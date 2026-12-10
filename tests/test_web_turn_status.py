"""PP-01-A2-3 WP-1: the exact-only, read-only turn-status endpoint (Contract §3.7, §10).

Real HTTP through the real application and a real migrated SQLite file. The assistant is
a ScriptedBackend; no provider is ever called. The tests pin:

* exact-only negotiation, authentication and ownership (§4.2, §10.1-§10.2);
* selection by authenticated owner + exact conversation + exact key, with the retained
  `user_message_id` joined in the same conversation with role `user` (§10.2);
* the independent strict `TurnRequest.expires_at > now` and `Message.expires_at > now`
  predicates, including turn-expired/user-retained, user-message-expired/turn-retained,
  completed-with-expired-assistant, and completed-with-null-assistant (§10.2, §10.5);
* status-specific presence: `assistant_message_id` null except completed, where it is a
  non-null M string; `error_code` only for failed/cancelled where a public code exists
  (§10.3-§10.4);
* read-only: no lock, claim, lease, write, key consumption or provider call (§10.2).
"""

import re
from contextlib import contextmanager
from datetime import timedelta
from uuid import UUID

import pytest
import sqlalchemy as sa

from house_helper.core.backend import BackendReply
from house_helper.core.recipes import Ingredient, Recipe, render_recipe
from house_helper.persistence.base import RETENTION
from house_helper.persistence.models import Message, TurnRequest
from tests.auth_support import ORIGIN, START
from tests.chat_support import ScriptedBackend, chat_app, error_of, post_headers

pytestmark = pytest.mark.asyncio

RECIPE = Recipe(
    index=0,
    title="Омлет",
    servings="1 порция",
    ingredients=(Ingredient("яйца", "2 шт"),),
    steps=("Взбейте.",),
)
REPLY = BackendReply(text=render_recipe(RECIPE), recipes=(RECIPE,))
FORMAT = "X-HH-Identity-Format"
APPLIED = "X-HH-Identity-Format-Applied"


M_MAX = 9223372036854775807


def status_headers(user_id, key="k-1", **extra):
    return {
        FORMAT: "string-v1",
        "X-Expected-User": str(user_id),
        "Idempotency-Key": key,
        **extra,
    }


async def completed_turn(chat, key="k-1", text="  Что приготовить?  "):
    conversation = await chat.create()
    sent = await chat.client.post(
        f"/api/conversations/{conversation}/messages",
        json={"identity_format": "string-v1", "text": text},
        headers={**status_headers(chat.user_id, key), "Origin": ORIGIN},
    )
    assert sent.status_code == 201, sent.text
    return conversation, sent.json()


async def read_status(chat, conversation, key="k-1", **extra):
    return await chat.client.get(
        f"/api/conversations/{conversation}/turn-status",
        headers=status_headers(chat.user_id, key, **extra),
    )


def set_turn(chat, key, **values):
    with chat.base.factory() as db, db.begin():
        db.execute(
            sa.update(TurnRequest)
            .where(TurnRequest.idempotency_key == key)
            .values(**values)
        )


def set_message(chat, message_id, **values):
    with chat.base.factory() as db, db.begin():
        db.execute(sa.update(Message).where(Message.id == message_id).values(**values))


@contextmanager
def statements(harness):
    seen: list[str] = []

    def record(connection, cursor, statement, parameters, context, executemany):
        seen.append(statement)

    engine = harness.app.state.database._engine
    sa.event.listen(engine, "before_cursor_execute", record)
    try:
        yield seen
    finally:
        sa.event.remove(engine, "before_cursor_execute", record)


# --- completed --------------------------------------------------------------------------


