"""The web chat API: conversations and their messages.

Six routes, all under /api, all answering JSON:

  POST   /api/conversations                     a new, empty conversation (body: {})
  GET    /api/conversations                     the user's conversations, newest activity first,
                                                each named by its stored title or first unexpired message
  PATCH  /api/conversations/{id}                set ({"title": "..."}) or reset ({"title": null})
                                                the user's own title for the conversation
  DELETE /api/conversations/{id}                delete the user's conversation and its history
  GET    /api/conversations/{id}/messages       the history (?limit=1..100, ?before=<message id>)
  POST   /api/conversations/{id}/messages       send a message, get the assistant's answer

Who. The user is whoever the session cookie resolves to on the server
(auth.require_user); a user id, a conversation owner or a role in the request is never
read. A conversation id that does not exist, belongs to somebody else or is not even a
UUID is the same 404 "conversation_not_found" for every route: nothing tells the caller
which of them it was.

Deleting a conversation (DELETE .../{id}). The conversation and every message, turn
request, stored message recipe and attachment beneath it are deleted in one transaction,
by the database's cascades (persistence.conversations.delete_conversation). Ownership is
the DELETE's WHERE, not a separate check. 204 when it was deleted; 404
conversation_not_found for a conversation that is unknown, somebody else's, already
deleted or not a UUID, all the same answer. A favourite is a copy with no key to the
conversation it came from (persistence.favorites), so it is untouched, as are all other
users' rows. There is no bulk deletion, no trash and no undo. A turn still being answered
for the deleted conversation stores nothing when it completes.

Sending a message (POST .../messages). The header `Idempotency-Key` (1 to 128 printable
ASCII characters, chosen by the client, one per message; not starting with "tg-", which is
the Telegram bot's: 400 invalid_idempotency_key) is required, and the body is
{"text": "..."}:

  201  the message was answered:
         {"conversation_id", "user_message": {...}, "assistant_message": {...},
          "truncated": bool, "replayed": false}
  200  the same key again with the same text, for a message that was answered: the same
         body, "replayed": true, and the header Idempotent-Replayed: true. Nothing is
         generated twice.
  409  conversation_busy (another message of this conversation is being answered) or
         turn_in_progress (this very request is): retryable, with Retry-After. Or
         turn_superseded / idempotency_key_unusable: not retryable with this key. Or
         idempotency_key_reused: the key was used before for a different text, a conflict
         with that earlier request and not a retry of it (send the message with a new key).
  5xx  the assistant failed (provider_*, interrupted) or the service did: the user's
         message is kept, marked "failed" in the history, `user_message_id` is in the
         error, and sending again with the SAME key tries again. A failed message does
         not become part of what the assistant is shown later.

Recipe-bound request (PP-01-A2-1). The body may add "recipe": {"message_id", "position"}
naming one stored structured recipe of this conversation, and "consent":
{"message_id", "position", "reset_boundary"} for a recipe whose message predates the
current context-reset boundary. A bound request must use an Idempotency-Key with the
reserved "recipe-" prefix; a retry may omit the recipe and is recovered from the stored
binding. The answer shape is the ordinary one. The recipe-specific errors are
recipe_not_found, recipe_reference_required, recipe_bound_key_required,
recipe_binding_conflict, recipe_consent_required (with reset_boundary),
recipe_consent_stale (with reset_boundary), recipe_authorization_expired,
recipe_source_unavailable, recipe_context_limit and recipe_reader_disabled.

Structured recipes. An assistant answer may carry validated recipes (the protocol of
house_helper.core.recipes, when the owner has switched it on). The history and the turn
answer name each of them as `"recipes": [{"position": 0, "title": "..."}]` on the
assistant message; that is all the page needs to offer one Save control for each, and the
favorite itself is copied by the favorites API from the stored recipe. A message without
one has no `recipes` field at all, so an ordinary answer keeps the response shape it
always had. The text is always the rendered answer: no marker or JSON block reaches a
client.

Errors. The catalogue and the shape of every error body are in diagnostics.py. Every
response, success or error, carries X-Correlation-ID (made by the server for this
request), `Cache-Control: no-store` and `Referrer-Policy: no-referrer`. Nothing the
client sent is echoed in an error: a request that cannot be understood is "invalid_request"
and not a quotation of it, and FastAPI's own validation errors (which quote the input) can
never reach the client because ChatRoute turns them into that. An unexpected exception is
logged by its class name and answered "internal_error": no traceback, no message.

Requests. A mutation must be application/json (a cross-site HTML form cannot send it),
at most MAX_BODY bytes, strict UTF-8 JSON without duplicate keys, with exactly the
fields it names. Its Origin, if the browser sends one, must be this site's (a request
without one passes, as for logout, unless it says it is cross-site in Sec-Fetch-Site).
The one exception is the conversation-title PATCH: it requires exactly one Origin header,
matching this site's, because that is what the A1 Scope Lock promises; Fetch Metadata is
not accepted in its place. The message text is trimmed, must not be empty, must not exceed
MAX_INPUT_LENGTH characters, and must not contain a control character other than tab,
newline and carriage return, or a lone surrogate: those cannot be stored everywhere (NUL
cannot be in a PostgreSQL text value, a surrogate cannot be encoded as UTF-8). No CORS
header is sent, ever: the page is served from the same origin as the API.

Reading writes nothing: the two GET routes take no write lock and never move a
conversation's updated_at.
"""

