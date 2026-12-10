"""The shopping-list API's contract through the real application.

The assistant is always a ScriptedBackend: it answers with one validated recipe (the
object the real backend carries beside its rendered text), so the stored rows a list is
copied from are the rows the application writes. Nothing reaches a provider, and the
database is a real migrated SQLite file. Ownership, the Origin rule, idempotent
creation, every item write and the complete/reopen life are exercised through HTTP.
"""

import asyncio
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
import sqlalchemy as sa

from house_helper.core.backend import BackendReply
from house_helper.core.recipes import Ingredient, Recipe, render_recipe
from house_helper.persistence import shopping_lists as shopping_store
from house_helper.persistence.database import create_session_factory
from house_helper.persistence.models import (
    ShoppingList,
    ShoppingListItem,
    ShoppingListRequest,
    User,
)
from house_helper.persistence.shopping_lists import creation_fingerprint
from tests.auth_support import ORIGIN, sign_in
from tests.backend_support import POSTGRES, backend_name, sqlite_only, verify_database
from tests.chat_support import ScriptedBackend, chat_app, error_of, post_headers
from tests.persistence_support import stored

pytestmark = pytest.mark.asyncio

postgres_only = pytest.mark.skipif(
    backend_name() != POSTGRES,
    reason="PostgreSQL-scoped storage/concurrency boundary (CI requires it when configured)",
)

SHOP_NOW = datetime(2026, 10, 17, 12, 0, 0, tzinfo=timezone.utc)

BORSH = Recipe(
    index=0,
    title="Борщ",
    servings="4 порции",
    ingredients=(
        Ingredient("свёкла", "2 шт."),
        Ingredient("капуста", "300 г"),
        Ingredient("говядина", "500 г"),
    ),
    steps=("Сварите бульон.", "Добавьте овощи."),
)
OMELETTE = Recipe(
    index=1,
    title="Омлет",
    servings=None,
    ingredients=(Ingredient("яйца", "3 шт."),),
    steps=("Взбейте и обжарьте.",),
)


def backend() -> ScriptedBackend:
    return ScriptedBackend(
        BackendReply(text=render_recipe(BORSH), recipes=(BORSH,)),
        BackendReply(text=render_recipe(OMELETTE), recipes=(OMELETTE,)),
    )


async def answered(chat, key="k-1", client=None):
    conversation = await chat.create(client)
    response = await chat.send(conversation, "Что приготовить?", key, client)
    assert response.status_code == 201, response.text
    return conversation, response.json()["assistant_message"]["id"]


async def keep(chat, conversation, message, recipe_index=0, client=None):
    response = await (client or chat.client).post(
        "/api/favorites",
        json={
            "conversation_id": conversation,
            "message_id": message,
            "recipe_index": recipe_index,
        },
        headers=post_headers(),
    )
    assert response.status_code == 201, response.text
    return response.json()


def message_body(conversation, message, recipe_index=0, item_states=None) -> dict:
    body = {
        "source": "message",
        "conversation_id": conversation,
        "message_id": message,
        "recipe_index": recipe_index,
    }
    if item_states is not None:
        body["item_states"] = [
            {"position": position, "state": state}
            for position, state in sorted(item_states.items())
        ]
    return body


async def save(chat, body, *, key="list-1", client=None):
    return await (client or chat.client).post(
        "/api/shopping-lists", json=body, headers=post_headers(key)
    )


async def saved(chat, body, *, key="list-1", client=None) -> dict:
    response = await save(chat, body, key=key, client=client)
    assert response.status_code == 201, response.text
    return response.json()


def expire(chat, message_id: int) -> None:
    """Make an answer expired without moving the clock (which would end the session).

    Both timestamps move together, by raw SQL, because the ORM refuses to rewrite a
    message's created_at and the retention CHECK requires expires_at after it: the row
    becomes an ordinary answer that expired a month ago.
    """
    now = chat.clock()
    with chat.base.factory() as db, db.begin():
        connection = db.connection()
        mark = "?" if connection.dialect.paramstyle == "qmark" else "%s"
        connection.exec_driver_sql(
            f"UPDATE messages SET created_at = {mark}, expires_at = {mark} WHERE id = {mark}",
            (stored(now - timedelta(days=400)), stored(now - timedelta(days=35)), message_id),
        )


def lists(chat) -> list[dict]:
    return chat.rows(ShoppingList)


def items(chat) -> list[ShoppingListItem]:
    return chat.rows(ShoppingListItem, order=ShoppingListItem.position)


# --- who may ask -------------------------------------------------------------------------


ROUTES = [
    pytest.param("get", "/api/shopping-lists", None, id="list"),
    pytest.param(
        "post",
        "/api/shopping-lists",
        {"source": "message", "conversation_id": str(uuid4()), "message_id": 1, "recipe_index": 0},
        id="create",
    ),
    pytest.param("get", "/api/shopping-lists/{id}", None, id="read"),
    pytest.param("patch", "/api/shopping-lists/{id}", {"status": "completed"}, id="status"),
    pytest.param("delete", "/api/shopping-lists/{id}", None, id="remove"),
    pytest.param("post", "/api/shopping-lists/{id}/items", {"name": "соль"}, id="add-item"),
    pytest.param("patch", "/api/shopping-lists/{id}/items/{item}", {"state": "at_home"}, id="edit-item"),
    pytest.param("delete", "/api/shopping-lists/{id}/items/{item}", None, id="remove-item"),
    pytest.param(
        "get",
        "/api/conversations/{id}/messages/1/recipes/0",
        None,
        id="read-recipe",
    ),
]


async def call(chat, method, path, body, *, client=None, list_id=None, item_id=None):
    path = path.format(id=list_id or str(uuid4()), item=item_id or str(uuid4()))
    client = client or chat.client
    if method == "get":
        return await client.get(path)
    if method == "delete":
        return await client.delete(path, headers=post_headers())
    if method == "patch":
        return await client.patch(path, json=body, headers=post_headers())
    return await client.post(path, json=body, headers=post_headers())


@pytest.mark.parametrize(("method", "path", "body"), ROUTES)
async def test_every_shopping_route_requires_a_session(tmp_path, method, path, body):
    async with chat_app(tmp_path, backend(), sign_in_first=False) as chat:
        response = await call(chat, method, path, body)

        assert response.status_code == 401
        assert error_of(response)["detail"] == "not_authenticated"
        assert lists(chat) == [] and items(chat) == []


@pytest.mark.parametrize(("method", "path", "body"), ROUTES)
async def test_a_disabled_user_is_refused(tmp_path, method, path, body):
    async with chat_app(tmp_path, backend()) as chat:
        with chat.base.factory() as db, db.begin():
            db.execute(sa.update(User).where(User.id == chat.user_id).values(disabled_at=chat.clock()))

        assert (await call(chat, method, path, body)).status_code == 401


