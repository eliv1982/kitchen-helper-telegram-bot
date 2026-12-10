"""PP-01-A2-3 WP-1: the exact identity protocol through the real application.

Contract §2-§7, §9.3, §14. The application is the real one on a real migrated SQLite
file; every request is raw HTTP through httpx's ASGI transport. The assistant is a
ScriptedBackend and no provider is ever called. Each test pins one frozen rule:

* negotiation: exactly one `X-HH-Identity-Format: string-v1`, malformed vs unsupported,
  absent = legacy, exact-only turn-status (Contract §4.1-§4.3, §3.7);
* confirmation `X-HH-Identity-Format-Applied` and merged `Vary` on every post-selection
  response including errors and 204, never on pre-selection Origin/auth failures or
  negotiation refusals (Contract §4.5-§4.6);
* `X-Expected-User`: exactly one UUID, `invalid_request` / `session_mismatch` (Contract
  §4.4, §7.3);
* the JSON root guard on every covered write class and the `s1~` outer-UUID guard on every
  covered bodyless DELETE, with zero side effects when they fail (Contract §7.1-§7.2);
* the exact wire shapes: message ids are canonical M strings, recipe positions and
  versions stay JSON numbers, the text Favorite sentinel is numeric -1 (Contract §3,
  §6.4, §9.3, §14);
* the M-width and M-maximum history cursor, the alias pair above 2**53, and the unchanged
  legacy 18-digit parser (Contract §3.4, §9.3, AC-18).
"""

import asyncio
import copy
import hashlib
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
import sqlalchemy as sa
from starlette.responses import Response

from house_helper.core.backend import BackendError, BackendRateLimitedError, BackendReply
from house_helper.core.recipes import Ingredient, Recipe, render_recipe
from house_helper.persistence import conversations as conversations_module
from house_helper.persistence.base import RETENTION
from house_helper.persistence.database import create_session_factory
from house_helper.persistence.models import (
    ATTACHMENT_CONTENT_TYPES,
    Conversation,
    FavoriteRecipe,
    Message,
    MessageAttachment,
    MessageRecipe,
    ShoppingList,
    ShoppingListItem,
    ShoppingListRequest,
    TurnRequest,
    User,
)
from house_helper.web import identity_protocol
from house_helper.web.chat_api import apply_identity_headers
from house_helper.web.diagnostics import ApiError, error_body, error_response
from tests.auth_support import ORIGIN, START
from tests.backend_support import POSTGRES, backend_name, sqlite_only, verify_database
from tests.chat_support import ScriptedBackend, chat_app, error_of, post_headers

# The symmetric counterpart of tests.backend_support.sqlite_only: a storage-boundary
# test that can only be proved on a real PostgreSQL ordinary INTEGER (which refuses
# 2147483648). CI requires it when the test server is configured (CI-07); locally it is
# opt-in (CI-13).
postgres_only = pytest.mark.skipif(
    backend_name() != POSTGRES,
    reason="PostgreSQL-scoped storage boundary (CI requires it when configured)",
)

PG_NOW = datetime(2026, 10, 17, 12, 0, 0, tzinfo=timezone.utc)


def _sqlstate(error: BaseException) -> "str | None":
    """The PostgreSQL SQLSTATE of a wrapped DBAPI error, whichever driver raised it."""
    original = getattr(error, "orig", None)
    for candidate in (
        getattr(original, "pgcode", None),
        getattr(original, "sqlstate", None),
        getattr(getattr(original, "diag", None), "sqlstate", None),
    ):
        if candidate:
            return candidate
    return None

pytestmark = pytest.mark.asyncio

RECIPE = Recipe(
    index=0,
    title="Омлет",
    servings="2 порции",
    ingredients=(Ingredient("яйца", "3 шт"), Ingredient("молоко", "1 стакан")),
    steps=("Взбейте яйца.", "Обжарьте."),
)
REPLY = BackendReply(text=render_recipe(RECIPE), recipes=(RECIPE,))
FORMAT = "X-HH-Identity-Format"
APPLIED = "X-HH-Identity-Format-Applied"


def exact(user_id, key=None, **extra):
    headers = {FORMAT: "string-v1", "X-Expected-User": str(user_id), **extra}
    if key is not None:
        headers["Idempotency-Key"] = key
    return headers


def exact_mutation(user_id, key=None, **extra):
    return exact(user_id, key, Origin=ORIGIN, **extra)


def assert_confirmed(response):
    assert response.headers.get(APPLIED) == "string-v1", response.headers
    assert "X-HH-Identity-Format" in response.headers.get("vary", ""), response.headers
    assert response.headers.get("cache-control") == "no-store"


def assert_legacy_headers(response):
    assert APPLIED not in response.headers
    assert "X-HH-Identity-Format" in response.headers.get("vary", "")


async def answered(chat, key="k-1", text="Что приготовить?"):
    conversation = await chat.create()
    response = await chat.send(conversation, text, key)
    assert response.status_code == 201, response.text
    return conversation, response.json()["assistant_message"]["id"]


def outcome_of(response):
    return response.json().get("detail")


def fill(value, values):
    """Replace `{name}` placeholders inside string values, recursively (no str.format:
    JSON braces are not a template syntax)."""
    if isinstance(value, str):
        for name, replacement in values.items():
            value = value.replace("{" + name + "}", str(replacement))
        return value
    if isinstance(value, dict):
        return {name: fill(item, values) for name, item in value.items()}
    if isinstance(value, list):
        return [fill(item, values) for item in value]
    return value


# --- negotiation and confirmation -------------------------------------------------------


async def test_legacy_absence_keeps_numbers_and_carries_only_vary(tmp_path):
    backend = ScriptedBackend(REPLY)
    async with chat_app(tmp_path, backend) as chat:
        conversation, _ = await answered(chat)

        history = await chat.client.get(f"/api/conversations/{conversation}/messages")
        assert history.status_code == 200
        assert_legacy_headers(history)
        assert isinstance(history.json()["messages"][0]["id"], int)
        assert isinstance(history.json().get("next_before"), (int, type(None)))