import json
import re
from typing import Any, Callable, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from sqlalchemy.exc import SQLAlchemyError
from starlette.requests import ClientDisconnect

from house_helper.core.limits import MAX_INPUT_LENGTH
from house_helper.persistence import attachments, conversations, message_recipes, turns
from house_helper.persistence.authn import AuthenticatedSession
from house_helper.persistence.conversations import ConversationNotFound, MessageView
from house_helper.persistence.identifiers import TELEGRAM_UPDATE_KEY_PREFIX, validate_idempotency_key
from house_helper.web.auth import AuthService, get_auth_service, require_user
from house_helper.web.database import DatabaseClosed, WebDatabase
from house_helper.web.dependencies import get_database
from house_helper.web.diagnostics import (
    CORRELATION_HEADER,
    ApiError,
    error_response,
    log_error,
    new_correlation_id,
)
from house_helper.web.turn_runner import TurnResult, WebTurnRunner

# 2000 characters, each at worst a 12-byte JSON escape of a character outside the
# basic plane ("😀"), and the framing around them.
MAX_BODY = 32 * 1024

DEFAULT_LIST_LIMIT = 50
MAX_LIST_LIMIT = 100

_PRIVATE_HEADERS = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}

_UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
_UNSTORABLE_TEXT = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ud800-\udfff]")
_NUMBER = re.compile(r"[0-9]{1,18}")


# --- the route wrapper ---------------------------------------------------------------


def _error_from_http(exc: HTTPException) -> ApiError:
    """An HTTPException raised by a dependency (auth.require_user, get_auth_service)."""
    if exc.status_code == 401:
        return ApiError("not_authenticated")
    if exc.status_code == 503:
        return ApiError("service_unavailable", category=f"HTTP{exc.status_code}")
    return ApiError("internal_error", category=f"HTTP{exc.status_code}")


class ChatRoute(APIRoute):
    """Every route of the chat API goes through here: the correlation id is made, and
    whatever goes wrong becomes one of the catalogue's errors with that id in it, in
    the log and in the body, without anything from the exception reaching either."""

    def get_route_handler(self) -> Callable[[Request], Any]:
        original = super().get_route_handler()
        route = f"{'/'.join(sorted(self.methods or ()))} {self.path}"

        async def handler(request: Request) -> Response:
            correlation_id = new_correlation_id()  # never taken from the request
            request.state.correlation_id = correlation_id
            request.state.route = route
            headers = {**_PRIVATE_HEADERS, CORRELATION_HEADER: correlation_id}
            try:
                response = await original(request)
            except ApiError as caught:
                error = caught  # (the name after "as" does not outlive its clause)
            except HTTPException as exc:
                error = _error_from_http(exc)
            except RequestValidationError:
                error = ApiError("invalid_request", category="RequestValidationError")
            except ClientDisconnect:
                error = ApiError("invalid_request", category="ClientDisconnect")
            except DatabaseClosed:
                error = ApiError("service_unavailable", category="DatabaseClosed")
            except SQLAlchemyError as exc:
                error = ApiError("service_unavailable", category=type(exc).__name__)
            except Exception as exc:  # a bug; CancelledError is not an Exception
                error = ApiError("internal_error", category=type(exc).__name__)
            else:
                response.headers.update(headers)
                return response
            if not error.logged:
                log_error(error, correlation_id, route)
            return error_response(error, correlation_id, headers)

        return handler


