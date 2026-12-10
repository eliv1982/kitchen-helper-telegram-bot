"""The favorites API: answers, and recipes of answers, that a user chose to keep.

Five routes under /api, all answering JSON, built the way chat_api.py's are (the same route
class, so the same correlation id, headers, error catalogue and log line; the same session,
Origin and body rules, except that an edit's body has a larger bound of its own: it carries
every field of the favorite, see MAX_EDIT_BODY):

  GET    /api/favorites                the user's favorites, newest first, without their text
  POST   /api/favorites                keep an answer, or one recipe of it
  GET    /api/favorites/{id}           one favorite, with its text and its fields
  PATCH  /api/favorites/{id}           edit its title, text (text kind), structured fields
                                       (structured kind) or personal note, by version
  DELETE /api/favorites/{id}           remove it

Who. The user is whoever the session cookie resolves to on the server; a user id or an owner
in the request is never read. A favorite that does not exist, belongs to somebody else or is
not even a UUID is the same 404 "favorite_not_found" for every route; a conversation that is
not the user's (or not a UUID) is the same 404 "conversation_not_found" as in the chat API.

Household measures (KH-F01-B1, extended by KH-F01-B1.1-C). The detail body carries an
additive `measures` object (measure_targets.measure_block_v2): the released B1 ingredient
conversions (the signed-in person's resolved target capacities, statuses and reasons,
exact rationals, practical rounded values, presentation) plus the additive
`schema_version: 2` data -- per-term `source_terms` with `capacity_origin`, step span
annotations with exact code-point offsets and text hashes, the per-term provenance audit,
and an analysis summary. Step hints follow the same exact arithmetic and 5% gate and use
no capacity inherited from a linked ingredient (OD-03). A GET may carry
`?source_glass_ml=<50..1000>` to clarify an undeclared source glass; an invalid value is
the catalogue's invalid_measure, and the clarification affects only this answer (nothing is
stored) and applies to both ingredient and step terms that are still undeclared. A
conversion that cannot be built does not fail the recipe: `measures` is null and the detail
is served normally. Derived analysis failures are confined to their own section and never
produce a new 4xx/5xx. The block is read-only: no conversion read writes to a favorite,
recipe, ingredient or shopping list. The same block is in the PATCH answer, with no
clarification parameter, recomputed at the new version.

Ingredient-specific mass conversion (KH-F01-B2-2). The same block carries an independent
`mass_conversions` extension (its own `schema_version: 1`): one item per quantified mass
ingredient, with the stored name and amount verbatim, a closed status/reason, and -- only
for an approved reference -- an approximate volume count or piece count with its evidence
identifier and registry revision. The shipped registry approves no reference, so a real
recipe reports non-conversion reasons and no number. The extension is a separate failure
domain: it never alters `ingredients`, `steps`, `provenance`, `analysis` or the outer
`schema_version` (still 2), and a failure inside it cannot null `measures`.

Keeping an answer (POST). The body is {"conversation_id", "message_id"} and, optionally,
"recipe_index" (0 to MAX_RECIPES_PER_REPLY - 1). Without it, the old behaviour is exactly
preserved: the whole assistant answer is copied as text. With it, only that structured
recipe of the answer is copied, from message_recipes, which the turn runner populates when
the answer is committed (KH-F06C). The text and the fields are read from the database,
never from the request, so a favorite can only ever be a real answer (or a real recipe of
one) of the assistant to this user. The answers:

  201  kept: the summary with "created": true
  200  that answer (that recipe) was already a favorite: the same summary with
         "created": false, and nothing is written (so a tap that is repeated, or a retry
         after a lost reply, is harmless)
  404  conversation_not_found / message_not_found (no such answer in it, not the
         assistant's or expired) / recipe_not_found (the answer has no accepted recipe at
         that position)
  409  favorites_full: the user keeps as many as they may (both kinds together)

A favorite is a copy (see persistence.favorites): it has no deadline and does not depend on
the conversation, so it stays when the history expires. Removing one (DELETE, 204) deletes
only the copy.

Editing (PATCH). The body names "expected_version" and at least one of "title", "text",
"notes" (a text favorite), or "title", "servings", "ingredients", "steps", "notes" (a
structured one). A field that is not named is left as it is; a field the kind does not have,
an unknown field, a missing or invalid expected_version and a value that cannot be stored
are all 400 invalid_request. Ownership, the source message, the recipe
position, the kind and created_at cannot be edited: they are not among the fields, and the
database refuses their change on the ORM path too. The answer is the detail body (the same
shape as GET, with the new version):

  200  changed: version is one more than the version named
  404  favorite_not_found (unknown, somebody else's, removed: not told apart)
  409  favorite_conflict: the favorite changed since expected_version; nothing is written
         and the client reloads (no UI for this is added in this stage)

Editing is server-side and DB-only: no model, no provider, no spelling correction. A text
favorite's text is stored as entered; a structured favorite's content is rendered again by
persistence.favorites.favorite_content from the validated fields.

Feature switch. HOUSE_HELPER_STRUCTURED_RECIPES (web.settings, off by default) switches
the *generation* of structured recipes: the assistant's prompt addition and the parser in
front of rendering (core.openai_chat), and the page's per-recipe Save controls. It is not a
switch of these routes, deliberately. GET and the detail read serve stored favorites of
both kinds; PATCH and DELETE must keep working for a structured favorite that already
exists (turning generation off is not a reason to strand it); and POST with
"recipe_index" copies a recipe that is already stored, makes no provider call and creates
no new structured content, so refusing it would add a failure mode without protecting
anything. What the switch does prevent is new structured rows: with it off the backend the
application builds is asked for no blocks and parses none, so the turn runner is given no
Recipe to store. It never deletes or rewrites a stored row, and the schema guard stays at
0010: disabling a feature is not a downgrade.
"""

