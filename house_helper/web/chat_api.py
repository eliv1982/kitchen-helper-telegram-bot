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
from house_helper.web import identity_protocol
from house_helper.web.auth import AuthService, get_auth_service, require_user
from house_helper.web.database import DatabaseClosed, WebDatabase
from house_helper.web.dependencies import get_database
from house_helper.web.diagnostics import (
    CATALOGUE,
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


def apply_identity_headers(
    request: Request,
    response: Response,
    covered: bool,
    *,
    continuity_only: bool = False,
) -> None:
    """Settle the protocol headers of one covered response (Contract §4.5, §4.6).

    Every response of a 21-route ``string-v1`` covered route carries
    `Vary: X-HH-Identity-Format`, merged with *every* `Vary` field line already present
    (a response may carry several); one that selected an exact form also carries
    `X-HH-Identity-Format-Applied: <selected token>`, errors and 204 included. A
    negotiation refusal carries no applied header, because no exact form was selected; an
    auth or Origin failure carries none either, because negotiation never ran.

    The two profile routes are in the closed continuity register but keep their legacy
    and ``string-v1`` headers unchanged; `continuity_only` leaves them untouched unless
    the request actually entered continuity negotiation (`request.state.identity_vary`).
    """
    if not covered:
        return
    if continuity_only and not getattr(request.state, "identity_vary", False):
        # Early profile refusals (Origin/authentication) happen before select_profile,
        # so consult the request header: a continuity-profile request still gets Vary,
        # with no applied confirmation; legacy/string-v1 profile stays unchanged.
        if not identity_protocol.profile_identity_negotiation_attempted(request):
            return
    response.headers["Vary"] = identity_protocol.merged_vary(
        response.headers.getlist("Vary")
    )
    token = getattr(request.state, "identity_token", None)
    if token is None and getattr(request.state, "identity_exact", False):
        # Unit-level callers that set only the historical boolean flag.
        token = identity_protocol.EXACT_TOKEN
    if token:
        response.headers[identity_protocol.APPLIED_HEADER] = token


class ChatRoute(APIRoute):
    """Every route of the chat API goes through here: the correlation id is made, and
    whatever goes wrong becomes one of the catalogue's errors with that id in it, in
    the log and in the body, without anything from the exception reaching either.

    PP-01-A2-3: on the covered routes this is also where the protocol headers settle
    (see `apply_identity_headers`)."""

    def get_route_handler(self) -> Callable[[Request], Any]:
        original = super().get_route_handler()
        route = f"{'/'.join(sorted(self.methods or ()))} {self.path}"
        string_covered = identity_protocol.is_covered(self.methods, self.path)
        covered = string_covered or identity_protocol.is_continuity_route(
            self.methods, self.path
        )
        continuity_only = covered and not string_covered

        def identity_headers(request: Request, response: Response) -> None:
            apply_identity_headers(
                request, response, covered, continuity_only=continuity_only
            )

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
                identity_headers(request, response)
                return response
            if not error.logged:
                log_error(error, correlation_id, route)
            response = error_response(
                error,
                correlation_id,
                headers,
                exact=getattr(request.state, "identity_exact", False),
            )
            identity_headers(request, response)
            return response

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


# PP-01-A2-3: the identity protocol runs as a dependency *after* the route's own Origin and
# authentication dependency, in the Contract §4.4 order. Declaring the same dependency the
# route declares (authenticated / authenticated_mutation / authenticated_title_mutation)
# means FastAPI evaluates it once per request (its cache), so the session is read once.


async def identity_read(
    request: Request, current: AuthenticatedSession = Depends(authenticated)
) -> identity_protocol.Identity:
    return identity_protocol.select(request, current)


async def identity_mutation(
    request: Request, current: AuthenticatedSession = Depends(authenticated_mutation)
) -> identity_protocol.Identity:
    return identity_protocol.select(request, current)


async def identity_title_mutation(
    request: Request, current: AuthenticatedSession = Depends(authenticated_title_mutation)
) -> identity_protocol.Identity:
    return identity_protocol.select(request, current)


async def identity_exact_only(
    request: Request, current: AuthenticatedSession = Depends(authenticated)
) -> identity_protocol.Identity:
    """The turn-status route has no legacy form: an absent header is a refusal."""
    return identity_protocol.select(request, current, require_exact=True)


async def identity_profile_read(
    request: Request, current: AuthenticatedSession = Depends(authenticated)
) -> identity_protocol.Identity:
    """The profile read is in the continuity register; legacy/string-v1 are unchanged."""
    return identity_protocol.select_profile(request, current)


async def identity_profile_mutation(
    request: Request, current: AuthenticatedSession = Depends(authenticated_mutation)
) -> identity_protocol.Identity:
    """The profile write: Origin and authentication precede profile negotiation."""
    return identity_protocol.select_profile(request, current)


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


def _query_exact_before(request: Request) -> Optional[int]:
    """The exact `?before=` cursor: one canonical M string (Contract §3.4, §6.2).

    No leading zeros, at most 19 digits, 1..2**63-1. A malformed or repeated value is
    `invalid_query`, as the legacy grammar's failures are. The legacy `[0-9]{1,18}` /
    2**62 parser stays in `_query_number` and is used when the header is absent.
    """
    values = request.query_params.getlist("before")
    if not values:
        return None
    if len(values) != 1:
        raise ApiError("invalid_query")
    number = identity_protocol.canonical(values[0], "M")
    if number is None:
        raise ApiError("invalid_query")
    return number


def exact_string_id(value: Any, domain: str) -> int:
    """A canonical string identity of `domain` from a JSON body, or `invalid_request`."""
    number = identity_protocol.canonical(value, domain)
    if number is None:
        raise ApiError("invalid_request", category="ExactIdentity")
    return number


def exact_document(document: dict, identity: identity_protocol.Identity) -> dict:
    """The body's field mapping: in exact mode the matching root guard is validated and
    removed (``string-v1`` or ``string-v1-continuity``, Contract §7.1)."""
    if not identity.exact:
        return document
    expected = identity.token or identity_protocol.EXACT_TOKEN
    return identity_protocol.strip_json_guard(document, expected)


def guarded_resource_id(
    raw: str, not_found: str, identity: identity_protocol.Identity
) -> UUID:
    """The outer resource UUID of a bodyless DELETE (Contract §7.2).

    Exact mode requires the selected form's guard: `s1~` for ``string-v1`` and `s2~` for
    ``string-v1-continuity``. Without the selected prefix the refusal is
    `identity_guard_required`. After stripping, a value that is not a UUID is the route's
    own not-found answer. Legacy mode keeps the existing plain-UUID parser, so a guarded
    path without the header is that same not-found answer.
    """
    if not identity.exact:
        if _UUID.fullmatch(raw) is None:
            raise ApiError(not_found)
        return UUID(raw)
    prefix = (
        identity_protocol.CONTINUITY_DELETE_GUARD_PREFIX
        if identity.continuity
        else identity_protocol.DELETE_GUARD_PREFIX
    )
    stripped = identity_protocol.strip_delete_guard(raw, prefix)
    if stripped is None:
        raise ApiError("identity_guard_required")
    if _UUID.fullmatch(stripped) is None:
        raise ApiError(not_found)
    return UUID(stripped)


def _reject_json_constant(value: str) -> Any:
    """Refuse a nonstandard JSON constant (`NaN`, `Infinity`, `-Infinity`).

    RFC 8259 has no such literals; Python's `json` accepts them by default. Exact mode
    refuses them as malformed JSON before any guard is examined (F07). Legacy decoding is
    not changed: it keeps the permissive behavior it always had.
    """
    raise ValueError(f"nonstandard JSON constant: {value}")


async def _read_json_object(
    request: Request, *, limit: int = MAX_BODY, strict: bool = False
) -> dict:
    """The body as a JSON object. ApiError for anything else: a content type other than
    application/json (UTF-8 if it says), a body over `limit` (MAX_BODY unless the route
    has a larger bound of its own), bytes that are not UTF-8, JSON that does not parse or
    repeats a key, or a value that is not an object.

    `strict` is used only by exact-mode writes: it additionally refuses the nonstandard
    constants `NaN`, `Infinity` and `-Infinity`, which are not JSON. The legacy reader is
    left permissive, exactly as it was (F07)."""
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
        document = json.loads(
            b"".join(chunks).decode("utf-8"),
            object_pairs_hook=no_duplicates,
            parse_constant=_reject_json_constant if strict else None,
        )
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


def _recipe_binding(
    document: dict, *, exact: bool = False
) -> Optional[turns.RecipeBinding]:
    if "recipe" not in document:
        return None
    raw = document["recipe"]
    if not isinstance(raw, dict) or set(raw) != {"message_id", "position"}:
        raise ApiError("invalid_request", category="RecipeBinding")
    return turns.RecipeBinding(
        # Exact mode: the S identity is a canonical string; legacy keeps the JSON integer.
        message_id=(
            exact_string_id(raw["message_id"], "S")
            if exact
            else _recipe_int(raw["message_id"], low=1, high=MAX_SAFE_RECIPE_INT)
        ),
        position=_recipe_int(raw["position"], low=0, high=MAX_RECIPE_POSITION),
    )


def _recipe_consent(
    document: dict, binding: Optional[turns.RecipeBinding], *, exact: bool = False
) -> Optional[turns.RecipeConsent]:
    if "consent" not in document:
        return None
    raw = document["consent"]
    if binding is None:
        raise ApiError("invalid_request", category="ConsentWithoutRecipe")
    if not isinstance(raw, dict) or set(raw) != {"message_id", "position", "reset_boundary"}:
        raise ApiError("invalid_request", category="RecipeConsent")
    consent = turns.RecipeConsent(
        message_id=(
            exact_string_id(raw["message_id"], "S")
            if exact
            else _recipe_int(raw["message_id"], low=1, high=MAX_SAFE_RECIPE_INT)
        ),
        position=_recipe_int(raw["position"], low=0, high=MAX_RECIPE_POSITION),
        reset_boundary=(
            exact_string_id(raw["reset_boundary"], "B")
            if exact
            else _recipe_int(raw["reset_boundary"], low=0, high=MAX_SAFE_RECIPE_INT)
        ),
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
    document: dict, *, exact: bool = False
) -> tuple[str, Optional[turns.RecipeBinding], Optional[turns.RecipeConsent]]:
    """The message text and its optional recipe reference and consent.

    Ordinary submissions keep the exact shape {"text": "..."}. A bound submission may add
    "recipe": {"message_id", "position"} and, for a pre-reset recipe, "consent":
    {"message_id", "position", "reset_boundary"}. Anything else is invalid_request. In
    exact mode the identities are canonical strings and the guard member has already been
    removed by the caller."""
    if "text" not in document or set(document) - {"text", "recipe", "consent"}:
        raise ApiError("invalid_request", category="UnexpectedFields")
    if not isinstance(document["text"], str):
        raise ApiError("invalid_request", category="UnexpectedFields")
    text = clean_message_text(document["text"])
    binding = _recipe_binding(document, exact=exact)
    consent = _recipe_consent(document, binding, exact=exact)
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
    *,
    exact: bool = False,
) -> dict[str, Any]:
    if exact:
        # F02: exact output may not spell an identity the frozen M domain does not admit.
        # An inadmissible stored id is an adapter failure, not a value to coerce.
        identity_protocol.require_projected_identity(view.id, "M")
    body: dict[str, Any] = {
        # PP-01-A2-3: the message identity is a canonical M string in exact mode; the
        # legacy surface keeps the JSON number it always sent. Positions stay numeric.
        "id": str(view.id) if exact else view.id,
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


def _turn_json(result: TurnResult, *, exact: bool = False) -> dict[str, Any]:
    done = result.completed
    if exact:
        identity_protocol.require_projected_identity(done.user_message.id, "M")
        identity_protocol.require_projected_identity(done.assistant_message.id, "M")
    user_message: dict[str, Any] = {
        "id": str(done.user_message.id) if exact else done.user_message.id,
        "role": "user",
        "text": done.user_message.text,
        "created_at": _timestamp(done.user_message.created_at),
        "status": conversations.MESSAGE_COMPLETED,
    }
    if done.user_message.attachment is not None:
        user_message["attachments"] = [_attachment_json(done.user_message.attachment)]
    assistant_message: dict[str, Any] = {
        "id": str(done.assistant_message.id) if exact else done.assistant_message.id,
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
    identity: identity_protocol.Identity = Depends(identity_mutation),
    database: WebDatabase = Depends(get_database),
) -> Response:
    if exact_document(
                await _read_json_object(request, strict=identity.exact), identity
            ):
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
    identity: identity_protocol.Identity = Depends(identity_read),
    database: WebDatabase = Depends(get_database),
) -> Response:
    # The capability read: after /auth/me, a confirmed exact GET of this route is the token
    # that promises the complete covered contract (Contract §4.7). No body or identity
    # field changes here; the negotiation dependency and the route class carry the headers.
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
    identity: identity_protocol.Identity = Depends(identity_mutation),
    database: WebDatabase = Depends(get_database),
) -> Response:
    """Delete the signed-in person's conversation, with everything the database cascades
    from it. The id is read exactly as the reads read it: unknown, somebody else's,
    already deleted and malformed are the same 404. Favourites kept from its answers are
    copies and stay. In exact mode the outer UUID is guarded with `s1~` (Contract §7.2)."""
    wanted = guarded_resource_id(conversation_id, "conversation_not_found", identity)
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
    identity: identity_protocol.Identity = Depends(identity_title_mutation),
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
    document = exact_document(
                await _read_json_object(request, strict=identity.exact), identity
            )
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
    identity: identity_protocol.Identity = Depends(identity_read),
    database: WebDatabase = Depends(get_database),
) -> Response:
    wanted = _conversation_id(conversation_id)
    limit = _query_number(
        request, "limit", default=DEFAULT_LIST_LIMIT, low=1, high=MAX_LIST_LIMIT
    )
    if identity.exact:
        # Contract §3.4/§6.2: the exact cursor is a canonical M string; the legacy
        # 18-digit/2**62 grammar is not reused as an exact substitute.
        before = _query_exact_before(request)
    else:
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
    next_before = page.messages[0].id if page.has_more and page.messages else None
    return JSONResponse(
        {
            "conversation_id": str(wanted),
            "messages": [
                _message_json(view, recipes.get(view.id, ()), exact=identity.exact)
                for view in page.messages
            ],
            "has_more": page.has_more,
            # Exact mode: M canonical string, exactly the oldest returned id, null at the
            # end. Legacy keeps the JSON number it always sent.
            "next_before": (
                (str(next_before) if next_before is not None else None)
                if identity.exact
                else next_before
            ),
        }
    )