router = APIRouter(prefix="/api", route_class=ChatRoute)


# --- who is asking -------------------------------------------------------------------


def _origin_is_foreign(request: Request, own_origin: str) -> bool:
    """True if the browser says the request comes from another site: an Origin that is
    not ours ("null" included), or, with no Origin, a Sec-Fetch-Site that is neither
    ours nor the address bar. A request with neither header is not from a browser
    (a browser sends Origin with every POST) and carries no cookie it did not choose to."""
    origins = request.headers.getlist("origin")
    if origins:
        return len(origins) != 1 or origins[0] != own_origin
    return request.headers.get("sec-fetch-site", "same-origin").lower() not in ("same-origin", "none")


async def authenticated(
    request: Request, auth: AuthService = Depends(get_auth_service)
) -> AuthenticatedSession:
    """The user of a read: 401 for anything but a live session (require_user)."""
    return await require_user(request, auth)


async def authenticated_mutation(
    request: Request, auth: AuthService = Depends(get_auth_service)
) -> AuthenticatedSession:
    """The user of a write. The Origin is checked first: a request from another site is
    refused whether or not it carries a session."""
    if _origin_is_foreign(request, auth.settings.origin):
        raise ApiError("forbidden_origin")
    return await require_user(request, auth)


async def authenticated_title_mutation(
    request: Request, auth: AuthService = Depends(get_auth_service)
) -> AuthenticatedSession:
    """The user of a conversation-title write, which requires the Origin explicitly.

    PP-01-A1's Scope Lock (section 3) says PATCH is refused without the application's
    Origin, like every other mutation, and the audit reads that as exactly one Origin
    header equal to this site's. A request with no Origin, repeated Origins, a foreign
    one or a malformed one is forbidden_origin. Sec-Fetch-Site is never consulted as a
    substitute: a request that says same-origin there but carries no Origin is refused,
    unlike the other mutations. Authentication and account isolation are unchanged."""
    origins = request.headers.getlist("origin")
    if len(origins) != 1 or origins[0] != auth.settings.origin:
        raise ApiError("forbidden_origin")
    return await require_user(request, auth)


# --- reading a request ---------------------------------------------------------------


def _conversation_id(raw: str) -> UUID:
    if _UUID.fullmatch(raw) is None:
        raise ApiError("conversation_not_found")
    return UUID(raw)


def _query_number(
    request: Request, name: str, *, default: Optional[int], low: int, high: int
) -> Optional[int]:
    values = request.query_params.getlist(name)
    if not values:
        return default
    if len(values) != 1 or _NUMBER.fullmatch(values[0]) is None:
        raise ApiError("invalid_query")
    number = int(values[0])
    if not low <= number <= high:
        raise ApiError("invalid_query")
    return number


