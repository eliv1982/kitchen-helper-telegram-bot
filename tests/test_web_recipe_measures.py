"""PP-01-A2-2: the recipe read's opt-in household measures, through the real application.

The recipe is a real one the scripted assistant answered with and the turn runner stored,
so the rows read here are the rows the application wrote. Nothing reaches a provider and
the database is a real migrated SQLite file. The tests pin the frozen contract:

  * the default read preserves the existing response schema, canonical values, statuses,
    error codes and consumer behavior -- no measure fields, no profile lookup, no
    composition, every other query parameter ignored;
  * `?measures=1` is the exact opt-in grammar (invalid_query otherwise, whatever the
    flags say), and `?source_glass_ml=50..1000` is honoured only under it;
  * the Reader's block is bound to the full resolved recipe identity, keeps
    `schema_version: 2` and never carries a favorite version;
  * D-1 graceful degradation: Reader off answers `reader_disabled` and a recoverable
    composition failure answers `composition_failed`, both with the canonical recipe;
  * authentication, ownership, association, role, retention, existence and validation
    keep their established answers, and an ineligible recipe never reaches the profile;
  * the capacities are the signed-in person's own, per account, refreshed on the next
    request, and nothing is ever written.
"""

from datetime import timedelta
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
import sqlalchemy as sa

from house_helper.core.backend import BackendReply
from house_helper.core.recipes import Ingredient, Recipe, render_recipe
from house_helper.persistence import profile as profile_store
from house_helper.persistence.models import (
    MESSAGE_RETENTION,
    Conversation,
    FavoriteRecipe,
    Message,
    MessageRecipe,
    ShoppingList,
    ShoppingListItem,
    ShoppingListRequest,
    User,
)
from house_helper.web import measure_targets, shopping_api
from tests.auth_support import CLIENT_SECRET
from tests.chat_support import ScriptedBackend, chat_app, error_of, post_headers
from tests.persistence_support import stored

pytestmark = pytest.mark.asyncio

# The clarification case (an undeclared glass), a declared nonstandard capacity, a spoon,
# a metric volume and a mass: every B1/B2 outcome the block can carry.
INGREDIENTS = (
    Ingredient("вода", "1 стакан"),
    Ingredient("молоко", "1 стакан 240 мл"),
    Ingredient("масло", "2 ст. л."),
    Ingredient("мука", "500 мл"),
    Ingredient("соль", "300 г"),
)
STEPS = ("Влейте 500 мл воды.", "Добавьте 1 стакан молока.")
RECIPE = Recipe(
    index=0,
    title="Тесто",
    servings="2 порции",
    ingredients=INGREDIENTS,
    steps=STEPS,
)
DEFAULT_TARGET = {"glass_ml": 250, "teaspoon_ml": 5, "tablespoon_ml": 15}
CATEGORY = "recipe_measures_composition"


def backend() -> ScriptedBackend:
    """The same real answer, as many times as the tests need one."""
    reply = BackendReply(text=render_recipe(RECIPE), recipes=(RECIPE,))
    return ScriptedBackend(reply, reply, reply, reply, reply, reply)


def url(conversation, message, position=0) -> str:
    return f"/api/conversations/{conversation}/messages/{message}/recipes/{position}"


async def answer(chat, client=None, key="k-1"):
    client = client or chat.client
    conversation = await chat.create(client)
    sent = await chat.send(conversation, "Что приготовить?", key, client)
    assert sent.status_code == 201, sent.text
    return conversation, sent.json()["assistant_message"]["id"]


async def read(chat, conversation, message, query="", client=None, position=0):
    return await (client or chat.client).get(url(conversation, message, position) + query)


async def set_measures(chat, client=None, **measures):
    response = await (client or chat.client).patch(
        "/api/profile", json={"measures": measures}, headers=post_headers()
    )
    assert response.status_code == 200, response.text
    return response


# Non-null, non-default overrides seeded before a non-mutation baseline. They differ from
# the system defaults (250/5/15), so a read that cleared them, or that rewrote the
# profile's updated_at, is detectable (V07B-R1-F05).
NON_DEFAULT_MEASURES = {"glass_ml": 317, "teaspoon_ml": 11, "tablespoon_ml": 43}


async def seed_personal_measures(chat, client=None) -> None:
    """Store and verify the overrides a non-mutation snapshot must find present."""
    response = await set_measures(chat, client, **NON_DEFAULT_MEASURES)
    for name, value in NON_DEFAULT_MEASURES.items():
        assert response.json()["measures"][name]["override"] == value


def canonical(message) -> dict:
    return {
        "message_id": message,
        "position": 0,
        "title": "Тесто",
        "servings": "2 порции",
        "ingredients": [
            {"name": item.name, "amount": item.amount} for item in INGREDIENTS
        ],
        "steps": list(STEPS),
    }


def insert_stored_answer(
    chat, conversation: str, message_id: int, *, position: int = 0
) -> None:
    """A valid assistant message and its structured recipe under an explicit identity.

    The two rows are written through the ORM in one transaction, with the same fields
    the turn runner writes; only the message id is chosen by the test, so the read can be
    exercised at a value the A2-1 transport bound would refuse. Nothing is weakened: the
    foreign key, the assistant-role CHECK, the position CHECK and the protocol's own
    validation all still accept these rows.
    """
    now = chat.clock()
    with chat.base.factory() as db, db.begin():
        db.add(
            Message(
                id=message_id,
                conversation_id=UUID(conversation),
                role="assistant",
                content=render_recipe(RECIPE),
                created_at=now,
                expires_at=now + MESSAGE_RETENTION,
            )
        )
        db.add(
            MessageRecipe(
                message_id=message_id,
                position=position,
                title=RECIPE.title,
                servings=RECIPE.servings,
                ingredients=[
                    {"name": item.name, "amount": item.amount}
                    for item in RECIPE.ingredients
                ],
                steps=list(RECIPE.steps),
                created_at=now,
            )
        )


class _Calls:
    """A stand-in that counts each call and fails loudly if the production path reaches it.

    The count is asserted OUTSIDE the route's exception boundary: the route confines an
    unexpected composition failure, so an AssertionError raised here cannot be relied on
    to surface. The counter is the evidence; the raise is only a belt-and-braces signal.
    """

    def __init__(self) -> None:
        self.count = 0

    def __call__(self, *args, **kwargs):
        self.count += 1
        raise AssertionError("this request must not read the profile or compose measures")


def forbid_personalization(monkeypatch):
    """Two observable spies: no profile lookup and no composition are allowed.

    Returns (profile_calls, compose_calls); the caller asserts both counts are zero.
    """
    profile_calls = _Calls()
    compose_calls = _Calls()
    monkeypatch.setattr(shopping_api.profile_store, "get_profile", profile_calls)
    monkeypatch.setattr(measure_targets, "measure_block_for_recipe", compose_calls)
    return profile_calls, compose_calls