@router.post("/conversations/{conversation_id}/messages")
async def send_message(
    request: Request,
    conversation_id: str,
    current: AuthenticatedSession = Depends(authenticated_mutation),
    identity: identity_protocol.Identity = Depends(identity_mutation),
) -> Response:
    runner: Optional[WebTurnRunner] = request.app.state.chat
    if runner is None:
        raise ApiError("chat_unavailable", category="NotConfigured")
    wanted = _conversation_id(conversation_id)
    # Exact mode: the root guard is validated and removed *before* the existing message
    # parser runs (Contract §7.1); a guarded body without the header never reaches here.
    document = exact_document(
                await _read_json_object(request, strict=identity.exact), identity
            )
    key = _idempotency_key(request)
    text, recipe, consent = _message_document(document, exact=identity.exact)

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
            _turn_json(result, exact=identity.exact),
            status_code=200,
            headers={"Idempotent-Replayed": "true"},
        )
    return JSONResponse(_turn_json(result, exact=identity.exact), status_code=201)


# PP-01-A2-1 refuses a bound turn for one of these internal reasons; the turn-status read
# answers the public code the page knows, exactly as the history does.
_TURN_STATUS_PUBLIC_ERROR = {
    turns.TurnStatus.FAILED.value: _REFUSAL_PUBLIC_CODES,
    turns.TurnStatus.CANCELLED.value: _REFUSAL_PUBLIC_CODES,
}