async def test_exact_negotiation_confirms_and_applies(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        response = await chat.client.get(
            "/api/conversations", headers=exact(chat.user_id)
        )
        assert response.status_code == 200, response.text
        assert_confirmed(response)


@pytest.mark.parametrize(
    "value",
    ["", "string v1", "string-v1,string-v1", "str!ng"],
)
async def test_a_malformed_negotiation_header_is_invalid_identity_format(tmp_path, value):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        response = await chat.client.get(
            "/api/conversations", headers={FORMAT: value, "X-Expected-User": str(chat.user_id)}
        )
        assert response.status_code == 400
        assert outcome_of(response) == "invalid_identity_format"
        assert APPLIED not in response.headers
        assert "X-HH-Identity-Format" in response.headers.get("vary", "")


async def test_a_repeated_negotiation_header_is_malformed(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        response = await chat.client.get(
            "/api/conversations",
            headers=[
                (FORMAT, "string-v1"),
                (FORMAT, "string-v1"),
                ("X-Expected-User", str(chat.user_id)),
            ],
        )
        assert response.status_code == 400 and outcome_of(response) == "invalid_identity_format"
        assert APPLIED not in response.headers


@pytest.mark.parametrize("token", ["string-v2", "String-v1", "STRING-V1", "v1"])
async def test_a_well_formed_unsupported_token_is_distinct(tmp_path, token):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        response = await chat.client.get(
            "/api/conversations",
            headers={FORMAT: token, "X-Expected-User": str(chat.user_id)},
        )
        assert response.status_code == 400
        assert outcome_of(response) == "unsupported_identity_format"
        assert APPLIED not in response.headers


async def test_turn_status_is_exact_only(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, _ = await answered(chat)
        missing = await chat.client.get(
            f"/api/conversations/{conversation}/turn-status",
            headers={"Idempotency-Key": "k-1"},
        )
        assert missing.status_code == 400
        assert outcome_of(missing) == "invalid_identity_format"
        unsupported = await chat.client.get(
            f"/api/conversations/{conversation}/turn-status",
            headers={
                FORMAT: "string-v2",
                "X-Expected-User": str(chat.user_id),
                "Idempotency-Key": "k-1",
            },
        )
        assert unsupported.status_code == 400
        assert outcome_of(unsupported) == "unsupported_identity_format"


# --- expected user ----------------------------------------------------------------------


async def test_expected_user_is_required_and_validated(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        missing = await chat.client.get(
            "/api/conversations", headers={FORMAT: "string-v1"}
        )
        assert missing.status_code == 400 and outcome_of(missing) == "invalid_request"
        # Exact was selected before the check, so an application error is confirmed.
        assert missing.headers.get(APPLIED) == "string-v1"

        malformed = await chat.client.get(
            "/api/conversations",
            headers={FORMAT: "string-v1", "X-Expected-User": "not-a-uuid"},
        )
        assert malformed.status_code == 400 and outcome_of(malformed) == "invalid_request"

        other = await chat.client.get(
            "/api/conversations",
            headers={FORMAT: "string-v1", "X-Expected-User": str(uuid4())},
        )
        assert other.status_code == 409 and outcome_of(other) == "session_mismatch"
        assert str(chat.user_id) not in other.json()["message"]

        repeated = await chat.client.get(
            "/api/conversations",
            headers=[
                (FORMAT, "string-v1"),
                ("X-Expected-User", str(chat.user_id)),
                ("X-Expected-User", str(chat.user_id)),
            ],
        )
        assert repeated.status_code == 400 and outcome_of(repeated) == "invalid_request"


async def test_legacy_ignores_expected_user(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        response = await chat.client.get(
            "/api/conversations", headers={"X-Expected-User": "garbage"}
        )
        assert response.status_code == 200
        assert APPLIED not in response.headers


# --- precedence -------------------------------------------------------------------------


async def test_authentication_precedes_negotiation(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY), sign_in_first=False) as chat:
        response = await chat.client.get(
            "/api/conversations",
            headers={FORMAT: "string-v1", "X-Expected-User": str(uuid4())},
        )
        assert response.status_code == 401 and outcome_of(response) == "not_authenticated"
        assert APPLIED not in response.headers
        assert "X-HH-Identity-Format" in response.headers.get("vary", "")


async def test_origin_precedes_negotiation_on_a_mutation(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        response = await chat.client.post(
            "/api/conversations",
            json={"identity_format": "string-v1"},
            headers={
                FORMAT: "string-v2",
                "X-Expected-User": str(chat.user_id),
                "Origin": "https://evil.example",
            },
        )
        assert response.status_code == 403 and outcome_of(response) == "forbidden_origin"
        assert APPLIED not in response.headers


async def test_negotiation_precedes_the_expected_user(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        response = await chat.client.get(
            "/api/conversations", headers={FORMAT: "bad token"}
        )
        assert response.status_code == 400 and outcome_of(response) == "invalid_identity_format"


async def test_route_errors_after_selection_are_confirmed(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        response = await chat.client.get(
            f"/api/conversations/{uuid4()}/messages", headers=exact(chat.user_id)
        )
        assert response.status_code == 404 and outcome_of(response) == "conversation_not_found"
        assert_confirmed(response)


# --- JSON guards ------------------------------------------------------------------------


async def _guard_targets(chat):
    """One real conversation, one structured favorite, one shopping list."""
    conversation, assistant = await answered(chat)
    favorite = await chat.client.post(
        "/api/favorites",
        json={"conversation_id": conversation, "message_id": assistant, "recipe_index": 0},
        headers=post_headers(),
    )
    assert favorite.status_code == 201, favorite.text
    listing = await chat.client.post(
        "/api/shopping-lists",
        json={"source": "favorite", "favorite_id": favorite.json()["id"], "expected_version": 1},
        headers=post_headers("shop-1"),
    )
    assert listing.status_code == 201, listing.text
    return conversation, favorite.json()["id"], listing.json()["id"]


WRITE_CLASSES = [
    # (method, path template, a valid legacy body, model to count)
    ("post", "/api/conversations", {}, Conversation),
    ("patch", "/api/conversations/{conversation}", {"title": "Борщ"}, Conversation),
    ("post", "/api/conversations/{conversation}/messages", {"text": "привет"}, TurnRequest),
    ("post", "/api/favorites", {"conversation_id": "{conversation}", "message_id": "{assistant}"}, FavoriteRecipe),
    ("patch", "/api/favorites/{favorite}", {"expected_version": 1, "title": "Другое"}, FavoriteRecipe),
    ("post", "/api/shopping-lists", {"source": "favorite", "favorite_id": "{favorite}", "expected_version": 1}, ShoppingList),
    ("patch", "/api/shopping-lists/{list}", {"status": "completed"}, ShoppingList),
    ("post", "/api/shopping-lists/{list}/items", {"name": "Соль"}, ShoppingListItem),
    ("patch", "/api/shopping-lists/{list}/items/{item}", {"state": "at_home"}, ShoppingListItem),
]


def legacy_favorites_message(document):
    """The legacy body must name the source message as a JSON number.

    Otherwise a string id would be refused by the legacy parser on its own, and the
    Favorite legacy-mode guard test would pass for the wrong reason (IA-02-F04).
    """
    if "message_id" in document:
        document["message_id"] = int(document["message_id"])
    return document


@pytest.mark.parametrize(("method", "path", "body", "model"), WRITE_CLASSES)
async def test_every_write_class_requires_the_root_guard_in_exact_mode(
    tmp_path, method, path, body, model
):
    async with chat_app(tmp_path, ScriptedBackend(REPLY, REPLY)) as chat:
        conversation, assistant = await answered(chat)
        favorite = await chat.client.post(
            "/api/favorites",
            json={"conversation_id": conversation, "message_id": assistant, "recipe_index": 0},
            headers=post_headers(),
        )
        listing = await chat.client.post(
            "/api/shopping-lists",
            json={"source": "favorite", "favorite_id": favorite.json()["id"], "expected_version": 1},
            headers=post_headers("shop-1"),
        )
        item = await chat.client.post(
            f"/api/shopping-lists/{listing.json()['id']}/items",
            json={"name": "Молоко"},
            headers=post_headers(),
        )
        values = {
            "conversation": conversation,
            "assistant": assistant,
            "favorite": favorite.json()["id"],
            "list": listing.json()["id"],
            "item": item.json()["id"],
        }
        url = path.format(**values)
        document = fill(body, values)
        before = len(chat.rows(model))

        response = await getattr(chat.client, method)(
            url, json=document, headers=exact_mutation(chat.user_id, "guard-key")
        )
        assert response.status_code == 400, response.text
        assert outcome_of(response) == "identity_guard_required"
        assert len(chat.rows(model)) == before
        assert_confirmed(response)


@pytest.mark.parametrize(("method", "path", "body", "model"), WRITE_CLASSES)
async def test_a_guarded_body_without_the_header_stays_legacy_and_is_refused(
    tmp_path, method, path, body, model
):
    """The candidate's legacy mode rejects the unknown root guard member. This is not the
    independently identified old artifact (IA-02-F04 separates that evidence)."""
    async with chat_app(tmp_path, ScriptedBackend(REPLY, REPLY)) as chat:
        conversation, assistant = await answered(chat)
        favorite = await chat.client.post(
            "/api/favorites",
            json={"conversation_id": conversation, "message_id": assistant, "recipe_index": 0},
            headers=post_headers(),
        )
        listing = await chat.client.post(
            "/api/shopping-lists",
            json={"source": "favorite", "favorite_id": favorite.json()["id"], "expected_version": 1},
            headers=post_headers("shop-1"),
        )
        item = await chat.client.post(
            f"/api/shopping-lists/{listing.json()['id']}/items",
            json={"name": "Молоко"},
            headers=post_headers(),
        )
        values = {
            "conversation": conversation,
            "assistant": assistant,
            "favorite": favorite.json()["id"],
            "list": listing.json()["id"],
            "item": item.json()["id"],
        }
        document = {"identity_format": "string-v1", **fill(body, values)}
        if method == "post" and path == "/api/favorites":
            document = legacy_favorites_message(document)
        before = state_snapshot(chat)

        response = await getattr(chat.client, method)(
            path.format(**values), json=document, headers=post_headers("legacy-key")
        )
        assert response.status_code == 400, response.text
        assert outcome_of(response) == "invalid_request"
        # Relevant values, timestamps, source/association fields, turn state, the ledger
        # and the provider count, not merely a row count (RA02-04).
        assert state_snapshot(chat) == before
        assert APPLIED not in response.headers


async def test_item_patch_also_requires_the_guard(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, favorite, listing = await _guard_targets(chat)
        item = await chat.client.post(
            f"/api/shopping-lists/{listing}/items", json={"name": "Молоко"},
            headers=post_headers(),
        )
        response = await chat.client.patch(
            f"/api/shopping-lists/{listing}/items/{item.json()['id']}",
            json={"state": "at_home"},
            headers=exact_mutation(chat.user_id),
        )
        assert response.status_code == 400
        assert outcome_of(response) == "identity_guard_required"


# --- DELETE guards ----------------------------------------------------------------------


async def test_exact_conversation_delete_requires_and_accepts_the_s1_guard(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation = await chat.create()

        unguarded = await chat.client.delete(
            f"/api/conversations/{conversation}", headers=exact_mutation(chat.user_id)
        )
        assert unguarded.status_code == 400
        assert outcome_of(unguarded) == "identity_guard_required"
        assert len(chat.rows(Conversation)) == 1

        guarded = await chat.client.delete(
            f"/api/conversations/s1~{conversation}", headers=exact_mutation(chat.user_id)
        )
        assert guarded.status_code == 204
        assert_confirmed(guarded)
        assert chat.rows(Conversation) == []


async def test_legacy_rejects_the_guarded_delete_segment(tmp_path):
    """The candidate's legacy mode, not the independent old artifact (IA-02-F04). The
    actual old-artifact reproduction remains an outstanding bounded assignment."""
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation = await chat.create()
        response = await chat.client.delete(
            f"/api/conversations/s1~{conversation}", headers=post_headers()
        )
        assert response.status_code == 404 and outcome_of(response) == "conversation_not_found"
        assert APPLIED not in response.headers  # legacy mode never confirms
        assert len(chat.rows(Conversation)) == 1


async def test_a_legacy_mixed_mode_item_delete_is_refused_without_effect(tmp_path):
    """RA02-04 / AC-09: a legacy-mode DELETE (no exact negotiation) of the item path with
    an `s1~`-guarded outer list segment and an otherwise valid nested item UUID. The
    guarded segment is not a list in legacy mode, so the route answers its own 404 and
    nothing is deleted. This is the candidate's legacy mode; the old artifact's actual
    behavior remains separate AC-10 evidence.
    """
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        values = await _all_write_targets(chat)
        list_id, item_id = values["list"], values["item"]
        before = state_snapshot(chat)  # lists, items, ledger (with fingerprints), provider

        refused = await chat.client.delete(
            f"/api/shopping-lists/s1~{list_id}/items/{item_id}", headers=post_headers()
        )
        assert refused.status_code == 404, refused.text
        assert outcome_of(refused) == "shopping_list_not_found"
        assert APPLIED not in refused.headers
        assert state_snapshot(chat) == before

        # Positive control: the same resource through the unguarded legacy path works.
        control = await chat.client.delete(
            f"/api/shopping-lists/{list_id}/items/{item_id}", headers=post_headers()
        )
        assert control.status_code == 204, control.text
        assert APPLIED not in control.headers


# --- exact wire shapes ------------------------------------------------------------------


async def test_exact_turn_dto_strings_ids_and_keeps_positions_numeric(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation = await chat.create()
        response = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json={"identity_format": "string-v1", "text": "Что приготовить?"},
            headers=exact_mutation(chat.user_id, "k-exact"),
        )
        assert response.status_code == 201, response.text
        assert_confirmed(response)
        body = response.json()
        assert type(body["conversation_id"]) is str
        assert type(body["truncated"]) is bool
        assert type(body["replayed"]) is bool
        assert isinstance(body["user_message"]["id"], str)
        assert isinstance(body["assistant_message"]["id"], str)
        assert int(body["user_message"]["id"]) > 0
        assert type(body["user_message"]["status"]) is str
        assert type(body["assistant_message"]["status"]) is str
        assert type(body["user_message"]["created_at"]) is str
        for recipe in body["assistant_message"]["recipes"]:
            assert type(recipe["position"]) is int

        replay = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json={"identity_format": "string-v1", "text": "Что приготовить?"},
            headers=exact_mutation(chat.user_id, "k-exact"),
        )
        assert replay.status_code == 200
        assert replay.headers.get("Idempotent-Replayed") == "true"
        assert replay.json()["replayed"] is True
        assert isinstance(replay.json()["assistant_message"]["id"], str)
        assert_confirmed(replay)
        assert chat.backend.calls == 1


async def test_exact_history_strings_ids_and_next_before(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY, REPLY)) as chat:
        conversation = await chat.create()
        for index in range(2):
            sent = await chat.client.post(
                f"/api/conversations/{conversation}/messages",
                json={"identity_format": "string-v1", "text": f"вопрос {index}"},
                headers=exact_mutation(chat.user_id, f"k-{index}"),
            )
            assert sent.status_code == 201, sent.text

        page = await chat.client.get(
            f"/api/conversations/{conversation}/messages",
            params={"limit": 2},
            headers=exact(chat.user_id),
        )
        assert page.status_code == 200
        body = page.json()
        assert type(body["conversation_id"]) is str
        assert type(body["has_more"]) is bool
        assert type(body["next_before"]) is str
        ids = [message["id"] for message in body["messages"]]
        assert all(type(value) is str for value in ids)
        for message in body["messages"]:
            assert type(message["role"]) is str
            assert type(message["text"]) is str
            assert type(message["created_at"]) is str
            assert type(message["status"]) is str
        assert ids == sorted(ids, key=int)
        assert body["has_more"] is True
        assert body["next_before"] == ids[0]

        older = await chat.client.get(
            f"/api/conversations/{conversation}/messages",
            params={"before": body["next_before"], "limit": 2},
            headers=exact(chat.user_id),
        )
        assert older.status_code == 200
        assert all(int(message["id"]) < int(body["next_before"]) for message in older.json()["messages"])


async def test_exact_history_accepts_m_width_and_rejects_bad_cursors(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation = await chat.create()

        # A canonical M cursor at the maximum is a valid request (no rows that high).
        maximum = "9223372036854775807"
        response = await chat.client.get(
            f"/api/conversations/{conversation}/messages",
            params={"before": maximum},
            headers=exact(chat.user_id),
        )
        assert response.status_code == 200, response.text

        for bad in ("09223372036854775807", "9223372036854775808", "1e3", "+1", " 1", "0", "01"):
            rejected = await chat.client.get(
                f"/api/conversations/{conversation}/messages",
                params={"before": bad},
                headers=exact(chat.user_id),
            )
            assert rejected.status_code == 400, bad
            assert outcome_of(rejected) == "invalid_query", bad

        for bad in ("09223372036854775807", "9223372036854775808"):
            legacy = await chat.client.get(
                f"/api/conversations/{conversation}/messages", params={"before": bad}
            )
            assert legacy.status_code == 400, bad


async def test_exact_history_survives_the_alias_pair_above_two_to_the_53(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation = await chat.create()
        moment = chat.clock()
        with chat.base.factory() as db, db.begin():
            for value in (9007199254740992, 9007199254740993):
                db.add(
                    Message(
                        id=value,
                        conversation_id=uuid4_from(conversation),
                        role="assistant",
                        content=f"message {value}",
                        created_at=moment,
                        expires_at=moment + RETENTION,
                    )
                )

        page = await chat.client.get(
            f"/api/conversations/{conversation}/messages",
            headers=exact(chat.user_id),
        )
        assert page.status_code == 200, page.text
        ids = [message["id"] for message in page.json()["messages"]]
        assert ids == ["9007199254740992", "9007199254740993"]
        assert ids[0] != ids[1]

        one = await chat.client.get(
            f"/api/conversations/{conversation}/messages",
            params={"before": "9007199254740993"},
            headers=exact(chat.user_id),
        )
        assert one.status_code == 200
        assert [message["id"] for message in one.json()["messages"]] == ["9007199254740992"]


async def test_exact_recipe_read_strings_the_message_and_binds_measures(tmp_path):
    backend = ScriptedBackend(REPLY)
    async with chat_app(tmp_path, backend, recipe_reader=True) as chat:
        conversation, assistant = await answered(chat)
        url = f"/api/conversations/{conversation}/messages/{assistant}/recipes/0"

        default = await chat.client.get(url, headers=exact(chat.user_id))
        assert default.status_code == 200, default.text
        body = default.json()
        assert isinstance(body["message_id"], str)
        assert isinstance(body["position"], int)
        assert "measures" not in body and "measures_status" not in body

        opt_in = await chat.client.get(
            url, params={"measures": "1"}, headers=exact(chat.user_id)
        )
        assert opt_in.status_code == 200, opt_in.text
        measures = opt_in.json()["measures"]
        assert isinstance(measures["recipe_identity"]["message_id"], str)
        assert isinstance(measures["recipe_identity"]["position"], int)
        assert "favorite_version" not in measures

        leading_zero_message = await chat.client.get(
            f"/api/conversations/{conversation}/messages/0{assistant}/recipes/0",
            headers=exact(chat.user_id),
        )
        assert leading_zero_message.status_code == 404
        assert outcome_of(leading_zero_message) == "message_not_found"

        leading_zero_position = await chat.client.get(
            f"/api/conversations/{conversation}/messages/{assistant}/recipes/00",
            headers=exact(chat.user_id),
        )
        assert leading_zero_position.status_code == 404
        assert outcome_of(leading_zero_position) == "recipe_not_found"


async def test_recipe_measures_opt_in_refusals_are_unchanged_in_exact_mode(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY), recipe_reader=True) as chat:
        conversation, assistant = await answered(chat)
        url = f"/api/conversations/{conversation}/messages/{assistant}/recipes/0"

        malformed = await chat.client.get(
            url, params={"measures": "0"}, headers=exact(chat.user_id)
        )
        assert malformed.status_code == 400 and outcome_of(malformed) == "invalid_query"

        bad_glass = await chat.client.get(
            url,
            params={"measures": "1", "source_glass_ml": "49"},
            headers=exact(chat.user_id),
        )
        assert bad_glass.status_code == 400 and outcome_of(bad_glass) == "invalid_measure"

        ignored = await chat.client.get(
            url, params={"source_glass_ml": "nonsense"}, headers=exact(chat.user_id)
        )
        assert ignored.status_code == 200


async def test_exact_favorite_write_f_and_read_m_are_distinct(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, assistant = await answered(chat)

        created = await chat.client.post(
            "/api/favorites",
            json={
                "identity_format": "string-v1",
                "conversation_id": conversation,
                "message_id": str(assistant),
                "recipe_index": 0,
            },
            headers=exact_mutation(chat.user_id),
        )
        assert created.status_code == 201, created.text
        body = created.json()
        assert isinstance(body["message_id"], str)
        assert body["message_id"] == str(assistant)
        assert isinstance(body["recipe_index"], int)
        assert isinstance(body["version"], int)
        assert body["created"] is True

        listed = await chat.client.get("/api/favorites", headers=exact(chat.user_id))
        assert isinstance(listed.json()["favorites"][0]["message_id"], str)

        detail = await chat.client.get(
            f"/api/favorites/{body['id']}", headers=exact(chat.user_id)
        )
        assert isinstance(detail.json()["message_id"], str)
        assert isinstance(detail.json()["version"], int)

        edited = await chat.client.patch(
            f"/api/favorites/{body['id']}",
            json={"identity_format": "string-v1", "expected_version": 1, "title": "Новое"},
            headers=exact_mutation(chat.user_id),
        )
        assert edited.status_code == 200, edited.text
        assert edited.json()["version"] == 2 and isinstance(edited.json()["message_id"], str)


async def test_exact_favorite_text_sentinel_is_numeric_minus_one(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, assistant = await answered(chat)
        created = await chat.client.post(
            "/api/favorites",
            json={"identity_format": "string-v1", "conversation_id": conversation,
                  "message_id": str(assistant)},
            headers=exact_mutation(chat.user_id),
        )
        assert created.status_code == 201, created.text
        assert created.json()["recipe_index"] == -1
        assert created.json()["kind"] == "text"


async def test_exact_favorite_versions_and_edit_interval(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, assistant = await answered(chat)
        created = await chat.client.post(
            "/api/favorites",
            json={"identity_format": "string-v1", "conversation_id": conversation,
                  "message_id": str(assistant), "recipe_index": 0},
            headers=exact_mutation(chat.user_id),
        )
        favorite = created.json()["id"]

        for bad in ("1", 0, 2147483647, 2147483648, True, 1.0):
            refused = await chat.client.patch(
                f"/api/favorites/{favorite}",
                json={"identity_format": "string-v1", "expected_version": bad, "title": "X"},
                headers=exact_mutation(chat.user_id),
            )
            assert refused.status_code == 400, bad
            assert outcome_of(refused) in ("invalid_request",), bad

        accepted = await chat.client.patch(
            f"/api/favorites/{favorite}",
            json={"identity_format": "string-v1", "expected_version": 2147483646, "title": "X"},
            headers=exact_mutation(chat.user_id),
        )
        # 2147483646 is within the edit interval even though it conflicts with version 1.
        assert accepted.status_code == 409
        assert outcome_of(accepted) == "favorite_conflict"


async def test_exact_shopping_shapes_and_ledger(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, assistant = await answered(chat)
        body = {
            "identity_format": "string-v1",
            "source": "message",
            "conversation_id": conversation,
            "message_id": str(assistant),
            "recipe_index": 0,
            "item_states": [{"position": 0, "state": "at_home"}],
        }
        created = await chat.client.post(
            "/api/shopping-lists", json=body, headers=exact_mutation(chat.user_id, "shop-e")
        )
        assert created.status_code == 201, created.text
        detail = created.json()
        assert isinstance(detail["source"]["message_id"], str)
        assert isinstance(detail["source"]["recipe_index"], int)
        assert detail["created"] is True
        assert isinstance(detail["items"][0]["position"], int)
        assert "counts" not in detail

        replay = await chat.client.post(
            "/api/shopping-lists", json=body, headers=exact_mutation(chat.user_id, "shop-e")
        )
        assert replay.status_code == 200
        assert replay.headers.get("Idempotent-Replayed") == "true"
        assert replay.json()["created"] is False

        listed = await chat.client.get("/api/shopping-lists", headers=exact(chat.user_id))
        summary = listed.json()["lists"][0]
        assert "source" not in summary and "items" not in summary
        assert set(summary["counts"]) == {"total", "unchecked", "at_home", "purchased"}

        item = await chat.client.post(
            f"/api/shopping-lists/{detail['id']}/items",
            json={"identity_format": "string-v1", "name": "Соль", "amount": None},
            headers=exact_mutation(chat.user_id),
        )
        assert item.status_code == 201
        assert isinstance(item.json()["position"], int) and item.json()["amount"] is None
        assert item.json()["state"] == "unchecked"
        assert "created_at" in item.json() and "updated_at" in item.json()

        edited = await chat.client.patch(
            f"/api/shopping-lists/{detail['id']}/items/{item.json()['id']}",
            json={"identity_format": "string-v1", "amount": "1 ч. л."},
            headers=exact_mutation(chat.user_id),
        )
        assert edited.status_code == 200 and edited.json()["amount"] == "1 ч. л."

        status = await chat.client.patch(
            f"/api/shopping-lists/{detail['id']}",
            json={"identity_format": "string-v1", "status": "completed"},
            headers=exact_mutation(chat.user_id),
        )
        assert status.status_code == 200
        assert status.json()["status"] == "completed" and "created" not in status.json()

        locked = await chat.client.post(
            f"/api/shopping-lists/{detail['id']}/items",
            json={"identity_format": "string-v1", "name": "Еще"},
            headers=exact_mutation(chat.user_id),
        )
        assert locked.status_code == 409
        assert outcome_of(locked) == "shopping_list_completed"


async def test_exact_shopping_expected_version_domain(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, assistant = await answered(chat)
        favorite = await chat.client.post(
            "/api/favorites",
            json={"conversation_id": conversation, "message_id": assistant, "recipe_index": 0},
            headers=post_headers(),
        )
        favorite_id = favorite.json()["id"]

        for bad in (0, 2147483648, "1", True, 1.0):
            refused = await chat.client.post(
                "/api/shopping-lists",
                json={"identity_format": "string-v1", "source": "favorite",
                      "favorite_id": favorite_id, "expected_version": bad},
                headers=exact_mutation(chat.user_id, f"shop-bad-{bad}"),
            )
            assert refused.status_code == 400, bad
            assert outcome_of(refused) == "invalid_request", bad

        # 2147483647 is a valid exact snapshot domain value; it simply conflicts.
        high = await chat.client.post(
            "/api/shopping-lists",
            json={"identity_format": "string-v1", "source": "favorite",
                  "favorite_id": favorite_id, "expected_version": 2147483647},
            headers=exact_mutation(chat.user_id, "shop-high"),
        )
        assert high.status_code == 409 and outcome_of(high) == "favorite_conflict"


async def test_exact_shopping_item_positions_domain(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, favorite, listing = await _guard_targets(chat)
        for bad in (-1, 100, "0", 0.0):
            refused = await chat.client.post(
                "/api/shopping-lists",
                json={"identity_format": "string-v1", "source": "favorite",
                      "favorite_id": favorite, "expected_version": 1,
                      "item_states": [{"position": bad, "state": "at_home"}]},
                headers=exact_mutation(chat.user_id, f"shop-pos-{bad}"),
            )
            assert refused.status_code == 400, bad
            assert outcome_of(refused) == "invalid_request", bad


async def test_exact_error_after_acceptance_strings_user_message_id(tmp_path):
    backend = ScriptedBackend(BackendError("x"))
    async with chat_app(tmp_path, backend) as chat:
        conversation = await chat.create()
        failed = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json={"identity_format": "string-v1", "text": "вопрос"},
            headers=exact_mutation(chat.user_id, "k-fail"),
        )
        assert failed.status_code == 502, failed.text
        body = error_of(failed)
        assert body["detail"] == "provider_error"
        assert isinstance(body["user_message_id"], str)
        assert_confirmed(failed)


async def test_two_accounts_are_isolated_in_exact_mode(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY, REPLY)) as chat:
        conversation, assistant = await answered(chat)
        other = await chat.second_user()

        # The other browser has its own session: the exact expected-user is its own id.
        other_id = chat.extra_users["7777777777777777777"]
        response = await other.get(
            f"/api/conversations/{conversation}/messages", headers=exact(other_id)
        )
        assert response.status_code == 404 and outcome_of(response) == "conversation_not_found"

        turn = await other.get(
            f"/api/conversations/{conversation}/turn-status",
            headers={**exact(other_id), "Idempotency-Key": "k-1"},
        )
        assert turn.status_code == 404 and outcome_of(turn) == "conversation_not_found"

        # Using the owner's id from the other person's session is a session mismatch.
        spoofed = await other.get(
            f"/api/conversations/{conversation}/messages", headers=exact(chat.user_id)
        )
        assert spoofed.status_code == 409 and outcome_of(spoofed) == "session_mismatch"


def uuid4_from(conversation: str):
    from uuid import UUID

    return UUID(conversation)


# --- error envelope identity fields (Contract §3.6, §5.3, AC-23) -----------------------


async def _pre_reset_recipe(chat):
    """A stored recipe whose message is at or before the current reset boundary."""
    conversation, assistant = await answered(chat)
    with chat.base.factory() as db, db.begin():
        boundary = conversations_module.advance_context_reset(
            db, chat.user_id, UUID(conversation), clock=chat.clock
        )
    return conversation, assistant, boundary


async def test_exact_consent_challenge_strings_the_reset_boundary(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY), recipe_reader=True) as chat:
        conversation, assistant, boundary = await _pre_reset_recipe(chat)
        response = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json={
                "identity_format": "string-v1",
                "text": "вопрос",
                "recipe": {"message_id": str(assistant), "position": 0},
            },
            headers=exact_mutation(chat.user_id, "recipe-k-consent"),
        )
        assert response.status_code == 409, response.text
        body = response.json()
        assert body["detail"] == "recipe_consent_required"
        assert body["reset_boundary"] == str(boundary)
        assert isinstance(body["reset_boundary"], str)
        assert body["retryable"] is False
        assert_confirmed(response)


async def test_exact_consent_payload_accepts_a_canonical_b_string(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY), recipe_reader=True) as chat:
        conversation, assistant, boundary = await _pre_reset_recipe(chat)
        accepted = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json={
                "identity_format": "string-v1",
                "text": "вопрос",
                "recipe": {"message_id": str(assistant), "position": 0},
                "consent": {
                    "message_id": str(assistant),
                    "position": 0,
                    "reset_boundary": str(boundary),
                },
            },
            headers=exact_mutation(chat.user_id, "recipe-k-ok"),
        )
        assert accepted.status_code == 201, accepted.text

        for index, bad in enumerate(
            (boundary, "9007199254740992", "0" + str(boundary), "1e3")
        ):
            other, other_assistant, _ = await _pre_reset_recipe(chat)
            refused = await chat.client.post(
                f"/api/conversations/{other}/messages",
                json={
                    "identity_format": "string-v1",
                    "text": "вопрос",
                    "recipe": {"message_id": str(other_assistant), "position": 0},
                    "consent": {
                        "message_id": str(other_assistant),
                        "position": 0,
                        "reset_boundary": bad,
                    },
                },
                headers=exact_mutation(chat.user_id, f"recipe-k-bad-{index}"),
            )
            assert refused.status_code == 400, bad
            assert outcome_of(refused) == "invalid_request", bad


@pytest.mark.parametrize(
    ("domain", "literal", "expected"),
    [
        ("M", "9223372036854775807", identity_protocol.M_MAX),
        ("M", "9223372036854775808", None),
        ("M", "0", None),
        ("M", "01", None),
        ("M", "+1", None),
        ("M", " 1", None),
        ("M", "1\n", None),
        ("M", "1e0", None),
        ("M", "1.0", None),
        ("M", "١", None),
        ("M", 1, None),
        ("M", 1.0, None),
        ("M", None, None),
        ("M", False, None),
        ("M", "", None),
        ("F", "4611686018427387904", identity_protocol.F_MAX),
        ("F", "4611686018427387905", None),
        ("R", "999999999999999999", identity_protocol.R_MAX),
        ("R", "1000000000000000000", None),
        ("S", "9007199254740991", identity_protocol.S_MAX),
        ("S", "9007199254740992", None),
        ("B", "0", 0),
        ("B", "9007199254740991", identity_protocol.B_MAX),
        ("B", "9007199254740992", None),
        ("B", "00", None),
    ],
)
async def test_the_canonical_string_domains(domain, literal, expected):
    assert identity_protocol.canonical(literal, domain) == expected


async def test_recipe_boundary_unrepresentable_carries_no_reset_boundary(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY), recipe_reader=True) as chat:
        conversation, assistant, _ = await _pre_reset_recipe(chat)
        with chat.base.factory() as db, db.begin():
            db.execute(
                sa.update(Conversation)
                .where(Conversation.id == UUID(conversation))
                .values(context_reset_boundary=9007199254740992)  # above S max
            )
        response = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json={
                "identity_format": "string-v1",
                "text": "вопрос",
                "recipe": {"message_id": str(assistant), "position": 0},
            },
            headers=exact_mutation(chat.user_id, "recipe-k-unrepresentable"),
        )
        assert response.status_code == 409, response.text
        body = response.json()
        assert body["detail"] == "recipe_boundary_unrepresentable"
        assert "reset_boundary" not in body
        assert_confirmed(response)


async def test_retry_after_seconds_stays_numeric_in_exact_mode(tmp_path):
    backend = ScriptedBackend()
    arrived, release = backend.hold()
    async with chat_app(tmp_path, backend) as chat:
        conversation = await chat.create()
        first = asyncio.create_task(
            chat.client.post(
                f"/api/conversations/{conversation}/messages",
                json={"identity_format": "string-v1", "text": "первый"},
                headers=exact_mutation(chat.user_id, "k-1"),
            )
        )
        await asyncio.wait_for(arrived.wait(), 5)
        busy = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json={"identity_format": "string-v1", "text": "второй"},
            headers=exact_mutation(chat.user_id, "k-2"),
        )
        release.set()
        await first
        assert busy.status_code == 409, busy.text
        body = busy.json()
        assert body["detail"] == "conversation_busy"
        assert body["retry_after_seconds"] == 5
        assert isinstance(body["retry_after_seconds"], int)
        assert busy.headers.get("Retry-After") == "5"


@pytest.mark.parametrize("reader", [False, True])
async def test_the_exact_protocol_is_independent_of_the_reader_flag(tmp_path, reader):
    async with chat_app(tmp_path, ScriptedBackend(REPLY), recipe_reader=reader) as chat:
        conversation, _ = await answered(chat)
        listed = await chat.client.get("/api/conversations", headers=exact(chat.user_id))
        assert listed.status_code == 200
        history = await chat.client.get(
            f"/api/conversations/{conversation}/messages", headers=exact(chat.user_id)
        )
        assert history.status_code == 200
        status = await chat.client.get(
            f"/api/conversations/{conversation}/turn-status",
            headers={**exact(chat.user_id), "Idempotency-Key": "k-1"},
        )
        assert status.status_code == 200 and status.json()["status"] == "completed"


@pytest.mark.parametrize("reader", [False, True])
@pytest.mark.parametrize("structured", [False, True])
async def test_the_exact_protocol_across_all_reader_and_generation_combinations(
    tmp_path, reader, structured
):
    """A3-WP1-AC-14 / AC-12 applicable flag combinations: the exact protocol never changes
    with the Reader or the structured-recipe generation flag."""
    async with chat_app(
        tmp_path,
        ScriptedBackend(REPLY),
        recipe_reader=reader,
        structured_recipes=structured,
    ) as chat:
        conversation = await chat.create()
        sent = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json={"identity_format": "string-v1", "text": "Что приготовить?"},
            headers=exact_mutation(chat.user_id, "k-flags"),
        )
        assert sent.status_code == 201, sent.text
        body = sent.json()
        assert type(body["user_message"]["id"]) is str
        assert type(body["assistant_message"]["id"]) is str
        # Whether generation is on or off, a recipe the backend did return keeps a numeric
        # position; the exact identity contract itself never varies with either flag.
        for recipe in body["assistant_message"].get("recipes", []):
            assert type(recipe["position"]) is int

        status = await chat.client.get(
            f"/api/conversations/{conversation}/turn-status",
            headers={**exact(chat.user_id), "Idempotency-Key": "k-flags"},
        )
        assert status.status_code == 200 and status.json()["status"] == "completed"
        history = await chat.client.get(
            f"/api/conversations/{conversation}/messages", headers=exact(chat.user_id)
        )
        assert all(type(m["id"]) is str for m in history.json()["messages"])


# --- F03: every Vary field line survives the merge -------------------------------------


async def test_merged_vary_keeps_every_line_and_adds_the_token_once():
    # Two field lines, one of which already names the identity token in another case: all
    # members survive, the token is not duplicated, and the comparison is case-insensitive.
    assert identity_protocol.merged_vary(
        ["Accept-Encoding", "Origin, x-hh-identity-format"]
    ) == "Accept-Encoding, Origin, x-hh-identity-format"
    assert identity_protocol.merged_vary(["Accept-Encoding", "Origin"]) == (
        "Accept-Encoding, Origin, X-HH-Identity-Format"
    )
    assert identity_protocol.merged_vary("Origin, X-HH-Identity-Format") == (
        "Origin, X-HH-Identity-Format"
    )
    # `*` is standalone wildcard semantics, never extended into a member list.
    assert identity_protocol.merged_vary(["*", "Origin"]) == "*"
    assert identity_protocol.merged_vary(["Accept-Encoding, *"]) == "*"
    assert identity_protocol.merged_vary("*") == "*"

    response = Response()
    response.headers.append("Vary", "Accept-Encoding")
    response.headers.append("Vary", "Origin")
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Unrelated"] = "keep-me"
    request = SimpleNamespace(state=SimpleNamespace(identity_exact=True))
    apply_identity_headers(request, response, True)

    assert response.headers.getlist("vary") == [
        "Accept-Encoding, Origin, X-HH-Identity-Format"
    ]
    assert response.headers["X-HH-Identity-Format-Applied"] == "string-v1"
    # Unrelated headers and the existing cache policy are untouched.
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Unrelated"] == "keep-me"

    wildcard = Response()
    wildcard.headers.append("Vary", "*")
    apply_identity_headers(request, wildcard, True)
    assert wildcard.headers.getlist("vary") == ["*"]
    assert wildcard.headers["X-HH-Identity-Format-Applied"] == "string-v1"

    untouched = Response()
    apply_identity_headers(request, untouched, False)
    assert untouched.headers.getlist("vary") == []
    assert APPLIED not in untouched.headers


async def test_merged_vary_keeps_the_first_identity_member_and_drops_later_duplicates():
    """RA02-03 residual: two pre-existing `Vary` lines each name the identity member.

    The original implementation only appended the token when it was absent, so a pair of
    lines like these merged to two identity members (verified against the pre-fix code:
    ``"Origin, x-hh-identity-format, X-HH-Identity-Format, Accept-Encoding"``). The merged
    line must name the member exactly once, keep the first occurrence as written, and
    retain every ordinary member in order.
    """
    trigger = [
        "Origin, x-hh-identity-format",
        "X-HH-Identity-Format, Accept-Encoding",
    ]

    merged = identity_protocol.merged_vary(trigger)
    members = [member.strip().lower() for member in merged.split(",")]
    assert members.count("x-hh-identity-format") == 1
    assert merged == "Origin, x-hh-identity-format, Accept-Encoding"
    assert [member.strip() for member in merged.split(",")] == [
        "Origin",
        "x-hh-identity-format",
        "Accept-Encoding",
    ]

    # The response wrapper merges every field line the same way, and the applied header
    # still settles in exact mode. Unrelated headers and the cache policy are untouched.
    response = Response()
    response.headers.append("Vary", trigger[0])
    response.headers.append("Vary", trigger[1])
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Unrelated"] = "keep-me"
    request = SimpleNamespace(state=SimpleNamespace(identity_exact=True))
    apply_identity_headers(request, response, True)

    assert response.headers.getlist("vary") == [
        "Origin, x-hh-identity-format, Accept-Encoding"
    ]
    assert [member.strip().lower() for member in response.headers["vary"].split(",")].count(
        "x-hh-identity-format"
    ) == 1
    assert response.headers[APPLIED] == "string-v1"
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Unrelated"] == "keep-me"


# --- F04: guard and compatibility evidence ---------------------------------------------


def state_snapshot(chat):
    """Everything a guarded refusal must leave exactly as it was."""
    return {
        "conversations": [
            (row.id, row.title, row.updated_at)
            for row in chat.rows(Conversation, order=Conversation.id)
        ],
        "messages": [
            (row.id, row.conversation_id, row.role, row.content, row.expires_at)
            for row in chat.rows(Message, order=Message.id)
        ],
        "turns": [
            (
                row.id,
                row.idempotency_key,
                row.status,
                row.attempt_count,
                row.error_code,
                row.updated_at,
            )
            for row in chat.rows(TurnRequest, order=TurnRequest.user_message_id)
        ],
        "favorites": [
            (row.id, row.version, row.title, row.content, row.notes, row.updated_at)
            for row in chat.rows(FavoriteRecipe, order=FavoriteRecipe.id)
        ],
        "lists": [
            (
                row.id,
                row.status,
                row.updated_at,
                row.source_kind,
                row.source_message_id,
                row.source_favorite_id,
                row.source_favorite_version,
            )
            for row in chat.rows(ShoppingList, order=ShoppingList.id)
        ],
        "items": [
            (row.id, row.position, row.name, row.amount, row.state, row.updated_at)
            for row in chat.rows(ShoppingListItem, order=ShoppingListItem.id)
        ],
        "ledger": [
            (row.id, row.idempotency_key, row.request_fingerprint, row.list_id)
            for row in chat.rows(ShoppingListRequest, order=ShoppingListRequest.id)
        ],
        "provider_calls": chat.backend.calls,
    }


async def _all_write_targets(chat):
    conversation, assistant = await answered(chat)
    favorite = await chat.client.post(
        "/api/favorites",
        json={"conversation_id": conversation, "message_id": assistant, "recipe_index": 0},
        headers=post_headers(),
    )
    assert favorite.status_code == 201, favorite.text
    listing = await chat.client.post(
        "/api/shopping-lists",
        json={
            "source": "favorite",
            "favorite_id": favorite.json()["id"],
            "expected_version": 1,
        },
        headers=post_headers("shop-1"),
    )
    assert listing.status_code == 201, listing.text
    item = await chat.client.post(
        f"/api/shopping-lists/{listing.json()['id']}/items",
        json={"name": "Молоко"},
        headers=post_headers(),
    )
    assert item.status_code == 201, item.text
    return {
        "conversation": conversation,
        "assistant": assistant,
        "favorite": favorite.json()["id"],
        "list": listing.json()["id"],
        "item": item.json()["id"],
    }


@pytest.mark.parametrize(("method", "path", "body", "model"), WRITE_CLASSES)
async def test_every_json_write_rejects_a_missing_or_wrong_guard_without_any_change(
    tmp_path, method, path, body, model
):
    """All nine guarded JSON mutations: missing and wrong guard fail before mutation with
    otherwise valid control requests, and every relevant stored value plus the provider
    count is unchanged."""
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        values = await _all_write_targets(chat)
        url = path.format(**values)
        before = state_snapshot(chat)

        for guard in ("missing", "wrong"):
            document = fill(body, values)
            if guard == "wrong":
                document = {"identity_format": "string-v2", **document}
            response = await getattr(chat.client, method)(
                url,
                json=document,
                headers=exact_mutation(chat.user_id, f"guard-{guard}"),
            )
            assert response.status_code == 400, (method, path, guard, response.text)
            assert outcome_of(response) == "identity_guard_required", (method, path, guard)
            assert state_snapshot(chat) == before, (method, path, guard)
            assert_confirmed(response)


@pytest.mark.parametrize(("method", "path", "body", "model"), WRITE_CLASSES)
async def test_every_json_write_rejects_a_duplicate_guard_key_before_any_change(
    tmp_path, method, path, body, model
):
    """A duplicated root member is malformed JSON (not a guard refusal): the strict reader
    rejects it, with no mutation and no provider call."""
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        values = await _all_write_targets(chat)
        url = path.format(**values)
        document = fill(body, values)
        # A syntactically valid object with the root member written twice. For an empty
        # body the old construction produced "{, ...}", which was a syntax failure rather
        # than the duplicate-member branch (RA02-04).
        inner = json.dumps(document)[1:-1]
        raw = (
            "{"
            + (inner + ", " if inner else "")
            + '"identity_format": "string-v1", "identity_format": "string-v1"}'
        )
        assert json.loads(raw) == {**document, "identity_format": "string-v1"}
        before = state_snapshot(chat)

        response = await getattr(chat.client, method)(
            url,
            content=raw.encode("utf-8"),
            headers={
                **exact_mutation(chat.user_id, "guard-duplicate"),
                "Content-Type": "application/json",
            },
        )
        assert response.status_code == 400, (method, path, response.text)
        assert outcome_of(response) == "invalid_request", (method, path)
        assert state_snapshot(chat) == before
        assert_confirmed(response)


DELETE_CLASSES = [
    ("conversation", "/api/conversations/{conversation}", "conversation"),
    ("favorite", "/api/favorites/{favorite}", "favorite"),
    ("list", "/api/shopping-lists/{list}", "list"),
    ("item", "/api/shopping-lists/{list}/items/{item}", "list"),
]


@pytest.mark.parametrize(("kind", "path", "guarded"), DELETE_CLASSES)
async def test_every_bodyless_delete_requires_the_s1_guard_on_the_outer_uuid(
    tmp_path, kind, path, guarded
):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        values = await _all_write_targets(chat)
        before = state_snapshot(chat)

        for prefix in ("", "s2~"):
            url = path.format(**{**values, guarded: f"{prefix}{values[guarded]}"})
            response = await chat.client.delete(
                url, headers=exact_mutation(chat.user_id)
            )
            assert response.status_code == 400, (kind, prefix, response.text)
            assert outcome_of(response) == "identity_guard_required", (kind, prefix)
            assert response.headers.get(APPLIED) == "string-v1", (kind, prefix)
            assert state_snapshot(chat) == before, (kind, prefix)

        # The guarded control request is otherwise valid: it deletes exactly one resource.
        control = path.format(**{**values, guarded: f"s1~{values[guarded]}"})
        accepted = await chat.client.delete(control, headers=exact_mutation(chat.user_id))
        assert accepted.status_code == 204, (kind, accepted.text)


@pytest.mark.parametrize(("kind", "path", "guarded"), DELETE_CLASSES)
@pytest.mark.parametrize("encoded_prefix", ["%73%31~", "s1%7E", "%73%31%7E"])
async def test_a_percent_encoded_outer_delete_guard_is_decoded(
    tmp_path, kind, path, guarded, encoded_prefix
):
    """The guard is applied to the decoded path segment (Contract §7.2). Percent-encoding
    `s1` or the tilde must decode to the same guard; the nested item UUID stays plain."""
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        values = await _all_write_targets(chat)
        url = path.format(
            **{**values, guarded: f"{encoded_prefix}{values[guarded]}"}
        )
        response = await chat.client.delete(url, headers=exact_mutation(chat.user_id))
        assert response.status_code == 204, (kind, encoded_prefix, response.text)
        assert response.headers.get(APPLIED) == "string-v1"


async def test_a_percent_encoded_ordinary_uuid_is_still_unguarded(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        values = await _all_write_targets(chat)
        before = state_snapshot(chat)
        encoded = values["conversation"].replace("-", "%2D", 1)
        response = await chat.client.delete(
            f"/api/conversations/{encoded}", headers=exact_mutation(chat.user_id)
        )
        assert response.status_code == 400
        assert outcome_of(response) == "identity_guard_required"
        assert response.headers.get(APPLIED) == "string-v1"  # exact mode was selected
        assert state_snapshot(chat) == before


def _repeated_format_headers(chat, key):
    return [
        (FORMAT, "string-v1"),
        (FORMAT, "string-v1"),
        ("X-Expected-User", str(chat.user_id)),
        ("Origin", ORIGIN),
        ("Idempotency-Key", key),
    ]


def _repeated_user_headers(chat, key):
    return [
        (FORMAT, "string-v1"),
        ("X-Expected-User", str(chat.user_id)),
        ("X-Expected-User", str(chat.user_id)),
        ("Origin", ORIGIN),
        ("Idempotency-Key", key),
    ]


@pytest.mark.parametrize(("method", "path", "body", "model"), WRITE_CLASSES)
@pytest.mark.parametrize("case", ["repeated-format", "repeated-user"])
async def test_mutations_refuse_repeated_protocol_headers_without_any_change(
    tmp_path, method, path, body, model, case
):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        values = await _all_write_targets(chat)
        url = path.format(**values)
        document = {"identity_format": "string-v1", **fill(body, values)}
        before = state_snapshot(chat)
        headers = (
            _repeated_format_headers(chat, "header-key")
            if case == "repeated-format"
            else _repeated_user_headers(chat, "header-key")
        )

        response = await getattr(chat.client, method)(
            url, json=document, headers=headers
        )
        assert response.status_code == 400, (case, method, path, response.text)
        expected = (
            "invalid_identity_format" if case == "repeated-format" else "invalid_request"
        )
        assert outcome_of(response) == expected, (case, method, path)
        assert state_snapshot(chat) == before
        if case == "repeated-format":
            assert APPLIED not in response.headers  # no exact mode was selected
        else:
            assert response.headers.get(APPLIED) == "string-v1"


@pytest.mark.parametrize(("kind", "path", "guarded"), DELETE_CLASSES)
@pytest.mark.parametrize("case", ["repeated-format", "repeated-user"])
async def test_guarded_delete_repeated_header_selectors(
    tmp_path, kind, path, guarded, case
):
    """One representative per shared selector boundary: repeated negotiation and repeated
    expected-user, on a guarded bodyless DELETE."""
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        values = await _all_write_targets(chat)
        url = path.format(**{**values, guarded: f"s1~{values[guarded]}"})
        before = state_snapshot(chat)
        if case == "repeated-format":
            headers = [
                (FORMAT, "string-v1"),
                (FORMAT, "string-v1"),
                ("X-Expected-User", str(chat.user_id)),
                ("Origin", ORIGIN),
            ]
        else:
            headers = [
                (FORMAT, "string-v1"),
                ("X-Expected-User", str(chat.user_id)),
                ("X-Expected-User", str(chat.user_id)),
                ("Origin", ORIGIN),
            ]

        response = await chat.client.delete(url, headers=headers)
        assert response.status_code == 400, (kind, case, response.text)
        expected = (
            "invalid_identity_format" if case == "repeated-format" else "invalid_request"
        )
        assert outcome_of(response) == expected, (kind, case)
        assert state_snapshot(chat) == before
        if case == "repeated-format":
            assert APPLIED not in response.headers
        else:
            assert response.headers.get(APPLIED) == "string-v1"


async def test_the_guarded_segment_is_the_outer_list_and_the_item_uuid_stays_plain(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        values = await _all_write_targets(chat)
        list_id, item_id = values["list"], values["item"]
        before = state_snapshot(chat)

        # `s1~` on the nested item UUID is not a UUID: the item is not found, and nothing
        # is deleted (the guard belongs to the list segment, Contract §7.2).
        misguarded = await chat.client.delete(
            f"/api/shopping-lists/s1~{list_id}/items/s1~{item_id}",
            headers=exact_mutation(chat.user_id),
        )
        assert misguarded.status_code == 404
        assert outcome_of(misguarded) == "shopping_list_item_not_found"
        assert misguarded.headers.get(APPLIED) == "string-v1"
        assert state_snapshot(chat) == before

        # The decoded outer segment is the guarded list; the nested item remains plain.
        accepted = await chat.client.delete(
            f"/api/shopping-lists/s1~{list_id}/items/{item_id}",
            headers=exact_mutation(chat.user_id),
        )
        assert accepted.status_code == 204
        assert len(chat.rows(ShoppingListItem)) == len(before["items"]) - 1


# --- F05: raw HTTP DTO shapes -----------------------------------------------------------


async def test_exact_conversation_creation_shape(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        response = await chat.client.post(
            "/api/conversations",
            json={"identity_format": "string-v1"},
            headers=exact_mutation(chat.user_id),
        )
        assert response.status_code == 201, response.text
        assert "Idempotent-Replayed" not in response.headers
        assert_confirmed(response)
        body = response.json()
        assert set(body) == {
            "id",
            "title",
            "title_origin",
            "can_reset_title",
            "created_at",
            "updated_at",
            "last_message_at",
        }
        assert type(body["id"]) is str and UUID(body["id"])
        assert body["title"] is None
        assert type(body["can_reset_title"]) is bool
        assert type(body["created_at"]) is str and type(body["updated_at"]) is str
        assert body["last_message_at"] is None


async def test_exact_conversation_capability_and_title_patch_shapes(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation = await chat.create()
        listed = await chat.client.get(
            "/api/conversations", headers=exact(chat.user_id)
        )
        assert listed.status_code == 200, listed.text
        assert_confirmed(listed)
        body = listed.json()
        assert set(body) == {"conversations", "has_more"}
        assert type(body["has_more"]) is bool
        summary = next(item for item in body["conversations"] if item["id"] == conversation)
        assert set(summary) == {
            "id",
            "title",
            "title_origin",
            "can_reset_title",
            "created_at",
            "updated_at",
            "last_message_at",
        }
        assert type(summary["id"]) is str
        assert type(summary["can_reset_title"]) is bool
        assert type(summary["created_at"]) is str

        patched = await chat.client.patch(
            f"/api/conversations/{conversation}",
            json={"identity_format": "string-v1", "title": "Новое имя"},
            headers=exact_mutation(chat.user_id),
        )
        assert patched.status_code == 200, patched.text
        assert_confirmed(patched)
        assert set(patched.json()) == set(summary)
        assert patched.json()["title"] == "Новое имя"
        assert patched.json()["can_reset_title"] is True

        reset = await chat.client.patch(
            f"/api/conversations/{conversation}",
            json={"identity_format": "string-v1", "title": None},
            headers=exact_mutation(chat.user_id),
        )
        assert reset.status_code == 200, reset.text
        assert reset.json()["title"] is None
        assert reset.json()["can_reset_title"] is False


_CONVERSATION_KEYS = {
    "id",
    "title",
    "title_origin",
    "can_reset_title",
    "created_at",
    "updated_at",
    "last_message_at",
}


def _assert_iso_timestamp(value):
    assert type(value) is str, value
    assert datetime.fromisoformat(value).tzinfo is not None, value


def _assert_conversation_envelope(body, *, conversation_id=None):
    """The full frozen conversation summary, with types and expected values."""
    assert set(body) == _CONVERSATION_KEYS
    assert type(body["id"]) is str and UUID(body["id"])
    if conversation_id is not None:
        assert body["id"] == conversation_id
    assert body["title"] is None or type(body["title"]) is str
    assert body["title_origin"] in {"none", "manual", "derived"}
    assert type(body["can_reset_title"]) is bool
    _assert_iso_timestamp(body["created_at"])
    _assert_iso_timestamp(body["updated_at"])
    if body["last_message_at"] is not None:
        _assert_iso_timestamp(body["last_message_at"])


async def test_exact_populated_conversation_get_and_title_mutations_pin_the_envelope(
    tmp_path,
):
    """E09: a populated conversation GET, a successful title PATCH and a reset are raw
    HTTP answers, not key sets alone: every required field, its type and its expected
    value, plus the applied header, are pinned on each."""
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation = await chat.create()
        sent = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json={"identity_format": "string-v1", "text": "Что приготовить?"},
            headers=exact_mutation(chat.user_id, "k-populated"),
        )
        assert sent.status_code == 201, sent.text
        answered_at = sent.json()["assistant_message"]["created_at"]

        listed = await chat.client.get("/api/conversations", headers=exact(chat.user_id))
        assert listed.status_code == 200, listed.text
        assert_confirmed(listed)
        wrapper = listed.json()
        assert set(wrapper) == {"conversations", "has_more"}
        assert type(wrapper["has_more"]) is bool
        assert len(wrapper["conversations"]) == 1
        summary = wrapper["conversations"][0]
        _assert_conversation_envelope(summary, conversation_id=conversation)
        assert summary["title"] == "Что приготовить?"
        assert summary["title_origin"] == "derived"
        assert summary["can_reset_title"] is False
        assert summary["last_message_at"] == answered_at

        renamed = await chat.client.patch(
            f"/api/conversations/{conversation}",
            json={"identity_format": "string-v1", "title": "Своё имя"},
            headers=exact_mutation(chat.user_id),
        )
        assert renamed.status_code == 200, renamed.text
        assert_confirmed(renamed)
        _assert_conversation_envelope(renamed.json(), conversation_id=conversation)
        assert renamed.json()["title"] == "Своё имя"
        assert renamed.json()["title_origin"] == "manual"
        assert renamed.json()["can_reset_title"] is True
        assert renamed.json()["last_message_at"] == answered_at

        reset = await chat.client.patch(
            f"/api/conversations/{conversation}",
            json={"identity_format": "string-v1", "title": None},
            headers=exact_mutation(chat.user_id),
        )
        assert reset.status_code == 200, reset.text
        assert_confirmed(reset)
        _assert_conversation_envelope(reset.json(), conversation_id=conversation)
        assert reset.json()["title"] == "Что приготовить?"
        assert reset.json()["title_origin"] == "derived"
        assert reset.json()["can_reset_title"] is False
        # The retained answer's timestamp is unchanged by a reset (it is not activity).
        assert reset.json()["last_message_at"] == answered_at


async def test_exact_favorite_create_and_duplicate_save_pairing(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, assistant = await answered(chat)
        body = {
            "identity_format": "string-v1",
            "conversation_id": conversation,
            "message_id": str(assistant),
            "recipe_index": 0,
        }
        first = await chat.client.post(
            "/api/favorites", json=body, headers=exact_mutation(chat.user_id)
        )
        assert first.status_code == 201, first.text
        assert type(first.json()["created"]) is bool and first.json()["created"] is True
        favorite_id = first.json()["id"]

        duplicate = await chat.client.post(
            "/api/favorites", json=body, headers=exact_mutation(chat.user_id)
        )
        assert duplicate.status_code == 200, duplicate.text
        assert type(duplicate.json()["created"]) is bool
        assert duplicate.json()["created"] is False
        assert duplicate.json()["id"] == favorite_id
        assert len(chat.rows(FavoriteRecipe)) == 1


async def test_exact_shopping_create_from_a_retained_source_at_f_max(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation = await chat.create()
        moment = chat.clock()
        with chat.base.factory() as db, db.begin():
            db.add(
                Message(
                    id=identity_protocol.F_MAX,
                    conversation_id=UUID(conversation),
                    role="assistant",
                    content="a recipe",
                    created_at=moment,
                    expires_at=moment + RETENTION,
                )
            )
            db.add(
                MessageRecipe(
                    message_id=identity_protocol.F_MAX,
                    position=0,
                    title="R",
                    ingredients=[{"name": "яйца", "amount": "2 шт"}],
                    steps=["Шаг."],
                )
            )

        response = await chat.client.post(
            "/api/shopping-lists",
            json={
                "identity_format": "string-v1",
                "source": "message",
                "conversation_id": conversation,
                "message_id": str(identity_protocol.F_MAX),
                "recipe_index": 0,
            },
            headers=exact_mutation(chat.user_id, "shop-fmax-create"),
        )
        assert response.status_code == 201, response.text
        body = response.json()
        assert body["created"] is True
        assert body["source"]["message_id"] == str(identity_protocol.F_MAX)
        assert type(body["source"]["message_id"]) is str
        assert type(body["source"]["recipe_index"]) is int
        assert body["items"] and type(body["items"][0]["position"]) is int
        assert len(chat.rows(ShoppingListRequest)) == 1
        assert chat.backend.calls == 0  # a retained source is copied, never generated


_SHOPPING_ITEM_KEYS = {
    "id",
    "position",
    "name",
    "amount",
    "state",
    "created_at",
    "updated_at",
}


def _assert_timestamp_string(value):
    assert type(value) is str, value
    assert datetime.fromisoformat(value).tzinfo is not None, value


def _assert_exact_item(item, *, item_id=None):
    """The full frozen Shopping item envelope, with types and expected values."""
    assert set(item) == _SHOPPING_ITEM_KEYS
    assert type(item["id"]) is str and UUID(item["id"])
    if item_id is not None:
        assert item["id"] == str(item_id)
    assert type(item["position"]) is int
    assert 0 <= item["position"] <= 2147483647
    assert type(item["name"]) is str and item["name"]
    assert item["amount"] is None or type(item["amount"]) is str
    assert item["state"] in {"unchecked", "at_home", "purchased"}
    _assert_timestamp_string(item["created_at"])
    _assert_timestamp_string(item["updated_at"])


def _assert_exact_detail(body, *, created=None):
    """The full frozen Shopping detail envelope. ``created`` is present only on a
    creation answer and absent from a read, a status change or an item edit."""
    keys = {"id", "title", "status", "source", "created_at", "updated_at", "items"}
    if created is not None:
        keys.add("created")
    assert set(body) == keys
    assert type(body["id"]) is str and UUID(body["id"])
    assert type(body["title"]) is str and body["title"]
    assert body["status"] in {"active", "completed"}
    source = body["source"]
    assert type(source["kind"]) is str
    if source["kind"] == "message":
        assert set(source) == {"kind", "message_id", "recipe_index"}
        assert type(source["message_id"]) is str
        assert identity_protocol.canonical(source["message_id"], "F") is not None
        assert type(source["recipe_index"]) is int
    elif source["kind"] == "favorite":
        assert set(source) == {"kind", "favorite_id", "version"}
        assert type(source["favorite_id"]) is str and UUID(source["favorite_id"])
        assert type(source["version"]) is int and 1 <= source["version"] <= 2147483647
    else:  # pragma: no cover - the schema allows exactly two discriminants
        raise AssertionError(source)
    _assert_timestamp_string(body["created_at"])
    _assert_timestamp_string(body["updated_at"])
    assert type(body["items"]) is list
    for item in body["items"]:
        _assert_exact_item(item)
    if created is not None:
        assert type(body["created"]) is bool and body["created"] is created
    else:
        assert "created" not in body and "counts" not in body


async def test_exact_shopping_detail_status_and_item_envelopes(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, assistant = await answered(chat)
        created = await chat.client.post(
            "/api/shopping-lists",
            json={
                "identity_format": "string-v1",
                "source": "message",
                "conversation_id": conversation,
                "message_id": str(assistant),
                "recipe_index": 0,
                "item_states": None,
            },
            headers=exact_mutation(chat.user_id, "shop-shape"),
        )
        assert created.status_code == 201, created.text
        assert "Idempotent-Replayed" not in created.headers
        assert_confirmed(created)
        detail = created.json()
        _assert_exact_detail(detail, created=True)
        assert set(detail) == {
            "id",
            "title",
            "status",
            "source",
            "created_at",
            "updated_at",
            "items",
            "created",
        }
        assert type(detail["created"]) is bool and detail["created"] is True
        assert type(detail["id"]) is str
        assert detail["status"] == "active"
        assert set(detail["source"]) == {"kind", "message_id", "recipe_index"}
        assert detail["source"]["kind"] == "message"
        assert type(detail["source"]["message_id"]) is str
        assert type(detail["source"]["recipe_index"]) is int
        assert "counts" not in detail
        assert detail["items"] and all(
            set(item) == {
                "id",
                "position",
                "name",
                "amount",
                "state",
                "created_at",
                "updated_at",
            }
            for item in detail["items"]
        )
        for item in detail["items"]:
            assert type(item["id"]) is str
            assert type(item["position"]) is int
            assert type(item["name"]) is str
            assert item["amount"] is None or type(item["amount"]) is str
            assert item["state"] in {"unchecked", "at_home", "purchased"}

        # Bind the returned list and item identities to the persisted fixture and to the
        # independently known stored recipe (Омлет: яйца, молоко).
        list_id = detail["id"]
        expected_items = [
            (item["id"], item["position"], item["name"], item["amount"], item["state"])
            for item in detail["items"]
        ]
        assert [value[1:] for value in expected_items] == [
            (0, "яйца", "3 шт", "unchecked"),
            (1, "молоко", "1 стакан", "unchecked"),
        ]
        with chat.base.factory() as db:
            assert str(db.get(ShoppingList, UUID(list_id)).id) == list_id
            persisted = db.scalars(
                sa.select(ShoppingListItem)
                .where(ShoppingListItem.list_id == UUID(list_id))
                .order_by(ShoppingListItem.position)
            ).all()
        assert [
            (str(row.id), row.position, row.name, row.amount, row.state)
            for row in persisted
        ] == expected_items

        got = await chat.client.get(
            f"/api/shopping-lists/{detail['id']}", headers=exact(chat.user_id)
        )
        assert got.status_code == 200
        assert_confirmed(got)
        _assert_exact_detail(got.json())
        assert got.json()["id"] == list_id
        assert [
            (item["id"], item["position"], item["name"], item["amount"], item["state"])
            for item in got.json()["items"]
        ] == expected_items
        assert set(got.json()) == {
            "id",
            "title",
            "status",
            "source",
            "created_at",
            "updated_at",
            "items",
        }

        patched = await chat.client.patch(
            f"/api/shopping-lists/{detail['id']}",
            json={"identity_format": "string-v1", "status": "completed"},
            headers=exact_mutation(chat.user_id),
        )
        assert patched.status_code == 200
        assert_confirmed(patched)
        _assert_exact_detail(patched.json())
        assert patched.json()["id"] == list_id
        assert [
            (item["id"], item["position"], item["name"], item["amount"], item["state"])
            for item in patched.json()["items"]
        ] == expected_items
        assert set(patched.json()) == set(got.json())
        assert patched.json()["status"] == "completed"
        assert "counts" not in patched.json() and "created" not in patched.json()

        item = await chat.client.post(
            f"/api/shopping-lists/{detail['id']}/items",
            json={"identity_format": "string-v1", "name": "Соль", "amount": None},
            headers=exact_mutation(chat.user_id),
        )
        # The list was completed above: adding is refused, so reopen it first.
        assert item.status_code == 409
        assert outcome_of(item) == "shopping_list_completed"
        await chat.client.patch(
            f"/api/shopping-lists/{detail['id']}",
            json={"identity_format": "string-v1", "status": "active"},
            headers=exact_mutation(chat.user_id),
        )
        item = await chat.client.post(
            f"/api/shopping-lists/{detail['id']}/items",
            json={"identity_format": "string-v1", "name": "Соль", "amount": None},
            headers=exact_mutation(chat.user_id),
        )
        assert item.status_code == 201, item.text
        assert_confirmed(item)
        _assert_exact_item(item.json())
        assert set(item.json()) == {
            "id",
            "position",
            "name",
            "amount",
            "state",
            "created_at",
            "updated_at",
        }
        assert item.json()["amount"] is None and item.json()["state"] == "unchecked"
        assert item.json()["position"] == 2  # the third row: two recipe ingredients
        assert item.json()["name"] == "Соль"
        manual = item.json()

        edited = await chat.client.patch(
            f"/api/shopping-lists/{detail['id']}/items/{manual['id']}",
            json={"identity_format": "string-v1", "amount": "1 ч. л."},
            headers=exact_mutation(chat.user_id),
        )
        assert edited.status_code == 200
        assert_confirmed(edited)
        _assert_exact_item(edited.json(), item_id=manual["id"])
        assert set(edited.json()) == set(manual)
        # Amount-only edit: identity, position, state, name and created_at are unchanged.
        assert edited.json()["id"] == manual["id"]
        assert edited.json()["position"] == manual["position"] == 2
        assert edited.json()["state"] == manual["state"] == "unchecked"
        assert edited.json()["name"] == manual["name"] == "Соль"
        assert edited.json()["created_at"] == manual["created_at"]
        assert edited.json()["amount"] == "1 ч. л."


async def test_exact_favorite_source_creation_and_replay_shape(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, assistant = await answered(chat)
        favorite = await chat.client.post(
            "/api/favorites",
            json={
                "identity_format": "string-v1",
                "conversation_id": conversation,
                "message_id": str(assistant),
                "recipe_index": 0,
            },
            headers=exact_mutation(chat.user_id),
        )
        assert favorite.status_code == 201, favorite.text
        body = {
            "identity_format": "string-v1",
            "source": "favorite",
            "favorite_id": favorite.json()["id"],
            "expected_version": 1,
        }
        first = await chat.client.post(
            "/api/shopping-lists",
            json=body,
            headers=exact_mutation(chat.user_id, "shop-favorite"),
        )
        assert first.status_code == 201, first.text
        assert "Idempotent-Replayed" not in first.headers
        detail = first.json()
        assert detail["created"] is True
        assert set(detail["source"]) == {"kind", "favorite_id", "version"}
        assert detail["source"]["kind"] == "favorite"
        assert type(detail["source"]["favorite_id"]) is str
        assert type(detail["source"]["version"]) is int
        assert "message_id" not in detail["source"]

        replay = await chat.client.post(
            "/api/shopping-lists",
            json=body,
            headers=exact_mutation(chat.user_id, "shop-favorite"),
        )
        assert replay.status_code == 200
        assert replay.headers.get("Idempotent-Replayed") == "true"
        assert replay.json()["created"] is False
        assert replay.json()["id"] == detail["id"]
        assert type(replay.json()["created"]) is bool


async def test_a_retained_favorite_source_above_f_is_read_in_the_m_domain(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        huge = 4611686018427387905  # above F (2**62), inside M
        moment = chat.clock()
        with chat.base.factory() as db, db.begin():
            favorite = FavoriteRecipe(
                user_id=chat.user_id,
                title="t",
                content="c",
                source_message_id=huge,
                kind="text",
                source_recipe_index=-1,
                version=1,
                created_at=moment,
                updated_at=moment,
            )
            db.add(favorite)
            db.flush()
            favorite_id = favorite.id

        detail = await chat.client.get(
            f"/api/favorites/{favorite_id}", headers=exact(chat.user_id)
        )
        assert detail.status_code == 200, detail.text
        assert detail.json()["message_id"] == str(huge)
        assert type(detail.json()["message_id"]) is str

        listed = await chat.client.get("/api/favorites", headers=exact(chat.user_id))
        assert listed.status_code == 200
        assert listed.json()["favorites"][0]["message_id"] == str(huge)


async def test_exact_recipe_read_repeated_parameters_refuse_or_are_ignored(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY), recipe_reader=True) as chat:
        conversation, assistant = await answered(chat)
        url = f"/api/conversations/{conversation}/messages/{assistant}/recipes/0"

        repeated_measures = await chat.client.get(
            url, params=[("measures", "1"), ("measures", "1")], headers=exact(chat.user_id)
        )
        assert repeated_measures.status_code == 400
        assert outcome_of(repeated_measures) == "invalid_query"

        repeated_glass = await chat.client.get(
            url,
            params=[
                ("measures", "1"),
                ("source_glass_ml", "200"),
                ("source_glass_ml", "250"),
            ],
            headers=exact(chat.user_id),
        )
        assert repeated_glass.status_code == 400
        assert outcome_of(repeated_glass) == "invalid_measure"

        ignored = await chat.client.get(
            url,
            params=[("source_glass_ml", "nonsense"), ("source_glass_ml", "nonsense")],
            headers=exact(chat.user_id),
        )
        assert ignored.status_code == 200
        assert "measures" not in ignored.json()
        assert "measures_status" not in ignored.json()


async def test_both_consent_challenge_shapes_in_exact_mode(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY, REPLY), recipe_reader=True) as chat:
        conversation, assistant, boundary = await _pre_reset_recipe(chat)
        required = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json={
                "identity_format": "string-v1",
                "text": "вопрос",
                "recipe": {"message_id": str(assistant), "position": 0},
            },
            headers=exact_mutation(chat.user_id, "recipe-consent-required"),
        )
        assert required.status_code == 409, required.text
        body = required.json()
        assert body["detail"] == "recipe_consent_required"
        assert body["reset_boundary"] == str(boundary)
        assert type(body["reset_boundary"]) is str
        assert body["retryable"] is False
        assert "retry_after_seconds" not in body
        assert "user_message_id" not in body
        assert set(body) == {"detail", "message", "retryable", "correlation_id", "reset_boundary"}
        assert_confirmed(required)

        # A recipe after the boundary needs no consent; a consent supplied for a different
        # boundary is stale and refused, never silently ignored.
        after_conversation, after_assistant = await answered(chat)
        stale = await chat.client.post(
            f"/api/conversations/{after_conversation}/messages",
            json={
                "identity_format": "string-v1",
                "text": "вопрос",
                "recipe": {"message_id": str(after_assistant), "position": 0},
                "consent": {
                    "message_id": str(after_assistant),
                    "position": 0,
                    "reset_boundary": "1",
                },
            },
            headers=exact_mutation(chat.user_id, "recipe-consent-stale"),
        )
        assert stale.status_code == 409, stale.text
        body = stale.json()
        assert body["detail"] == "recipe_consent_stale"
        assert body["reset_boundary"] == "0"
        assert type(body["reset_boundary"]) is str
        assert "retry_after_seconds" not in body and "user_message_id" not in body
        assert_confirmed(stale)
        assert [
            turn
            for turn in chat.turns(after_conversation)
            if turn.idempotency_key == "recipe-consent-stale"
        ] == []


async def test_optional_error_fields_are_absent_where_the_catalogue_does_not_use_them(
    tmp_path,
):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        response = await chat.client.get(
            "/api/conversations",
            headers={FORMAT: "string-v1", "X-Expected-User": "not-a-uuid"},
        )
        assert response.status_code == 400
        body = response.json()
        assert set(body) == {"detail", "message", "retryable", "correlation_id"}
        assert "retry_after_seconds" not in body
        assert "user_message_id" not in body
        assert "reset_boundary" not in body
        assert "Retry-After" not in response.headers


async def test_two_accounts_are_isolated_for_favorites_and_shopping_in_exact_mode(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        values = await _all_write_targets(chat)
        other = await chat.second_user()
        other_id = chat.extra_users["7777777777777777777"]

        assert (await other.get("/api/favorites", headers=exact(other_id))).json() == {
            "favorites": []
        }
        assert (await other.get("/api/shopping-lists", headers=exact(other_id))).json() == {
            "lists": []
        }
        for path in (
            f"/api/favorites/{values['favorite']}",
            f"/api/shopping-lists/{values['list']}",
        ):
            denied = await other.get(path, headers=exact(other_id))
            assert denied.status_code == 404

        foreign_delete = await other.delete(
            f"/api/favorites/s1~{values['favorite']}", headers=exact(other_id)
        )
        assert foreign_delete.status_code == 404
        assert len(chat.rows(FavoriteRecipe)) == 1

        foreign_list_delete = await other.delete(
            f"/api/shopping-lists/s1~{values['list']}", headers=exact(other_id)
        )
        assert foreign_list_delete.status_code == 404
        assert len(chat.rows(ShoppingList)) == 1


async def test_other_exact_adapters_emit_identities_in_their_frozen_domains(tmp_path):
    """F02 review: the other exact-output adapters are protected by persisted invariants,
    not repaired after the fact. A message id is a positive database sequence value within
    the BIGINT width (M); the Recipe Read answers the very R the parser admitted; a
    Favorite answers the stored message id in M; a Shopping source answers the F the
    creation parser admitted."""
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, assistant = await answered(chat)

        history = await chat.client.get(
            f"/api/conversations/{conversation}/messages", headers=exact(chat.user_id)
        )
        body = history.json()
        for message in body["messages"]:
            assert identity_protocol.canonical(message["id"], "M") is not None
        if body["next_before"] is not None:
            assert identity_protocol.canonical(body["next_before"], "M") is not None

        recipe = await chat.client.get(
            f"/api/conversations/{conversation}/messages/{assistant}/recipes/0",
            headers=exact(chat.user_id),
        )
        assert identity_protocol.canonical(recipe.json()["message_id"], "R") is not None

        favorite = await chat.client.post(
            "/api/favorites",
            json={
                "identity_format": "string-v1",
                "conversation_id": conversation,
                "message_id": str(assistant),
                "recipe_index": 0,
            },
            headers=exact_mutation(chat.user_id),
        )
        assert identity_protocol.canonical(favorite.json()["message_id"], "M") is not None

        shopping = await chat.client.post(
            "/api/shopping-lists",
            json={
                "identity_format": "string-v1",
                "source": "message",
                "conversation_id": conversation,
                "message_id": str(assistant),
                "recipe_index": 0,
            },
            headers=exact_mutation(chat.user_id, "shop-domain"),
        )
        assert identity_protocol.canonical(
            shopping.json()["source"]["message_id"], "F"
        ) is not None


async def test_exact_history_refuses_an_inadmissible_stored_message_identity(tmp_path):
    """The sequence is not a constraint: an out-of-band row can spell an id M does not
    admit. Exact output refuses with the existing sanitized adapter failure; legacy output
    is unchanged (F02)."""
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation = await chat.create()
        moment = chat.clock()
        with chat.base.factory() as db, db.begin():
            db.add(
                Message(
                    id=-1,
                    conversation_id=UUID(conversation),
                    role="assistant",
                    content="out of band",
                    created_at=moment,
                    expires_at=moment + RETENTION,
                )
            )

        exact_read = await chat.client.get(
            f"/api/conversations/{conversation}/messages", headers=exact(chat.user_id)
        )
        assert exact_read.status_code == 500, exact_read.text
        assert outcome_of(exact_read) == "internal_error"
        assert exact_read.headers.get(APPLIED) == "string-v1"

        legacy_read = await chat.client.get(
            f"/api/conversations/{conversation}/messages"
        )
        assert legacy_read.status_code == 200, legacy_read.text
        assert [message["id"] for message in legacy_read.json()["messages"]] == [-1]


async def test_exact_favorites_refuse_an_inadmissible_stored_source_or_version(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        moment = chat.clock()
        with chat.base.factory() as db, db.begin():
            favorite = FavoriteRecipe(
                user_id=chat.user_id,
                title="t",
                content="c",
                source_message_id=-1,
                kind="text",
                source_recipe_index=-1,
                version=1,
                created_at=moment,
                updated_at=moment,
            )
            db.add(favorite)
            db.flush()
            favorite_id = favorite.id

        for path in ("/api/favorites", f"/api/favorites/{favorite_id}"):
            refused = await chat.client.get(path, headers=exact(chat.user_id))
            assert refused.status_code == 500, (path, refused.text)
            assert outcome_of(refused) == "internal_error", path

        legacy = await chat.client.get(f"/api/favorites/{favorite_id}")
        assert legacy.status_code == 200
        assert legacy.json()["message_id"] == -1


@sqlite_only
async def test_exact_favorites_refuse_an_out_of_domain_stored_version(tmp_path):
    """SQLite can store version 2147483648; a PostgreSQL ordinary Integer cannot. This
    backend-specific fixture proves the shared projection behavior on the backend that can
    represent it; it makes no PostgreSQL representability claim."""
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        moment = chat.clock()
        with chat.base.factory() as db, db.begin():
            favorite = FavoriteRecipe(
                user_id=chat.user_id,
                title="t",
                content="c",
                source_message_id=1,
                kind="text",
                source_recipe_index=-1,
                version=2147483648,
                created_at=moment,
                updated_at=moment,
            )
            db.add(favorite)
            db.flush()
            favorite_id = favorite.id

        exact_version = await chat.client.get(
            f"/api/favorites/{favorite_id}", headers=exact(chat.user_id)
        )
        assert exact_version.status_code == 500
        assert outcome_of(exact_version) == "internal_error"
        legacy_version = await chat.client.get(f"/api/favorites/{favorite_id}")
        assert legacy_version.status_code == 200
        assert legacy_version.json()["version"] == 2147483648

    # The shared adapter's own domain check, without claiming DB representability.
    for bad in (0, -1, 2147483648, True):
        with pytest.raises(ApiError) as raised:
            identity_protocol.require_returned_version(bad)
        assert raised.value.code == "internal_error"
    assert identity_protocol.require_returned_version(1) == 1
    assert identity_protocol.require_returned_version(2147483647) == 2147483647


async def test_exact_shopping_refuses_inadmissible_stored_source_identity_or_version(
    tmp_path,
):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        moment = chat.clock()
        above_f = identity_protocol.F_MAX + 1
        with chat.base.factory() as db, db.begin():
            db.add(
                ShoppingList(
                    user_id=chat.user_id,
                    title="bad source",
                    status="active",
                    source_kind="message",
                    source_message_id=above_f,
                    source_recipe_index=0,
                    idempotency_key="bad-source",
                    request_fingerprint="0" * 64,
                    created_at=moment,
                    updated_at=moment,
                )
            )
            db.flush()
            message_list_id = db.scalars(
                sa.select(ShoppingList.id).where(
                    ShoppingList.idempotency_key == "bad-source"
                )
            ).one()
        refused = await chat.client.get(
            f"/api/shopping-lists/{message_list_id}", headers=exact(chat.user_id)
        )
        assert refused.status_code == 500, refused.text
        assert outcome_of(refused) == "internal_error"
        legacy = await chat.client.get(f"/api/shopping-lists/{message_list_id}")
        assert legacy.status_code == 200
        assert legacy.json()["source"]["message_id"] == above_f


@sqlite_only
async def test_exact_shopping_refuses_an_out_of_domain_stored_favorite_version(
    tmp_path,
):
    """SQLite can store snapshot version 2147483648; a PostgreSQL ordinary Integer cannot.
    Backend-specific storage fixture plus the shared adapter's own domain check."""
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        moment = chat.clock()
        with chat.base.factory() as db, db.begin():
            db.add(
                ShoppingList(
                    user_id=chat.user_id,
                    title="bad version",
                    status="active",
                    source_kind="favorite",
                    source_favorite_id=uuid4(),
                    source_favorite_version=2147483648,
                    idempotency_key="bad-version",
                    request_fingerprint="0" * 64,
                    created_at=moment,
                    updated_at=moment,
                )
            )
            db.flush()
            favorite_list_id = db.scalars(
                sa.select(ShoppingList.id).where(
                    ShoppingList.idempotency_key == "bad-version"
                )
            ).one()
        refused_version = await chat.client.get(
            f"/api/shopping-lists/{favorite_list_id}", headers=exact(chat.user_id)
        )
        assert refused_version.status_code == 500
        assert outcome_of(refused_version) == "internal_error"
        legacy_version = await chat.client.get(f"/api/shopping-lists/{favorite_list_id}")
        assert legacy_version.status_code == 200
        assert legacy_version.json()["source"]["version"] == 2147483648

    for bad in (0, -1, 2147483648, True):
        with pytest.raises(ApiError) as raised:
            identity_protocol.require_returned_version(bad)
        assert raised.value.code == "internal_error"


async def test_the_projection_adapters_are_portable_outside_dialect_scoped_http_tests():
    """RA02-05: the pure projection domain checks, unmarked and backend-independent.

    The returned V domain is 1..2147483647; the ordinary Shopping item position is
    0..2147483647 (zero is valid there, never for V). A boolean is not an identity and
    neither is a float, a string or ``None``; ``max + 1`` and a negative value are out of
    range. These assertions do not depend on any stored row a backend happens to accept.
    """
    for valid in (1, 2, 2147483646, identity_protocol.RETURNED_VERSION_MAX):
        assert identity_protocol.require_returned_version(valid) == valid
    for invalid in (0, -1, -2147483648, 2147483648, 2**63, True, False, 1.0, "1", None):
        with pytest.raises(ApiError) as raised:
            identity_protocol.require_returned_version(invalid)
        assert raised.value.code == "internal_error", invalid

    for valid in (0, 1, 2147483646, identity_protocol.ITEM_POSITION_MAX):
        assert identity_protocol.require_item_position(valid) == valid
    for invalid in (-1, -2147483648, 2147483648, 2**63, True, False, 0.0, "0", None):
        with pytest.raises(ApiError) as raised:
            identity_protocol.require_item_position(invalid)
        assert raised.value.code == "internal_error", invalid


async def test_valid_identity_boundaries_are_readable_in_exact_mode(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        moment = chat.clock()
        with chat.base.factory() as db, db.begin():
            favorite = FavoriteRecipe(
                user_id=chat.user_id,
                title="boundary",
                content="c",
                source_message_id=identity_protocol.M_MAX,
                kind="text",
                source_recipe_index=-1,
                version=identity_protocol.RETURNED_VERSION_MAX,
                created_at=moment,
                updated_at=moment,
            )
            db.add(favorite)
            db.flush()
            favorite_id = favorite.id
            db.add(
                ShoppingList(
                    user_id=chat.user_id,
                    title="boundary source",
                    status="active",
                    source_kind="message",
                    source_message_id=identity_protocol.F_MAX,
                    source_recipe_index=0,
                    idempotency_key="boundary-source",
                    request_fingerprint="0" * 64,
                    created_at=moment,
                    updated_at=moment,
                )
            )
            db.flush()
            list_id = db.scalars(
                sa.select(ShoppingList.id).where(
                    ShoppingList.idempotency_key == "boundary-source"
                )
            ).one()

        favorite_detail = await chat.client.get(
            f"/api/favorites/{favorite_id}", headers=exact(chat.user_id)
        )
        assert favorite_detail.status_code == 200, favorite_detail.text
        assert favorite_detail.json()["message_id"] == str(identity_protocol.M_MAX)
        assert favorite_detail.json()["version"] == identity_protocol.RETURNED_VERSION_MAX

        shopping_detail = await chat.client.get(
            f"/api/shopping-lists/{list_id}", headers=exact(chat.user_id)
        )
        assert shopping_detail.status_code == 200, shopping_detail.text
        assert shopping_detail.json()["source"]["message_id"] == str(
            identity_protocol.F_MAX
        )


# --- F06: the literal WP-1 history fixture corpus ---------------------------------------
#
# Scope §5.7 requires history fixtures with a duplicate recipe slot and a mismatched
# attachment identity. These are wire fixtures, not server state: MessageRecipe's primary
# key makes duplicate slots unpersistable, and the server derives an attachment's id and
# URL from one value. Their acceptance/rejection is the WP-2 decoder's obligation
# (Contract §9.3.1, §15.3; Scope AC-24); no decoder is implemented here.

_FIXTURE_ATTACHMENT_ID = "7a1c2e3f-4b5d-6e7f-8a9b-0c1d2e3f4a5b"

VALID_HISTORY_PAGE = {
    "conversation_id": "12345678-1234-4234-8234-123456789abc",
    "messages": [
        {
            "id": "9007199254740992",
            "role": "assistant",
            "text": "Soup.",
            "created_at": "2026-12-03T10:00:00+00:00",
            "status": "completed",
            "recipes": [{"position": 0, "title": "Soup"}],
            "attachments": [
                {
                    "id": _FIXTURE_ATTACHMENT_ID,
                    "content_type": "image/jpeg",
                    "size": 3,
                    "url": f"/api/attachments/{_FIXTURE_ATTACHMENT_ID}",
                }
            ],
        },
        {
            "id": "9007199254740993",
            "role": "user",
            "text": "Hi",
            "created_at": "2026-12-03T10:01:00+00:00",
            "status": "completed",
        },
    ],
    "has_more": False,
    "next_before": None,
}

DUPLICATE_RECIPE_SLOT_PAGE = copy.deepcopy(VALID_HISTORY_PAGE)
DUPLICATE_RECIPE_SLOT_PAGE["messages"][0]["recipes"] = [
    {"position": 0, "title": "Soup"},
    {"position": 0, "title": "Stew"},
]

MISMATCHED_ATTACHMENT_PAGE = copy.deepcopy(VALID_HISTORY_PAGE)
MISMATCHED_ATTACHMENT_PAGE["messages"][0]["attachments"][0][
    "url"
] = "/api/attachments/00000000-0000-4000-8000-000000000000"


def history_page_defects(page):
    """The fixture's intended defects, not a decoder: WP-1 supplies the corpus only."""
    defects = set()
    ids = [message["id"] for message in page["messages"]]
    if ids != sorted(ids, key=int):
        defects.add("ordering")
    if page["has_more"]:
        if page["next_before"] != ids[0]:
            defects.add("cursor")
    elif page["next_before"] is not None:
        defects.add("cursor")
    for message in page["messages"]:
        positions = [recipe["position"] for recipe in message.get("recipes", [])]
        if len(positions) != len(set(positions)):
            defects.add("duplicate_recipe_slot")
        if any(not 0 <= position <= 4 for position in positions):
            defects.add("out_of_range_recipe_slot")
        for attachment in message.get("attachments", []):
            if attachment["url"].rsplit("/", 1)[-1] != attachment["id"]:
                defects.add("mismatched_attachment")
    return defects


async def test_the_wp1_history_fixture_corpus_is_valid_and_deliberately_malformed():
    assert history_page_defects(VALID_HISTORY_PAGE) == set()
    assert history_page_defects(DUPLICATE_RECIPE_SLOT_PAGE) == {"duplicate_recipe_slot"}
    assert history_page_defects(MISMATCHED_ATTACHMENT_PAGE) == {"mismatched_attachment"}


async def test_server_exact_history_uses_the_control_fixture_vocabulary(tmp_path):
    known_message_keys = {
        "id",
        "role",
        "text",
        "created_at",
        "status",
        "recipes",
        "attachments",
        "idempotency_key",
        "error_code",
    }
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, _ = await answered(chat)
        body = (
            await chat.client.get(
                f"/api/conversations/{conversation}/messages", headers=exact(chat.user_id)
            )
        ).json()
        assert set(body) == set(VALID_HISTORY_PAGE)
        for message in body["messages"]:
            assert {"id", "role", "text", "created_at", "status"} <= set(message)
            assert set(message) <= known_message_keys
            for recipe in message.get("recipes", []):
                assert set(recipe) == {"position", "title"}
                assert type(recipe["position"]) is int
            for attachment in message.get("attachments", []):
                assert set(attachment) == {"id", "content_type", "size", "url"}


# --- RA02-01: the optional accepted-error user_message_id --------------------------------


async def test_exact_error_body_omits_an_unrepresentable_optional_user_message_id():
    """Injected serialization evidence, distinct from HTTP: the optional member is omitted
    in exact mode and never stringified; legacy keeps its number."""
    for bad in (-1, 0, 2**63, True):
        error = ApiError("internal_error", user_message_id=bad)
        exact = error_body(error, "hh-0123456789abcdef", exact=True)
        assert "user_message_id" not in exact, bad
        legacy = error_body(error, "hh-0123456789abcdef", exact=False)
        assert legacy["user_message_id"] == bad

    boundary = ApiError("internal_error", user_message_id=identity_protocol.M_MAX)
    body = error_body(boundary, "hh-0123456789abcdef", exact=True)
    assert body["user_message_id"] == "9223372036854775807"
    assert type(body["user_message_id"]) is str


async def test_exact_error_retry_and_terminal_refusals_keep_their_shape():
    retry = ApiError("provider_rate_limited", user_message_id=-1)
    response = error_response(retry, "hh-0123456789abcdef", {}, exact=True)
    body = json.loads(response.body)
    assert body["detail"] == "provider_rate_limited"
    assert body["retryable"] is True
    assert body["retry_after_seconds"] == 30
    assert response.headers["Retry-After"] == "30"
    assert "user_message_id" not in body

    for code in (
        "recipe_authorization_expired",
        "recipe_context_limit",
        "recipe_consent_stale",
    ):
        terminal = error_body(
            ApiError(code, user_message_id=-1), "hh-0123456789abcdef", exact=True
        )
        assert terminal["detail"] == code
        assert "user_message_id" not in terminal
        assert "retry_after_seconds" not in terminal

    valid = error_body(
        ApiError("recipe_context_limit", user_message_id=42),
        "hh-0123456789abcdef",
        exact=True,
    )
    assert valid["detail"] == "recipe_context_limit"
    assert valid["user_message_id"] == "42"


async def test_exact_accepted_rate_limit_is_a_real_guarded_lifecycle_error(tmp_path):
    """E08 / AC-24: the same key is retried, the provider reports a rate limit, and the
    real accepted-error branch answers it -- not a synthetic ApiError."""
    backend = ScriptedBackend(
        BackendRateLimitedError("limited"), BackendRateLimitedError("limited")
    )
    async with chat_app(tmp_path, backend) as chat:
        conversation = await chat.create()
        body = {"identity_format": "string-v1", "text": "вопрос"}

        first = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json=body,
            headers=exact_mutation(chat.user_id, "k-rate"),
        )
        assert first.status_code == 503, first.text
        payload = first.json()
        assert payload["detail"] == "provider_rate_limited"
        assert set(payload) == {
            "detail",
            "message",
            "retryable",
            "correlation_id",
            "retry_after_seconds",
            "user_message_id",
        }
        assert payload["retryable"] is True
        assert payload["retry_after_seconds"] == 30
        assert type(payload["retry_after_seconds"]) is int
        assert first.headers.get("Retry-After") == "30"
        assert first.headers.get(APPLIED) == "string-v1"
        (turn,) = chat.turns(conversation)
        assert type(payload["user_message_id"]) is str
        assert payload["user_message_id"] == str(turn.user_message_id)
        assert (turn.status, turn.error_code) == ("failed", "provider_rate_limited")
        assert len(chat.messages(conversation)) == 1
        assert backend.calls == 1

        # The same key is a retry of the same request: a second attempt, one message.
        second = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json=body,
            headers=exact_mutation(chat.user_id, "k-rate"),
        )
        assert second.status_code == 503, second.text
        assert second.json()["user_message_id"] == str(turn.user_message_id)
        (retried,) = chat.turns(conversation)
        assert (retried.id, retried.attempt_count) == (turn.id, 2)
        assert (retried.status, retried.error_code) == ("failed", "provider_rate_limited")
        assert len(chat.messages(conversation)) == 1
        assert backend.calls == 2


async def test_exact_accepted_rate_limit_omits_an_inadmissible_stored_user_id(tmp_path):
    """E08 / AC-24: an accepted rate-limit error whose retained user identity is not a
    canonical M value omits the optional member while keeping every other valid field."""
    backend = ScriptedBackend(BackendRateLimitedError("limited"))
    async with chat_app(tmp_path, backend) as chat:
        conversation = await chat.create()
        moment = chat.clock()
        key, text = "k-rate-bad", "retained pending question"
        with chat.base.factory() as db, db.begin():
            db.add(
                Message(
                    id=-1,
                    conversation_id=UUID(conversation),
                    role="user",
                    content=text,
                    created_at=moment,
                    expires_at=moment + RETENTION,
                )
            )
            db.add(
                TurnRequest(
                    conversation_id=UUID(conversation),
                    idempotency_key=key,
                    request_fingerprint=hashlib.sha256(text.encode("utf-8")).hexdigest(),
                    status="pending",
                    user_message_id=-1,
                    created_at=moment,
                    updated_at=moment,
                    expires_at=moment + RETENTION,
                )
            )

        response = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json={"identity_format": "string-v1", "text": text},
            headers=exact_mutation(chat.user_id, key),
        )
        assert response.status_code == 503, response.text
        payload = response.json()
        assert payload["detail"] == "provider_rate_limited"
        assert set(payload) == {
            "detail",
            "message",
            "retryable",
            "correlation_id",
            "retry_after_seconds",
        }
        assert "user_message_id" not in payload
        assert payload["retryable"] is True
        assert payload["retry_after_seconds"] == 30
        assert response.headers.get("Retry-After") == "30"
        assert response.headers.get(APPLIED) == "string-v1"
        (turn,) = chat.turns(conversation)
        assert (turn.status, turn.error_code) == ("failed", "provider_rate_limited")
        assert backend.calls == 1
        assert text not in payload["message"]


async def test_exact_accepted_bound_refusal_is_a_real_terminal_refusal(tmp_path):
    """E08 / AC-24: a bound request is accepted, its first attempt fails, its stored
    source is then removed, and the same-key retry reaches the real terminal
    ``recipe_source_unavailable`` branch. The CANCELLED state is durable and the provider
    is not asked again."""
    backend = ScriptedBackend(BackendRateLimitedError("limited"))
    async with chat_app(tmp_path, backend, recipe_reader=True) as chat:
        conversation = await chat.create()
        moment = chat.clock()
        with chat.base.factory() as db, db.begin():
            source = Message(
                conversation_id=UUID(conversation),
                role="assistant",
                content="a recipe",
                created_at=moment,
                expires_at=moment + RETENTION,
            )
            db.add(source)
            db.flush()
            source_id = source.id
            db.add(
                MessageRecipe(
                    message_id=source_id,
                    position=0,
                    title="R",
                    ingredients=[{"name": "яйца", "amount": "2 шт"}],
                    steps=["Шаг."],
                )
            )

        body = {
            "identity_format": "string-v1",
            "text": "по рецепту",
            "recipe": {"message_id": str(source_id), "position": 0},
        }
        first = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json=body,
            headers=exact_mutation(chat.user_id, "recipe-k-1"),
        )
        assert first.status_code == 503, first.text
        assert first.json()["detail"] == "provider_rate_limited"
        (turn,) = chat.turns(conversation)
        assert (turn.status, turn.error_code) == ("failed", "provider_rate_limited")
        assert backend.calls == 1

        # The accepted source disappears after acceptance.
        with chat.base.factory() as db, db.begin():
            db.execute(sa.delete(Message).where(Message.id == source_id))

        retry = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json=body,
            headers=exact_mutation(chat.user_id, "recipe-k-1"),
        )
        assert retry.status_code == 409, retry.text
        payload = retry.json()
        assert payload["detail"] == "recipe_source_unavailable"
        assert set(payload) == {
            "detail",
            "message",
            "retryable",
            "correlation_id",
            "user_message_id",
        }
        assert payload["retryable"] is False
        assert "retry_after_seconds" not in payload
        assert "Retry-After" not in retry.headers
        assert type(payload["user_message_id"]) is str
        assert payload["user_message_id"] == str(turn.user_message_id)
        assert retry.headers.get(APPLIED) == "string-v1"
        assert backend.calls == 1  # the terminal refusal is decided before the provider

        (cancelled,) = chat.turns(conversation)
        assert cancelled.id == turn.id
        assert (cancelled.status, cancelled.error_code) == (
            "cancelled",
            "recipe_unavailable",
        )
        assert cancelled.assistant_message_id is None and cancelled.result_payload is None
        assert len(chat.messages(conversation)) == 1  # the user's bound question is kept


async def test_exact_accepted_error_omits_a_negative_stored_user_message_id(tmp_path):
    """End-to-end HTTP: a retained pending turn whose stored user message id is -1 is
    retried with the same key/text/fingerprint, the scripted backend fails, and the
    original public error is preserved while the optional id is omitted."""
    backend = ScriptedBackend(BackendError("boom"))
    async with chat_app(tmp_path, backend) as chat:
        conversation = await chat.create()
        moment = chat.clock()
        key = "k-negative-user"
        text = "retained pending question"
        with chat.base.factory() as db, db.begin():
            db.add(
                Message(
                    id=-1,
                    conversation_id=UUID(conversation),
                    role="user",
                    content=text,
                    created_at=moment,
                    expires_at=moment + RETENTION,
                )
            )
            db.add(
                TurnRequest(
                    conversation_id=UUID(conversation),
                    idempotency_key=key,
                    request_fingerprint=hashlib.sha256(text.encode("utf-8")).hexdigest(),
                    status="pending",
                    user_message_id=-1,
                    created_at=moment,
                    updated_at=moment,
                    expires_at=moment + RETENTION,
                )
            )

        response = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json={"identity_format": "string-v1", "text": text},
            headers=exact_mutation(chat.user_id, key),
        )
        assert response.status_code == 502, response.text
        body = response.json()
        assert body["detail"] == "provider_error"
        assert set(body) == {"detail", "message", "retryable", "correlation_id"}
        assert "user_message_id" not in body
        assert response.headers.get(APPLIED) == "string-v1"
        assert "Retry-After" not in response.headers  # provider_error is not a retry code
        assert text not in body["message"]
        assert chat.backend.calls == 1
        turn = chat.turns(conversation)[0]
        assert turn.status == "failed" and turn.error_code == "provider_error"


async def test_exact_completed_replay_with_a_negative_stored_user_id_is_refused(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation = await chat.create()
        moment = chat.clock()
        key = "k-negative-replay"
        text = "q"
        with chat.base.factory() as db, db.begin():
            db.add(
                Message(
                    id=-1,
                    conversation_id=UUID(conversation),
                    role="user",
                    content=text,
                    created_at=moment,
                    expires_at=moment + RETENTION,
                )
            )
            db.add(
                Message(
                    id=2,
                    conversation_id=UUID(conversation),
                    role="assistant",
                    content="a",
                    created_at=moment,
                    expires_at=moment + RETENTION,
                )
            )
            db.add(
                TurnRequest(
                    conversation_id=UUID(conversation),
                    idempotency_key=key,
                    request_fingerprint=hashlib.sha256(text.encode("utf-8")).hexdigest(),
                    status="completed",
                    result_payload={"text": "a"},
                    finished_at=moment,
                    user_message_id=-1,
                    assistant_message_id=2,
                    created_at=moment,
                    updated_at=moment,
                    expires_at=moment + RETENTION,
                )
            )

        response = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json={"identity_format": "string-v1", "text": text},
            headers=exact_mutation(chat.user_id, key),
        )
        assert response.status_code == 500, response.text
        assert outcome_of(response) == "internal_error"
        assert response.headers.get(APPLIED) == "string-v1"
        assert chat.backend.calls == 0


async def test_exact_completed_replay_with_valid_inverted_ids_is_served_for_wp2(tmp_path):
    """WP-1's success/replay wire contract does not impose user < assistant ordering;
    §9.3.1 assigns that acceptance check to the WP-2 decoder. The server therefore serves
    the stored completed replay unchanged, and the deferred decoder check is recorded."""
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation = await chat.create()
        moment = chat.clock()
        key = "k-inverted"
        text = "q"
        with chat.base.factory() as db, db.begin():
            db.add(
                Message(
                    id=5,
                    conversation_id=UUID(conversation),
                    role="user",
                    content=text,
                    created_at=moment,
                    expires_at=moment + RETENTION,
                )
            )
            db.add(
                Message(
                    id=4,
                    conversation_id=UUID(conversation),
                    role="assistant",
                    content="a",
                    created_at=moment,
                    expires_at=moment + RETENTION,
                )
            )
            db.add(
                TurnRequest(
                    conversation_id=UUID(conversation),
                    idempotency_key=key,
                    request_fingerprint=hashlib.sha256(text.encode("utf-8")).hexdigest(),
                    status="completed",
                    result_payload={"text": "a"},
                    finished_at=moment,
                    user_message_id=5,
                    assistant_message_id=4,
                    created_at=moment,
                    updated_at=moment,
                    expires_at=moment + RETENTION,
                )
            )

        response = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json={"identity_format": "string-v1", "text": text},
            headers=exact_mutation(chat.user_id, key),
        )
        assert response.status_code == 200, response.text
        assert response.headers.get("Idempotent-Replayed") == "true"
        body = response.json()
        assert body["replayed"] is True
        assert body["user_message"]["id"] == "5"
        assert body["assistant_message"]["id"] == "4"
        assert chat.backend.calls == 0


async def test_exact_history_attachment_identity_is_self_consistent(tmp_path):
    """The server derives both the attachment id and its URL from the same stored value, so
    it can never emit a mismatched pair. The deliberately mismatched page is therefore a
    decoder fixture (WP-2); here WP-1 pins the self-consistent raw shape and the schema's
    one-attachment-per-message rule (F06)."""
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, assistant = await answered(chat)
        attachment_id = uuid4()
        moment = chat.clock()
        with chat.base.factory() as db, db.begin():
            db.add(
                MessageAttachment(
                    id=attachment_id,
                    user_id=chat.user_id,
                    message_id=int(assistant),
                    content_type=sorted(ATTACHMENT_CONTENT_TYPES)[0],
                    size_bytes=1,
                    sha256=hashlib.sha256(b"x").hexdigest(),
                    data=b"x",
                    created_at=moment,
                    expires_at=moment + RETENTION,
                )
            )

        history = await chat.client.get(
            f"/api/conversations/{conversation}/messages", headers=exact(chat.user_id)
        )
        assert history.status_code == 200, history.text
        message = next(
            item for item in history.json()["messages"] if item["id"] == str(assistant)
        )
        attachment = message["attachments"][0]
        assert set(attachment) == {"id", "content_type", "size", "url"}
        assert attachment["id"] == str(attachment_id)
        assert attachment["url"] == f"/api/attachments/{attachment_id}"
        embedded = attachment["url"].rsplit("/", 1)[-1]
        assert UUID(embedded) == UUID(attachment["id"])
        assert type(attachment["size"]) is int


async def test_exact_writes_refuse_nonstandard_json_constants_before_the_guard(tmp_path):
    """RFC 8259 has no NaN/Infinity. An exact write refuses them as malformed JSON before
    the guard is examined; valid JSON with a missing guard keeps its guard-specific
    refusal, and no request mutates anything or reaches a provider (F07)."""
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation = await chat.create()
        before = state_snapshot(chat)

        for constant in ("NaN", "Infinity", "-Infinity"):
            for raw in (
                '{"identity_format":"string-v1","text":' + constant + "}",
                '{"identity_format":' + constant + ',"text":"x"}',
            ):
                response = await chat.client.post(
                    f"/api/conversations/{conversation}/messages",
                    content=raw.encode("utf-8"),
                    headers={
                        **exact_mutation(chat.user_id, f"constant-{constant}"),
                        "Content-Type": "application/json",
                    },
                )
                assert response.status_code == 400, (constant, raw)
                assert outcome_of(response) == "invalid_request", (constant, raw)
                assert_confirmed(response)
                assert state_snapshot(chat) == before

        # Syntactically valid JSON whose guard is absent is still the guard-specific
        # refusal, never confused with malformed JSON.
        missing_guard = await chat.client.post(
            f"/api/conversations/{conversation}/messages",
            json={"text": "x"},
            headers=exact_mutation(chat.user_id, "no-guard"),
        )
        assert missing_guard.status_code == 400
        assert outcome_of(missing_guard) == "identity_guard_required"
        assert state_snapshot(chat) == before


async def test_a_favorite_can_be_edited_to_the_maximum_stored_version(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, assistant = await answered(chat)
        created = await chat.client.post(
            "/api/favorites",
            json={
                "identity_format": "string-v1",
                "conversation_id": conversation,
                "message_id": str(assistant),
                "recipe_index": 0,
            },
            headers=exact_mutation(chat.user_id),
        )
        favorite_id = created.json()["id"]
        with chat.base.factory() as db, db.begin():
            db.execute(
                sa.update(FavoriteRecipe)
                .where(FavoriteRecipe.id == UUID(favorite_id))
                .values(version=2147483646)
            )

        edited = await chat.client.patch(
            f"/api/favorites/{favorite_id}",
            json={
                "identity_format": "string-v1",
                "expected_version": 2147483646,
                "title": "Максимум",
            },
            headers=exact_mutation(chat.user_id),
        )
        assert edited.status_code == 200, edited.text
        assert edited.json()["version"] == 2147483647
        assert type(edited.json()["version"]) is int

        read = await chat.client.get(
            f"/api/favorites/{favorite_id}", headers=exact(chat.user_id)
        )
        assert read.json()["version"] == 2147483647

        snapshot = await chat.client.post(
            "/api/shopping-lists",
            json={
                "identity_format": "string-v1",
                "source": "favorite",
                "favorite_id": favorite_id,
                "expected_version": 2147483647,
            },
            headers=exact_mutation(chat.user_id, "shop-max-version"),
        )
        assert snapshot.status_code == 201, snapshot.text
        assert snapshot.json()["source"]["version"] == 2147483647
        assert type(snapshot.json()["source"]["version"]) is int


# --- RA02-05 / E05: the ordinary INTEGER storage boundary on PostgreSQL ------------------
#
# Each of these columns is a plain ``INTEGER``: the largest value it can hold is
# 2147483647, and 2147483648 is refused by the database itself with SQLSTATE 22003
# (numeric_value_out_of_range) -- not by a CHECK, a UNIQUE index or a foreign key. The
# valid maximum is persisted first, the overflow is attempted through an actual write,
# the failed transaction is rolled back, and a fresh session proves the durable row (and
# its associations) unchanged.


@postgres_only
@pytest.mark.postgres
async def test_postgres_favorite_version_ordinary_integer_boundary(
    database_backend, tmp_path
):
    database = database_backend.new_database(schema="migrations", tmp_path=tmp_path)
    engine = database.app_engine()
    verify_database(engine, database)
    factory = create_session_factory(engine)
    try:
        with factory() as db, db.begin():
            user = User()
            db.add(user)
            db.flush()
            user_id = user.id
            favorite = FavoriteRecipe(
                user_id=user_id,
                title="boundary",
                content="c",
                source_message_id=1,
                kind="text",
                source_recipe_index=-1,
                version=2147483647,
                created_at=PG_NOW,
                updated_at=PG_NOW,
            )
            db.add(favorite)
            db.flush()
            favorite_id = favorite.id

        with factory() as db:
            assert db.get(FavoriteRecipe, favorite_id).version == 2147483647

        with pytest.raises(sa.exc.DBAPIError) as raised:
            with factory() as db, db.begin():
                db.execute(
                    sa.update(FavoriteRecipe)
                    .where(FavoriteRecipe.id == favorite_id)
                    .values(version=2147483648)
                )
        assert _sqlstate(raised.value) == "22003", raised.value
        assert "version" in str(raised.value)
        assert "constraint" not in str(raised.value).lower()

        with factory() as db:
            row = db.get(FavoriteRecipe, favorite_id)
            assert (row.version, row.title, row.content, row.user_id) == (
                2147483647,
                "boundary",
                "c",
                user_id,
            )
    finally:
        engine.dispose()


@postgres_only
@pytest.mark.postgres
async def test_postgres_shopping_favorite_snapshot_version_integer_boundary(
    database_backend, tmp_path
):
    database = database_backend.new_database(schema="migrations", tmp_path=tmp_path)
    engine = database.app_engine()
    verify_database(engine, database)
    factory = create_session_factory(engine)
    try:
        with factory() as db, db.begin():
            user = User()
            db.add(user)
            db.flush()
            user_id = user.id
            listing = ShoppingList(
                user_id=user_id,
                title="boundary",
                status="active",
                source_kind="favorite",
                source_favorite_id=uuid4(),
                source_favorite_version=2147483647,
                idempotency_key="pg-boundary-version",
                request_fingerprint="0" * 64,
                created_at=PG_NOW,
                updated_at=PG_NOW,
            )
            db.add(listing)
            db.flush()
            list_id = listing.id
            source_favorite_id = listing.source_favorite_id

        with factory() as db:
            assert db.get(ShoppingList, list_id).source_favorite_version == 2147483647

        with pytest.raises(sa.exc.DBAPIError) as raised:
            with factory() as db, db.begin():
                db.execute(
                    sa.update(ShoppingList)
                    .where(ShoppingList.id == list_id)
                    .values(source_favorite_version=2147483648)
                )
        assert _sqlstate(raised.value) == "22003", raised.value
        assert "source_favorite_version" in str(raised.value)
        assert "constraint" not in str(raised.value).lower()

        with factory() as db:
            row = db.get(ShoppingList, list_id)
            assert (
                row.source_favorite_version,
                row.source_kind,
                row.source_favorite_id,
                row.status,
                row.user_id,
            ) == (2147483647, "favorite", source_favorite_id, "active", user_id)
    finally:
        engine.dispose()


@postgres_only
@pytest.mark.postgres
async def test_postgres_shopping_item_position_ordinary_integer_boundary(
    database_backend, tmp_path
):
    database = database_backend.new_database(schema="migrations", tmp_path=tmp_path)
    engine = database.app_engine()
    verify_database(engine, database)
    factory = create_session_factory(engine)
    try:
        with factory() as db, db.begin():
            user = User()
            db.add(user)
            db.flush()
            user_id = user.id
            listing = ShoppingList(
                user_id=user_id,
                title="boundary",
                status="active",
                source_kind="message",
                source_message_id=1,
                source_recipe_index=0,
                idempotency_key="pg-boundary-position",
                request_fingerprint="0" * 64,
                created_at=PG_NOW,
                updated_at=PG_NOW,
            )
            db.add(listing)
            db.flush()
            item = ShoppingListItem(
                list_id=listing.id,
                position=2147483647,
                name="max",
                amount=None,
                state="unchecked",
                created_at=PG_NOW,
                updated_at=PG_NOW,
            )
            db.add(item)
            db.flush()
            list_id, item_id = listing.id, item.id

        with factory() as db:
            assert db.get(ShoppingListItem, item_id).position == 2147483647

        with pytest.raises(sa.exc.DBAPIError) as raised:
            with factory() as db, db.begin():
                db.execute(
                    sa.update(ShoppingListItem)
                    .where(ShoppingListItem.id == item_id)
                    .values(position=2147483648)
                )
        assert _sqlstate(raised.value) == "22003", raised.value
        assert "position" in str(raised.value)
        assert "constraint" not in str(raised.value).lower()

        with factory() as db:
            assert db.get(ShoppingListItem, item_id).position == 2147483647
            copied = db.scalars(
                sa.select(ShoppingListItem).where(ShoppingListItem.list_id == list_id)
            ).all()
            assert [(entry.id, entry.position) for entry in copied] == [
                (item_id, 2147483647)
            ]
            assert db.get(ShoppingList, list_id).user_id == user_id
    finally:
        engine.dispose()