async def _read_json_object(request: Request, *, limit: int = MAX_BODY) -> dict:
    """The body as a JSON object. ApiError for anything else: a content type other than
    application/json (UTF-8 if it says), a body over `limit` (MAX_BODY unless the route
    has a larger bound of its own), bytes that are not UTF-8, JSON that does not parse or
    repeats a key, or a value that is not an object."""
    media, *parameters = (part.strip() for part in request.headers.get("content-type", "").split(";"))
    if media.lower() != "application/json":
        raise ApiError("unsupported_media_type")
    for parameter in parameters:
        name, _, value = parameter.partition("=")
        if name.strip().lower() != "charset" or value.strip().strip('"').lower() != "utf-8":
            raise ApiError("unsupported_media_type")

    declared = request.headers.get("content-length")
    if declared is not None and (not declared.isascii() or not declared.isdigit() or int(declared) > limit):
        raise ApiError("request_too_large")
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > limit:
            raise ApiError("request_too_large")
        chunks.append(chunk)

    def no_duplicates(pairs: list[tuple[str, Any]]) -> dict:
        keys = [key for key, _ in pairs]
        if len(set(keys)) != len(keys):
            raise ValueError("duplicate key")
        return dict(pairs)

    try:
        document = json.loads(b"".join(chunks).decode("utf-8"), object_pairs_hook=no_duplicates)
    except (ValueError, RecursionError):  # not UTF-8, not JSON, nested too deep, repeats a key
        raise ApiError("invalid_request", category="MalformedJson") from None
    if not isinstance(document, dict):
        raise ApiError("invalid_request", category="NotAnObject")
    return document


def _idempotency_key(request: Request) -> str:
    values = request.headers.getlist("idempotency-key")
    if not values:
        raise ApiError("idempotency_key_required")
    try:
        if len(values) != 1:
            raise ValueError("repeated header")
        key = validate_idempotency_key(values[0])
        if key.startswith(TELEGRAM_UPDATE_KEY_PREFIX):
            # Reserved for the Telegram bot's turns ("tg-<update id>"): a key made up here could
            # otherwise stand for somebody else's update (persistence.telegram, "the identity of
            # an update"). The page's own keys are "web-..." and are not touched.
            raise ValueError("a key of the Telegram bot")
        return key
    except ValueError:
        raise ApiError("invalid_idempotency_key") from None


def clean_message_text(raw: str) -> str:
    """A message as it is stored: trimmed, and ApiError if it is empty, has a character that
    cannot be stored, or is longer than MAX_INPUT_LENGTH. The same rule for every channel
    (the website's, and the Telegram bot's, which calls this too)."""
    text = raw.strip()
    if not text:
        raise ApiError("empty_message")
    if _UNSTORABLE_TEXT.search(text) is not None:
        raise ApiError("invalid_message_text")
    if len(text) > MAX_INPUT_LENGTH:
        raise ApiError("message_too_long", max_length=MAX_INPUT_LENGTH)
    return text


# PP-01-A2-1: a bound request names one stored recipe by (message_id, position). The
# largest id a JavaScript client carries without losing precision is 2**53 - 1.
MAX_SAFE_RECIPE_INT = 9007199254740991
MAX_RECIPE_POSITION = 4


def _recipe_int(value: Any, *, low: int, high: int) -> int:
    """A JSON integer in [low, high]. Booleans are rejected although Python's bool is an
    int; floats, strings and out-of-range values are rejected too."""
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ApiError("invalid_request", category="RecipeField")
    return value


def _recipe_binding(document: dict) -> Optional[turns.RecipeBinding]:
    if "recipe" not in document:
        return None
    raw = document["recipe"]
    if not isinstance(raw, dict) or set(raw) != {"message_id", "position"}:
        raise ApiError("invalid_request", category="RecipeBinding")
    return turns.RecipeBinding(
        message_id=_recipe_int(raw["message_id"], low=1, high=MAX_SAFE_RECIPE_INT),
        position=_recipe_int(raw["position"], low=0, high=MAX_RECIPE_POSITION),
    )


def _recipe_consent(
    document: dict, binding: Optional[turns.RecipeBinding]
) -> Optional[turns.RecipeConsent]:
    if "consent" not in document:
        return None
    raw = document["consent"]
    if binding is None:
        raise ApiError("invalid_request", category="ConsentWithoutRecipe")
    if not isinstance(raw, dict) or set(raw) != {"message_id", "position", "reset_boundary"}:
        raise ApiError("invalid_request", category="RecipeConsent")
    consent = turns.RecipeConsent(
        message_id=_recipe_int(raw["message_id"], low=1, high=MAX_SAFE_RECIPE_INT),
        position=_recipe_int(raw["position"], low=0, high=MAX_RECIPE_POSITION),
        reset_boundary=_recipe_int(raw["reset_boundary"], low=0, high=MAX_SAFE_RECIPE_INT),
    )
    # The consent must name the very recipe the request references; a confirmation for
    # another recipe authorizes nothing.
    if consent.message_id != binding.message_id or consent.position != binding.position:
        raise ApiError("invalid_request", category="ConsentMismatch")
    return consent