import re
from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse

from house_helper.core.recipes import (
    MAX_RECIPE_BLOCK_LENGTH,
    MAX_RECIPES_PER_REPLY,
    MAX_TITLE_LENGTH,
)
from house_helper.persistence import favorites, profile as profile_store
from house_helper.persistence.authn import AuthenticatedSession
from house_helper.persistence.models import MAX_FAVORITE_NOTES_LENGTH
from house_helper.persistence.conversations import ConversationNotFound
from house_helper.web import identity_protocol, measure_targets
from house_helper.web.chat_api import (
    _UUID,
    ChatRoute,
    _conversation_id,
    _read_json_object,
    _timestamp,
    authenticated,
    authenticated_mutation,
    exact_document,
    exact_string_id,
    guarded_resource_id,
    identity_mutation,
    identity_read,
)
from house_helper.web.database import WebDatabase
from house_helper.web.dependencies import get_database
from house_helper.web.diagnostics import ApiError

# The largest message id the body may name (the same bound as the history's ?before=).
_MAX_MESSAGE_ID = 2**62

# The largest body a valid edit can send, which is much larger than the chat API's
# MAX_BODY: an edit carries every field of the favorite, and a favorite's own bounds are
# far wider than a message's. A text favorite's text is at most MAX_FAVORITE_TEXT_LENGTH
# characters; a structured favorite's title, servings, ingredients and steps are at most
# MAX_RECIPE_BLOCK_LENGTH characters together on the protocol's compact wire form. A
# title and the notes are bounded separately (MAX_TITLE_LENGTH, and the notes' own
# MAX_FAVORITE_NOTES_LENGTH). JSON may write one character as twelve bytes (the two
# \uXXXX escapes of one outside the basic plane; a quote or a backslash takes two, other
# characters one to four), and the field names, the expected version and the punctuation
# add a few dozen more. The larger kind decides. It is still one finite, defensive bound,
# larger than any valid edit and far smaller than an oversized request may claim.
MAX_EDIT_BODY = 12 * (
    max(favorites.MAX_FAVORITE_TEXT_LENGTH, MAX_RECIPE_BLOCK_LENGTH)
    + MAX_TITLE_LENGTH
    + MAX_FAVORITE_NOTES_LENGTH
) + 1024