def assert_no_personalization(spies) -> None:
    profile_calls, compose_calls = spies
    assert profile_calls.count == 0, "the profile was read for a non-personalizing request"
    assert compose_calls.count == 0, "measures were composed for a non-personalizing request"


async def saved_favorite(chat, conversation, message, client=None) -> dict:
    """A non-empty favorite of the answer, so the non-mutation checks have rows to compare."""
    response = await (client or chat.client).post(
        "/api/favorites",
        json={
            "conversation_id": conversation,
            "message_id": message,
            "recipe_index": 0,
        },
        headers=post_headers(),
    )
    assert response.status_code == 201, response.text
    return response.json()


async def saved_shopping_list(
    chat, conversation, message, key="list-k-1", client=None
) -> dict:
    """A non-empty saved list (and its request ledger), copied from the stored recipe."""
    response = await (client or chat.client).post(
        "/api/shopping-lists",
        json={
            "source": "message",
            "conversation_id": conversation,
            "message_id": message,
            "recipe_index": 0,
        },
        headers=post_headers(key),
    )
    assert response.status_code == 201, response.text
    return response.json()


async def with_saved_rows(chat, conversation, message) -> None:
    """Both kinds of persisted copy exist before the reads under test begin."""
    await saved_favorite(chat, conversation, message)
    await saved_shopping_list(chat, conversation, message)


class _FlagCounter:
    """The application's settings, with each read of `recipe_reader` counted.

    Only the route reads the flag from `request.app.state.settings`; the auth service holds
    its own settings object, so this proxy observes the Reader-flag evaluation itself and
    nothing else. `reads` is the evidence for the frozen ordering (Teya IM-F07).
    """

    def __init__(self, settings) -> None:
        self._settings = settings
        self.reads = 0

    def __getattr__(self, name):
        if name == "recipe_reader":
            self.reads += 1
        return getattr(self._settings, name)


def expire(chat, message_id: int) -> None:
    """Make an answer expired without moving the clock (which would end the session)."""
    now = chat.clock()
    with chat.base.factory() as db, db.begin():
        connection = db.connection()
        mark = "?" if connection.dialect.paramstyle == "qmark" else "%s"
        connection.exec_driver_sql(
            f"UPDATE messages SET created_at = {mark}, expires_at = {mark} WHERE id = {mark}",
            (
                stored(now - timedelta(days=400)),
                stored(now - timedelta(days=35)),
                message_id,
            ),
        )


def corrupt_ingredients(chat, message_id: int) -> None:
    """A stored row the protocol could never have produced: a JSON string, not a list."""
    with chat.base.factory() as db, db.begin():
        connection = db.connection()
        mark = "?" if connection.dialect.paramstyle == "qmark" else "%s"
        connection.exec_driver_sql(
            f"UPDATE message_recipes SET ingredients = {mark} WHERE message_id = {mark}",
            ('"not a list"', message_id),
        )


def by_position(block) -> dict:
    return {item["position"]: item for item in block["ingredients"]}


# --- the default read is exactly what it was -----------------------------------------------


async def test_a_default_read_is_the_canonical_recipe_with_no_measure_fields(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answer(chat)

        response = await read(chat, conversation, message)

    assert response.status_code == 200
    assert response.json() == canonical(message)  # both measure fields absent
    assert response.headers["x-correlation-id"].startswith("hh-")
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "query",
    [
        "?source_glass_ml=abc",
        "?source_glass_ml=",
        "?source_glass_ml=200&source_glass_ml=250",
        "?source_glass_ml=1001",
        "?limit=0&before=x&measures_extra=1",
    ],
)
async def test_a_default_read_ignores_every_other_query_parameter(tmp_path, query):
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)

        response = await read(chat, conversation, message, query)

    assert response.status_code == 200
    assert response.json() == canonical(message)


async def test_a_default_read_never_reads_the_profile_or_composes(tmp_path, monkeypatch):
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)
        spies = forbid_personalization(monkeypatch)

        response = await read(chat, conversation, message)

    assert response.status_code == 200
    assert response.json() == canonical(message)
    assert_no_personalization(spies)


# --- the opt-in grammar --------------------------------------------------------------------


@pytest.mark.parametrize(
    "query",
    [
        "?measures=",
        "?measures=0",
        "?measures=true",
        "?measures=01",
        "?measures=2",
        "?measures=1&measures=1",
    ],
)
@pytest.mark.parametrize("recipe_reader", [False, True])
async def test_a_malformed_opt_in_is_a_bad_query_whatever_the_reader_says(
    tmp_path, monkeypatch, query, recipe_reader
):
    async with chat_app(
        tmp_path, backend(), recipe_reader=recipe_reader
    ) as chat:
        conversation, message = await answer(chat)
        spies = forbid_personalization(monkeypatch)

        response = await read(chat, conversation, message, query)

    assert response.status_code == 400
    assert error_of(response)["detail"] == "invalid_query"
    assert_no_personalization(spies)


async def test_the_frozen_error_precedence_is_kept(tmp_path):
    """Path syntax (step 2) precedes the opt-in grammar (step 3), which precedes the
    conversation-existence check (step 5): a malformed identifier is answered as the path
    contract says, a malformed opt-in as invalid_query, whatever the identifiers name."""
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)

        bad_position = await read(chat, conversation, message, "?measures=0", position=9)
        bad_message = await read(chat, conversation, "not-a-number", "?measures=0")
        unknown_conversation = await chat.client.get(
            f"/api/conversations/{uuid4()}/messages/{message}/recipes/0?measures=0"
        )

    assert (bad_position.status_code, error_of(bad_position)["detail"]) == (
        404,
        "recipe_not_found",
    )
    assert (bad_message.status_code, error_of(bad_message)["detail"]) == (
        404,
        "message_not_found",
    )
    assert (unknown_conversation.status_code, error_of(unknown_conversation)["detail"]) == (
        400,
        "invalid_query",
    )


async def test_authentication_precedes_a_malformed_query(tmp_path):
    """Step 1 outranks the query grammar: without a session the answer is 401, however
    malformed the opt-in and the clarification are."""
    async with chat_app(tmp_path, backend(), sign_in_first=False, recipe_reader=True) as chat:
        response = await chat.client.get(
            f"/api/conversations/{uuid4()}/messages/1/recipes/0"
            "?measures=0&source_glass_ml=abc"
        )

    assert response.status_code == 401
    assert error_of(response)["detail"] == "not_authenticated"


async def test_authentication_precedes_malformed_path_identifiers(tmp_path):
    """V07B-R1-F06: step 1 outranks step 2.

    Without a session, a route request whose path identifiers are syntactically malformed
    is still answered 401 not_authenticated, not a path-level 404. The path parser runs
    only after authentication has resolved the session.
    """
    async with chat_app(tmp_path, backend(), sign_in_first=False, recipe_reader=True) as chat:
        response = await chat.client.get(
            "/api/conversations/not-a-uuid/messages/not-a-number/recipes/not-a-position"
            "?measures=1"
        )

    assert response.status_code == 401
    assert error_of(response)["detail"] == "not_authenticated"