async def test_a_mutation_from_another_site_is_refused(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        response = await chat.client.post(
            "/api/shopping-lists",
            json=message_body(conversation, message),
            headers={"Origin": "https://evil.example", "Idempotency-Key": "list-1"},
        )

        assert response.status_code == 403
        assert error_of(response)["detail"] == "forbidden_origin"
        assert lists(chat) == []


# --- reading a recipe for the draft --------------------------------------------------------


async def test_the_draft_reads_the_stored_recipe_the_list_will_copy(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)

        response = await chat.client.get(
            f"/api/conversations/{conversation}/messages/{message}/recipes/0"
        )

        assert response.status_code == 200
        assert response.json() == {
            "message_id": message,
            "position": 0,
            "title": "Борщ",
            "servings": "4 порции",
            "ingredients": [
                {"name": "свёкла", "amount": "2 шт."},
                {"name": "капуста", "amount": "300 г"},
                {"name": "говядина", "amount": "500 г"},
            ],
            "steps": ["Сварите бульон.", "Добавьте овощи."],
        }


async def test_the_recipe_read_is_scoped_by_conversation_user_and_expiry(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        other = await chat.second_user()
        conversation, message = await answered(chat)
        unknown = str(uuid4())

        assert (
            await other.get(f"/api/conversations/{conversation}/messages/{message}/recipes/0")
        ).status_code == 404
        assert (
            await chat.client.get(f"/api/conversations/{conversation}/messages/{message}/recipes/1")
        ).status_code == 404
        assert (
            await chat.client.get(f"/api/conversations/{unknown}/messages/{message}/recipes/0")
        ).status_code == 404
        assert (
            await chat.client.get(f"/api/conversations/{conversation}/messages/1/recipes/0")
        ).status_code == 404
        assert (
            await chat.client.get(f"/api/conversations/{conversation}/messages/{message}/recipes/9")
        ).status_code == 404

        expire(chat, message)
        expired = await chat.client.get(
            f"/api/conversations/{conversation}/messages/{message}/recipes/0"
        )
        assert expired.status_code == 404
        assert error_of(expired)["detail"] == "message_not_found"


# --- creating from a message recipe -------------------------------------------------------


async def test_a_list_copies_every_ingredient_and_the_drafts_states(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)

        body = await saved(
            chat, message_body(conversation, message, item_states={0: "at_home", 2: "purchased"})
        )

        assert body["created"] is True
        assert body["title"] == "Борщ"
        assert body["status"] == "active"
        assert body["source"] == {
            "kind": "message",
            "message_id": message,
            "recipe_index": 0,
        }
        assert [(item["position"], item["name"], item["amount"], item["state"]) for item in body["items"]] == [
            (0, "свёкла", "2 шт.", "at_home"),
            (1, "капуста", "300 г", "unchecked"),
            (2, "говядина", "500 г", "purchased"),
        ]
        assert len(lists(chat)) == 1 and len(items(chat)) == 3


async def test_a_list_with_every_ingredient_at_home_is_still_saved_whole(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)

        body = await saved(
            chat,
            message_body(
                conversation,
                message,
                item_states={0: "at_home", 1: "at_home", 2: "at_home"},
            ),
        )

        assert len(body["items"]) == 3
        assert {item["state"] for item in body["items"]} == {"at_home"}
        listed = (await chat.client.get("/api/shopping-lists")).json()["lists"][0]
        assert listed["counts"] == {
            "total": 3,
            "unchecked": 0,
            "at_home": 3,
            "purchased": 0,
        }


async def test_an_omitted_state_means_unchecked(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)

        body = await saved(chat, message_body(conversation, message))

        assert [item["state"] for item in body["items"]] == [
            "unchecked",
            "unchecked",
            "unchecked",
        ]


async def test_an_idempotent_replay_answers_the_same_list_and_writes_nothing(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        body = message_body(conversation, message, item_states={0: "at_home"})
        first = await saved(chat, body)

        again = await save(chat, body)

        assert again.status_code == 200
        assert again.headers["idempotent-replayed"] == "true"
        assert again.json()["id"] == first["id"]
        assert again.json()["created"] is False
        assert len(lists(chat)) == 1 and len(items(chat)) == 3


async def test_the_same_key_for_another_request_is_a_conflict(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        await saved(chat, message_body(conversation, message, item_states={0: "at_home"}))

        response = await save(
            chat, message_body(conversation, message, item_states={0: "purchased"})
        )

        assert response.status_code == 409
        assert error_of(response)["detail"] == "shopping_list_key_reused"
        assert len(lists(chat)) == 1


async def test_a_retry_after_deletion_is_a_stable_conflict_and_recreates_nothing(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        body = message_body(conversation, message)
        first = await saved(chat, body)
        removed = await chat.client.delete(
            f"/api/shopping-lists/{first['id']}", headers=post_headers()
        )
        assert removed.status_code == 204

        for _ in range(2):  # the same answer every time: the key stays consumed
            again = await save(chat, body)
            assert again.status_code == 409
            assert error_of(again)["detail"] == "shopping_list_deleted"
            assert "idempotent-replayed" not in again.headers

        assert lists(chat) == [] and items(chat) == []  # nothing was resurrected
        assert (await chat.client.get("/api/shopping-lists")).json() == {"lists": []}
        assert (
            await chat.client.get(f"/api/shopping-lists/{first['id']}")
        ).status_code == 404


async def test_a_changed_body_with_a_consumed_key_is_refused_after_deletion(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        first = await saved(chat, message_body(conversation, message, item_states={0: "at_home"}))
        assert (
            await chat.client.delete(
                f"/api/shopping-lists/{first['id']}", headers=post_headers()
            )
        ).status_code == 204

        response = await save(
            chat, message_body(conversation, message, item_states={0: "purchased"})
        )

        assert response.status_code == 409
        assert error_of(response)["detail"] == "shopping_list_key_reused"
        assert lists(chat) == [] and items(chat) == []


async def test_a_new_key_after_deletion_saves_a_new_list(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        body = message_body(conversation, message)
        first = await saved(chat, body)
        assert (
            await chat.client.delete(
                f"/api/shopping-lists/{first['id']}", headers=post_headers()
            )
        ).status_code == 204

        second = await saved(chat, body, key="list-2")

        assert second["created"] is True and second["id"] != first["id"]
        assert len(lists(chat)) == 1 and len(items(chat)) == 3
        assert (await chat.client.get("/api/shopping-lists")).json()["lists"][0]["id"] == second["id"]
        # ... and the first key is still spent
        assert (await save(chat, body)).status_code == 409


async def test_two_concurrent_retries_with_one_key_create_one_list(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        body = message_body(conversation, message)

        first, second = await asyncio.gather(save(chat, body), save(chat, body))

        assert sorted({first.status_code, second.status_code}) == [200, 201]
        assert len(lists(chat)) == 1 and len(items(chat)) == 3


async def test_creation_requires_an_idempotency_key(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)

        response = await chat.client.post(
            "/api/shopping-lists",
            json=message_body(conversation, message),
            headers={"Origin": ORIGIN},
        )

        assert response.status_code == 400
        assert error_of(response)["detail"] == "idempotency_key_required"
        assert lists(chat) == []


@pytest.mark.parametrize(
    "body",
    [
        {"source": "message"},
        {"source": "message", "conversation_id": "x", "message_id": 1, "recipe_index": 0},
        {"source": "favorite", "favorite_id": "x", "expected_version": 1},
        {"source": "elsewhere"},
        {"source": "message", "conversation_id": str(uuid4()), "message_id": 1, "recipe_index": 0, "extra": 1},
    ],
    ids=["missing-fields", "bad-conversation", "bad-favorite", "unknown-source", "extra-field"],
)
async def test_a_malformed_creation_is_refused(tmp_path, body):
    async with chat_app(tmp_path, backend()) as chat:
        response = await save(chat, body)

        assert response.status_code in (400, 404)
        assert lists(chat) == []


async def test_a_bad_state_or_position_is_a_bad_request(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        for states in (
            [{"position": 0, "state": "lost"}],
            [{"position": 1, "state": "at_home"}, {"position": 1, "state": "purchased"}],
            [{"position": 9, "state": "at_home"}],
        ):
            response = await save(
                chat,
                {
                    **message_body(conversation, message),
                    "item_states": states,
                },
            )
            assert response.status_code == 400, states
            assert error_of(response)["detail"] == "invalid_request"

        assert lists(chat) == []


async def test_the_message_source_must_be_the_users_unexpired_answer(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        other = await chat.second_user()
        conversation, message = await answered(chat)
        unknown = str(uuid4())

        stolen = await save(chat, message_body(conversation, message), client=other)
        unknown_conversation = await save(chat, message_body(unknown, message))
        unknown_message = await save(chat, message_body(conversation, 999999))
        unknown_recipe = await save(chat, message_body(conversation, message, recipe_index=1))

        assert (stolen.status_code, error_of(stolen)["detail"]) == (404, "conversation_not_found")
        assert (unknown_conversation.status_code, error_of(unknown_conversation)["detail"]) == (
            404,
            "conversation_not_found",
        )
        assert (unknown_message.status_code, error_of(unknown_message)["detail"]) == (
            404,
            "message_not_found",
        )
        assert (unknown_recipe.status_code, error_of(unknown_recipe)["detail"]) == (
            404,
            "recipe_not_found",
        )
        assert lists(chat) == []

        expire(chat, message)
        expired = await save(chat, message_body(conversation, message), key="list-2")
        assert expired.status_code == 404
        assert error_of(expired)["detail"] == "message_not_found"


# --- creating from a structured favorite ---------------------------------------------------


async def test_a_list_is_created_from_a_structured_favorite_at_its_version(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        favorite = await keep(chat, conversation, message)

        body = await saved(
            chat,
            {
                "source": "favorite",
                "favorite_id": favorite["id"],
                "expected_version": favorite["version"],
                "item_states": [{"position": 1, "state": "purchased"}],
            },
            key="fav-1",
        )

        assert body["title"] == "Борщ"
        assert body["source"] == {
            "kind": "favorite",
            "favorite_id": favorite["id"],
            "version": favorite["version"],
        }
        assert [(item["name"], item["state"]) for item in body["items"]] == [
            ("свёкла", "unchecked"),
            ("капуста", "purchased"),
            ("говядина", "unchecked"),
        ]


async def test_a_changed_favorite_is_a_conflict_and_never_a_silent_copy(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        favorite = await keep(chat, conversation, message)
        edited = await chat.client.patch(
            f"/api/favorites/{favorite['id']}",
            json={
                "expected_version": favorite["version"],
                "title": "Другой борщ",
                "ingredients": [{"name": "морковь", "amount": "1 шт."}],
            },
            headers=post_headers(),
        )
        assert edited.status_code == 200
        assert edited.json()["version"] == favorite["version"] + 1

        stale = await save(
            chat,
            {
                "source": "favorite",
                "favorite_id": favorite["id"],
                "expected_version": favorite["version"],
            },
            key="fav-1",
        )
        assert stale.status_code == 409
        assert error_of(stale)["detail"] == "favorite_conflict"
        assert lists(chat) == []

        current = await saved(
            chat,
            {
                "source": "favorite",
                "favorite_id": favorite["id"],
                "expected_version": favorite["version"] + 1,
            },
            key="fav-2",
        )
        assert [(item["name"], item["amount"]) for item in current["items"]] == [
            ("морковь", "1 шт.")
        ]


async def test_a_text_favorite_has_no_ingredients_to_copy(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        text = (
            await chat.client.post(
                "/api/favorites",
                json={"conversation_id": conversation, "message_id": message},
                headers=post_headers(),
            )
        ).json()

        response = await save(
            chat,
            {"source": "favorite", "favorite_id": text["id"], "expected_version": text["version"]},
            key="fav-1",
        )

        assert response.status_code == 400
        assert error_of(response)["detail"] == "invalid_request"
        assert lists(chat) == []


async def test_another_users_or_unknown_favorite_is_not_found(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        other = await chat.second_user()
        conversation, message = await answered(chat)
        favorite = await keep(chat, conversation, message)

        stolen = await save(
            chat,
            {
                "source": "favorite",
                "favorite_id": favorite["id"],
                "expected_version": favorite["version"],
            },
            client=other,
        )
        unknown = await save(
            chat,
            {"source": "favorite", "favorite_id": str(uuid4()), "expected_version": 1},
            key="fav-2",
        )

        assert stolen.status_code == 404 and error_of(stolen)["detail"] == "favorite_not_found"
        assert unknown.status_code == 404 and error_of(unknown)["detail"] == "favorite_not_found"
        assert lists(chat) == []


# --- reading, item editing and the list's life ---------------------------------------------


async def test_the_lists_are_newest_first_and_a_completed_one_stays(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        first = await saved(chat, message_body(conversation, message), key="list-1")
        chat.clock.advance(hours=1)
        second = await saved(
            chat,
            message_body(conversation, message, item_states={0: "at_home"}),
            key="list-2",
        )
        completed = await chat.client.patch(
            f"/api/shopping-lists/{first['id']}",
            json={"status": "completed"},
            headers=post_headers(),
        )
        assert completed.status_code == 200

        listing = (await chat.client.get("/api/shopping-lists")).json()["lists"]

        assert [item["id"] for item in listing] == [second["id"], first["id"]]
        assert [item["status"] for item in listing] == ["active", "completed"]
        assert (await chat.client.get(f"/api/shopping-lists/{first['id']}")).status_code == 200


async def test_the_list_and_its_items_are_read_back_in_order(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        body = await saved(chat, message_body(conversation, message))

        detail = await chat.client.get(f"/api/shopping-lists/{body['id']}")
        listing = await chat.client.get("/api/shopping-lists")

        assert detail.status_code == 200
        assert [item["id"] for item in detail.json()["items"]] == [
            item["id"] for item in body["items"]
        ]
        assert listing.status_code == 200
        assert listing.json()["lists"] == [
            {
                "id": body["id"],
                "title": "Борщ",
                "status": "active",
                "created_at": body["created_at"],
                "updated_at": body["updated_at"],
                "counts": {"total": 3, "unchecked": 3, "at_home": 0, "purchased": 0},
            }
        ]


async def test_an_item_is_added_edited_and_deleted_through_the_api(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        body = await saved(chat, message_body(conversation, message))
        list_id = body["id"]

        added = await chat.client.post(
            f"/api/shopping-lists/{list_id}/items",
            json={"name": "соль", "amount": "по вкусу", "state": "at_home"},
            headers=post_headers(),
        )
        assert added.status_code == 201
        item = added.json()
        assert (item["position"], item["state"]) == (3, "at_home")

        edited = await chat.client.patch(
            f"/api/shopping-lists/{list_id}/items/{item['id']}",
            json={"name": "морская соль", "amount": None, "state": "purchased"},
            headers=post_headers(),
        )
        assert edited.status_code == 200
        assert (edited.json()["name"], edited.json()["amount"], edited.json()["state"]) == (
            "морская соль",
            None,
            "purchased",
        )

        removed = await chat.client.delete(
            f"/api/shopping-lists/{list_id}/items/{item['id']}", headers=post_headers()
        )
        assert removed.status_code == 204
        detail = (await chat.client.get(f"/api/shopping-lists/{list_id}")).json()
        assert [entry["position"] for entry in detail["items"]] == [0, 1, 2]


async def test_a_position_above_the_item_cap_is_returned_after_deletions(tmp_path):
    """Positions are monotonic (max + 1), not indexes: a list that lost an item at the cap
    can legitimately hold position 200, and the API answers it like any other."""
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        body = await saved(chat, message_body(conversation, message))
        list_id = body["id"]
        assert [item["position"] for item in body["items"]] == [0, 1, 2]

        with chat.base.factory() as db, db.begin():
            for position in range(3, 200):
                db.add(
                    ShoppingListItem(
                        list_id=UUID(list_id),
                        position=position,
                        name=f"item {position}",
                        state="unchecked",
                        created_at=chat.clock(),
                        updated_at=chat.clock(),
                    )
                )

        # Free one slot below the end: the next item's position is max + 1 = 200.
        removed = await chat.client.delete(
            f"/api/shopping-lists/{list_id}/items/{body['items'][0]['id']}",
            headers=post_headers(),
        )
        assert removed.status_code == 204
        added = await chat.client.post(
            f"/api/shopping-lists/{list_id}/items",
            json={"name": "соль", "amount": "1 ч. л."},
            headers=post_headers(),
        )
        assert added.status_code == 201
        assert added.json()["position"] == 200

        detail = (await chat.client.get(f"/api/shopping-lists/{list_id}")).json()
        assert [item["position"] for item in detail["items"]] == list(range(1, 201))

        edited = await chat.client.patch(
            f"/api/shopping-lists/{list_id}/items/{added.json()['id']}",
            json={"state": "purchased"},
            headers=post_headers(),
        )
        assert edited.status_code == 200
        assert (edited.json()["position"], edited.json()["state"]) == (200, "purchased")


async def test_a_completed_list_is_read_only_and_can_be_reopened(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        body = await saved(chat, message_body(conversation, message))
        list_id, item_id = body["id"], body["items"][0]["id"]

        completed = await chat.client.patch(
            f"/api/shopping-lists/{list_id}",
            json={"status": "completed"},
            headers=post_headers(),
        )
        assert completed.status_code == 200
        assert completed.json()["status"] == "completed"
        assert len(completed.json()["items"]) == 3

        for method, path, payload in (
            ("post", f"/api/shopping-lists/{list_id}/items", {"name": "соль"}),
            ("patch", f"/api/shopping-lists/{list_id}/items/{item_id}", {"state": "at_home"}),
            ("delete", f"/api/shopping-lists/{list_id}/items/{item_id}", None),
        ):
            if method == "delete":
                response = await chat.client.delete(path, headers=post_headers())
            elif method == "patch":
                response = await chat.client.patch(path, json=payload, headers=post_headers())
            else:
                response = await chat.client.post(path, json=payload, headers=post_headers())
            assert response.status_code == 409, (method, path)
            assert error_of(response)["detail"] == "shopping_list_completed"

        assert len(items(chat)) == 3

        reopened = await chat.client.patch(
            f"/api/shopping-lists/{list_id}",
            json={"status": "active"},
            headers=post_headers(),
        )
        assert reopened.status_code == 200 and reopened.json()["status"] == "active"

        edited = await chat.client.patch(
            f"/api/shopping-lists/{list_id}/items/{item_id}",
            json={"state": "at_home"},
            headers=post_headers(),
        )
        assert edited.status_code == 200 and edited.json()["state"] == "at_home"


async def test_a_list_is_deleted_with_its_items_and_nobody_elses_is_touched(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        other = await chat.second_user()
        conversation, message = await answered(chat)
        body = await saved(chat, message_body(conversation, message))
        second = await saved(chat, message_body(conversation, message), key="list-2")

        stolen = await other.delete(f"/api/shopping-lists/{body['id']}", headers=post_headers())
        removed = await chat.client.delete(
            f"/api/shopping-lists/{body['id']}", headers=post_headers()
        )

        assert stolen.status_code == 404
        assert removed.status_code == 204
        assert (await chat.client.get(f"/api/shopping-lists/{body['id']}")).status_code == 404
        assert len(chat.rows(ShoppingList)) == 1
        assert len(items(chat)) == 3
        assert (await chat.client.get(f"/api/shopping-lists/{second['id']}")).status_code == 200


async def test_another_person_cannot_read_or_change_a_list_or_its_items(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        other = await chat.second_user()
        conversation, message = await answered(chat)
        body = await saved(chat, message_body(conversation, message))
        list_id, item_id = body["id"], body["items"][0]["id"]

        assert (await other.get(f"/api/shopping-lists/{list_id}")).status_code == 404
        assert (await other.get("/api/shopping-lists")).json() == {"lists": []}
        for method, path, payload in (
            ("patch", f"/api/shopping-lists/{list_id}", {"status": "completed"}),
            ("post", f"/api/shopping-lists/{list_id}/items", {"name": "соль"}),
            ("patch", f"/api/shopping-lists/{list_id}/items/{item_id}", {"state": "at_home"}),
            ("delete", f"/api/shopping-lists/{list_id}/items/{item_id}", None),
            ("delete", f"/api/shopping-lists/{list_id}", None),
        ):
            if method == "delete":
                response = await other.delete(path, headers=post_headers())
            elif method == "patch":
                response = await other.patch(path, json=payload, headers=post_headers())
            else:
                response = await other.post(path, json=payload, headers=post_headers())
            assert response.status_code == 404, (method, path)

        detail = (await chat.client.get(f"/api/shopping-lists/{list_id}")).json()
        assert detail["status"] == "active" and len(detail["items"]) == 3


async def test_a_second_device_of_the_same_person_sees_and_changes_the_same_list(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        body = await saved(chat, message_body(conversation, message))

        second = chat.base.new_client()
        response = await sign_in(second, chat.base.telegram)
        assert response.status_code == 303

        assert (await second.get(f"/api/shopping-lists/{body['id']}")).status_code == 200
        added = await second.post(
            f"/api/shopping-lists/{body['id']}/items",
            json={"name": "соль", "state": "purchased"},
            headers=post_headers(),
        )
        assert added.status_code == 201

        first_view = (await chat.client.get(f"/api/shopping-lists/{body['id']}")).json()
        assert [(item["name"], item["state"]) for item in first_view["items"]][-1] == (
            "соль",
            "purchased",
        )


# --- the snapshot is independent of its source ----------------------------------------------


async def test_a_list_survives_the_conversation_it_was_copied_from(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        body = await saved(chat, message_body(conversation, message))

        removed = await chat.client.delete(
            f"/api/conversations/{conversation}", headers=post_headers()
        )
        assert removed.status_code == 204

        found = await chat.client.get(f"/api/shopping-lists/{body['id']}")
        assert found.status_code == 200
        assert [(item["name"], item["amount"]) for item in found.json()["items"]] == [
            ("свёкла", "2 шт."),
            ("капуста", "300 г"),
            ("говядина", "500 г"),
        ]


async def test_a_list_survives_editing_and_deleting_the_favorite_it_was_copied_from(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        favorite = await keep(chat, conversation, message)
        body = await saved(
            chat,
            {
                "source": "favorite",
                "favorite_id": favorite["id"],
                "expected_version": favorite["version"],
            },
            key="fav-1",
        )
        before = [(item["name"], item["amount"], item["state"]) for item in body["items"]]

        edited = await chat.client.patch(
            f"/api/favorites/{favorite['id']}",
            json={
                "expected_version": favorite["version"],
                "title": "Овощной борщ",
                "ingredients": [{"name": "морковь", "amount": "1 шт."}],
            },
            headers=post_headers(),
        )
        assert edited.status_code == 200
        removed = await chat.client.delete(
            f"/api/favorites/{favorite['id']}", headers=post_headers()
        )
        assert removed.status_code == 204

        found = await chat.client.get(f"/api/shopping-lists/{body['id']}")
        assert found.status_code == 200
        assert [(item["name"], item["amount"], item["state"]) for item in found.json()["items"]] == before


async def test_a_replay_still_answers_after_the_source_is_deleted(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        body = message_body(conversation, message)
        first = await saved(chat, body)
        assert (
            await chat.client.delete(f"/api/conversations/{conversation}", headers=post_headers())
        ).status_code == 204

        again = await save(chat, body)

        assert again.status_code == 200
        assert again.json()["id"] == first["id"]
        assert len(lists(chat)) == 1


# --- limits --------------------------------------------------------------------------------


async def test_an_item_value_that_cannot_be_stored_is_a_bad_request(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        body = await saved(chat, message_body(conversation, message))
        list_id, item_id = body["id"], body["items"][0]["id"]

        for method, path, payload in (
            ("post", f"/api/shopping-lists/{list_id}/items", {"name": ""}),
            ("post", f"/api/shopping-lists/{list_id}/items", {"name": "соль", "state": "lost"}),
            ("patch", f"/api/shopping-lists/{list_id}/items/{item_id}", {"name": ""}),
            ("patch", f"/api/shopping-lists/{list_id}/items/{item_id}", {"state": "lost"}),
            ("patch", f"/api/shopping-lists/{list_id}", {"status": "lost"}),
        ):
            if method == "post":
                response = await chat.client.post(
                    path, json=payload, headers=post_headers()
                )
            else:
                response = await chat.client.patch(
                    path, json=payload, headers=post_headers()
                )
            assert response.status_code == 400, (path, payload)
            assert error_of(response)["detail"] == "invalid_request"

        assert (await chat.client.get(f"/api/shopping-lists/{list_id}")).json()["items"][0][
            "name"
        ] == "свёкла"


async def test_the_item_cap_answers_the_catalogue_error(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        body = await saved(chat, message_body(conversation, message), key="first")
        # The recipe has three ingredients; fill the list to the cap directly.
        with chat.base.factory() as db, db.begin():
            for position in range(3, 200):
                db.add(
                    ShoppingListItem(
                        list_id=UUID(body["id"]),
                        position=position,
                        name=f"item {position}",
                        state="unchecked",
                        created_at=chat.clock(),
                        updated_at=chat.clock(),
                    )
                )

        response = await chat.client.post(
            f"/api/shopping-lists/{body['id']}/items",
            json={"name": "ещё"},
            headers=post_headers(),
        )

        assert response.status_code == 409
        assert error_of(response)["detail"] == "shopping_list_items_full"


async def test_the_list_cap_answers_the_catalogue_error(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, message = await answered(chat)
        with chat.base.factory() as db, db.begin():
            for index in range(100):
                db.add(
                    ShoppingList(
                        user_id=chat.user_id,
                        title=f"Список {index}",
                        status="active",
                        source_kind="message",
                        source_message_id=message,
                        source_recipe_index=0,
                        idempotency_key=f"filler-{index}",
                        request_fingerprint=creation_fingerprint(
                            source="message",
                            conversation_id=UUID(conversation),
                            message_id=message,
                            recipe_index=0,
                        ),
                        created_at=chat.clock(),
                        updated_at=chat.clock(),
                    )
                )

        response = await save(chat, message_body(conversation, message))

        assert response.status_code == 409
        assert error_of(response)["detail"] == "shopping_lists_full"
        assert len(lists(chat)) == 100


# --- PP-01-A2-3 WP-1: the exact protocol -------------------------------------------------------


def exact_mutation(user_id, key=None, **extra):
    headers = {
        "X-HH-Identity-Format": "string-v1",
        "X-Expected-User": str(user_id),
        "Origin": ORIGIN,
        **extra,
    }
    if key is not None:
        headers["Idempotency-Key"] = key
    return headers


def exact_read(user_id, **extra):
    return {
        "X-HH-Identity-Format": "string-v1",
        "X-Expected-User": str(user_id),
        **extra,
    }


def exact_body(conversation, message, **extra):
    return {
        "identity_format": "string-v1",
        "source": "message",
        "conversation_id": conversation,
        "message_id": str(message),
        "recipe_index": 0,
        **extra,
    }




async def test_exact_guarded_delete_of_a_list_and_its_item(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, assistant = await answered(chat)
        listing = await saved(chat, message_body(conversation, assistant))
        list_id = listing["id"]
        item = await chat.client.post(
            f"/api/shopping-lists/{list_id}/items",
            json={"name": "соль"},
            headers=post_headers(),
        )
        item_id = item.json()["id"]
        copied_items = len(items(chat))  # the three ingredients plus the manual item

        # The candidate's legacy mode (no identity header): the guarded segment is not a
        # list; nothing is deleted. This is not the independently identified old artifact
        # (IA-02-F04 requires separate bounded evidence for that).
        legacy = await chat.client.delete(
            f"/api/shopping-lists/s1~{list_id}", headers=post_headers()
        )
        assert legacy.status_code == 404
        assert error_of(legacy)["detail"] == "shopping_list_not_found"
        assert len(lists(chat)) == 1 and len(items(chat)) == copied_items

        # Exact: the outer list UUID must be guarded; the item UUID stays plain.
        unguarded = await chat.client.delete(
            f"/api/shopping-lists/{list_id}/items/{item_id}",
            headers=exact_mutation(chat.user_id),
        )
        assert unguarded.status_code == 400
        assert error_of(unguarded)["detail"] == "identity_guard_required"
        assert len(items(chat)) == copied_items

        item_deleted = await chat.client.delete(
            f"/api/shopping-lists/s1~{list_id}/items/{item_id}",
            headers=exact_mutation(chat.user_id),
        )
        assert item_deleted.status_code == 204
        assert len(items(chat)) == copied_items - 1 and len(lists(chat)) == 1

        list_deleted = await chat.client.delete(
            f"/api/shopping-lists/s1~{list_id}", headers=exact_mutation(chat.user_id)
        )
        assert list_deleted.status_code == 204
        assert list_deleted.headers.get("X-HH-Identity-Format-Applied") == "string-v1"
        assert lists(chat) == []


async def test_exact_status_change_with_a_nonrepresentable_stored_source_rolls_back(
    tmp_path,
):
    """RA02-02: status PATCH builds its complete exact detail inside the transaction. A
    stored source outside F must refuse before commit, leaving status, timestamps, items
    and the ledger untouched; the list stays editable and a repeat reveals no hidden
    status change."""
    async with chat_app(tmp_path, backend()) as chat:
        conversation, assistant = await answered(chat)
        first = await saved(chat, message_body(conversation, assistant), key="list-1")
        legacy_control = await saved(
            chat, message_body(conversation, assistant), key="list-2"
        )
        exact_control = await saved(
            chat, message_body(conversation, assistant), key="list-3"
        )
        list_id = first["id"]
        above_f = 2**62 + 1
        with chat.base.factory() as db, db.begin():
            db.execute(
                sa.update(ShoppingList)
                .where(ShoppingList.id == UUID(list_id))
                .values(source_message_id=above_f)
            )

        def snapshot(target):
            with chat.base.factory() as db:
                row = db.get(ShoppingList, UUID(target))
                copied = db.scalars(
                    sa.select(ShoppingListItem)
                    .where(ShoppingListItem.list_id == UUID(target))
                    .order_by(ShoppingListItem.position)
                ).all()
                ledger = db.scalars(
                    sa.select(ShoppingListRequest).where(
                        ShoppingListRequest.list_id == UUID(target)
                    )
                ).all()
                return (
                    row.status,
                    row.created_at,
                    row.updated_at,
                    [
                        (
                            i.id,
                            i.position,
                            i.name,
                            i.amount,
                            i.state,
                            i.created_at,
                            i.updated_at,
                        )
                        for i in copied
                    ],
                    [
                        (r.id, r.idempotency_key, r.request_fingerprint, r.list_id)
                        for r in ledger
                    ],
                )

        before = snapshot(list_id)
        calls = chat.backend.calls
        for _ in range(2):
            # A hidden commit would move these timestamps to the request's own clock.
            chat.clock.advance(minutes=5)
            refused = await chat.client.patch(
                f"/api/shopping-lists/{list_id}",
                json={"identity_format": "string-v1", "status": "completed"},
                headers=exact_mutation(chat.user_id),
            )
            assert refused.status_code == 500, refused.text
            assert error_of(refused)["detail"] == "internal_error"
            assert (
                refused.headers.get("X-HH-Identity-Format-Applied") == "string-v1"
            )
            assert snapshot(list_id) == before
            assert chat.backend.calls == calls

        # The list is still active: an exact item write commits normally.
        added = await chat.client.post(
            f"/api/shopping-lists/{list_id}/items",
            json={"identity_format": "string-v1", "name": "Still active"},
            headers=exact_mutation(chat.user_id),
        )
        assert added.status_code == 201, added.text
        assert type(added.json()["position"]) is int

        # Legacy positive control on an independent fixture.
        legacy = await chat.client.patch(
            f"/api/shopping-lists/{legacy_control['id']}",
            json={"status": "completed"},
            headers=post_headers(),
        )
        assert legacy.status_code == 200, legacy.text
        assert legacy.json()["status"] == "completed"

        # A valid exact status change still commits and returns the detail DTO.
        valid = await chat.client.patch(
            f"/api/shopping-lists/{exact_control['id']}",
            json={"identity_format": "string-v1", "status": "completed"},
            headers=exact_mutation(chat.user_id),
        )
        assert valid.status_code == 200, valid.text
        assert valid.json()["status"] == "completed"
        assert "created" not in valid.json() and "counts" not in valid.json()


async def test_exact_message_source_f_domain_boundary(tmp_path):
    """The exact write identity is F (1..2**62). Above it is refused before any source
    lookup; the maximum itself parses and reaches the existing message lookup."""
    async with chat_app(tmp_path, backend()) as chat:
        conversation, assistant = await answered(chat)
        base = {
            "identity_format": "string-v1",
            "source": "message",
            "conversation_id": conversation,
            "recipe_index": 0,
        }
        before = len(lists(chat))
        ledger_before = len(chat.rows(ShoppingListRequest))
        calls = chat.backend.calls  # the answer that produced the source, nothing more

        for index, bad in enumerate((str(2**62 + 1), 2**62 + 1, True, "01")):
            refused = await chat.client.post(
                "/api/shopping-lists",
                json={**base, "message_id": bad},
                headers=exact_mutation(chat.user_id, f"shop-f-bad-{index}"),
            )
            assert refused.status_code == 400, bad
            assert error_of(refused)["detail"] == "invalid_request", bad
            assert len(lists(chat)) == before
            assert len(chat.rows(ShoppingListRequest)) == ledger_before
            assert chat.backend.calls == calls

        at_maximum = await chat.client.post(
            "/api/shopping-lists",
            json={**base, "message_id": "4611686018427387904"},
            headers=exact_mutation(chat.user_id, "shop-f-max"),
        )
        assert at_maximum.status_code == 404
        assert error_of(at_maximum)["detail"] == "message_not_found"
        assert len(lists(chat)) == before
        assert len(chat.rows(ShoppingListRequest)) == ledger_before
        assert chat.backend.calls == calls


async def test_exact_replay_with_a_malformed_stored_source_refuses_without_effect(
    tmp_path,
):
    """RA02-02 review: a same-key replay writes nothing; a malformed stored source makes
    the exact projection refuse, with no extra ledger row, item change or provider call."""
    async with chat_app(tmp_path, backend()) as chat:
        conversation, assistant = await answered(chat)
        body = exact_body(conversation, assistant)
        first = await chat.client.post(
            "/api/shopping-lists",
            json=body,
            headers=exact_mutation(chat.user_id, "shop-replay-malformed"),
        )
        assert first.status_code == 201, first.text
        list_id = first.json()["id"]
        with chat.base.factory() as db, db.begin():
            db.execute(
                sa.update(ShoppingList)
                .where(ShoppingList.id == UUID(list_id))
                .values(source_message_id=2**62 + 1)
            )

        def snapshot():
            with chat.base.factory() as db:
                row = db.get(ShoppingList, UUID(list_id))
                ledger = db.scalars(sa.select(ShoppingListRequest)).all()
                copied = db.scalars(
                    sa.select(ShoppingListItem).where(
                        ShoppingListItem.list_id == UUID(list_id)
                    )
                ).all()
                return (
                    (
                        row.status,
                        row.created_at,
                        row.updated_at,
                        row.source_message_id,
                    ),
                    [
                        (r.id, r.idempotency_key, r.request_fingerprint, r.list_id)
                        for r in ledger
                    ],
                    [
                        (
                            i.id,
                            i.position,
                            i.name,
                            i.amount,
                            i.state,
                            i.created_at,
                            i.updated_at,
                        )
                        for i in copied
                    ],
                )

        before = snapshot()
        calls = chat.backend.calls
        for _ in range(2):
            chat.clock.advance(minutes=5)
            replay = await chat.client.post(
                "/api/shopping-lists",
                json=body,
                headers=exact_mutation(chat.user_id, "shop-replay-malformed"),
            )
            assert replay.status_code == 500, replay.text
            assert error_of(replay)["detail"] == "internal_error"
            assert replay.headers.get("X-HH-Identity-Format-Applied") == "string-v1"
            assert snapshot() == before
            assert chat.backend.calls == calls


@sqlite_only
async def test_exact_replay_with_a_malformed_stored_item_refuses_without_effect(
    tmp_path,
):
    """RA02-05/E06: SQLite can store an item position 2147483648; the same-key replay's
    exact projection refuses it. Nothing is written, no provider is called, and the
    key-conflict and tombstone precedences remain ahead of the projection."""
    async with chat_app(tmp_path, backend()) as chat:
        conversation, assistant = await answered(chat)
        body = exact_body(conversation, assistant)
        key = "shop-replay-malformed-item"
        first = await chat.client.post(
            "/api/shopping-lists", json=body, headers=exact_mutation(chat.user_id, key)
        )
        assert first.status_code == 201, first.text
        list_id = first.json()["id"]
        with chat.base.factory() as db, db.begin():
            first_item = db.scalars(
                sa.select(ShoppingListItem)
                .where(ShoppingListItem.list_id == UUID(list_id))
                .order_by(ShoppingListItem.position)
            ).first()
            db.execute(
                sa.update(ShoppingListItem)
                .where(ShoppingListItem.id == first_item.id)
                .values(position=2147483648)
            )

        def snapshot():
            with chat.base.factory() as db:
                row = db.get(ShoppingList, UUID(list_id))
                ledger = db.scalars(sa.select(ShoppingListRequest)).all()
                copied = db.scalars(
                    sa.select(ShoppingListItem)
                    .where(ShoppingListItem.list_id == UUID(list_id))
                    .order_by(ShoppingListItem.position)
                ).all()
                return (
                    (row.status, row.created_at, row.updated_at),
                    [
                        (entry.id, entry.idempotency_key, entry.request_fingerprint, entry.list_id)
                        for entry in ledger
                    ],
                    [
                        (
                            item.id,
                            item.position,
                            item.name,
                            item.amount,
                            item.state,
                            item.created_at,
                            item.updated_at,
                        )
                        for item in copied
                    ],
                )

        before = snapshot()
        calls = chat.backend.calls
        for _ in range(2):
            chat.clock.advance(minutes=5)
            replay = await chat.client.post(
                "/api/shopping-lists", json=body, headers=exact_mutation(chat.user_id, key)
            )
            assert replay.status_code == 500, replay.text
            assert error_of(replay)["detail"] == "internal_error"
            assert replay.headers.get("X-HH-Identity-Format-Applied") == "string-v1"
            assert snapshot() == before
            assert chat.backend.calls == calls

        # Conflict precedence: a different request under the same key is decided before
        # the stored projection is ever built.
        mismatch = await chat.client.post(
            "/api/shopping-lists",
            json={**body, "item_states": [{"position": 0, "state": "purchased"}]},
            headers=exact_mutation(chat.user_id, key),
        )
        assert mismatch.status_code == 409
        assert error_of(mismatch)["detail"] == "shopping_list_key_reused"
        assert snapshot() == before

        # Tombstone precedence: deleting the list leaves the key consumed.
        removed = await chat.client.delete(
            f"/api/shopping-lists/{list_id}", headers=post_headers()
        )
        assert removed.status_code == 204
        tombstone = await chat.client.post(
            "/api/shopping-lists", json=body, headers=exact_mutation(chat.user_id, key)
        )
        assert tombstone.status_code == 409
        assert error_of(tombstone)["detail"] == "shopping_list_deleted"
        assert chat.backend.calls == calls


# --- RA02-06 / E07: preserved legacy and default allocation at the boundary -------------


async def test_the_legacy_and_default_allocators_reach_the_ordinary_maximum(tmp_path):
    """The exact ceiling is not imposed on the legacy HTTP path or on the persistence
    allocator's default (``max_position=None``): both still allocate 2147483647 from a
    retained 2147483646. This is valid on either backend (the maximum is storable)."""
    async with chat_app(tmp_path, backend()) as chat:
        conversation, assistant = await answered(chat)
        first = await saved(chat, message_body(conversation, assistant))
        moment = chat.clock()
        with chat.base.factory() as db, db.begin():
            db.execute(
                sa.delete(ShoppingListItem).where(
                    ShoppingListItem.list_id == UUID(first["id"])
                )
            )
            db.add(
                ShoppingListItem(
                    list_id=UUID(first["id"]),
                    position=2147483646,
                    name="near maximum",
                    amount=None,
                    state="unchecked",
                    created_at=moment,
                    updated_at=moment,
                )
            )

        legacy = await chat.client.post(
            f"/api/shopping-lists/{first['id']}/items",
            json={"name": "legacy append"},
            headers=post_headers(),
        )
        assert legacy.status_code == 201, legacy.text
        assert legacy.json()["position"] == 2147483647
        assert legacy.headers.get("X-HH-Identity-Format-Applied") is None

        second = await saved(chat, message_body(conversation, assistant), key="list-2")
        with chat.base.factory() as db, db.begin():
            db.execute(
                sa.delete(ShoppingListItem).where(
                    ShoppingListItem.list_id == UUID(second["id"])
                )
            )
            db.add(
                ShoppingListItem(
                    list_id=UUID(second["id"]),
                    position=2147483646,
                    name="near maximum",
                    amount=None,
                    state="unchecked",
                    created_at=moment,
                    updated_at=moment,
                )
            )
        with chat.base.factory() as db, db.begin():
            appended = shopping_store.add_item(
                db,
                chat.user_id,
                UUID(second["id"]),
                name="default allocator",
                now=chat.clock(),
                max_position=None,
            )
            assert appended.position == 2147483647

        detail = await chat.client.get(f"/api/shopping-lists/{second['id']}")
        assert [item["position"] for item in detail.json()["items"]] == [
            2147483646,
            2147483647,
        ]


@sqlite_only
async def test_sqlite_legacy_and_default_allocators_have_no_exact_ceiling(tmp_path):
    """Backend-attributed control: SQLite can store the ordinary INTEGER's successor, so
    the legacy HTTP append and the default allocator demonstrate that neither applies the
    exact ceiling. A PostgreSQL ordinary INTEGER could not hold these rows; that is why
    this control is SQLite-scoped and the exact-mode refusal is proved separately."""
    async with chat_app(tmp_path, backend()) as chat:
        conversation, assistant = await answered(chat)
        listing = await saved(chat, message_body(conversation, assistant))
        moment = chat.clock()
        with chat.base.factory() as db, db.begin():
            db.execute(
                sa.delete(ShoppingListItem).where(
                    ShoppingListItem.list_id == UUID(listing["id"])
                )
            )
            db.add(
                ShoppingListItem(
                    list_id=UUID(listing["id"]),
                    position=2147483647,
                    name="at maximum",
                    amount=None,
                    state="unchecked",
                    created_at=moment,
                    updated_at=moment,
                )
            )

        legacy = await chat.client.post(
            f"/api/shopping-lists/{listing['id']}/items",
            json={"name": "legacy successor"},
            headers=post_headers(),
        )
        assert legacy.status_code == 201, legacy.text
        assert legacy.json()["position"] == 2147483648

        with chat.base.factory() as db, db.begin():
            appended = shopping_store.add_item(
                db,
                chat.user_id,
                UUID(listing["id"]),
                name="default successor",
                now=chat.clock(),
                max_position=None,
            )
            assert appended.position == 2147483649

        detail = await chat.client.get(f"/api/shopping-lists/{listing['id']}")
        assert [item["position"] for item in detail.json()["items"]] == [
            2147483647,
            2147483648,
            2147483649,
        ]


@postgres_only
@pytest.mark.postgres
async def test_postgres_concurrent_exact_appends_commit_exactly_one_maximum(
    database_backend, tmp_path
):
    """E07 / REM-05 R02: real row-lock contention, not scheduling order.

    The leader is a checked-out physical connection with an OPEN transaction that has
    already appended the last ordinary position (2147483647), so it holds the list row's
    write lock. A distinct physical connection starts the follower's actual ``add_item``
    and blocks on that lock. A third, autocommit observer connection must see
    ``pg_blocking_pids(follower_pid)`` contain the leader's backend PID *before* the
    leader is allowed to commit. Only then does the leader commit; the follower wakes,
    reads the committed maximum, and refuses with ``ShoppingItemPositionExhausted``.

    Discrimination: this fixture cannot pass by mere sequential scheduling. The leader
    is deliberately uncommitted while the follower is observed; if the follower were not
    actually blocked by the leader, the blocking observation would fail. If the follower
    had already finished before the observation, the ``future.done()`` check would fail.
    The observation is made on a fresh autocommit connection, not on a stale snapshot.
    """
    engine = None
    leader = None
    executor = None
    leader_committed = False

    initial_at = SHOP_NOW
    leader_at = SHOP_NOW + timedelta(minutes=1)
    follower_at = SHOP_NOW + timedelta(minutes=2)
    assert initial_at < leader_at < follower_at
    known_fingerprint = "a" * 64
    ledger_id = uuid4()

    try:
        database = database_backend.new_database(schema="migrations", tmp_path=tmp_path)
        engine = database.app_engine()
        # The initial verification is inside the engine's disposal scope.
        verify_database(engine, database)
        factory = create_session_factory(engine)

        # 1. Seed and commit: list, item at max-1, and a real ledger association.
        with factory() as db, db.begin():
            user = User()
            db.add(user)
            db.flush()
            user_id = user.id
            listing = ShoppingList(
                user_id=user_id,
                title="race",
                status="active",
                source_kind="message",
                source_message_id=1,
                source_recipe_index=0,
                idempotency_key="pg-race",
                request_fingerprint=known_fingerprint,
                created_at=initial_at,
                updated_at=initial_at,
            )
            db.add(listing)
            db.flush()
            list_id = listing.id
            db.add(
                ShoppingListItem(
                    list_id=list_id,
                    position=2147483646,
                    name="near maximum",
                    amount=None,
                    state="unchecked",
                    created_at=initial_at,
                    updated_at=initial_at,
                )
            )
            db.add(
                ShoppingListRequest(
                    id=ledger_id,
                    user_id=user_id,
                    idempotency_key="pg-race-ledger",
                    request_fingerprint=known_fingerprint,
                    list_id=list_id,
                    created_at=initial_at,
                )
            )

        def durable_state():
            with factory() as db:
                row = db.get(ShoppingList, list_id)
                ledger = db.scalars(sa.select(ShoppingListRequest)).all()
                copied = db.scalars(
                    sa.select(ShoppingListItem)
                    .where(ShoppingListItem.list_id == list_id)
                    .order_by(ShoppingListItem.position)
                ).all()
                return (
                    (row.status, row.created_at, row.updated_at, row.request_fingerprint),
                    [
                        (
                            entry.id,
                            entry.user_id,
                            entry.idempotency_key,
                            entry.request_fingerprint,
                            entry.list_id,
                            entry.created_at,
                        )
                        for entry in ledger
                    ],
                    [
                        (
                            item.id,
                            item.position,
                            item.name,
                            item.amount,
                            item.state,
                            item.created_at,
                            item.updated_at,
                        )
                        for item in copied
                    ],
                )

        seeded = durable_state()
        seeded_items = seeded[2]
        seeded_ledger = seeded[1]
        assert len(seeded_items) == 1 and seeded_items[0][1] == 2147483646
        assert seeded_ledger == [
            (ledger_id, user_id, "pg-race-ledger", known_fingerprint, list_id, initial_at)
        ]

        # 2. Leader: own checked-out physical connection, open transaction, actual
        #    add_item. It holds the list row lock and is NOT committed.
        leader = factory()
        leader_connection = leader.connection()
        leader_pid = leader_connection.exec_driver_sql("SELECT pg_backend_pid()").scalar()
        leader_item = shopping_store.add_item(
            leader,
            user_id,
            list_id,
            name="leader",
            now=leader_at,
            max_position=2147483647,
        )
        assert leader_item.position == 2147483647
        expected_leader = (
            leader_item.id,
            leader_item.position,
            leader_item.name,
            leader_item.amount,
            leader_item.state,
            leader_item.created_at,
            leader_item.updated_at,
        )
        assert expected_leader[3] is None and expected_leader[4] == "unchecked"

        # 3. Follower: a distinct physical connection in its own thread. It publishes
        #    its backend PID and then calls the same actual add_item. Nothing in the
        #    locked path waits on an event or barrier.
        follower_ready = threading.Event()
        holder: dict[str, object] = {}

        def follower_work():
            try:
                with factory() as db, db.begin():
                    connection = db.connection()
                    pid = connection.exec_driver_sql("SELECT pg_backend_pid()").scalar()
                    connection.exec_driver_sql("SET LOCAL statement_timeout = '20s'")
                    holder["pid"] = pid
                    follower_ready.set()
                    shopping_store.add_item(
                        db,
                        user_id,
                        list_id,
                        name="follower",
                        now=follower_at,
                        max_position=2147483647,
                    )
                return None
            except Exception as exc:  # classified by the test, never hidden
                return exc

        executor = ThreadPoolExecutor(max_workers=1)
        follower_future = executor.submit(follower_work)
        assert follower_ready.wait(15), "the follower never checked out its connection"
        follower_pid = holder["pid"]
        assert follower_pid != leader_pid

        # 4. Positively observe the database lock wait before any commit.
        blocked = False
        observed_wait = None
        with engine.connect() as observer:
            observer = observer.execution_options(isolation_level="AUTOCOMMIT")
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                blockers = observer.execute(
                    sa.text("SELECT pg_blocking_pids(:pid)"), {"pid": follower_pid}
                ).scalar()
                if leader_pid in (blockers or ()):
                    blocked = True
                    observed_wait = observer.execute(
                        sa.text(
                            "SELECT wait_event_type, wait_event FROM pg_stat_activity "
                            "WHERE pid = :pid"
                        ),
                        {"pid": follower_pid},
                    ).first()
                    break
                assert not follower_future.done(), (
                    "the follower finished without ever being observed blocked"
                )
                time.sleep(0.05)
        assert blocked, (
            f"follower {follower_pid} was never observed blocked by leader {leader_pid}"
        )
        assert not follower_future.done()  # still waiting at the observation

        # 5. Release the leader only after the lock observation.
        leader.commit()
        leader_committed = True
        outcome = follower_future.result(timeout=30)
        if not isinstance(outcome, shopping_store.ShoppingItemPositionExhausted):
            if isinstance(outcome, Exception):
                raise AssertionError(
                    f"unexpected follower outcome: {type(outcome).__name__}: {outcome}"
                ) from outcome
            raise AssertionError(f"the follower appended unexpectedly: {outcome!r}")

        # 6. Durable final state: seeded item + leader's only; ledger untouched.
        final = durable_state()
        assert len(final[2]) == 2
        assert final[2][0] == seeded_items[0]
        assert final[2][1] == expected_leader
        assert final[1] == seeded_ledger
        assert final[0][0] == "active"
        assert final[0][1] == initial_at          # created_at never moves
        assert final[0][2] == leader_at           # leader-only list timestamp
        assert final[0][3] == known_fingerprint
        assert observed_wait is not None
    finally:
        # Cleanup order: leader release, worker join, engine disposal. Each stage is
        # attempted even if an earlier one raises, and no failure is suppressed.
        try:
            if leader is not None:
                try:
                    if not leader_committed:
                        leader.rollback()
                finally:
                    leader.close()
        finally:
            try:
                if executor is not None:
                    executor.shutdown(wait=True)
            finally:
                if engine is not None:
                    engine.dispose()


async def test_exact_append_stops_at_the_item_position_maximum(tmp_path):
    """RA02-06: the successor is checked under the same lock before any row is added. A
    retained item at 2147483646 lets an exact append reach 2147483647; the next would be
    2147483648 and is refused with no row, timestamp or provider change."""
    async with chat_app(tmp_path, backend()) as chat:
        conversation, assistant = await answered(chat)
        listing = await saved(chat, message_body(conversation, assistant))
        list_id = listing["id"]
        moment = chat.clock()
        with chat.base.factory() as db, db.begin():
            db.execute(
                sa.delete(ShoppingListItem).where(
                    ShoppingListItem.list_id == UUID(list_id)
                )
            )
            db.add(
                ShoppingListItem(
                    list_id=UUID(list_id),
                    position=2147483646,
                    name="near maximum",
                    amount=None,
                    state="unchecked",
                    created_at=moment,
                    updated_at=moment,
                )
            )

        first = await chat.client.post(
            f"/api/shopping-lists/{list_id}/items",
            json={"identity_format": "string-v1", "name": "at maximum"},
            headers=exact_mutation(chat.user_id),
        )
        assert first.status_code == 201, first.text
        assert first.json()["position"] == 2147483647
        assert type(first.json()["position"]) is int

        def state():
            with chat.base.factory() as db:
                row = db.get(ShoppingList, UUID(list_id))
                copied = db.scalars(
                    sa.select(ShoppingListItem)
                    .where(ShoppingListItem.list_id == UUID(list_id))
                    .order_by(ShoppingListItem.position)
                ).all()
                ledger = db.scalars(sa.select(ShoppingListRequest)).all()
                return (
                    (
                        row.status,
                        row.created_at,
                        row.updated_at,
                        row.request_fingerprint,
                    ),
                    [
                        (
                            item.id,
                            item.position,
                            item.name,
                            item.amount,
                            item.state,
                            item.created_at,
                            item.updated_at,
                        )
                        for item in copied
                    ],
                    [
                        (request.id, request.idempotency_key, request.request_fingerprint, request.list_id)
                        for request in ledger
                    ],
                )

        before = state()
        calls = chat.backend.calls
        for _ in range(2):
            # A hidden commit would move the item/list timestamp to this later clock.
            chat.clock.advance(minutes=5)
            refused = await chat.client.post(
                f"/api/shopping-lists/{list_id}/items",
                json={"identity_format": "string-v1", "name": "beyond maximum"},
                headers=exact_mutation(chat.user_id),
            )
            assert refused.status_code == 500, refused.text
            assert error_of(refused)["detail"] == "internal_error"
            assert (
                refused.headers.get("X-HH-Identity-Format-Applied") == "string-v1"
            )
            assert state() == before
            assert chat.backend.calls == calls

        detail = await chat.client.get(
            f"/api/shopping-lists/{list_id}", headers=exact_read(chat.user_id)
        )
        assert detail.status_code == 200, detail.text
        positions = [item["position"] for item in detail.json()["items"]]
        assert positions == [2147483646, 2147483647]
        assert all(type(position) is int for position in positions)


@sqlite_only
async def test_exact_item_reads_and_edits_refuse_out_of_domain_stored_positions(
    tmp_path,
):
    """SQLite can store position 2147483648; PostgreSQL Integer cannot. Exact projection
    refuses it (read) and rolls back a deterministic edit; legacy is unchanged."""
    async with chat_app(tmp_path, backend()) as chat:
        conversation, assistant = await answered(chat)
        listing = await saved(chat, message_body(conversation, assistant))
        list_id = listing["id"]
        moment = chat.clock()
        with chat.base.factory() as db, db.begin():
            db.execute(
                sa.delete(ShoppingListItem).where(
                    ShoppingListItem.list_id == UUID(list_id)
                )
            )
            item = ShoppingListItem(
                list_id=UUID(list_id),
                position=2147483648,
                name="out of domain",
                amount=None,
                state="unchecked",
                created_at=moment,
                updated_at=moment,
            )
            db.add(item)
            db.flush()
            item_id = item.id

        refused_read = await chat.client.get(
            f"/api/shopping-lists/{list_id}", headers=exact_read(chat.user_id)
        )
        assert refused_read.status_code == 500
        assert error_of(refused_read)["detail"] == "internal_error"

        legacy_read = await chat.client.get(f"/api/shopping-lists/{list_id}")
        assert legacy_read.status_code == 200
        assert legacy_read.json()["items"][0]["position"] == 2147483648

        def snapshot():
            with chat.base.factory() as db:
                row = db.get(ShoppingList, UUID(list_id))
                stored_item = db.get(ShoppingListItem, item_id)
                ledger = db.scalars(sa.select(ShoppingListRequest)).all()
                return (
                    (row.status, row.created_at, row.updated_at, row.request_fingerprint),
                    (
                        stored_item.id,
                        stored_item.position,
                        stored_item.name,
                        stored_item.amount,
                        stored_item.state,
                        stored_item.created_at,
                        stored_item.updated_at,
                    ),
                    [
                        (entry.id, entry.idempotency_key, entry.request_fingerprint, entry.list_id)
                        for entry in ledger
                    ],
                )

        before = snapshot()
        calls = chat.backend.calls
        for _ in range(2):
            # The list is deliberately locked through an UPDATE and then rolled back;
            # this proves no business state (and no list timestamp) survived.
            chat.clock.advance(minutes=5)
            refused_edit = await chat.client.patch(
                f"/api/shopping-lists/{list_id}/items/{item_id}",
                json={"identity_format": "string-v1", "name": "changed"},
                headers=exact_mutation(chat.user_id),
            )
            assert refused_edit.status_code == 500
            assert error_of(refused_edit)["detail"] == "internal_error"
            assert snapshot() == before
            assert chat.backend.calls == calls

        legacy_edit = await chat.client.patch(
            f"/api/shopping-lists/{list_id}/items/{item_id}",
            json={"name": "changed"},
            headers=post_headers(),
        )
        assert legacy_edit.status_code == 200, legacy_edit.text
        assert legacy_edit.json()["name"] == "changed"


async def test_exact_ledger_first_creation_replay_mismatch_and_tombstone(tmp_path):
    async with chat_app(tmp_path, backend()) as chat:
        conversation, assistant = await answered(chat)
        body = exact_body(conversation, assistant)

        first = await chat.client.post(
            "/api/shopping-lists", json=body, headers=exact_mutation(chat.user_id, "shop-1")
        )
        assert first.status_code == 201, first.text
        assert first.json()["created"] is True
        assert "Idempotent-Replayed" not in first.headers  # first creation is not a replay
        assert first.json()["source"]["message_id"] == str(assistant)
        assert isinstance(first.json()["source"]["recipe_index"], int)
        assert isinstance(first.json()["items"][0]["position"], int)
        list_id = first.json()["id"]

        replay = await chat.client.post(
            "/api/shopping-lists", json=body, headers=exact_mutation(chat.user_id, "shop-1")
        )
        assert replay.status_code == 200
        assert replay.headers.get("Idempotent-Replayed") == "true"
        assert replay.json()["created"] is False
        assert replay.json()["id"] == list_id

        mismatch = await chat.client.post(
            "/api/shopping-lists",
            json={**body, "item_states": [{"position": 0, "state": "purchased"}]},
            headers=exact_mutation(chat.user_id, "shop-1"),
        )
        assert mismatch.status_code == 409
        assert error_of(mismatch)["detail"] == "shopping_list_key_reused"

        removed = await chat.client.delete(
            f"/api/shopping-lists/s1~{list_id}", headers=exact_mutation(chat.user_id)
        )
        assert removed.status_code == 204

        tombstone = await chat.client.post(
            "/api/shopping-lists", json=body, headers=exact_mutation(chat.user_id, "shop-1")
        )
        assert tombstone.status_code == 409
        assert error_of(tombstone)["detail"] == "shopping_list_deleted"
        assert lists(chat) == []