_EDITABLE_FIELDS = frozenset(
    {"expected_version", "title", "text", "notes", "servings", "ingredients", "steps"}
)

router = APIRouter(prefix="/api", route_class=ChatRoute)


def _favorite_id(raw: str) -> UUID:
    if _UUID.fullmatch(raw) is None:
        raise ApiError("favorite_not_found")
    return UUID(raw)


def _summary_json(item: favorites.FavoriteSummary, *, exact: bool = False) -> dict[str, Any]:
    if exact:
        # F02: the stored source is M and the returned version is V; a stored value outside
        # either frozen domain is the sanitized adapter failure, never an invalid string.
        identity_protocol.require_projected_identity(item.source_message_id, "M")
        identity_protocol.require_returned_version(item.version)
    return {
        "id": str(item.id),
        "title": item.title,
        # PP-01-A2-3: the stored source message is an M string in exact mode; the write
        # request named it in F. position stays numeric (-1 text / 0-4 structured).
        "message_id": str(item.source_message_id) if exact else item.source_message_id,
        "created_at": _timestamp(item.created_at),
        "kind": item.kind,
        "recipe_index": item.source_recipe_index,
        "version": item.version,
    }


def _ingredient_json(item: Any) -> dict[str, str]:
    return {"name": item.name, "amount": item.amount}


def _detail_json(
    found: favorites.FavoriteDetail,
    measures: Optional[dict[str, Any]],
    *,
    exact: bool = False,
) -> dict[str, Any]:
    if exact:
        identity_protocol.require_projected_identity(found.source_message_id, "M")
        identity_protocol.require_returned_version(found.version)
    return {
        "id": str(found.id),
        "title": found.title,
        "text": found.text,
        "message_id": str(found.source_message_id) if exact else found.source_message_id,
        "created_at": _timestamp(found.created_at),
        "updated_at": _timestamp(found.updated_at),
        "kind": found.kind,
        "recipe_index": found.source_recipe_index,
        "version": found.version,
        "notes": found.notes,
        "servings": found.servings,
        "ingredients": (
            None
            if found.ingredients is None
            else [_ingredient_json(item) for item in found.ingredients]
        ),
        "steps": None if found.steps is None else list(found.steps),
        "measures": measures,
    }


# A clarification is a whole number of millilitres; leading zeros are harmless, and the
# value is checked against the same approved fence as a declared source glass.
_SOURCE_GLASS_TEXT = re.compile(r"[0-9]{1,4}")


def _source_glass(request: Request) -> Optional[int]:
    """The optional ?source_glass_ml= clarification, validated, or None.

    A repeated parameter, a value that is not digits, or one outside 50--1000 mL is
    invalid_measure. Only the detail GET accepts it; it is never read from a body and is
    never persisted.
    """
    values = request.query_params.getlist("source_glass_ml")
    if not values:
        return None
    if len(values) != 1 or _SOURCE_GLASS_TEXT.fullmatch(values[0]) is None:
        raise ApiError("invalid_measure")
    value = int(values[0])
    if not 50 <= value <= 1000:
        raise ApiError("invalid_measure")
    return value


def _measures_block(
    session: Any,
    user_id: UUID,
    found: favorites.FavoriteDetail,
    *,
    source_glass_ml: Optional[int] = None,
    correlation_id: Optional[str] = None,
) -> Optional[dict[str, Any]]:
    """The person's target measures applied to this favorite's ingredients and steps.

    The target capacities are read from the signed-in person's own profile (never from
    the request). The block is bound to the detail's version so a client can reject a
    stale answer. A catastrophic conversion failure is confined to this block: the caller
    still serves the readable recipe, with `measures` null. Inside the block, provenance
    and step failures are confined further and leave the ingredient hints intact. The
    request's correlation id reaches the B2 diagnostics, if the caller has one.
    """
    profile = profile_store.get_profile(session, user_id)
    try:
        # A corrupt stored override is confined like any other conversion failure: the
        # recipe stays readable and no target is clamped or invented (15.6.4).
        target = measure_targets.volumes(
            profile.measures.glass_ml,
            profile.measures.teaspoon_ml,
            profile.measures.tablespoon_ml,
        )
        return measure_targets.measure_block_v2(
            found.ingredients,
            found.steps,
            target,
            source_glass_ml=source_glass_ml,
            favorite_version=found.version,
            correlation_id=correlation_id,
        )
    except Exception:
        # The recipe itself is still readable; only its conversion section is missing.
        return None