async def test_a_malformed_opt_in_precedes_a_malformed_clarification(tmp_path):
    """Step 3 (the opt-in grammar) is decided before step 4 (the clarification grammar)."""
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)

        response = await read(
            chat, conversation, message, "?measures=0&source_glass_ml=abc"
        )

    assert response.status_code == 400
    assert error_of(response)["detail"] == "invalid_query"


async def test_a_malformed_clarification_precedes_the_recipe_lookup(tmp_path):
    """Step 4 outranks every lookup: a syntactically valid but nonexistent identity does
    not turn a malformed clarification into a 404."""
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)

        unknown_conversation = await chat.client.get(
            f"/api/conversations/{uuid4()}/messages/1/recipes/0"
            "?measures=1&source_glass_ml=49"
        )
        unknown_message = await read(
            chat, conversation, message + 1, "?measures=1&source_glass_ml=49"
        )
        unknown_recipe = await read(
            chat, conversation, message, "?measures=1&source_glass_ml=49", position=4
        )

    for response in (unknown_conversation, unknown_message, unknown_recipe):
        assert response.status_code == 400
        assert error_of(response)["detail"] == "invalid_measure"


@pytest.mark.parametrize("recipe_reader", [False, True])
async def test_one_measures_one_is_accepted(tmp_path, recipe_reader):
    async with chat_app(
        tmp_path, backend(), recipe_reader=recipe_reader
    ) as chat:
        conversation, message = await answer(chat)

        response = await read(chat, conversation, message, "?measures=1")

    assert response.status_code == 200


# --- the four flag combinations and the closed status taxonomy -----------------------------


@pytest.mark.parametrize("structured_recipes", [False, True])
async def test_the_reader_off_answers_reader_disabled_without_personalizing(
    tmp_path, monkeypatch, structured_recipes
):
    async with chat_app(
        tmp_path,
        backend(),
        structured_recipes=structured_recipes,
        recipe_reader=False,
    ) as chat:
        conversation, message = await answer(chat)
        spies = forbid_personalization(monkeypatch)

        default = await read(chat, conversation, message)
        opt_in = await read(chat, conversation, message, "?measures=1")

    assert_no_personalization(spies)
    assert default.status_code == 200 and default.json() == canonical(message)
    assert opt_in.status_code == 200
    body = opt_in.json()
    assert body["measures"] is None
    assert body["measures_status"] == "reader_disabled"
    assert {k: v for k, v in body.items() if k not in {"measures", "measures_status"}} == (
        canonical(message)
    )


@pytest.mark.parametrize("structured_recipes", [False, True])
async def test_the_reader_on_composes_for_a_valid_opt_in(tmp_path, structured_recipes):
    async with chat_app(
        tmp_path,
        backend(),
        structured_recipes=structured_recipes,
        recipe_reader=True,
    ) as chat:
        conversation, message = await answer(chat)

        default = await read(chat, conversation, message)
        opt_in = await read(chat, conversation, message, "?measures=1")

    assert default.json() == canonical(message)
    body = opt_in.json()
    assert body["measures_status"] == "available"
    block = body["measures"]
    assert block["schema_version"] == 2
    assert "favorite_version" not in block
    assert block["recipe_identity"] == {
        "conversation_id": conversation,
        "message_id": message,
        "position": 0,
    }
    assert block["target"] == DEFAULT_TARGET
    assert block["source_glass_ml"] is None
    assert sorted(by_position(block)) == [0, 1, 2, 3]  # the 300 g salt has no B1 item
    assert block["source_glass_required"] is True
    assert block["steps_source_glass_required"] is True
    assert {k: v for k, v in body.items() if k not in {"measures", "measures_status"}} == (
        canonical(message)
    )


# --- Teya IM-F07: the frozen processing order of the Reader flag ----------------------------


@pytest.mark.parametrize("recipe_reader", [False, True])
async def test_the_reader_flag_is_read_once_only_after_a_valid_opt_in(
    tmp_path, recipe_reader
):
    async with chat_app(tmp_path, backend(), recipe_reader=recipe_reader) as chat:
        conversation, message = await answer(chat)
        counter = _FlagCounter(chat.app.state.settings)
        chat.app.state.settings = counter

        default = await read(chat, conversation, message)
        assert counter.reads == 0  # a default read never evaluates the flag

        opt_in = await read(chat, conversation, message, "?measures=1")
        # Exactly one evaluation: the same value decides composition and the status.
        assert counter.reads == 1

    assert default.status_code == 200 and default.json() == canonical(message)
    assert opt_in.status_code == 200
    assert opt_in.json()["measures_status"] == (
        "available" if recipe_reader else "reader_disabled"
    )


async def test_the_reader_flag_is_not_read_when_the_lookup_or_request_fails(
    tmp_path,
):
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)
        counter = _FlagCounter(chat.app.state.settings)
        chat.app.state.settings = counter

        unknown_recipe = await read(
            chat, conversation, message, "?measures=1", position=4
        )
        assert counter.reads == 0

        corrupt_ingredients(chat, message)
        invalid_stored = await read(chat, conversation, message, "?measures=1")
        assert counter.reads == 0

        expire(chat, message)
        expired = await read(chat, conversation, message, "?measures=1")
        malformed = await read(chat, conversation, message, "?measures=0")

    assert (unknown_recipe.status_code, error_of(unknown_recipe)["detail"]) == (
        404,
        "recipe_not_found",
    )
    assert (invalid_stored.status_code, error_of(invalid_stored)["detail"]) == (
        500,
        "internal_error",
    )
    assert (expired.status_code, error_of(expired)["detail"]) == (
        404,
        "message_not_found",
    )
    assert (malformed.status_code, error_of(malformed)["detail"]) == (
        400,
        "invalid_query",
    )
    assert counter.reads == 0


async def test_the_reader_binding_names_the_resolved_identity_not_the_request(
    tmp_path,
):
    """A second recipe of another answer carries its own message id and position."""
    other = Recipe(
        index=1,
        title="Омлет",
        servings=None,
        ingredients=(Ingredient("яйца", "3 шт."),),
        steps=("Взбейте и обжарьте.",),
    )
    reply = BackendReply(
        text=render_recipe(RECIPE) + render_recipe(other), recipes=(RECIPE, other)
    )
    async with chat_app(tmp_path, ScriptedBackend(reply), recipe_reader=True) as chat:
        conversation = await chat.create()
        sent = await chat.send(conversation, "Два рецепта", "k-1")
        message = sent.json()["assistant_message"]["id"]

        first = (await read(chat, conversation, message, "?measures=1", position=0)).json()
        second = (await read(chat, conversation, message, "?measures=1", position=1)).json()

    assert first["measures"]["recipe_identity"] == {
        "conversation_id": conversation,
        "message_id": message,
        "position": 0,
    }
    assert second["measures"]["recipe_identity"] == {
        "conversation_id": conversation,
        "message_id": message,
        "position": 1,
    }
    assert second["title"] == "Омлет"
    assert second["measures"]["ingredients"] == []  # 3 eggs is a count, not a volume