def _message_text(document: dict) -> str:
    """The text of an ordinary message: exactly {"text": "..."} (the pre-A2-1 shape).

    Kept as the narrow validator the page/shell parity tests call; the send route uses
    _message_document, which also accepts the optional recipe fields."""
    if set(document) != {"text"} or not isinstance(document["text"], str):
        raise ApiError("invalid_request", category="UnexpectedFields")
    return clean_message_text(document["text"])


def _message_document(
    document: dict,
) -> tuple[str, Optional[turns.RecipeBinding], Optional[turns.RecipeConsent]]:
    """The message text and its optional recipe reference and consent.

    Ordinary submissions keep the exact shape {"text": "..."}. A bound submission may add
    "recipe": {"message_id", "position"} and, for a pre-reset recipe, "consent":
    {"message_id", "position", "reset_boundary"}. Anything else is invalid_request."""
    if "text" not in document or set(document) - {"text", "recipe", "consent"}:
        raise ApiError("invalid_request", category="UnexpectedFields")
    if not isinstance(document["text"], str):
        raise ApiError("invalid_request", category="UnexpectedFields")
    text = clean_message_text(document["text"])
    binding = _recipe_binding(document)
    consent = _recipe_consent(document, binding)
    return text, binding, consent


# --- writing a response --------------------------------------------------------------


def _timestamp(value: Any) -> str:
    return value.isoformat()


def _conversation_json(summary: conversations.ConversationSummary) -> dict[str, Any]:
    return {
        "id": str(summary.id),
        "title": summary.title,
        "title_origin": summary.title_origin,
        "can_reset_title": summary.can_reset_title,
        "created_at": _timestamp(summary.created_at),
        "updated_at": _timestamp(summary.updated_at),
        "last_message_at": (
            None if summary.last_message_at is None else _timestamp(summary.last_message_at)
        ),
    }


def _recipe_json(
    recipe: message_recipes.RecipeSummary | message_recipes.StoredRecipe,
) -> dict[str, Any]:
    """One stored recipe as the page names it under its answer: where to save it from
    (message id is the message's own) and what to call its button. The recipe itself is
    read by the favorites API when the person saves it."""
    return {"position": recipe.position, "title": recipe.title}


# PP-01-A2-1: a terminal recipe refusal stores an internal reason in
# turn_requests.error_code; the history answers with the public code the page knows,
# so a reload keeps the meaningful message (and can suppress a same-key retry).
_REFUSAL_PUBLIC_CODES = {
    turns.REFUSAL_AUTHORIZATION: "recipe_authorization_expired",
    turns.REFUSAL_SOURCE: "recipe_source_unavailable",
    turns.REFUSAL_CONTEXT_LIMIT: "recipe_context_limit",
}


def _message_json(
    view: MessageView,
    recipes: tuple[message_recipes.RecipeSummary, ...] = (),
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "id": view.id,
        "role": view.role,
        "text": view.text,
        "created_at": _timestamp(view.created_at),
        "status": view.status,
    }
    if view.idempotency_key is not None:
        body["idempotency_key"] = view.idempotency_key
    if view.error_code is not None:
        body["error_code"] = _REFUSAL_PUBLIC_CODES.get(view.error_code, view.error_code)
    if view.attachment is not None:
        body["attachments"] = [_attachment_json(view.attachment)]
    if recipes:
        # Only an answer of the assistant can have them, and only when it carried some:
        # an ordinary answer keeps the response shape it always had.
        body["recipes"] = [_recipe_json(recipe) for recipe in recipes]
    return body


def _attachment_json(ref: attachments.AttachmentRef) -> dict[str, Any]:
    """A photo as the history names it: where to fetch it, never its bytes."""
    return {
        "id": str(ref.id),
        "content_type": ref.content_type,
        "size": ref.size_bytes,
        "url": f"/api/attachments/{ref.id}",
    }


