"""PP-01-A2-3 U-17 server foundation: closed 23-route register and 15 mutation classes.

Real HTTP through the real application on isolated migrated per-test databases, with a
scripted assistant and synthetic Telegram fixtures only. Every route of the closed
``string-v1-continuity`` register is exercised once end to end, and every one of the 15
closed mutation classes is shown to refuse a missing/wrong guard with zero side effects
and to reject the continuity guard on legacy/``string-v1`` requests without mutation.
"""

from __future__ import annotations

import json
from uuid import UUID

import pytest

from house_helper.core.backend import BackendReply
from house_helper.core.recipes import Ingredient, Recipe, render_recipe
from house_helper.persistence.models import (
    Conversation,
    FavoriteRecipe,
    Message,
    ShoppingList,
    ShoppingListItem,
    ShoppingListRequest,
    TurnRequest,
    User,
)
from tests.auth_support import ORIGIN
from tests.chat_support import ScriptedBackend, chat_app, error_of, post_headers
from tests.continuity_support import (
    APPLIED,
    CONTINUITY_TOKEN,
    EXACT_TOKEN,
    FORMAT,
    assert_confirmed_continuity,
    assert_error,
    continuity_headers,
    key,
    noncanonical_marker,
    unequal_canonical_marker,
)

pytestmark = pytest.mark.asyncio

RECIPE = Recipe(
    index=0,
    title="Омлет",
    servings="2 порции",
    ingredients=(Ingredient("яйца", "3 шт"), Ingredient("молоко", "1 стакан")),
    steps=("Взбейте яйца.", "Обжарьте."),
)
REPLY = BackendReply(text=render_recipe(RECIPE), recipes=(RECIPE,))


def fill(value, values):
    if isinstance(value, str):
        for name, replacement in values.items():
            value = value.replace("{" + name + "}", str(replacement))
        return value
    if isinstance(value, dict):
        return {name: fill(item, values) for name, item in value.items()}
    if isinstance(value, list):
        return [fill(item, values) for item in value]
    return value


async def _marker(chat) -> str:
    response = await chat.client.get("/auth/me")
    assert response.status_code == 200, response.text
    marker = response.json()["session_continuity"]
    assert marker.startswith("c1.k1.")
    return marker


async def _response(chat, marker, method, path, *, origin=None, key_value=None, **kwargs):
    headers = continuity_headers(
        chat.user_id, marker, origin=origin, key=key_value
    )
    return await getattr(chat.client, method)(path, headers=headers, **kwargs)


async def _answered(chat, key_value="seed-1", text="Что приготовить?"):
    """Legacy setup: one answered turn carrying the structured recipe."""
    conversation = await chat.create()
    sent = await chat.send(conversation, text, key_value)
    assert sent.status_code == 201, sent.text
    return conversation, sent.json()["assistant_message"]["id"]


async def _targets(chat):
    conversation, assistant = await _answered(chat)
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