# --- the Reader's identity domain is the recipe read, not A2-1's transport ------------------


@pytest.mark.parametrize("recipe_reader", [False, True])
@pytest.mark.parametrize("message_id", [2**53 - 1, 2**53 + 1])
async def test_a_stored_identity_at_or_above_the_safe_integer_bound_reads_normally(
    tmp_path, message_id, recipe_reader
):
    """V07B-R1-F01: a valid stored recipe whose message id is at or above the JavaScript
    safe-integer bound is an ordinary recipe-read identity.

    The A2-1 transport and durable-binding cap (2**53 - 1) gates bound chat, not ordinary
    recipe reading: the authoritative endpoint accepted this identity, so the Reader
    annotation must carry it exactly rather than fail composition at that boundary.
    """
    async with chat_app(tmp_path, backend(), recipe_reader=recipe_reader) as chat:
        conversation = await chat.create()
        insert_stored_answer(chat, conversation, message_id)

        default = await read(chat, conversation, message_id)
        opt_in = await read(chat, conversation, message_id, "?measures=1")

    # 1. The default canonical read succeeds, for both identities.
    assert default.status_code == 200
    assert default.json() == canonical(message_id)

    # 2. A valid opt-in is answered with HTTP 200 in both Reader states.
    assert opt_in.status_code == 200
    body = opt_in.json()
    # The canonical fields are preserved beside the annotation, and the canonical message
    # id agrees with the identity the test stored.
    assert body["message_id"] == message_id
    assert {k: v for k, v in body.items() if k not in {"measures", "measures_status"}} == (
        canonical(message_id)
    )

    if not recipe_reader:
        # 7. Reader disabled keeps the existing D-1 contract, whatever the identity.
        assert body["measures"] is None
        assert body["measures_status"] == "reader_disabled"
        return

    # 3. Reader enabled produces the available composition.
    assert body["measures_status"] == "available"
    block = body["measures"]

    # 4. The complete measure block carries the exact authorized identity.
    assert block["recipe_identity"] == {
        "conversation_id": conversation,
        "message_id": message_id,
        "position": 0,
    }
    assert block["schema_version"] == 2 and "favorite_version" not in block

    # 5. The canonical message id and the annotation message id agree exactly.
    assert block["recipe_identity"]["message_id"] == body["message_id"] == message_id

    # 6. The composition semantics are the ordinary ones for this stored recipe.
    assert block["target"] == DEFAULT_TARGET
    assert block["source_glass_required"] is True
    assert sorted(by_position(block)) == [0, 1, 2, 3]
    assert by_position(block)[1]["exact"] == {"numerator": 24, "denominator": 25}
    assert by_position(block)[3]["exact"] == {"numerator": 2, "denominator": 1}


# --- the source-glass clarification ---------------------------------------------------------


async def test_the_clarification_applies_only_under_a_valid_opt_in(tmp_path):
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)

        block = (await read(chat, conversation, message, "?measures=1&source_glass_ml=200")).json()[
            "measures"
        ]
        without = (await read(chat, conversation, message, "?source_glass_ml=200")).json()

    assert block["source_glass_ml"] == 200
    assert by_position(block)[0]["exact"] == {"numerator": 4, "denominator": 5}
    assert by_position(block)[1]["exact"] == {"numerator": 24, "denominator": 25}
    assert without == canonical(message)  # ignored entirely without the opt-in


@pytest.mark.parametrize("recipe_reader", [False, True])
async def test_leading_zeros_are_harmless_under_the_opt_in(tmp_path, recipe_reader):
    async with chat_app(tmp_path, backend(), recipe_reader=recipe_reader) as chat:
        conversation, message = await answer(chat)

        response = await read(
            chat, conversation, message, "?measures=1&source_glass_ml=0200"
        )

    assert response.status_code == 200
    if recipe_reader:
        assert response.json()["measures"]["source_glass_ml"] == 200
        assert response.json()["measures_status"] == "available"
    else:
        assert response.json()["measures"] is None
        assert response.json()["measures_status"] == "reader_disabled"


@pytest.mark.parametrize("recipe_reader", [False, True])
@pytest.mark.parametrize("value", [50, 1000])
async def test_the_clarification_fence_accepts_its_bounds(tmp_path, recipe_reader, value):
    async with chat_app(tmp_path, backend(), recipe_reader=recipe_reader) as chat:
        conversation, message = await answer(chat)

        response = await read(
            chat, conversation, message, f"?measures=1&source_glass_ml={value}"
        )

    assert response.status_code == 200
    body = response.json()
    if recipe_reader:
        assert body["measures"]["source_glass_ml"] == value
        assert body["measures_status"] == "available"
    else:
        assert body["measures"] is None
        assert body["measures_status"] == "reader_disabled"


async def test_a_valid_clarification_with_the_reader_off_serves_the_recipe_uncomposed(
    tmp_path, monkeypatch
):
    """The clarification is validated, then ignored: the canonical recipe is served with
    `reader_disabled`, and neither the profile nor the composer is touched."""
    async with chat_app(tmp_path, backend(), recipe_reader=False) as chat:
        conversation, message = await answer(chat)
        spies = forbid_personalization(monkeypatch)

        response = await read(
            chat, conversation, message, "?measures=1&source_glass_ml=200"
        )

    body = response.json()
    assert body["measures"] is None
    assert body["measures_status"] == "reader_disabled"
    assert {k: v for k, v in body.items() if k not in {"measures", "measures_status"}} == (
        canonical(message)
    )
    assert_no_personalization(spies)


@pytest.mark.parametrize("recipe_reader", [False, True])
@pytest.mark.parametrize(
    "query",
    [
        "?measures=1&source_glass_ml=",
        "?measures=1&source_glass_ml=abc",
        "?measures=1&source_glass_ml=49",
        "?measures=1&source_glass_ml=1001",
        "?measures=1&source_glass_ml=-5",
        "?measures=1&source_glass_ml=200.0",
        "?measures=1&source_glass_ml=200&source_glass_ml=250",
        # More than four ASCII digits: an in-range value carried by excessive leading
        # zeros and an over-range five-digit value are both refused by the grammar.
        "?measures=1&source_glass_ml=00050",
        "?measures=1&source_glass_ml=0000200",
        "?measures=1&source_glass_ml=10000",
        # Non-ASCII digits (Arabic-Indic ٥٠, fullwidth ５０), percent-encoded so the query
        # parser hands the exact Unicode text to the ASCII-only rule.
        "?measures=1&source_glass_ml=%D9%A5%D9%A0",
        "?measures=1&source_glass_ml=%EF%BC%95%EF%BC%90",
    ],
)
async def test_an_unusable_clarification_under_the_opt_in_is_a_bad_measure(
    tmp_path, monkeypatch, query, recipe_reader
):
    async with chat_app(tmp_path, backend(), recipe_reader=recipe_reader) as chat:
        conversation, message = await answer(chat)
        spies = forbid_personalization(monkeypatch)

        response = await read(chat, conversation, message, query)

    assert response.status_code == 400
    assert error_of(response)["detail"] == "invalid_measure"
    assert_no_personalization(spies)