# The Favorite edit version interval (OD-04): an edit at 2147483647 would make the
# successor overflow the stored 1..2147483647 domain, so the edit input stops one lower.
MAX_FAVORITE_EDIT_VERSION = 2147483646


def _kept_answer(document: dict, *, exact: bool = False) -> tuple[UUID, int, Optional[int]]:
    """The conversation, the message and the optional recipe position a request names:
    exactly those fields, and nothing else. A conversation id that is not a UUID is a
    conversation that is not there; a message id that is not a positive whole number (a
    boolean included) is a request that cannot be understood. In exact mode the message is
    the canonical F string of the write id (Contract §3.8)."""
    if set(document) not in (
        {"conversation_id", "message_id"},
        {"conversation_id", "message_id", "recipe_index"},
    ):
        raise ApiError("invalid_request", category="UnexpectedFields")
    conversation, message = document["conversation_id"], document["message_id"]
    if not isinstance(conversation, str):
        raise ApiError("invalid_request", category="UnexpectedFields")
    if exact:
        message = exact_string_id(message, "F")
    elif (
        isinstance(message, bool)
        or not isinstance(message, int)
        or not 1 <= message <= _MAX_MESSAGE_ID
    ):
        raise ApiError("invalid_request", category="UnexpectedFields")
    recipe_index = document.get("recipe_index")
    if "recipe_index" in document and (
        isinstance(recipe_index, bool)
        or not isinstance(recipe_index, int)
        or not 0 <= recipe_index < MAX_RECIPES_PER_REPLY
    ):
        raise ApiError("invalid_request", category="UnexpectedFields")
    return _conversation_id(conversation), message, recipe_index


def _edit(document: dict, *, exact: bool = False) -> tuple[int, dict[str, Any]]:
    """The expected version and the fields an edit names. Unknown fields, a missing or
    invalid expected_version and an edit that names no field are refused here; whether the
    kind has the field is decided against the row (persistence.favorites). In exact mode
    the version is a JSON integer in the Favorite edit interval 1..2147483646 (Contract
    §3.8, OD-04); it is never a string, never defaulted and never falls back."""
    if set(document) - _EDITABLE_FIELDS:
        raise ApiError("invalid_request", category="UnexpectedFields")
    if "expected_version" not in document:
        raise ApiError("invalid_request", category="UnexpectedFields")
    expected_version = document["expected_version"]
    if (
        isinstance(expected_version, bool)
        or not isinstance(expected_version, int)
        or expected_version < 1
        or (exact and expected_version > MAX_FAVORITE_EDIT_VERSION)
    ):
        raise ApiError("invalid_request", category="UnexpectedFields")
    changes = {
        name: value for name, value in document.items() if name != "expected_version"
    }
    if not changes:
        raise ApiError("invalid_request", category="UnexpectedFields")
    return expected_version, changes


@router.get("/favorites")
async def list_favorites(
    current: AuthenticatedSession = Depends(authenticated),
    identity: identity_protocol.Identity = Depends(identity_read),
    database: WebDatabase = Depends(get_database),
) -> Response:
    kept = await database.run(lambda session: favorites.list_favorites(session, current.user_id))
    return JSONResponse(
        {"favorites": [_summary_json(item, exact=identity.exact) for item in kept]}
    )