def _turn_json(result: TurnResult) -> dict[str, Any]:
    done = result.completed
    user_message: dict[str, Any] = {
        "id": done.user_message.id,
        "role": "user",
        "text": done.user_message.text,
        "created_at": _timestamp(done.user_message.created_at),
        "status": conversations.MESSAGE_COMPLETED,
    }
    if done.user_message.attachment is not None:
        user_message["attachments"] = [_attachment_json(done.user_message.attachment)]
    assistant_message: dict[str, Any] = {
        "id": done.assistant_message.id,
        "role": "assistant",
        "text": done.assistant_message.text,
        "created_at": _timestamp(done.assistant_message.created_at),
        "status": conversations.MESSAGE_COMPLETED,
    }
    if done.recipes:
        assistant_message["recipes"] = [_recipe_json(recipe) for recipe in done.recipes]
    return {
        "conversation_id": str(done.conversation_id),
        "user_message": user_message,
        "assistant_message": assistant_message,
        "truncated": done.truncated,
        "replayed": result.replayed,
    }


# --- the routes ----------------------------------------------------------------------


@router.get("/attachments/{attachment_id}")
async def get_attachment(
    request: Request,
    attachment_id: str,
    current: AuthenticatedSession = Depends(authenticated),
    database: WebDatabase = Depends(get_database),
) -> Response:
    """A photo of the signed-in person, as the bytes it was stored with. A photo that does not
    exist, is somebody else's, has expired or whose id is not even a UUID is the same 404.
    The answer is `no-store` (the chat API's rule), cannot be sniffed into anything else and,
    if a browser ever rendered it as a document, runs nothing."""
    if _UUID.fullmatch(attachment_id) is None:
        raise ApiError("attachment_not_found")
    wanted = UUID(attachment_id)
    now = request.app.state.clock()
    found = await database.run(
        lambda session: attachments.get_for_user(session, current.user_id, wanted, now=now)
    )
    if found is None:
        raise ApiError("attachment_not_found")
    return Response(
        found.data,
        media_type=found.content_type,
        headers={
            "Content-Disposition": "inline",
            "Content-Security-Policy": "default-src 'none'; sandbox",
            "Cross-Origin-Resource-Policy": "same-origin",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/conversations")
async def create_conversation(
    request: Request,
    current: AuthenticatedSession = Depends(authenticated_mutation),
    database: WebDatabase = Depends(get_database),
) -> Response:
    if await _read_json_object(request):
        raise ApiError("invalid_request", category="UnexpectedFields")
    now = request.app.state.clock()
    created = await database.run(
        lambda session: conversations.create_conversation(session, current.user_id, now=now)
    )
    return JSONResponse(_conversation_json(created), status_code=201)


@router.get("/conversations")
async def list_conversations(
    request: Request,
    current: AuthenticatedSession = Depends(authenticated),
    database: WebDatabase = Depends(get_database),
) -> Response:
    limit = _query_number(
        request, "limit", default=DEFAULT_LIST_LIMIT, low=1, high=MAX_LIST_LIMIT
    )
    now = request.app.state.clock()
    page = await database.run(
        lambda session: conversations.list_conversations(session, current.user_id, now=now, limit=limit)
    )
    return JSONResponse(
        {
            "conversations": [_conversation_json(item) for item in page.conversations],
            "has_more": page.has_more,
        }
    )


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    current: AuthenticatedSession = Depends(authenticated_mutation),
    database: WebDatabase = Depends(get_database),
) -> Response:
    """Delete the signed-in person's conversation, with everything the database cascades
    from it. The id is read exactly as the reads read it: unknown, somebody else's,
    already deleted and malformed are the same 404. Favourites kept from its answers are
    copies and stay."""
    wanted = _conversation_id(conversation_id)
    try:
        await database.run(
            lambda session: conversations.delete_conversation(
                session, current.user_id, wanted
            )
        )
    except ConversationNotFound:
        raise ApiError("conversation_not_found") from None
    return Response(status_code=204)


@router.patch("/conversations/{conversation_id}")
async def rename_conversation(
    request: Request,
    conversation_id: str,
    current: AuthenticatedSession = Depends(authenticated_title_mutation),
    database: WebDatabase = Depends(get_database),
) -> Response:
    """Set or reset the signed-in person's own title for a conversation.

    Body: {"title": "<text>"} stores a user title; {"title": null} removes it and
    restores the derived (or missing) one. The answer is the conversation as the list
    shows it, so the page takes the resulting title and its origin from the server. A
    title over 200 code points is refused, never truncated. A conversation that is
    unknown, somebody else's or not a UUID is the same 404. A rename is navigation
    metadata: it changes no message, no object and no activity time.
    """
    wanted = _conversation_id(conversation_id)
    document = await _read_json_object(request)
    if set(document) != {"title"}:
        raise ApiError("invalid_request", category="UnexpectedFields")
    raw = document["title"]
    now = request.app.state.clock()
    if raw is None:
        def operation(session: Any) -> conversations.ConversationSummary:
            return conversations.reset_conversation_title(
                session, current.user_id, wanted, now=now
            )
    elif isinstance(raw, str):
        try:
            title = conversations.normalize_conversation_title(raw)
        except conversations.InvalidConversationTitle as exc:
            raise ApiError(
                {
                    "empty": "empty_title",
                    "too_long": "title_too_long",
                    "characters": "invalid_title",
                }[exc.reason]
            ) from None

        def operation(session: Any) -> conversations.ConversationSummary:
            return conversations.set_conversation_title(
                session, current.user_id, wanted, title=title, now=now
            )
    else:
        raise ApiError("invalid_request", category="UnexpectedFields")
    try:
        summary = await database.run(operation)
    except ConversationNotFound:
        raise ApiError("conversation_not_found") from None
    return JSONResponse(_conversation_json(summary))


@router.get("/conversations/{conversation_id}/messages")
async def list_messages(
    request: Request,
    conversation_id: str,
    current: AuthenticatedSession = Depends(authenticated),
    database: WebDatabase = Depends(get_database),
) -> Response:
    wanted = _conversation_id(conversation_id)
    limit = _query_number(
        request, "limit", default=DEFAULT_LIST_LIMIT, low=1, high=MAX_LIST_LIMIT
    )
    before = _query_number(request, "before", default=None, low=1, high=2**62)
    now = request.app.state.clock()

    def read_history(session: Any) -> Any:
        page = conversations.list_messages(
            session, current.user_id, wanted, now=now, limit=limit, before=before
        )
        # One extra read in the same transaction: which of the visible answers carry
        # structured recipes, so the page can offer one Save control for each. The
        # caller has just found these messages through the user's conversation.
        recipes = message_recipes.summaries_for_messages(
            session, [view.id for view in page.messages]
        )
        return page, recipes

    try:
        page, recipes = await database.run(read_history)
    except ConversationNotFound:
        raise ApiError("conversation_not_found") from None
    return JSONResponse(
        {
            "conversation_id": str(wanted),
            "messages": [
                _message_json(view, recipes.get(view.id, ())) for view in page.messages
            ],
            "has_more": page.has_more,
            "next_before": page.messages[0].id if page.has_more and page.messages else None,
        }
    )


@router.post("/conversations/{conversation_id}/messages")
async def send_message(
    request: Request,
    conversation_id: str,
    current: AuthenticatedSession = Depends(authenticated_mutation),
) -> Response:
    runner: Optional[WebTurnRunner] = request.app.state.chat
    if runner is None:
        raise ApiError("chat_unavailable", category="NotConfigured")
    wanted = _conversation_id(conversation_id)
    document = await _read_json_object(request)
    key = _idempotency_key(request)
    text, recipe, consent = _message_document(document)

    result = await runner.submit(
        user_id=current.user_id,
        conversation_id=wanted,
        idempotency_key=key,
        text=text,
        correlation_id=request.state.correlation_id,
        route=request.state.route,
        recipe=recipe,
        consent=consent,
    )
    if result.replayed:
        return JSONResponse(
            _turn_json(result), status_code=200, headers={"Idempotent-Replayed": "true"}
        )
    return JSONResponse(_turn_json(result), status_code=201)