async def test_the_clarification_is_request_scoped_and_never_persisted(tmp_path):
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)
        await seed_personal_measures(chat)
        chat.clock.advance(minutes=1)  # a profile write would stamp a new updated_at
        profile_before = (await chat.client.get("/api/profile")).json()
        before = snapshot(chat)
        assert before["profiles"][0][2:5] == (317, 11, 43)

        assert (await read(chat, conversation, message, "?measures=1&source_glass_ml=250")).status_code == 200

        after = snapshot(chat)
        profile_after = (await chat.client.get("/api/profile")).json()
        plain = (await read(chat, conversation, message, "?measures=1")).json()["measures"]

    assert after == before
    assert profile_after == profile_before
    assert plain["source_glass_ml"] is None


# --- the failure boundaries ------------------------------------------------------------------


async def test_a_recoverable_composition_failure_keeps_the_recipe_readable(
    tmp_path, monkeypatch
):
    def broken(*args, **kwargs):
        raise RuntimeError("the composition exploded")

    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)
        monkeypatch.setattr(measure_targets, "measure_block_for_recipe", broken)

        response = await read(chat, conversation, message, "?measures=1")

    assert response.status_code == 200
    body = response.json()
    assert body["measures"] is None
    assert body["measures_status"] == "composition_failed"
    assert {k: v for k, v in body.items() if k not in {"measures", "measures_status"}} == (
        canonical(message)
    )


async def test_a_corrupt_personal_override_is_a_composition_failure(
    tmp_path, monkeypatch
):
    corrupt = SimpleNamespace(
        measures=SimpleNamespace(glass_ml=49, teaspoon_ml=None, tablespoon_ml=None)
    )
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)
        monkeypatch.setattr(
            shopping_api.profile_store, "get_profile", lambda session, user_id: corrupt
        )

        response = await read(chat, conversation, message, "?measures=1")

    assert response.status_code == 200
    body = response.json()
    assert body["measures"] is None and body["measures_status"] == "composition_failed"
    assert [item["amount"] for item in body["ingredients"]] == [
        item.amount for item in INGREDIENTS
    ]


async def test_a_missing_user_record_keeps_the_authentication_answer(tmp_path, monkeypatch):
    def missing(session, user_id):
        raise profile_store.ProfileNotFound(str(user_id))

    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)
        monkeypatch.setattr(shopping_api.profile_store, "get_profile", missing)

        response = await read(chat, conversation, message, "?measures=1")

    assert response.status_code == 401
    assert error_of(response)["detail"] == "not_authenticated"


async def test_an_infrastructure_failure_is_not_a_degraded_success(tmp_path, monkeypatch):
    def outage(session, user_id):
        raise sa.exc.SQLAlchemyError("connection lost while reading the profile")

    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)
        monkeypatch.setattr(shopping_api.profile_store, "get_profile", outage)

        response = await read(chat, conversation, message, "?measures=1")

    assert response.status_code == 503
    assert error_of(response)["detail"] == "service_unavailable"
    assert "connection lost" not in response.text


# --- eligibility: no profile access, no composition, established answers ----------------------


async def test_an_ineligible_recipe_never_reaches_the_profile(tmp_path, monkeypatch):
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        other = await chat.second_user()
        conversation, message = await answer(chat)
        # A real answer of the same person's OTHER conversation: the wrong association is
        # exercised with a real message id, not only with a nonexistent one.
        _, other_message = await answer(chat, key="k-2")
        user_message = next(
            view.id for view in chat.messages(conversation) if view.role == "user"
        )
        spies = forbid_personalization(monkeypatch)

        stolen = await read(chat, conversation, message, "?measures=1", client=other)
        unknown_conversation = await chat.client.get(
            f"/api/conversations/{uuid4()}/messages/{message}/recipes/0?measures=1"
        )
        unknown_message = await read(chat, conversation, message + 1, "?measures=1")
        wrong_conversation = await read(chat, conversation, other_message, "?measures=1")
        not_an_answer = await read(chat, conversation, user_message, "?measures=1")
        unknown_recipe = await read(chat, conversation, message, "?measures=1", position=1)

    assert_no_personalization(spies)
    assert (stolen.status_code, error_of(stolen)["detail"]) == (404, "conversation_not_found")
    assert (unknown_conversation.status_code, error_of(unknown_conversation)["detail"]) == (
        404,
        "conversation_not_found",
    )
    assert (unknown_message.status_code, error_of(unknown_message)["detail"]) == (
        404,
        "message_not_found",
    )
    assert (wrong_conversation.status_code, error_of(wrong_conversation)["detail"]) == (
        404,
        "message_not_found",
    )
    assert (not_an_answer.status_code, error_of(not_an_answer)["detail"]) == (
        404,
        "message_not_found",
    )
    assert (unknown_recipe.status_code, error_of(unknown_recipe)["detail"]) == (
        404,
        "recipe_not_found",
    )


async def test_an_expired_answer_keeps_its_not_found_answer(tmp_path, monkeypatch):
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)
        expire(chat, message)
        spies = forbid_personalization(monkeypatch)

        response = await read(chat, conversation, message, "?measures=1")

    assert response.status_code == 404
    assert error_of(response)["detail"] == "message_not_found"
    assert_no_personalization(spies)


async def test_an_invalid_stored_recipe_keeps_the_internal_error(tmp_path, monkeypatch):
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)
        corrupt_ingredients(chat, message)
        spies = forbid_personalization(monkeypatch)

        response = await read(chat, conversation, message, "?measures=1")

    assert response.status_code == 500
    assert error_of(response)["detail"] == "internal_error"
    assert_no_personalization(spies)


async def test_a_request_without_a_session_is_not_authenticated(tmp_path):
    async with chat_app(tmp_path, backend(), sign_in_first=False, recipe_reader=True) as chat:
        response = await chat.client.get(
            f"/api/conversations/{uuid4()}/messages/1/recipes/0?measures=1"
        )

    assert response.status_code == 401
    assert error_of(response)["detail"] == "not_authenticated"