@router.get("/conversations/{conversation_id}/turn-status")
async def read_turn_status(
    request: Request,
    conversation_id: str,
    current: AuthenticatedSession = Depends(authenticated),
    identity: identity_protocol.Identity = Depends(identity_exact_only),
    database: WebDatabase = Depends(get_database),
) -> Response:
    """The exact-only, read-only status of one turn request (Contract §3.7, §10).

    Selection is by the authenticated owner (through the conversation's ownership), the
    exact conversation and the exact original key. The retained `user_message_id` is
    joined in that same conversation with role `user`, under independent strict
    `TurnRequest.expires_at > now` and `Message.expires_at > now` predicates. A
    `completed` turn whose assistant message is expired, missing or not an assistant of
    this conversation is not a `200 completed`: it is the confirmed `404 turn_not_found`.
    Nothing is written, locked, claimed or sent to a provider.

    No answer content, key, protocol, intent or expiry is echoed. `assistant_message_id`
    is `null` unless completed; `error_code` appears only for a failed or cancelled turn
    whose stored code maps to a catalogued public code.
    """
    wanted = _conversation_id(conversation_id)
    key = _idempotency_key(request)
    now = request.app.state.clock()
    try:
        view = await database.run(
            lambda session: turns.read_turn_status(
                session,
                user_id=current.user_id,
                conversation_id=wanted,
                idempotency_key=key,
                now=now,
            )
        )
    except ConversationNotFound:
        raise ApiError("conversation_not_found") from None
    if view is None:
        # No retained turn, an expired turn or user message, or a completed turn without
        # a valid retained assistant identity: unavailable evidence, not non-acceptance.
        raise ApiError("turn_not_found")
    body: dict[str, Any] = {
        "conversation_id": str(wanted),
        "status": view.status,
        "user_message": {
            "id": str(view.user_message_id),
            "text": view.user_message_text,
        },
        "assistant_message_id": (
            None
            if view.assistant_message_id is None
            else str(view.assistant_message_id)
        ),
    }
    public_error = _TURN_STATUS_PUBLIC_ERROR.get(view.status)
    if public_error is not None and view.error_code is not None:
        code = public_error.get(view.error_code, view.error_code)
        if code in CATALOGUE:
            body["error_code"] = code
    return JSONResponse(body)