async def test_completed_returns_the_retained_question_and_answer_id(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, sent = await completed_turn(chat)
        response = await read_status(chat, conversation)

        assert response.status_code == 200, response.text
        assert response.headers.get(APPLIED) == "string-v1"
        body = response.json()
        assert set(body) == {"conversation_id", "status", "user_message", "assistant_message_id"}
        assert body["conversation_id"] == conversation
        assert body["status"] == "completed"
        assert body["user_message"]["id"] == sent["user_message"]["id"]
        assert body["user_message"]["text"] == "Что приготовить?"  # server-normalized
        assert body["assistant_message_id"] == sent["assistant_message"]["id"]
        assert isinstance(body["assistant_message_id"], str)


async def test_no_answer_key_protocol_intent_or_expiry_is_echoed(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, _ = await completed_turn(chat)
        text = (await read_status(chat, conversation)).text
        for forbidden in ("Idempotency-Key", "k-1", "string-v1", "expires_at", "result_available", "protocol", "intent"):
            assert forbidden not in text


# --- status presence --------------------------------------------------------------------


@pytest.mark.parametrize("status", ["pending", "processing", "committing"])
async def test_non_terminal_statuses_have_null_assistant_and_no_error_code(tmp_path, status):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, _ = await completed_turn(chat)
        now = chat.clock()
        values = {
            "status": status,
            "assistant_message_id": None,
            "result_payload": {"text": "x"} if status == "committing" else None,
            "finished_at": None,
            "error_code": None,
            "failure_kind": None,
            "processing_started_at": now,
            "lease_expires_at": now + timedelta(minutes=5),
        }
        if status == "pending":
            values["processing_started_at"] = None
            values["lease_expires_at"] = None
        set_turn(chat, "k-1", **values)

        response = await read_status(chat, conversation)
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["status"] == status
        assert body["assistant_message_id"] is None
        assert "error_code" not in body


async def test_failed_maps_the_internal_refusal_to_a_public_code(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, _ = await completed_turn(chat)
        set_turn(
            chat,
            "k-1",
            status="failed",
            assistant_message_id=None,
            result_payload=None,
            failure_kind="generation",
            error_code="authorization_invalidated",
            finished_at=chat.clock(),
        )
        response = await read_status(chat, conversation)
        assert response.status_code == 200, response.text
        assert response.json()["status"] == "failed"
        assert response.json()["assistant_message_id"] is None
        assert response.json()["error_code"] == "recipe_authorization_expired"


async def test_cancelled_maps_a_refusal_and_omits_a_missing_code(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, _ = await completed_turn(chat)
        set_turn(
            chat, "k-1", status="cancelled", assistant_message_id=None,
            result_payload=None, failure_kind=None, error_code="context_limit",
            finished_at=chat.clock(),
        )
        mapped = await read_status(chat, conversation)
        assert mapped.json()["error_code"] == "recipe_context_limit"

        set_turn(chat, "k-1", error_code=None)
        omitted = await read_status(chat, conversation)
        assert "error_code" not in omitted.json()


async def test_a_completed_turn_with_a_withheld_identity_is_never_reported(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, _ = await completed_turn(chat)
        set_turn(chat, "k-1", assistant_message_id=None)

        response = await read_status(chat, conversation)
        assert response.status_code == 404
        assert error_of(response)["detail"] == "turn_not_found"
        turn = chat.turns(conversation)[0]
        assert turn.status == "completed"  # durable status is not altered


# --- independent retention clocks -------------------------------------------------------


async def test_an_expired_turn_is_unavailable_while_its_messages_are_retained(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, sent = await completed_turn(chat)
        chat.clock.advance(minutes=5)
        set_turn(chat, "k-1", expires_at=chat.clock() - timedelta(seconds=1))

        response = await read_status(chat, conversation)
        assert response.status_code == 404 and error_of(response)["detail"] == "turn_not_found"

        # Read-only completed retrieval survives independently: the answer is still
        # addressable through history while its own message is retained (§10.5).
        answer = int(sent["assistant_message"]["id"])
        successor = str(answer + 1)
        history = await chat.client.get(
            f"/api/conversations/{conversation}/messages",
            params={"before": successor, "limit": 1},
            headers={FORMAT: "string-v1", "X-Expected-User": str(chat.user_id)},
        )
        assert history.status_code == 200
        messages = history.json()["messages"]
        assert len(messages) == 1
        assert messages[0]["id"] == str(answer) and messages[0]["role"] == "assistant"


async def test_an_expired_user_message_makes_the_turn_unavailable(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, sent = await completed_turn(chat)
        chat.clock.advance(minutes=5)
        set_message(
            chat,
            int(sent["user_message"]["id"]),
            expires_at=chat.clock() - timedelta(seconds=1),
        )
        response = await read_status(chat, conversation)
        assert response.status_code == 404 and error_of(response)["detail"] == "turn_not_found"


async def test_an_expired_assistant_message_makes_a_completed_turn_unavailable(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, sent = await completed_turn(chat)
        chat.clock.advance(minutes=5)
        set_message(
            chat,
            int(sent["assistant_message"]["id"]),
            expires_at=chat.clock() - timedelta(seconds=1),
        )
        response = await read_status(chat, conversation)
        assert response.status_code == 404 and error_of(response)["detail"] == "turn_not_found"
        assert chat.turns(conversation)[0].status == "completed"


async def test_a_completed_turn_survives_a_missing_assistant_association(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, _ = await completed_turn(chat)
        set_turn(chat, "k-1", assistant_message_id=None)
        response = await read_status(chat, conversation)
        assert response.status_code == 404 and error_of(response)["detail"] == "turn_not_found"


# --- selection, ownership and isolation -------------------------------------------------


async def test_a_missing_key_is_refused_and_an_unknown_key_is_turn_not_found(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, _ = await completed_turn(chat)
        missing = await chat.client.get(
            f"/api/conversations/{conversation}/turn-status",
            headers={FORMAT: "string-v1", "X-Expected-User": str(chat.user_id)},
        )
        assert missing.status_code == 400 and error_of(missing)["detail"] == "idempotency_key_required"

        unknown = await read_status(chat, conversation, key="other-key")
        assert unknown.status_code == 404 and error_of(unknown)["detail"] == "turn_not_found"


async def test_the_key_is_scoped_to_its_conversation(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY, REPLY)) as chat:
        first, _ = await completed_turn(chat, key="k-a")
        second = await chat.create()
        response = await read_status(chat, second, key="k-a")
        assert response.status_code == 404 and error_of(response)["detail"] == "turn_not_found"


async def test_ownership_failure_keeps_the_neutral_answer(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, _ = await completed_turn(chat)
        other = await chat.second_user()
        other_id = chat.extra_users["7777777777777777777"]

        response = await other.get(
            f"/api/conversations/{conversation}/turn-status",
            headers=status_headers(other_id),
        )
        assert response.status_code == 404
        assert error_of(response)["detail"] == "conversation_not_found"


async def test_an_unauthenticated_status_read_is_401(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY), sign_in_first=False) as chat:
        response = await chat.client.get(
            "/api/conversations/x/turn-status",
            headers={FORMAT: "string-v1", "X-Expected-User": str(chat.user_id or 0), "Idempotency-Key": "k"},
        )
        assert response.status_code == 401


# --- read-only --------------------------------------------------------------------------


async def test_the_status_read_writes_nothing_and_calls_no_provider(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, _ = await completed_turn(chat)
        calls = chat.backend.calls
        turn_before = chat.turns(conversation)[0]
        messages_before = [(m.id, m.content) for m in chat.messages(conversation)]
        updated_before = chat.conversation(conversation).updated_at

        with statements(chat) as seen:
            response = await read_status(chat, conversation)
        assert response.status_code == 200

        # Not one DML statement against any table: the projection is a pure read.
        dml = [
            statement
            for statement in seen
            if re.match(r"\s*(INSERT|UPDATE|DELETE)", statement, re.I)
        ]
        assert dml == []
        assert not any(
            "for update" in statement.lower() or "for share" in statement.lower()
            for statement in seen
        )
        assert chat.backend.calls == calls
        turn_after = chat.turns(conversation)[0]
        assert (turn_after.status, turn_after.attempt_count) == (
            turn_before.status,
            turn_before.attempt_count,
        )
        assert [(m.id, m.content) for m in chat.messages(conversation)] == messages_before
        assert chat.conversation(conversation).updated_at == updated_before


# --- F02: stored identities the frozen M domain does not admit --------------------------


async def test_an_inadmissible_stored_user_identity_is_not_projected(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation = await chat.create()
        moment = chat.clock()
        # The schema bounds a message id only by the BIGINT width (no positive CHECK), so a
        # stored fixture can spell an identity M does not admit. It is unusable evidence.
        with chat.base.factory() as db, db.begin():
            db.add(
                Message(
                    id=-1,
                    conversation_id=UUID(conversation),
                    role="user",
                    content="q",
                    created_at=moment,
                    expires_at=moment + RETENTION,
                )
            )
            db.add(
                TurnRequest(
                    conversation_id=UUID(conversation),
                    idempotency_key="bad-user",
                    request_fingerprint="0" * 64,
                    status="pending",
                    user_message_id=-1,
                    created_at=moment,
                    updated_at=moment,
                    expires_at=moment + RETENTION,
                )
            )

        response = await read_status(chat, conversation, key="bad-user")
        assert response.status_code == 404
        assert error_of(response)["detail"] == "turn_not_found"


async def test_an_inadmissible_stored_assistant_identity_is_turn_not_found(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation = await chat.create()
        moment = chat.clock()
        with chat.base.factory() as db, db.begin():
            user = Message(
                conversation_id=UUID(conversation),
                role="user",
                content="q",
                created_at=moment,
                expires_at=moment + RETENTION,
            )
            db.add(user)
            db.flush()
            db.add(
                Message(
                    id=-2,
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
                    idempotency_key="bad-assistant",
                    request_fingerprint="0" * 64,
                    status="completed",
                    result_payload={"text": "a"},
                    finished_at=moment,
                    user_message_id=user.id,
                    assistant_message_id=-2,
                    created_at=moment,
                    updated_at=moment,
                    expires_at=moment + RETENTION,
                )
            )

        response = await read_status(chat, conversation, key="bad-assistant")
        assert response.status_code == 404
        assert error_of(response)["detail"] == "turn_not_found"
        assert response.headers.get(APPLIED) == "string-v1"  # exact was selected
        # The durable status is preserved, never rewritten by the projection.
        with chat.base.factory() as db:
            turn = db.scalars(
                sa.select(TurnRequest).where(
                    TurnRequest.idempotency_key == "bad-assistant"
                )
            ).one()
            assert turn.status == "completed"


# --- F06: each independent retention clock is strict at the boundary ------------------


@pytest.mark.parametrize("kind", ["turn", "user", "assistant"])
async def test_each_retention_boundary_is_strict_at_equality(tmp_path, kind):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, sent = await completed_turn(chat)
        chat.clock.advance(minutes=5)
        now = chat.clock()
        if kind == "turn":
            set_turn(chat, "k-1", expires_at=now)
        elif kind == "user":
            set_message(chat, int(sent["user_message"]["id"]), expires_at=now)
        else:
            set_message(chat, int(sent["assistant_message"]["id"]), expires_at=now)

        response = await read_status(chat, conversation)
        assert response.status_code == 404, response.text
        assert error_of(response)["detail"] == "turn_not_found"


# --- F06: purge, substitution and the M-maximum answer --------------------------------


async def test_a_purged_turn_leaves_its_validated_answer_addressable(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, sent = await completed_turn(chat)
        with chat.base.factory() as db, db.begin():
            db.execute(
                sa.delete(TurnRequest).where(TurnRequest.idempotency_key == "k-1")
            )

        unavailable = await read_status(chat, conversation)
        assert unavailable.status_code == 404
        assert error_of(unavailable)["detail"] == "turn_not_found"

        answer = int(sent["assistant_message"]["id"])
        history = await chat.client.get(
            f"/api/conversations/{conversation}/messages",
            params={"before": str(answer + 1), "limit": 1},
            headers={FORMAT: "string-v1", "X-Expected-User": str(chat.user_id)},
        )
        assert history.status_code == 200, history.text
        assert [m["id"] for m in history.json()["messages"]] == [str(answer)]
        assert history.json()["messages"][0]["role"] == "assistant"


async def test_an_expired_answer_is_not_recovered_as_another_history_row(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation, sent = await completed_turn(chat)
        chat.clock.advance(minutes=5)
        set_message(
            chat,
            int(sent["assistant_message"]["id"]),
            expires_at=chat.clock() - timedelta(seconds=1),
        )
        answer = int(sent["assistant_message"]["id"])

        history = await chat.client.get(
            f"/api/conversations/{conversation}/messages",
            params={"before": str(answer + 1), "limit": 1},
            headers={FORMAT: "string-v1", "X-Expected-User": str(chat.user_id)},
        )
        assert history.status_code == 200, history.text
        messages = history.json()["messages"]
        # The nearest retained row is the question, not some substituted answer.
        assert [m["id"] for m in messages] == [sent["user_message"]["id"]]
        assert messages[0]["role"] == "user"
        assert all(m["role"] != "assistant" for m in messages)


async def test_a_retained_assistant_at_the_m_maximum_is_reported_and_addressable(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(REPLY)) as chat:
        conversation = await chat.create()
        moment = chat.clock()
        with chat.base.factory() as db, db.begin():
            user = Message(
                conversation_id=UUID(conversation),
                role="user",
                content="the last question",
                created_at=moment,
                expires_at=moment + RETENTION,
            )
            db.add(user)
            db.flush()
            user_id = user.id
            db.add(
                Message(
                    id=M_MAX,
                    conversation_id=UUID(conversation),
                    role="assistant",
                    content="the last answer",
                    created_at=moment,
                    expires_at=moment + RETENTION,
                )
            )
            db.add(
                TurnRequest(
                    conversation_id=UUID(conversation),
                    idempotency_key="m-max",
                    request_fingerprint="0" * 64,
                    status="completed",
                    result_payload={"text": "the last answer"},
                    finished_at=moment,
                    user_message_id=user_id,
                    assistant_message_id=M_MAX,
                    created_at=moment,
                    updated_at=moment,
                    expires_at=moment + RETENTION,
                )
            )

        status = await read_status(chat, conversation, key="m-max")
        assert status.status_code == 200, status.text
        assert status.json()["assistant_message_id"] == "9223372036854775807"
        assert isinstance(status.json()["assistant_message_id"], str)

        headers = {FORMAT: "string-v1", "X-Expected-User": str(chat.user_id)}
        newest = await chat.client.get(
            f"/api/conversations/{conversation}/messages",
            params={"limit": 1},
            headers=headers,
        )
        assert [m["id"] for m in newest.json()["messages"]] == ["9223372036854775807"]

        # The cursor is exclusive: the maximum row itself is not returned below itself.
        below = await chat.client.get(
            f"/api/conversations/{conversation}/messages",
            params={"before": "9223372036854775807", "limit": 1},
            headers=headers,
        )
        assert [m["id"] for m in below.json()["messages"]] == [str(user_id)]