async def test_a2_1_bound_chat_keeps_its_recipe_reader_disabled_answer(tmp_path):
    """The read's opt-in never reclassifies A2-1's own 409 contract."""
    async with chat_app(tmp_path, backend(), recipe_reader=False) as chat:
        conversation, message = await answer(chat)

        response = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json={
                "text": "Расскажи подробнее про этот рецепт",
                "recipe": {"message_id": message, "position": 0},
            },
            headers=post_headers("recipe-k-1"),
        )

    assert response.status_code == 409
    assert error_of(response)["detail"] == "recipe_reader_disabled"


# --- the person's own measures, per account --------------------------------------------------


async def test_each_account_composes_with_its_own_measures(tmp_path):
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        other = await chat.second_user()
        mine = await answer(chat)
        theirs = await answer(chat, other, key="k-1")
        # Independently owned recipes with identical canonical content: two answers, two
        # conversations, two stored rows -- never one stored row shared between accounts.
        assert mine != theirs

        # 1. The system defaults, identically, before any override exists.
        my_default = (await read(chat, *mine, "?measures=1")).json()["measures"]
        their_default = (
            await read(chat, *theirs, "?measures=1", client=other)
        ).json()["measures"]

        # 2. Different personal overrides for the two accounts.
        await set_measures(chat, glass_ml=240, teaspoon_ml=6, tablespoon_ml=20)
        await set_measures(chat, other, glass_ml=200, teaspoon_ml=4, tablespoon_ml=10)

        # 3. Each account's initial effective targets and composition results.
        my_initial = (await read(chat, *mine, "?measures=1")).json()["measures"]
        their_initial = (
            await read(chat, *theirs, "?measures=1", client=other)
        ).json()["measures"]

        # 4-5. A profile update to account A changes A's next composition.
        await set_measures(chat, glass_ml=300)
        my_updated = (await read(chat, *mine, "?measures=1")).json()["measures"]

        # 6. ... and leaves B's composition exactly as it was.
        their_after = (
            await read(chat, *theirs, "?measures=1", client=other)
        ).json()["measures"]

        # 7. Neither account can read the other's recipe.
        stolen = await read(chat, *mine, "?measures=1", client=other)
        reverse = await read(chat, *theirs, "?measures=1", client=chat.client)

        # 8. Both canonical stored recipes are preserved.
        my_canonical = (await read(chat, *mine)).json()
        their_canonical = (await read(chat, *theirs, client=other)).json()

    assert my_default["target"] == DEFAULT_TARGET
    assert their_default["target"] == DEFAULT_TARGET
    assert by_position(my_default)[3]["exact"] == {"numerator": 2, "denominator": 1}
    assert by_position(their_default)[3]["exact"] == {"numerator": 2, "denominator": 1}

    assert my_initial["target"] == {
        "glass_ml": 240,
        "teaspoon_ml": 6,
        "tablespoon_ml": 20,
    }
    assert their_initial["target"] == {
        "glass_ml": 200,
        "teaspoon_ml": 4,
        "tablespoon_ml": 10,
    }
    # 500 mL in a 240 mL glass is 25/12; in a 200 mL glass it is 5/2.
    assert by_position(my_initial)[3]["exact"] == {"numerator": 25, "denominator": 12}
    assert by_position(their_initial)[3]["exact"] == {"numerator": 5, "denominator": 2}
    # 2 tbsp at 20 mL is 3/2; at 10 mL it is 3.
    assert by_position(my_initial)[2]["exact"] == {"numerator": 3, "denominator": 2}
    assert by_position(their_initial)[2]["exact"] == {"numerator": 3, "denominator": 1}

    assert my_updated["target"] == {
        "glass_ml": 300,
        "teaspoon_ml": 6,
        "tablespoon_ml": 20,
    }
    assert by_position(my_updated)[3]["exact"] == {"numerator": 5, "denominator": 3}
    assert their_after == their_initial  # A's update never reached B

    assert my_initial["recipe_identity"] != their_initial["recipe_identity"]
    assert (stolen.status_code, error_of(stolen)["detail"]) == (404, "conversation_not_found")
    assert (reverse.status_code, error_of(reverse)["detail"]) == (404, "conversation_not_found")

    assert my_canonical == canonical(mine[1])
    assert their_canonical == canonical(theirs[1])


async def test_a_profile_update_reaches_the_next_eligible_request(tmp_path):
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)

        before = (await read(chat, conversation, message, "?measures=1")).json()["measures"]
        await set_measures(chat, glass_ml=200)
        after = (await read(chat, conversation, message, "?measures=1")).json()["measures"]
        await set_measures(chat, glass_ml=None)
        restored = (await read(chat, conversation, message, "?measures=1")).json()["measures"]

    assert before["target"] == DEFAULT_TARGET
    assert after["target"]["glass_ml"] == 200
    assert by_position(after)[3]["exact"] == {"numerator": 5, "denominator": 2}
    assert restored["target"] == DEFAULT_TARGET


async def test_caller_supplied_targets_have_no_effect(tmp_path):
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)

        response = await read(
            chat,
            conversation,
            message,
            "?measures=1&glass_ml=999&teaspoon_ml=1&tablespoon_ml=50",
        )

    assert response.status_code == 200
    assert response.json()["measures"]["target"] == DEFAULT_TARGET


# --- nothing is written ------------------------------------------------------------------------