@router.post("/favorites")
async def keep_favorite(
    request: Request,
    current: AuthenticatedSession = Depends(authenticated_mutation),
    identity: identity_protocol.Identity = Depends(identity_mutation),
    database: WebDatabase = Depends(get_database),
) -> Response:
    document = exact_document(
        await _read_json_object(request, strict=identity.exact), identity
    )
    conversation_id, message_id, recipe_index = _kept_answer(
        document, exact=identity.exact
    )
    now = request.app.state.clock()
    try:
        saved = await database.run(
            lambda session: favorites.save_favorite(
                session,
                current.user_id,
                conversation_id,
                message_id,
                now=now,
                recipe_index=recipe_index,
            )
        )
    except ConversationNotFound:
        raise ApiError("conversation_not_found") from None
    except favorites.MessageNotFound:
        raise ApiError("message_not_found") from None
    except favorites.RecipeNotFound:
        raise ApiError("recipe_not_found") from None
    except favorites.FavoritesFull:
        raise ApiError("favorites_full") from None
    body = {**_summary_json(saved.favorite, exact=identity.exact), "created": saved.created}
    return JSONResponse(body, status_code=201 if saved.created else 200)


@router.patch("/favorites/{favorite_id}")
async def edit_favorite(
    favorite_id: str,
    request: Request,
    current: AuthenticatedSession = Depends(authenticated_mutation),
    identity: identity_protocol.Identity = Depends(identity_mutation),
    database: WebDatabase = Depends(get_database),
) -> Response:
    wanted = _favorite_id(favorite_id)
    expected_version, changes = _edit(
        exact_document(
            await _read_json_object(
                request, limit=MAX_EDIT_BODY, strict=identity.exact
            ),
            identity,
        ),
        exact=identity.exact,
    )
    now = request.app.state.clock()

    def edited(session):
        updated = favorites.update_favorite(
            session,
            current.user_id,
            wanted,
            expected_version=expected_version,
            changes=changes,
            now=now,
        )
        measures = _measures_block(
            session,
            current.user_id,
            updated,
            correlation_id=getattr(request.state, "correlation_id", None),
        )
        # RA02-02: the complete required exact projection is built before the transaction
        # commits. A deterministic invalid projection raises inside database.run(), which
        # rolls the edit back; nothing is caught or compensated after commit.
        return _detail_json(updated, measures, exact=identity.exact)

    try:
        body = await database.run(edited)
    except favorites.FavoriteNotFound:
        raise ApiError("favorite_not_found") from None
    except favorites.FavoriteConflict:
        raise ApiError("favorite_conflict") from None
    except favorites.InvalidFavorite:
        raise ApiError("invalid_request", category="InvalidFavoriteField") from None
    except profile_store.ProfileNotFound:
        raise ApiError("not_authenticated") from None
    return JSONResponse(body)


@router.get("/favorites/{favorite_id}")
async def read_favorite(
    favorite_id: str,
    request: Request,
    current: AuthenticatedSession = Depends(authenticated),
    identity: identity_protocol.Identity = Depends(identity_read),
    database: WebDatabase = Depends(get_database),
) -> Response:
    wanted = _favorite_id(favorite_id)
    source_glass_ml = _source_glass(request)

    def detail(session):
        found = favorites.get_favorite(session, current.user_id, wanted)
        return found, _measures_block(
            session,
            current.user_id,
            found,
            source_glass_ml=source_glass_ml,
            correlation_id=getattr(request.state, "correlation_id", None),
        )

    try:
        found, measures = await database.run(detail)
    except favorites.FavoriteNotFound:
        raise ApiError("favorite_not_found") from None
    except profile_store.ProfileNotFound:
        raise ApiError("not_authenticated") from None
    return JSONResponse(_detail_json(found, measures, exact=identity.exact))


@router.delete("/favorites/{favorite_id}")
async def remove_favorite(
    favorite_id: str,
    current: AuthenticatedSession = Depends(authenticated_mutation),
    identity: identity_protocol.Identity = Depends(identity_mutation),
    database: WebDatabase = Depends(get_database),
) -> Response:
    wanted = guarded_resource_id(favorite_id, "favorite_not_found", identity)
    try:
        await database.run(
            lambda session: favorites.remove_favorite(session, current.user_id, wanted)
        )
    except favorites.FavoriteNotFound:
        raise ApiError("favorite_not_found") from None
    return Response(status_code=204)