def state_snapshot(chat):
    with chat.base.factory() as db:
        profile = db.get(User, chat.user_id)
        profile_values = (
            profile.display_name,
            profile.text_size,
            profile.measure_glass_ml,
            profile.measure_teaspoon_ml,
            profile.measure_tablespoon_ml,
            profile.updated_at,
        )
    return {
        "profile": profile_values,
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


# --- the closed 23-route register, all 15 mutation classes end to end ------------------


async def test_all_23_registered_routes_and_all_15_mutation_classes_work_with_continuity(tmp_path):
    async with chat_app(
        tmp_path, ScriptedBackend(REPLY, REPLY), continuity=key(), recipe_reader=True
    ) as chat:
        marker = await _marker(chat)

        # 1. GET /api/conversations (capability read).
        capability = await _response(chat, marker, "get", "/api/conversations")
        assert capability.status_code == 200, capability.text
        assert_confirmed_continuity(capability)

        # 2. POST /api/conversations (class 1: conversation create).
        created = await _response(
            chat,
            marker,
            "post",
            "/api/conversations",
            origin=ORIGIN,
            json={"identity_format": CONTINUITY_TOKEN},
        )
        assert created.status_code == 201, created.text
        assert_confirmed_continuity(created)
        conversation = created.json()["id"]

        # 3. PATCH /api/conversations/{cid} (class 2: conversation title).
        renamed = await _response(
            chat,
            marker,
            "patch",
            f"/api/conversations/{conversation}",
            origin=ORIGIN,
            json={"identity_format": CONTINUITY_TOKEN, "title": "Ужин"},
        )
        assert renamed.status_code == 200, renamed.text
        assert_confirmed_continuity(renamed)
        assert renamed.json()["title"] == "Ужин"

        # 4. POST .../messages ordinary (class 4: ordinary turn submission).
        turn = await _response(
            chat,
            marker,
            "post",
            f"/api/conversations/{conversation}/messages",
            origin=ORIGIN,
            key_value="turn-1",
            json={"identity_format": CONTINUITY_TOKEN, "text": "Что приготовить?"},
        )
        assert turn.status_code == 201, turn.text
        assert_confirmed_continuity(turn)
        turn_body = turn.json()
        assert isinstance(turn_body["user_message"]["id"], str)
        assert isinstance(turn_body["assistant_message"]["id"], str)
        assistant = turn_body["assistant_message"]["id"]

        # 5. GET .../messages (read).
        history = await _response(
            chat, marker, "get", f"/api/conversations/{conversation}/messages"
        )
        assert history.status_code == 200, history.text
        assert_confirmed_continuity(history)
        assert all(type(message["id"]) is str for message in history.json()["messages"])

        # 7. GET recipe (read; exact identity fields are strings).
        recipe = await _response(
            chat,
            marker,
            "get",
            f"/api/conversations/{conversation}/messages/{assistant}/recipes/0",
            params={"measures": "1"},
        )
        assert recipe.status_code == 200, recipe.text
        assert_confirmed_continuity(recipe)
        assert recipe.json()["message_id"] == assistant

        # 6. POST .../messages bound (class 5: bound turn submission).
        bound = await _response(
            chat,
            marker,
            "post",
            f"/api/conversations/{conversation}/messages",
            origin=ORIGIN,
            key_value="recipe-1",
            json={
                "identity_format": CONTINUITY_TOKEN,
                "text": "Можно заменить молоко?",
                "recipe": {"message_id": assistant, "position": 0},
            },
        )
        assert bound.status_code == 201, bound.text
        assert_confirmed_continuity(bound)

        # 21. GET .../turn-status (exact-only read).
        status = await _response(
            chat,
            marker,
            "get",
            f"/api/conversations/{conversation}/turn-status",
            key_value="recipe-1",
        )
        assert status.status_code == 200, status.text
        assert_confirmed_continuity(status)
        assert status.json()["status"] == "completed"
        assert isinstance(status.json()["assistant_message_id"], str)

        # 8. POST /api/favorites (class 6: Favorite save).
        favorite = await _response(
            chat,
            marker,
            "post",
            "/api/favorites",
            origin=ORIGIN,
            json={
                "identity_format": CONTINUITY_TOKEN,
                "conversation_id": conversation,
                "message_id": assistant,
                "recipe_index": 0,
            },
        )
        assert favorite.status_code == 201, favorite.text
        assert_confirmed_continuity(favorite)
        favorite_id = favorite.json()["id"]
        assert favorite.json()["message_id"] == assistant

        # 9/10. GET /api/favorites and /api/favorites/{fid} (reads).
        listed = await _response(chat, marker, "get", "/api/favorites")
        assert listed.status_code == 200 and listed.json()["favorites"]
        assert_confirmed_continuity(listed)
        detail = await _response(chat, marker, "get", f"/api/favorites/{favorite_id}")
        assert detail.status_code == 200 and detail.json()["message_id"] == assistant
        assert_confirmed_continuity(detail)

        # 11. PATCH /api/favorites/{fid} (class 7: Favorite edit).
        edited = await _response(
            chat,
            marker,
            "patch",
            f"/api/favorites/{favorite_id}",
            origin=ORIGIN,
            json={
                "identity_format": CONTINUITY_TOKEN,
                "expected_version": 1,
                "title": "Омлет на завтрак",
            },
        )
        assert edited.status_code == 200, edited.text
        assert_confirmed_continuity(edited)
        assert edited.json()["version"] == 2

        # 13. POST /api/shopping-lists (class 9: Shopping-list create).
        listing = await _response(
            chat,
            marker,
            "post",
            "/api/shopping-lists",
            origin=ORIGIN,
            key_value="shop-continuity-1",
            json={
                "identity_format": CONTINUITY_TOKEN,
                "source": "favorite",
                "favorite_id": favorite_id,
                "expected_version": 2,
                "item_states": [{"position": 0, "state": "at_home"}],
            },
        )
        assert listing.status_code == 201, listing.text
        assert_confirmed_continuity(listing)
        list_id = listing.json()["id"]

        # 14/15. GET /api/shopping-lists and /api/shopping-lists/{lid} (reads).
        lists = await _response(chat, marker, "get", "/api/shopping-lists")
        assert lists.status_code == 200 and lists.json()["lists"]
        assert_confirmed_continuity(lists)
        list_detail = await _response(chat, marker, "get", f"/api/shopping-lists/{list_id}")
        assert list_detail.status_code == 200 and list_detail.json()["id"] == list_id
        assert_confirmed_continuity(list_detail)

        # 18. POST .../items (class 12: Shopping-item add).
        item = await _response(
            chat,
            marker,
            "post",
            f"/api/shopping-lists/{list_id}/items",
            origin=ORIGIN,
            json={"identity_format": CONTINUITY_TOKEN, "name": "Соль"},
        )
        assert item.status_code == 201, item.text
        assert_confirmed_continuity(item)
        item_id = item.json()["id"]

        # 19. PATCH .../items/{iid} (class 13: Shopping-item edit).
        item_edit = await _response(
            chat,
            marker,
            "patch",
            f"/api/shopping-lists/{list_id}/items/{item_id}",
            origin=ORIGIN,
            json={"identity_format": CONTINUITY_TOKEN, "state": "at_home"},
        )
        assert item_edit.status_code == 200 and item_edit.json()["state"] == "at_home"
        assert_confirmed_continuity(item_edit)

        # 20. DELETE .../items/{iid} (class 14): outer list UUID s2~-guarded, item UUID
        # unchanged.
        item_delete = await _response(
            chat,
            marker,
            "delete",
            f"/api/shopping-lists/s2~{list_id}/items/{item_id}",
            origin=ORIGIN,
        )
        assert item_delete.status_code == 204, item_delete.text
        assert_confirmed_continuity(item_delete)

        # 16. PATCH /api/shopping-lists/{lid} (class 10: Shopping-list status).
        status_change = await _response(
            chat,
            marker,
            "patch",
            f"/api/shopping-lists/{list_id}",
            origin=ORIGIN,
            json={"identity_format": CONTINUITY_TOKEN, "status": "completed"},
        )
        assert status_change.status_code == 200, status_change.text
        assert status_change.json()["status"] == "completed"
        assert_confirmed_continuity(status_change)

        # 17. DELETE /api/shopping-lists/{lid} (class 11).
        list_delete = await _response(
            chat,
            marker,
            "delete",
            f"/api/shopping-lists/s2~{list_id}",
            origin=ORIGIN,
        )
        assert list_delete.status_code == 204, list_delete.text
        assert_confirmed_continuity(list_delete)

        # 12. DELETE /api/favorites/{fid} (class 8).
        favorite_delete = await _response(
            chat,
            marker,
            "delete",
            f"/api/favorites/s2~{favorite_id}",
            origin=ORIGIN,
        )
        assert favorite_delete.status_code == 204, favorite_delete.text
        assert_confirmed_continuity(favorite_delete)

        # 22. GET /api/profile (read in the continuity register).
        profile = await _response(chat, marker, "get", "/api/profile")
        assert profile.status_code == 200, profile.text
        assert_confirmed_continuity(profile)
        assert "identity_format" not in profile.text

        # 23. PATCH /api/profile (class 15: profile update; guard removed before _changes).
        profile_patch = await _response(
            chat,
            marker,
            "patch",
            "/api/profile",
            origin=ORIGIN,
            json={"identity_format": CONTINUITY_TOKEN, "display_name": "Иван"},
        )
        assert profile_patch.status_code == 200, profile_patch.text
        assert profile_patch.json()["display_name"] == "Иван"
        assert_confirmed_continuity(profile_patch)
        assert "identity_format" not in profile_patch.text

        # 4. DELETE /api/conversations/{cid} (class 3).
        conversation_delete = await _response(
            chat,
            marker,
            "delete",
            f"/api/conversations/s2~{conversation}",
            origin=ORIGIN,
        )
        assert conversation_delete.status_code == 204, conversation_delete.text
        assert_confirmed_continuity(conversation_delete)
        assert chat.rows(Conversation) == []


# --- all 15 mutation classes: guard refusal, zero side effects -------------------------


JSON_MUTATIONS = [
    # (class, method, path template, body, idempotency key)
    (
        "conversation create",
        "post",
        "/api/conversations",
        {},
        None,
    ),
    (
        "conversation title",
        "patch",
        "/api/conversations/{conversation}",
        {"title": "Борщ"},
        None,
    ),
    (
        "ordinary turn",
        "post",
        "/api/conversations/{conversation}/messages",
        {"text": "привет"},
        "turn-guard",
    ),
    (
        "bound turn",
        "post",
        "/api/conversations/{conversation}/messages",
        {"text": "привет", "recipe": {"message_id": "{assistant}", "position": 0}},
        "recipe-guard",
    ),
    (
        "Favorite save",
        "post",
        "/api/favorites",
        {"conversation_id": "{conversation}", "message_id": "{assistant}"},
        None,
    ),
    (
        "Favorite edit",
        "patch",
        "/api/favorites/{favorite}",
        {"expected_version": 1, "title": "Другое"},
        None,
    ),
    (
        "Shopping-list create",
        "post",
        "/api/shopping-lists",
        {
            "source": "favorite",
            "favorite_id": "{favorite}",
            "expected_version": 1,
        },
        "shop-guard",
    ),
    (
        "Shopping-list status",
        "patch",
        "/api/shopping-lists/{list}",
        {"status": "completed"},
        None,
    ),
    (
        "Shopping-item add",
        "post",
        "/api/shopping-lists/{list}/items",
        {"name": "Соль"},
        None,
    ),
    (
        "Shopping-item edit",
        "patch",
        "/api/shopping-lists/{list}/items/{item}",
        {"state": "at_home"},
        None,
    ),
    (
        "profile update",
        "patch",
        "/api/profile",
        {"display_name": "Иван"},
        None,
    ),
]


@pytest.mark.parametrize(("name", "method", "path", "body", "idem"), JSON_MUTATIONS)
async def test_every_json_mutation_class_requires_the_continuity_root_guard_with_no_change(
    tmp_path, name, method, path, body, idem
):
    async with chat_app(
        tmp_path, ScriptedBackend(REPLY), continuity=key(), recipe_reader=True
    ) as chat:
        values = await _targets(chat)
        marker = await _marker(chat)
        url = path.format(**values)
        before = state_snapshot(chat)

        for guard in ("missing", "wrong"):
            document = fill(body, values)
            if guard == "wrong":
                document = {"identity_format": EXACT_TOKEN, **document}
            response = await _response(
                chat,
                marker,
                method,
                url,
                origin=ORIGIN,
                key_value=idem,
                json=document,
            )
            assert response.status_code == 400, (name, guard, response.text)
            assert error_of(response)["detail"] == "identity_guard_required", (name, guard)
            assert state_snapshot(chat) == before, (name, guard)
            assert_confirmed_continuity(response)

        # A continuity-guarded body without the continuity header is legacy and is
        # refused before any mutation (unknown root member), unconfirmed.
        legacy = await getattr(chat.client, method)(
            url,
            json={"identity_format": CONTINUITY_TOKEN, **fill(body, values)},
            headers=post_headers(idem),
        )
        assert legacy.status_code in (400, 404), (name, legacy.text)
        assert APPLIED not in legacy.headers
        assert state_snapshot(chat) == before, (name, "legacy")

        # A string-v1 request carrying the continuity guard is refused as a guard
        # mismatch before any mutation, confirmed string-v1.
        exact_headers = {
            FORMAT: EXACT_TOKEN,
            "X-Expected-User": str(chat.user_id),
            "Origin": ORIGIN,
        }
        if idem:
            exact_headers["Idempotency-Key"] = idem
        string_v1 = await getattr(chat.client, method)(
            url,
            json={"identity_format": CONTINUITY_TOKEN, **fill(body, values)},
            headers=exact_headers,
        )
        assert string_v1.status_code == 400, (name, string_v1.text)
        if name == "profile update":
            # Profile was outside the string-v1 register; its behavior is unchanged:
            # the unknown root guard member is invalid_request without applied header.
            assert error_of(string_v1)["detail"] == "invalid_request", name
            assert APPLIED not in string_v1.headers
        else:
            assert error_of(string_v1)["detail"] == "identity_guard_required", name
            assert string_v1.headers.get(APPLIED) == EXACT_TOKEN
        assert state_snapshot(chat) == before, (name, "string-v1")


DELETE_MUTATIONS = [
    ("conversation delete", "/api/conversations/{outer}", "conversation"),
    ("Favorite delete", "/api/favorites/{outer}", "favorite"),
    ("Shopping-list delete", "/api/shopping-lists/{outer}", "list"),
    (
        "Shopping-item delete",
        "/api/shopping-lists/{outer}/items/{item}",
        "list",
    ),
]


@pytest.mark.parametrize(("name", "path", "outer_field"), DELETE_MUTATIONS)
async def test_every_bodyless_delete_class_requires_s2_and_leaves_state_unchanged(
    tmp_path, name, path, outer_field
):
    async with chat_app(
        tmp_path, ScriptedBackend(REPLY), continuity=key(), recipe_reader=True
    ) as chat:
        values = await _targets(chat)
        marker = await _marker(chat)
        url = path.format(**{**values, "outer": values[outer_field]})
        before = state_snapshot(chat)

        # Missing guard: ordinary UUID is refused identity_guard_required.
        missing = await _response(chat, marker, "delete", url, origin=ORIGIN)
        assert missing.status_code == 400, (name, missing.text)
        assert error_of(missing)["detail"] == "identity_guard_required", name
        assert_confirmed_continuity(missing)
        assert state_snapshot(chat) == before, (name, "missing")

        # Wrong guard prefix (s1~ is string-v1 only).
        wrong_url = path.format(**{**values, "outer": f"s1~{values[outer_field]}"})
        wrong = await _response(chat, marker, "delete", wrong_url, origin=ORIGIN)
        assert wrong.status_code == 400, (name, wrong.text)
        assert error_of(wrong)["detail"] == "identity_guard_required", name
        assert_confirmed_continuity(wrong)
        assert state_snapshot(chat) == before, (name, "wrong")

        # Legacy has no exact guard: s2~ is not a UUID and is the route's not-found.
        guarded_url = path.format(**{**values, "outer": f"s2~{values[outer_field]}"})
        legacy = await chat.client.delete(guarded_url, headers=post_headers())
        assert legacy.status_code == 404, (name, legacy.text)
        assert APPLIED not in legacy.headers
        assert state_snapshot(chat) == before, (name, "legacy")

        # string-v1 requires s1~; s2~ is its guard refusal.
        exact_headers = {
            FORMAT: EXACT_TOKEN,
            "X-Expected-User": str(chat.user_id),
            "Origin": ORIGIN,
        }
        string_v1 = await chat.client.delete(guarded_url, headers=exact_headers)
        assert string_v1.status_code == 400, (name, string_v1.text)
        assert error_of(string_v1)["detail"] == "identity_guard_required", name
        assert string_v1.headers.get(APPLIED) == EXACT_TOKEN
        assert state_snapshot(chat) == before, (name, "string-v1")


# --- all 15 mutation classes: marker refusal leaves zero side effects -------------------


MARKER_REFUSALS = (
    ("missing", None, "invalid_request"),
    ("noncanonical", "noncanonical", "invalid_request"),
    ("canonical-unequal", "canonical-unequal", "session_continuity_mismatch"),
)


def _marker_value(kind: str | None, marker: str) -> str | None:
    if kind is None:
        return None
    if kind == "noncanonical":
        return noncanonical_marker()
    assert kind == "canonical-unequal"
    return unequal_canonical_marker(marker)


@pytest.mark.parametrize(("name", "method", "path", "body", "idem"), JSON_MUTATIONS)
async def test_every_json_mutation_class_marker_refusal_has_zero_side_effects(
    tmp_path, name, method, path, body, idem
):
    async with chat_app(
        tmp_path, ScriptedBackend(REPLY), continuity=key(), recipe_reader=True
    ) as chat:
        values = await _targets(chat)
        marker = await _marker(chat)
        url = path.format(**values)
        before = state_snapshot(chat)
        document = {"identity_format": CONTINUITY_TOKEN, **fill(body, values)}

        for label, kind, code in MARKER_REFUSALS:
            response = await _response(
                chat,
                _marker_value(kind, marker),
                method,
                url,
                origin=ORIGIN,
                key_value=idem,
                json=document,
            )
            assert_error(response, code, applied=CONTINUITY_TOKEN)
            assert state_snapshot(chat) == before, (name, label)


@pytest.mark.parametrize(("name", "path", "outer_field"), DELETE_MUTATIONS)
async def test_every_delete_class_marker_refusal_has_zero_side_effects(
    tmp_path, name, path, outer_field
):
    async with chat_app(
        tmp_path, ScriptedBackend(REPLY), continuity=key(), recipe_reader=True
    ) as chat:
        values = await _targets(chat)
        marker = await _marker(chat)
        url = path.format(
            **{**values, "outer": f"s2~{values[outer_field]}"}
        )
        before = state_snapshot(chat)

        for label, kind, code in MARKER_REFUSALS:
            response = await _response(
                chat,
                _marker_value(kind, marker),
                "delete",
                url,
                origin=ORIGIN,
            )
            assert_error(response, code, applied=CONTINUITY_TOKEN)
            assert state_snapshot(chat) == before, (name, label)


# --- Shopping-item DELETE path/guard precedence (continuity vs legacy/string-v1) -------


async def test_continuity_item_delete_parses_path_before_guard_while_legacy_and_string_v1_keep_their_order(
    tmp_path,
):
    async with chat_app(
        tmp_path, ScriptedBackend(REPLY), continuity=key(), recipe_reader=True
    ) as chat:
        values = await _targets(chat)
        marker = await _marker(chat)
        list_id, item_id = values["list"], values["item"]
        before = state_snapshot(chat)
        exact_headers = {
            FORMAT: EXACT_TOKEN,
            "X-Expected-User": str(chat.user_id),
            "Origin": ORIGIN,
        }

        # Continuity: path parsing precedes the strict path guard. A malformed plain
        # item UUID is 404 item-not-found even when the outer s2~ guard is missing or
        # wrong; a missing/wrong guard with a valid item is 400 identity_guard_required.
        for outer in (list_id, f"s1~{list_id}"):
            malformed_item = await _response(
                chat,
                marker,
                "delete",
                f"/api/shopping-lists/{outer}/items/not-a-uuid",
                origin=ORIGIN,
            )
            assert malformed_item.status_code == 404, malformed_item.text
            assert error_of(malformed_item)["detail"] == "shopping_list_item_not_found"
            assert_confirmed_continuity(malformed_item)
            assert state_snapshot(chat) == before

            guard_refusal = await _response(
                chat,
                marker,
                "delete",
                f"/api/shopping-lists/{outer}/items/{item_id}",
                origin=ORIGIN,
            )
            assert_error(
                guard_refusal, "identity_guard_required", applied=CONTINUITY_TOKEN
            )
            assert state_snapshot(chat) == before

        # Correctly prefixed outer list: malformed list UUID or item UUID keeps the
        # existing route not-found codes, before mutation.
        malformed_list = await _response(
            chat,
            marker,
            "delete",
            "/api/shopping-lists/s2~not-a-uuid/items/not-a-uuid",
            origin=ORIGIN,
        )
        assert malformed_list.status_code == 404
        assert error_of(malformed_list)["detail"] == "shopping_list_not_found"
        assert_confirmed_continuity(malformed_list)
        assert state_snapshot(chat) == before

        malformed_item = await _response(
            chat,
            marker,
            "delete",
            f"/api/shopping-lists/s2~{list_id}/items/not-a-uuid",
            origin=ORIGIN,
        )
        assert malformed_item.status_code == 404
        assert error_of(malformed_item)["detail"] == "shopping_list_item_not_found"
        assert_confirmed_continuity(malformed_item)
        assert state_snapshot(chat) == before

        # Legacy and string-v1 preserve their accepted order: legacy validates the
        # list path then item; string-v1 checks the outer s1~ guard before the item.
        legacy_bad_item = await chat.client.delete(
            f"/api/shopping-lists/{list_id}/items/not-a-uuid",
            headers=post_headers(),
        )
        assert legacy_bad_item.status_code == 404
        assert error_of(legacy_bad_item)["detail"] == "shopping_list_item_not_found"
        assert APPLIED not in legacy_bad_item.headers
        assert state_snapshot(chat) == before

        legacy_s2_list = await chat.client.delete(
            f"/api/shopping-lists/s2~{list_id}/items/{item_id}",
            headers=post_headers(),
        )
        assert legacy_s2_list.status_code == 404
        assert error_of(legacy_s2_list)["detail"] == "shopping_list_not_found"
        assert APPLIED not in legacy_s2_list.headers
        assert state_snapshot(chat) == before

        string_v1_unguarded_bad_item = await chat.client.delete(
            f"/api/shopping-lists/{list_id}/items/not-a-uuid",
            headers=exact_headers,
        )
        assert string_v1_unguarded_bad_item.status_code == 400
        assert error_of(string_v1_unguarded_bad_item)["detail"] == "identity_guard_required"
        assert string_v1_unguarded_bad_item.headers.get(APPLIED) == EXACT_TOKEN
        assert state_snapshot(chat) == before

        string_v1_guarded_bad_item = await chat.client.delete(
            f"/api/shopping-lists/s1~{list_id}/items/not-a-uuid",
            headers=exact_headers,
        )
        assert string_v1_guarded_bad_item.status_code == 404
        assert error_of(string_v1_guarded_bad_item)["detail"] == "shopping_list_item_not_found"
        assert string_v1_guarded_bad_item.headers.get(APPLIED) == EXACT_TOKEN
        assert state_snapshot(chat) == before

        # Positive control: the correctly guarded continuity DELETE removes exactly the
        # item and leaves its list.
        accepted = await _response(
            chat,
            marker,
            "delete",
            f"/api/shopping-lists/s2~{list_id}/items/{item_id}",
            origin=ORIGIN,
        )
        assert accepted.status_code == 204, accepted.text
        assert_confirmed_continuity(accepted)
        assert len(chat.rows(ShoppingList)) == 1
        assert chat.rows(ShoppingListItem, ShoppingListItem.id == UUID(item_id)) == []


# --- profile routes: continuity register, older-profile exception unchanged ------------


async def test_profile_continuity_form_requires_its_guards_and_legacy_string_v1_are_unchanged(
    tmp_path,
):
    async with chat_app(tmp_path, ScriptedBackend(), continuity=key()) as chat:
        marker = await _marker(chat)
        bad_marker = unequal_canonical_marker(marker)
        before = state_snapshot(chat)

        # Early continuity-profile refusals (authentication/Origin before selection)
        # carry Vary: X-HH-Identity-Format, with no applied confirmation. Legacy and
        # string-v1 profile refusals keep their unchanged headers (no Vary).
        anonymous = chat.base.new_client()
        early_auth = await anonymous.get(
            "/api/profile",
            headers={
                FORMAT: CONTINUITY_TOKEN,
                "X-Expected-User": str(chat.user_id),
                "X-HH-Session-Continuity": marker,
            },
        )
        assert early_auth.status_code == 401
        assert error_of(early_auth)["detail"] == "not_authenticated"
        assert APPLIED not in early_auth.headers
        assert "X-HH-Identity-Format" in early_auth.headers.get("vary", "")
        early_origin = await _response(
            chat,
            marker,
            "patch",
            "/api/profile",
            origin="https://evil.example",
            json={"identity_format": CONTINUITY_TOKEN, "display_name": "Иван"},
        )
        assert early_origin.status_code == 403
        assert error_of(early_origin)["detail"] == "forbidden_origin"
        assert APPLIED not in early_origin.headers
        assert "X-HH-Identity-Format" in early_origin.headers.get("vary", "")
        for header in ({FORMAT: EXACT_TOKEN}, {}):
            legacy_origin = await chat.client.patch(
                "/api/profile",
                json={},
                headers={"Origin": "https://evil.example", **header},
            )
            assert legacy_origin.status_code == 403
            assert APPLIED not in legacy_origin.headers
            assert "X-HH-Identity-Format" not in legacy_origin.headers.get("vary", "")

        # Legacy GET and string-v1 GET are unchanged: no applied header, no expected-user
        # or marker requirement even when the old header carries junk.
        legacy_get = await chat.client.get("/api/profile", headers={"X-Expected-User": "garbage"})
        assert legacy_get.status_code == 200 and APPLIED not in legacy_get.headers
        string_v1_get = await chat.client.get(
            "/api/profile",
            headers={
                FORMAT: EXACT_TOKEN,
                "X-Expected-User": "garbage",
                "X-HH-Session-Continuity": "garbage",
            },
        )
        assert string_v1_get.status_code == 200 and APPLIED not in string_v1_get.headers

        # Malformed and unsupported identity headers on profile are negotiation
        # refusals, unconfirmed, with Vary on the continuity-register route.
        malformed = await chat.client.get(
            "/api/profile", headers={FORMAT: "bad token"}
        )
        assert_error(malformed, "invalid_identity_format")
        unsupported = await chat.client.get(
            "/api/profile", headers={FORMAT: "string-v2"}
        )
        assert_error(unsupported, "unsupported_identity_format")

        # Continuity GET requires expected-user and the matching marker.
        missing_expected = await chat.client.get(
            "/api/profile", headers={FORMAT: CONTINUITY_TOKEN, "X-HH-Session-Continuity": marker}
        )
        assert_error(missing_expected, "invalid_request", applied=CONTINUITY_TOKEN)
        mismatch = await _response(chat, bad_marker, "get", "/api/profile")
        assert_error(mismatch, "session_continuity_mismatch", applied=CONTINUITY_TOKEN)
        ok_get = await _response(chat, marker, "get", "/api/profile")
        assert ok_get.status_code == 200
        assert_confirmed_continuity(ok_get)

        # Legacy PATCH with the continuity guard is refused as an unknown root member
        # (the older profile-route exception), before any change and unconfirmed.
        legacy_patch = await chat.client.patch(
            "/api/profile",
            json={"identity_format": CONTINUITY_TOKEN, "display_name": "Иван"},
            headers={"Origin": ORIGIN},
        )
        assert legacy_patch.status_code == 400
        assert error_of(legacy_patch)["detail"] == "invalid_request"
        assert APPLIED not in legacy_patch.headers
        assert state_snapshot(chat) == before

        # Continuity PATCH requires the root guard; wrong marker refuses before the body
        # (the body is never parsed or applied) and changes nothing.
        missing_guard = await _response(
            chat, marker, "patch", "/api/profile", origin=ORIGIN, json={"display_name": "Иван"}
        )
        assert_error(missing_guard, "identity_guard_required", applied=CONTINUITY_TOKEN)
        wrong_guard = await _response(
            chat,
            marker,
            "patch",
            "/api/profile",
            origin=ORIGIN,
            json={"identity_format": EXACT_TOKEN, "display_name": "Иван"},
        )
        assert_error(wrong_guard, "identity_guard_required", applied=CONTINUITY_TOKEN)
        mismatch_patch = await _response(
            chat,
            bad_marker,
            "patch",
            "/api/profile",
            origin=ORIGIN,
            json={"identity_format": CONTINUITY_TOKEN, "display_name": "Иван"},
        )
        assert_error(mismatch_patch, "session_continuity_mismatch", applied=CONTINUITY_TOKEN)
        assert state_snapshot(chat) == before

        # A valid continuity PATCH removes the guard before _changes and persists.
        accepted = await _response(
            chat,
            marker,
            "patch",
            "/api/profile",
            origin=ORIGIN,
            json={"identity_format": CONTINUITY_TOKEN, "display_name": "  Иван  "},
        )
        assert accepted.status_code == 200, accepted.text
        assert accepted.json()["display_name"] == "Иван"
        assert_confirmed_continuity(accepted)
        assert "identity_format" not in accepted.text

        # A string-v1 header on PATCH is still the unchanged legacy profile route: the
        # continuity guard value is an unknown member, refused before any change.
        string_v1_patch = await chat.client.patch(
            "/api/profile",
            json={"identity_format": CONTINUITY_TOKEN, "display_name": "Другой"},
            headers={FORMAT: EXACT_TOKEN, "Origin": ORIGIN},
        )
        assert string_v1_patch.status_code == 400
        assert error_of(string_v1_patch)["detail"] == "invalid_request"
        assert APPLIED not in string_v1_patch.headers
        assert state_snapshot(chat)["profile"][0] == "Иван"