def snapshot(chat) -> dict:
    """Every frozen persisted value the read must not change, for this account.

    The frozen non-mutation contract names stored structured recipes, source messages,
    conversations, user profiles, favorite recipes, and shopping lists with their items
    and creation ledger, including the profile row's own updated_at (the value the
    profile update operation stamps). Each is compared by its persisted values, not by a
    count, so a changed record cannot hide behind an unchanged row count. Authentication
    bookkeeping (the login session's last-seen time) and the chat request ledger are
    outside the frozen contract and are deliberately not compared.
    """
    user_id = chat.user_id
    with chat.base.factory() as db:
        recipes = [
            tuple(row)
            for row in db.execute(
                sa.select(
                    MessageRecipe.message_id,
                    MessageRecipe.position,
                    MessageRecipe.title,
                    MessageRecipe.servings,
                    MessageRecipe.ingredients,
                    MessageRecipe.steps,
                    MessageRecipe.created_at,
                )
                .join(Message, Message.id == MessageRecipe.message_id)
                .join(Conversation, Conversation.id == Message.conversation_id)
                .where(Conversation.user_id == user_id)
                .order_by(MessageRecipe.message_id, MessageRecipe.position)
            ).all()
        ]
        messages = [
            tuple(row)
            for row in db.execute(
                sa.select(
                    Message.id,
                    Message.conversation_id,
                    Message.role,
                    Message.content,
                    Message.created_at,
                    Message.expires_at,
                )
                .join(Conversation, Conversation.id == Message.conversation_id)
                .where(Conversation.user_id == user_id)
                .order_by(Message.id)
            ).all()
        ]
        conversations = [
            tuple(row)
            for row in db.execute(
                sa.select(
                    Conversation.id,
                    Conversation.user_id,
                    Conversation.title,
                    Conversation.created_at,
                    Conversation.updated_at,
                    Conversation.context_reset_boundary,
                )
                .where(Conversation.user_id == user_id)
                .order_by(Conversation.id)
            ).all()
        ]
        profiles = [
            tuple(row)
            for row in db.execute(
                sa.select(
                    User.display_name,
                    User.text_size,
                    User.measure_glass_ml,
                    User.measure_teaspoon_ml,
                    User.measure_tablespoon_ml,
                    # The profile update operation stamps this column, so it is part of
                    # the frozen profile value comparison (V07B-R1-F05).
                    User.updated_at,
                ).where(User.id == user_id)
            ).all()
        ]
        favorites = [
            tuple(row)
            for row in db.execute(
                sa.select(
                    FavoriteRecipe.id,
                    FavoriteRecipe.title,
                    FavoriteRecipe.content,
                    FavoriteRecipe.source_message_id,
                    FavoriteRecipe.created_at,
                    FavoriteRecipe.kind,
                    FavoriteRecipe.source_recipe_index,
                    FavoriteRecipe.servings,
                    FavoriteRecipe.ingredients,
                    FavoriteRecipe.steps,
                    FavoriteRecipe.notes,
                    FavoriteRecipe.version,
                    FavoriteRecipe.updated_at,
                )
                .where(FavoriteRecipe.user_id == user_id)
                .order_by(FavoriteRecipe.id)
            ).all()
        ]
        lists = [
            tuple(row)
            for row in db.execute(
                sa.select(
                    ShoppingList.id,
                    ShoppingList.user_id,
                    ShoppingList.title,
                    ShoppingList.status,
                    ShoppingList.source_kind,
                    ShoppingList.source_message_id,
                    ShoppingList.source_recipe_index,
                    ShoppingList.source_favorite_id,
                    ShoppingList.source_favorite_version,
                    ShoppingList.idempotency_key,
                    ShoppingList.request_fingerprint,
                    ShoppingList.created_at,
                    ShoppingList.updated_at,
                )
                .where(ShoppingList.user_id == user_id)
                .order_by(ShoppingList.id)
            ).all()
        ]
        items = [
            tuple(row)
            for row in db.execute(
                sa.select(
                    ShoppingListItem.id,
                    ShoppingListItem.list_id,
                    ShoppingListItem.position,
                    ShoppingListItem.name,
                    ShoppingListItem.amount,
                    ShoppingListItem.state,
                    ShoppingListItem.created_at,
                    ShoppingListItem.updated_at,
                )
                .join(ShoppingList, ShoppingList.id == ShoppingListItem.list_id)
                .where(ShoppingList.user_id == user_id)
                .order_by(ShoppingListItem.id)
            ).all()
        ]
        requests = [
            tuple(row)
            for row in db.execute(
                sa.select(
                    ShoppingListRequest.id,
                    ShoppingListRequest.user_id,
                    ShoppingListRequest.idempotency_key,
                    ShoppingListRequest.request_fingerprint,
                    ShoppingListRequest.list_id,
                    ShoppingListRequest.created_at,
                )
                .where(ShoppingListRequest.user_id == user_id)
                .order_by(ShoppingListRequest.id)
            ).all()
        ]
    return {
        "recipes": recipes,
        "messages": messages,
        "conversations": conversations,
        "profiles": profiles,
        "favorites": favorites,
        "shopping_lists": lists,
        "shopping_list_items": items,
        "shopping_list_requests": requests,
    }


async def test_a_successful_read_writes_nothing(tmp_path):
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)
        await with_saved_rows(chat, conversation, message)
        await seed_personal_measures(chat)
        # Move the clock so an accidental profile UPDATE (which stamps updated_at) would
        # write a value distinguishable from the baseline.
        chat.clock.advance(minutes=1)
        before = snapshot(chat)
        # The fixtures are non-empty, so the comparison is not of empty tables.
        assert before["favorites"] and before["shopping_lists"]
        assert before["shopping_list_items"] and before["shopping_list_requests"]
        assert before["profiles"][0][2:5] == (317, 11, 43)  # overrides are really present
        calls = chat.backend.calls

        for query in ("", "?measures=1", "?measures=1&source_glass_ml=200"):
            assert (await read(chat, conversation, message, query)).status_code == 200

        after = snapshot(chat)
        assert chat.backend.calls == calls  # one answer; every read is derived locally

    assert after == before


async def test_a_reader_disabled_read_writes_nothing(tmp_path):
    async with chat_app(tmp_path, backend(), recipe_reader=False) as chat:
        conversation, message = await answer(chat)
        await with_saved_rows(chat, conversation, message)
        await seed_personal_measures(chat)
        chat.clock.advance(minutes=1)
        before = snapshot(chat)
        assert before["profiles"][0][2:5] == (317, 11, 43)

        response = await read(chat, conversation, message, "?measures=1")

        after = snapshot(chat)

    assert response.json()["measures_status"] == "reader_disabled"
    assert after == before


async def test_a_degraded_read_writes_nothing(tmp_path, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("the composition exploded")

    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)
        await with_saved_rows(chat, conversation, message)
        await seed_personal_measures(chat)
        chat.clock.advance(minutes=1)
        before = snapshot(chat)
        assert before["profiles"][0][2:5] == (317, 11, 43)
        monkeypatch.setattr(measure_targets, "measure_block_for_recipe", broken)

        response = await read(chat, conversation, message, "?measures=1&source_glass_ml=200")

        after = snapshot(chat)

    assert response.json()["measures_status"] == "composition_failed"
    assert after == before


async def test_a_rejected_read_writes_nothing(tmp_path):
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)
        await with_saved_rows(chat, conversation, message)
        await seed_personal_measures(chat)
        chat.clock.advance(minutes=1)

        # Rejected by the request grammar, before any lookup.
        before = snapshot(chat)
        assert before["profiles"][0][2:5] == (317, 11, 43)
        assert (await read(chat, conversation, message, "?measures=0")).status_code == 400
        assert (
            await read(chat, conversation, message, "?measures=1&source_glass_ml=49")
        ).status_code == 400
        # Rejected by the authoritative lookup.
        assert (
            await read(chat, conversation, message, "?measures=1", position=4)
        ).status_code == 404
        assert snapshot(chat) == before

        # An expired answer: the test moves the deadline, not the read.
        expire(chat, message)
        expired_before = snapshot(chat)
        assert (await read(chat, conversation, message, "?measures=1")).status_code == 404
        assert snapshot(chat) == expired_before

        # An invalid stored recipe is a separate answer the test damages beforehand.
        other_conversation, other_message = await answer(chat, key="k-2")
        corrupt_ingredients(chat, other_message)
        invalid_before = snapshot(chat)
        assert (
            await read(chat, other_conversation, other_message, "?measures=1")
        ).status_code == 500
        assert snapshot(chat) == invalid_before


# --- diagnostics ------------------------------------------------------------------------------


async def test_an_unexpected_composition_failure_is_diagnosed_safely(
    tmp_path, monkeypatch, caplog
):
    def broken(*args, **kwargs):
        raise RuntimeError("secret detail of the failure")

    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)
        # Distinguishable personal values: any profile value in the diagnostic would be
        # one of these three, so their absence is meaningful.
        await set_measures(chat, glass_ml=317, teaspoon_ml=11, tablespoon_ml=43)
        monkeypatch.setattr(measure_targets, "measure_block_for_recipe", broken)
        caplog.clear()  # nothing captured during setup can be mistaken for this request

        response = await read(chat, conversation, message, "?measures=1")

        # Every application record this request produced. The test client's own request
        # lines are excluded by logger name; nothing else is filtered by wording, so an
        # unexpected warning cannot escape merely because it does not mention composition.
        records = [record for record in caplog.records if record.name != "httpx"]
        logged = "\n".join(
            f"{record.name} {record.levelname}: {record.getMessage()}"
            for record in records
        )

    assert response.status_code == 200
    body = response.json()
    assert body["measures"] is None
    assert body["measures_status"] == "composition_failed"
    # The response legitimately carries the authorized canonical recipe; only the
    # diagnostic output is restricted.
    assert body["title"] == "Тесто"
    assert body["ingredients"][0] == {"name": "вода", "amount": "1 стакан"}

    # The complete application diagnostic output for this request: exactly one record,
    # and it is exactly the fixed category plus the server's own correlation id. An
    # additional warning of any wording would appear in this list and fail the assertion.
    expected = (
        "house_helper.web.shopping_api WARNING: Recipe measure composition failed: "
        f"category={CATEGORY} correlation_id={response.headers['x-correlation-id']}"
    )
    assert [
        f"{record.name} {record.levelname}: {record.getMessage()}"
        for record in records
    ] == [expected]
    # No record carries exception metadata or a traceback that could hold a value.
    assert all(record.exc_info is None for record in records)

    # The server-generated correlation id is the only id-like value allowed. It is
    # removed before the numeric sensitive-value checks, so a coincidental digit sequence
    # in it can neither hide nor fake a personal measure value.
    without_id = logged.replace(response.headers["x-correlation-id"], "")
    for personal in ("317", "11", "43"):
        assert personal not in without_id

    # No raw exception, traceback, recipe text, account id or credential anywhere.
    for secret in (
        "secret detail",
        "RuntimeError",
        "Traceback",
        "Тесто",
        "мука",
        "500 мл",
        str(chat.user_id),
        CLIENT_SECRET,
    ):
        assert secret not in logged

    # The correlation id travels only in the existing header, never in the JSON body.
    assert "correlation_id" not in body
    assert response.headers["x-correlation-id"].startswith("hh-")


async def test_reader_deactivation_is_not_logged_as_a_composition_error(tmp_path, caplog):
    async with chat_app(tmp_path, backend(), recipe_reader=False) as chat:
        conversation, message = await answer(chat)
        caplog.clear()  # only the tested request's records are inspected

        response = await read(chat, conversation, message, "?measures=1")

        # Every application record this request produced, not only warnings whose wording
        # mentions composition (V07B-R1-F04).
        messages = [
            record.getMessage()
            for record in caplog.records
            if record.name != "httpx"
        ]

    assert response.json()["measures_status"] == "reader_disabled"
    # Reader deactivation is a normal operational state, never a composition diagnostic.
    assert not any("composition" in message.lower() for message in messages)
    assert not any(CATEGORY in message for message in messages)


async def test_a_failing_diagnostic_does_not_make_the_recipe_unreadable(
    tmp_path, monkeypatch
):
    class BrokenLogger:
        def warning(self, *args, **kwargs):
            raise RuntimeError("the log handler is broken")

    def broken(*args, **kwargs):
        raise RuntimeError("the composition exploded")

    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)
        monkeypatch.setattr(measure_targets, "measure_block_for_recipe", broken)
        monkeypatch.setattr(shopping_api, "logger", BrokenLogger())

        response = await read(chat, conversation, message, "?measures=1")

    assert response.status_code == 200
    body = response.json()
    assert body["measures_status"] == "composition_failed"
    assert body["title"] == "Тесто"


# --- PP-01-A2-3 WP-1: exact identity of the recipe read ----------------------------------------


def exact(user_id):
    return {"X-HH-Identity-Format": "string-v1", "X-Expected-User": str(user_id)}


async def test_exact_recipe_read_strings_the_identity_and_keeps_the_default_omission(tmp_path):
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)

        default = await chat.client.get(url(conversation, message), headers=exact(chat.user_id))
        assert default.status_code == 200, default.text
        body = default.json()
        assert isinstance(body["message_id"], str)
        assert body["message_id"] == str(message)
        assert isinstance(body["position"], int)
        assert "measures" not in body and "measures_status" not in body

        opt_in = await chat.client.get(
            url(conversation, message) + "?measures=1", headers=exact(chat.user_id)
        )
        assert opt_in.status_code == 200, opt_in.text
        block = opt_in.json()["measures"]
        assert opt_in.json()["measures_status"] == "available"
        identity = block["recipe_identity"]
        assert identity["message_id"] == body["message_id"]  # the same R string
        assert isinstance(identity["position"], int)
        assert "favorite_version" not in block


async def test_exact_valid_glass_is_placed_inside_measures_only(tmp_path):
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)

        response = await chat.client.get(
            url(conversation, message) + "?measures=1&source_glass_ml=200",
            headers=exact(chat.user_id),
        )
        assert response.status_code == 200, response.text
        body = response.json()
        # Never a top-level member: the clarification lives inside the measure block.
        assert "source_glass_ml" not in body
        assert body["measures_status"] == "available"
        block = body["measures"]
        assert block["source_glass_ml"] == 200
        assert type(block["source_glass_ml"]) is int
        identity = block["recipe_identity"]
        assert identity["message_id"] == str(message)
        assert type(identity["message_id"]) is str
        assert type(identity["position"]) is int

        # Without the opt-in the parameter is not interpreted and no measure members exist.
        default = await chat.client.get(
            url(conversation, message) + "?source_glass_ml=200",
            headers=exact(chat.user_id),
        )
        assert default.status_code == 200
        assert "source_glass_ml" not in default.json()
        assert "measures" not in default.json()
        assert "measures_status" not in default.json()


async def test_legacy_recipe_read_is_untouched(tmp_path):
    async with chat_app(tmp_path, backend(), recipe_reader=True) as chat:
        conversation, message = await answer(chat)
        response = await read(chat, conversation, message, "?measures=1")
        body = response.json()
        assert body["message_id"] == message  # numeric, as before
        assert isinstance(body["measures"]["recipe_identity"]["message_id"], int)
