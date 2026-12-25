"""The page's logic against the real application, over real HTTP.

The application runs for real, on a loopback port (uvicorn in a thread of this process), on a
real migrated SQLite file, with a fake assistant and nothing else faked: no ASGI shortcut, no
scripted answers. Node.js runs the very script the page loads (chat-logic.js) against it, with a
small fetch wrapper for the browser's part (the session cookie, the Origin a browser puts on a
POST, Sec-Fetch-Site) and, where a journey says so, a lost request or a lost answer.

What this adds to tests/test_web_ui_logic.py, which scripts the server: the real answers (their
shapes, statuses, Retry-After, keys and correlation ids) are what the script is made to understand,
and a message that is sent twice because the network lost something is answered, stored and given
to the assistant once. After each journey the database and the assistant's calls are counted here.

Needs Node.js; skipped without it. It is NOT a browser: nothing here draws a page.
"""

import asyncio
import json
import shutil
import socket
import subprocess
import threading
import time
from collections import Counter
from datetime import timedelta
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
import sqlalchemy as sa
import uvicorn
from sqlalchemy.exc import SQLAlchemyError

from house_helper.core.backend import BackendConnectionError, BackendReply
from house_helper.core.recipes import Ingredient, Recipe, render_recipe
from house_helper.persistence import authn
from house_helper.persistence.base import utcnow
from house_helper.persistence.database import create_session_factory
from house_helper.persistence.models import Conversation, Message
from house_helper.persistence.models import Session as LoginSession
from house_helper.web import ui
from house_helper.web.app import create_app
from house_helper.web.settings import WebSettings
from tests import backend_support
from tests.auth_support import auth_settings, seed_user
from tests.continuity_support import key as continuity_key

NODE = shutil.which("node")
JOURNEYS = Path(__file__).parent / "js" / "integration_journeys.js"

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")


class LiveBackend:
    """The assistant of the live server: instant, except for a message that starts with "slow"
    (most of a second), and a message that starts with "break once" (fails the first time) or
    "break always" (fails every time). Everything it was asked is kept, to be counted."""

    def __init__(self) -> None:
        self.asked: list[str] = []
        self._failed_once: set[str] = set()
        self._lock = threading.Lock()

    async def complete(self, messages, *, conversation, context_len):
        text = messages[-1]["content"]
        with self._lock:
            self.asked.append(text)
            first_time = text not in self._failed_once
            if text.startswith("break once"):
                self._failed_once.add(text)
        if text.startswith("slow"):
            await asyncio.sleep(0.8)
        if text.startswith("break always") or (text.startswith("break once") and first_time):
            raise BackendConnectionError("the assistant is down")
        if text.startswith("борщ"):
            recipe = Recipe(
                index=0,
                title="Борщ",
                servings="4 порции",
                ingredients=(Ingredient("свёкла", "2 шт."), Ingredient("мясо", "500 г")),
                steps=("Сварите бульон.",),
            )
            return BackendReply(text=render_recipe(recipe), recipes=(recipe,))
        return BackendReply(text="Ответ на: " + text)


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class LiveServer:
    def __init__(self, directory: Path, database, *, continuity=None) -> None:
        self.port = _free_port()
        self.origin = f"http://127.0.0.1:{self.port}"
        # R2-02: the server and this harness share the selected backend's database, and the
        # application is configured with the restricted application login's URL - never the
        # bootstrap, provisioning or purge credential. The dialect and the database identity
        # are asserted, not taken from the configured URL.
        self.handle = database
        self.url = database.url_text
        self.engine = database.app_engine()
        backend_support.verify_database(self.engine, database)
        self.factory = create_session_factory(self.engine)
        self.backend = LiveBackend()
        self.lost_acknowledgements: set[str] = set()
        app = create_app(
            WebSettings(
                database_url=self.url,
                auth=auth_settings(self.origin),
                session_continuity=continuity,
            ),
            chat_backend=self.backend,
        )
        self.app = app
        config = uvicorn.Config(
            app, host="127.0.0.1", port=self.port, log_level="warning", access_log=False, lifespan="on"
        )
        self.server = uvicorn.Server(config)
        self.thread = threading.Thread(target=self.server.run, daemon=True)
        self.users: dict[str, object] = {}

    def start(self) -> None:
        self.thread.start()
        deadline = time.monotonic() + 20
        while not self.server.started:
            assert self.thread.is_alive() and time.monotonic() < deadline, "the server did not start"
            time.sleep(0.05)
        self._lose_acknowledgements()

    def _lose_acknowledgements(self) -> None:
        """A fault of the live server, in the real route: for a message that starts with "ack lost",
        the turn is run and COMPLETED (stored, by the real runner), and then, the first time that key
        is seen, the route fails the way a lost commit acknowledgement does (a SQLAlchemyError, which
        ChatRoute answers 503 "service_unavailable" with a correlation id). The same key again is
        answered by the runner's own replay (200)."""
        runner = self.app.state.chat
        submit = runner.submit

        async def submit_then_lose_the_acknowledgement(**kwargs):
            result = await submit(**kwargs)
            key = kwargs["idempotency_key"]
            if kwargs["text"].startswith("ack lost") and key not in self.lost_acknowledgements:
                self.lost_acknowledgements.add(key)
                raise SQLAlchemyError("the acknowledgement of the commit was lost")
            return result

        runner.submit = submit_then_lose_the_acknowledgement

    def stop(self) -> None:
        self.server.should_exit = True
        self.thread.join(20)
        self.engine.dispose()

    def sign_in_new_user(self, name: str) -> str:
        """A person of their own, signed in: the Cookie header their browser would send."""
        subject = f"{9_000_000_000_000_000_000 + len(self.users)}"  # a distinct 19-digit "sub" per person
        user_id = seed_user(self.factory, subject=subject, display_name=name)
        with self.factory() as session, session.begin():
            issued = authn.complete_login(
                session, "telegram", subject, now=utcnow(), lifetime=timedelta(hours=1)
            )
        self.users[name] = user_id
        return f"hh_session={issued.token}"

    def revocations(self, name: str) -> list:
        """When each session of this person was revoked (None: still open), read from the database."""
        with self.factory() as session:
            return list(
                session.scalars(
                    sa.select(LoginSession.revoked_at).where(LoginSession.user_id == self.users[name])
                )
            )

    def counts(self, name: str) -> tuple[int, int]:
        """(user messages, assistant messages) stored for this person."""
        with self.factory() as session:
            rows = session.execute(
                sa.select(Message.role, sa.func.count())
                .join(Conversation, Conversation.id == Message.conversation_id)
                .where(Conversation.user_id == self.users[name])
                .group_by(Message.role)
            ).all()
        by_role = dict(rows)
        return by_role.get("user", 0), by_role.get("assistant", 0)


@pytest.fixture(scope="module")
def live(tmp_path_factory, database_backend):
    directory = tmp_path_factory.mktemp("live")
    database = backend_support.untrack(
        database_backend.new_database(schema="migrations", tmp_path=directory)
    )
    server = LiveServer(directory, database)
    server.start()
    try:
        yield server
    finally:
        server.stop()  # the server first, then the database it used
        database.close()


@pytest.fixture(scope="module")
def live_continuity(tmp_path_factory, database_backend):
    """The real application over real HTTP with independent session-continuity key material."""
    directory = tmp_path_factory.mktemp("live_continuity")
    database = backend_support.untrack(
        database_backend.new_database(schema="migrations", tmp_path=directory)
    )
    server = LiveServer(directory, database, continuity=continuity_key())
    server.start()
    try:
        yield server
    finally:
        server.stop()
        database.close()


def _names() -> list[str]:
    if NODE is None:
        return []
    completed = subprocess.run(
        [NODE, str(JOURNEYS), "--list"], capture_output=True, text=True, encoding="utf-8", timeout=60
    )
    assert completed.returncode == 0, completed.stderr
    return json.loads(completed.stdout)["names"]


NAMES = _names()

# What the assistant must have been asked, and what must be stored, when a journey is over: a
# message that the network made the page send twice is asked once and stored once.
EXPECTED = {
    "first_conversation": (Counter({"Как варить борщ?": 1}), (1, 1)),
    "profile_survives_a_reload_and_its_text_size_is_the_servers": (Counter(), (0, 0)),
    "reload_restores_the_history_and_the_list": (Counter({"Первый вопрос": 1, "Второй вопрос": 1}), (2, 2)),
    "paging_through_a_long_history": (Counter({f"вопрос {i}": 1 for i in range(1, 31)}), (30, 30)),
    "a_lost_answer_is_seen_in_the_history_and_confirmed_by_the_same_key_without_a_second_run": (
        Counter({"потерянный ответ": 1}), (1, 1)
    ),
    "a_lost_request_is_retried_with_the_same_key_and_runs_once": (Counter({"потерянный запрос": 1}), (1, 1)),
    "a_replay_after_an_unseen_completion_is_one_answer_not_two": (Counter({"нет связи после ответа": 1}), (1, 1)),
    "a_busy_conversation_waits_and_then_sends_the_same_key": (
        Counter({"начало": 1, "slow первый": 1, "второй вопрос": 1}), (3, 3)
    ),
    "a_provider_failure_is_known_only_through_the_history_and_the_same_key_tries_again": (
        Counter({"break once пожалуйста": 2}), (1, 1)
    ),
    "a_503_after_a_committed_completion_is_one_turn_whatever_is_tried": (Counter({"ack lost вопрос": 1}), (1, 1)),
    "a_message_passed_over_can_only_be_sent_again_as_a_new_one": (
        Counter({"break always первый": 2, "дальше без сбоя": 1}), (3, 1)
    ),
    "the_limit_is_in_code_points_end_to_end": (Counter({"😀" * 2000: 1}), (1, 1)),
    "the_session_ending_is_noticed_and_the_unsent_message_is_kept_for_next_time": (Counter({"пока вхожу": 1}), (1, 1)),
    "a_lost_answer_to_sign_out_cannot_end_the_session_of_whoever_signed_in_since": (Counter({"секрет Анны": 1}), (1, 1)),
    "a_sign_out_whose_answer_was_lost_is_repeated_by_the_same_person_and_closes_nothing_twice": (
        Counter({"пока выхожу": 1}), (1, 1)
    ),
    "a_sign_out_whose_request_was_lost_is_repeated_and_ends_the_session": (Counter({"пока не вышла": 1}), (1, 1)),
    "a_long_first_message_is_named_the_same_by_the_page_and_by_the_server": (
        Counter({"Подскажите,   пожалуйста,\nкак приготовить домашнюю лапшу 🍜 для куриного супа без яиц и без муки высшего сорта": 1}),
        (1, 1),
    ),
    "favorites_are_kept_reopened_after_a_reload_and_removed": (Counter({"Как варить борщ?": 1}), (1, 1)),
    "favorites_belong_to_the_person_who_kept_them": (Counter({"секрет рецепт Анны": 1}), (1, 1)),
    "deleting_a_conversation_keeps_its_favorite_and_returns_to_a_new_draft": (
        Counter({"Удалить это?": 1}), (0, 0)
    ),
    "a_shopping_list_is_saved_from_a_recipe_and_kept_across_devices": (
        Counter({"борщ для списка": 1}), (1, 1)
    ),
}

# The database after a journey, for the ones about signing out: whose session is revoked and whose is not.
SECOND = " (second)"  # the name of the other person a journey is given, signed in as well


def _after_cross_principal_retry(live, name):
    assert all(when is not None for when in live.revocations(name)), "her session was ended by her own sign-out"
    assert live.revocations(name + SECOND) == [None], "his session was not touched by her repeat"


def _after_same_person_repeat(live, name):
    assert len(live.revocations(name)) == 1 and live.revocations(name)[0] is not None
    assert live.revocations(name + SECOND) == [None]


AFTER = {
    "a_lost_answer_to_sign_out_cannot_end_the_session_of_whoever_signed_in_since": _after_cross_principal_retry,
    "a_sign_out_whose_answer_was_lost_is_repeated_by_the_same_person_and_closes_nothing_twice": _after_same_person_repeat,
    "a_sign_out_whose_request_was_lost_is_repeated_and_ends_the_session": _after_same_person_repeat,
}


def test_every_journey_has_its_expectations():
    assert len(NAMES) >= 15
    assert set(NAMES) == set(EXPECTED)
    assert set(AFTER) <= set(EXPECTED)


@pytest.mark.parametrize("name", NAMES)
def test_journey(live, name):
    cookie = live.sign_in_new_user(name)
    other = live.sign_in_new_user(name + SECOND)  # (a second person, for the journeys that have one sign in too)
    asked_before = len(live.backend.asked)

    completed = subprocess.run(
        [NODE, str(JOURNEYS), name, live.origin, cookie, other],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )

    assert completed.returncode == 0, completed.stderr
    result = json.loads(completed.stdout.strip().splitlines()[-1])
    assert result["ok"], result.get("error")
    asked, stored = EXPECTED[name]
    assert Counter(live.backend.asked[asked_before:]) == asked
    assert live.counts(name) == stored
    if name in AFTER:
        AFTER[name](live, name)
    else:
        assert live.revocations(name + SECOND) == [None]  # nothing a journey does to one person touches the other's session


# --- the real server, over a real socket: what a browser would be sent -----------------------------------


def _get(live, path: str, headers=None):
    request = Request(live.origin + path, headers=headers or {})
    with urlopen(request, timeout=20) as response:  # a loopback address: the network guard lets it pass
        return response.status, {k.lower(): v for k, v in response.headers.items()}, response.read()


def test_the_shell_and_the_static_files_over_real_http(live):
    status, headers, body = _get(live, "/")
    assert status == 200 and headers["content-type"] == "text/html; charset=utf-8"
    assert "script-src 'self'" in headers["content-security-policy"]
    assert b'data-telegram="1"' in body and b'data-email="0"' in body

    for name, media in (("app.js", "text/javascript; charset=utf-8"), ("chat-logic.js", "text/javascript; charset=utf-8"), ("app.css", "text/css; charset=utf-8")):
        status, headers, content = _get(live, f"/static/{name}")
        assert status == 200 and headers["content-type"] == media and headers["x-content-type-options"] == "nosniff"
        assert content == (Path(__file__).parent.parent / "house_helper" / "web" / "static" / name).read_bytes()
        assert not any(h.startswith("access-control-") for h in headers)


def test_a_browser_style_post_from_this_origin_works_and_one_from_another_is_refused(live):
    cookie = live.sign_in_new_user("origin check")

    def post(origin):
        request = Request(
            live.origin + "/api/conversations",
            data=b"{}",
            method="POST",
            headers={"Content-Type": "application/json", "Cookie": cookie, "Origin": origin},
        )
        for _ in range(5):
            try:
                with urlopen(request, timeout=20) as response:
                    return response.status
            except HTTPError as error:  # urllib raises for 4xx
                return error.code
            except ConnectionResetError:
                # The answer to a refused request is sent before its body is read; on some systems
                # the reset of the connection then overtakes it. The status is still what is asserted.
                continue
        raise AssertionError("the server never answered")

    assert post(live.origin) == 201
    assert post("https://evil.example.test") == 403
    assert post("null") == 403  # an Origin of "null" is refused, which is why the page never changes the fetch mode


# --- PP-01-A2-3 WP-2: paired assets and continuity client over real HTTP --------------------

def test_the_shell_carries_the_paired_generation_and_the_new_assets_over_real_http(live):
    generation = ui.asset_generation()
    status, headers, body = _get(live, "/")
    assert status == 200
    html = body.decode("utf-8")
    assert f'data-asset-generation="{generation}"' in html
    for name in ("identity.js", "storage.js", "chat-logic.js", "app.js"):
        tag = f'<script src="/static/{name}?v={generation}"></script>'
        assert tag in html, name
    assert html.index("/static/identity.js") < html.index("/static/storage.js") < html.index("/static/chat-logic.js") < html.index("/static/app.js")
    for name in ("identity.js", "storage.js"):
        status, headers, content = _get(live, f"/static/{name}")
        assert status == 200 and headers["content-type"] == "text/javascript; charset=utf-8"
        assert content == (Path(__file__).parent.parent / "house_helper" / "web" / "static" / name).read_bytes()


_CONFORMANCE_SCRIPT = r"""
const assert = require("node:assert/strict");
const fs = require("node:fs");
const payload = JSON.parse(fs.readFileSync(0, "utf8"));
const Identity = require(payload.identityPath);
const TOKEN = "string-v1-continuity";
const { base, cookie, userId, marker } = payload;

function headersFor(method, key, hasBody) {
  const headers = {
    Accept: "application/json",
    Cookie: cookie,
    "X-HH-Identity-Format": TOKEN,
    "X-Expected-User": userId,
    "X-HH-Session-Continuity": marker,
  };
  if (method !== "GET") {
    headers.Origin = base;
  }
  if (key) {
    headers["Idempotency-Key"] = key;
  }
  if (hasBody) {
    headers["Content-Type"] = "application/json";
  }
  return headers;
}

async function call(method, path, body, key, extraHeaders) {
  const hasBody = body !== undefined && body !== null;
  const headers = Object.assign(headersFor(method, key, hasBody), extraHeaders || {});
  const init = { method, headers, redirect: "error" };
  if (hasBody) {
    init.body = JSON.stringify(Object.assign({ identity_format: TOKEN }, body));
  }
  const response = await fetch(base + path, init);
  const text = await response.text();
  let json = null;
  try {
    json = text === "" ? null : JSON.parse(text);
  } catch (ignored) {
    json = null;
  }
  return {
    status: response.status,
    headers: { get: (name) => response.headers.get(name) },
    json,
  };
}

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

(async () => {
  // Capability read in the continuity form: applied confirmation and exact DTO.
  const capability = await call("GET", "/api/conversations?limit=1");
  assert.equal(capability.status, 200);
  assert.equal(capability.headers.get("X-HH-Identity-Format-Applied"), TOKEN);
  assert.ok(Identity.decodeConversationList(capability.json));

  // Conversation create and turn submission with the JSON root guard.
  const made = await call("POST", "/api/conversations", {});
  assert.equal(made.status, 201, JSON.stringify(made.json));
  assert.equal(made.headers.get("X-HH-Identity-Format-Applied"), TOKEN);
  const conversation = Identity.decodeConversation(made.json);
  assert.ok(conversation);
  const cid = conversation.id;
  const turn = await call("POST", `/api/conversations/${cid}/messages`, { text: "борщ" }, "web-conf-1");
  assert.equal(turn.status, 201, JSON.stringify(turn.json));
  const decodedTurn = Identity.decodeTurnResponse(turn.status, turn.json, turn.headers, cid);
  assert.ok(decodedTurn, JSON.stringify(turn.json));
  const assistantId = decodedTurn.assistant.id;
  assert.equal(typeof assistantId, "string");

  // Recipe Read: the canonical six fields; default omits measure members; opt-in shapes;
  // the measures/source_glass_ml refusal distinction.
  const recipePath = `/api/conversations/${cid}/messages/${assistantId}/recipes/0`;
  const recipe = await call("GET", recipePath);
  assert.equal(recipe.status, 200, JSON.stringify(recipe.json));
  assert.ok(Identity.decodeRecipeRead(recipe.json, cid, assistantId, 0, false));
  assert.equal(Object.prototype.hasOwnProperty.call(recipe.json, "measures"), false);
  assert.equal(Object.prototype.hasOwnProperty.call(recipe.json, "measures_status"), false);
  const recipeWithMeasures = clone(recipe.json);
  recipeWithMeasures.measures = null;
  assert.equal(Identity.decodeRecipeRead(recipeWithMeasures, cid, assistantId, 0, false), null);
  const recipeBadId = clone(recipe.json);
  recipeBadId.message_id = "0" + recipe.json.message_id;
  assert.equal(Identity.decodeRecipeRead(recipeBadId, cid, assistantId, 0, false), null);
  const recipeStringPosition = clone(recipe.json);
  recipeStringPosition.position = "0";
  assert.equal(Identity.decodeRecipeRead(recipeStringPosition, cid, assistantId, 0, false), null);
  const recipeExtra = clone(recipe.json);
  recipeExtra.extra = 1;
  assert.equal(Identity.decodeRecipeRead(recipeExtra, cid, assistantId, 0, false), null);

  const badMeasure = await call("GET", `${recipePath}?measures=1&source_glass_ml=abc`);
  assert.equal(badMeasure.status, 400);
  assert.equal(badMeasure.json.detail, "invalid_measure");
  const repeatedMeasure = await call("GET", `${recipePath}?measures=1&measures=2`);
  assert.equal(repeatedMeasure.status, 400);
  assert.equal(repeatedMeasure.json.detail, "invalid_query");
  const repeatedGlass = await call("GET", `${recipePath}?measures=1&source_glass_ml=500&source_glass_ml=600`);
  assert.equal(repeatedGlass.status, 400);
  assert.equal(repeatedGlass.json.detail, "invalid_measure");
  // Without the opt-in source_glass_ml is not interpreted at all.
  const ignoredGlass = await call("GET", `${recipePath}?source_glass_ml=abc`);
  assert.equal(ignoredGlass.status, 200);
  assert.ok(Identity.decodeRecipeRead(ignoredGlass.json, cid, assistantId, 0, false));
  // With a valid opt-in the response carries measures and measures_status.
  const optIn = await call("GET", `${recipePath}?measures=1`);
  assert.equal(optIn.status, 200, JSON.stringify(optIn.json));
  assert.ok(Identity.decodeRecipeRead(optIn.json, cid, assistantId, 0, true));
  const brokenOptIn = clone(optIn.json);
  brokenOptIn.measures_status = "available";
  brokenOptIn.measures = null;
  assert.equal(Identity.decodeRecipeRead(brokenOptIn, cid, assistantId, 0, true), null);

  // Favorites: write-F/read-M identity, created pairing, exact detail.
  const kept = await call("POST", "/api/favorites", {
    conversation_id: cid,
    message_id: assistantId,
    recipe_index: 0,
  });
  assert.equal(kept.status, 201, JSON.stringify(kept.json));
  const favorite = Identity.decodeFavorite(kept.json);
  assert.ok(favorite);
  assert.equal(favorite.messageId, assistantId);
  assert.equal(typeof kept.json.message_id, "string");
  assert.equal(kept.json.created, true);
  const numericMessage = clone(kept.json);
  numericMessage.message_id = Number(kept.json.message_id);
  assert.equal(Identity.decodeFavorite(numericMessage), null);
  const favorites = await call("GET", "/api/favorites");
  assert.equal(favorites.status, 200);
  assert.ok(Identity.decodeFavoriteList(favorites.json));
  const favoriteDetail = await call("GET", `/api/favorites/${favorite.id}`);
  assert.equal(favoriteDetail.status, 200);
  assert.ok(Identity.decodeFavoriteDetail(favoriteDetail.json, favorite.id));
  const favoriteDetailExtra = clone(favoriteDetail.json);
  favoriteDetailExtra.unknown = true;
  assert.equal(Identity.decodeFavoriteDetail(favoriteDetailExtra, favorite.id), null);

  // Shopping: create (201 created:true) and replay (200 created:false with
  // Idempotent-Replayed: true), detail, summary, status, item create/edit envelopes.
  const creationBody = {
    source: "message",
    conversation_id: cid,
    message_id: assistantId,
    recipe_index: 0,
    item_states: [{ position: 0, state: "at_home" }],
  };
  const created = await call("POST", "/api/shopping-lists", creationBody, "shop-conf-1");
  assert.equal(created.status, 201, JSON.stringify(created.json));
  const createdDetail = Identity.decodeShoppingDetail(created.json, true);
  assert.ok(createdDetail);
  assert.equal(created.json.created, true);
  assert.equal(createdDetail.source.kind, "message");
  assert.equal(createdDetail.source.messageId, assistantId);
  assert.equal(Object.prototype.hasOwnProperty.call(created.json, "counts"), false);
  assert.equal(created.headers.get("Idempotent-Replayed"), null);
  const lid = created.json.id;
  const replay = await call("POST", "/api/shopping-lists", creationBody, "shop-conf-1");
  assert.equal(replay.status, 200, JSON.stringify(replay.json));
  assert.equal(replay.headers.get("Idempotent-Replayed"), "true");
  assert.equal(replay.json.created, false);
  assert.ok(Identity.decodeShoppingDetail(replay.json, true));
  const createdWithCounts = clone(created.json);
  createdWithCounts.counts = { total: 0, unchecked: 0, at_home: 0, purchased: 0 };
  assert.equal(Identity.decodeShoppingDetail(createdWithCounts, true), null);
  const createdNumericSource = clone(created.json);
  createdNumericSource.source.message_id = Number(created.json.source.message_id);
  assert.equal(Identity.decodeShoppingDetail(createdNumericSource, true), null);
  const createdMixedSource = clone(created.json);
  createdMixedSource.source.favorite_id = favorite.id;
  assert.equal(Identity.decodeShoppingDetail(createdMixedSource, true), null);
  const createdMissingCreated = clone(created.json);
  delete createdMissingCreated.created;
  assert.equal(Identity.decodeShoppingDetail(createdMissingCreated, true), null);
  const createdWrongCreated = clone(created.json);
  createdWrongCreated.created = "true";
  assert.equal(Identity.decodeShoppingDetail(createdWrongCreated, true), null);

  const summary = await call("GET", "/api/shopping-lists");
  assert.equal(summary.status, 200);
  assert.ok(Identity.decodeShoppingList(summary.json));
  const badSummary = clone(summary.json);
  badSummary.lists[0].source = { kind: "message" };
  assert.equal(Identity.decodeShoppingList(badSummary), null);

  const detail = await call("GET", `/api/shopping-lists/${lid}`);
  assert.equal(detail.status, 200, JSON.stringify(detail.json));
  assert.ok(Identity.decodeShoppingDetail(detail.json, false));
  assert.equal(Object.prototype.hasOwnProperty.call(detail.json, "created"), false);
  const detailWithCreated = clone(detail.json);
  detailWithCreated.created = false;
  assert.equal(Identity.decodeShoppingDetail(detailWithCreated, false), null);
  const detailNoSource = clone(detail.json);
  delete detailNoSource.source;
  assert.equal(Identity.decodeShoppingDetail(detailNoSource, false), null);

  const added = await call("POST", `/api/shopping-lists/${lid}/items`, { name: "соль", amount: null });
  assert.equal(added.status, 201, JSON.stringify(added.json));
  const item = Identity.decodeShoppingItem(added.json);
  assert.ok(item);
  assert.equal(item.amount, null);
  const iid = item.id;
  const badItem = clone(added.json);
  badItem.position = String(added.json.position);
  assert.equal(Identity.decodeShoppingItem(badItem), null);
  const edited = await call("PATCH", `/api/shopping-lists/${lid}/items/${iid}`, { state: "purchased" });
  assert.equal(edited.status, 200, JSON.stringify(edited.json));
  assert.ok(Identity.decodeShoppingItem(edited.json));
  const badEdited = clone(edited.json);
  badEdited.state = "lost";
  assert.equal(Identity.decodeShoppingItem(badEdited), null);
  const badEditedAmount = clone(edited.json);
  badEditedAmount.amount = 5;
  assert.equal(Identity.decodeShoppingItem(badEditedAmount), null);

  const status = await call("PATCH", `/api/shopping-lists/${lid}`, { status: "completed" });
  assert.equal(status.status, 200, JSON.stringify(status.json));
  const statusDetail = Identity.decodeShoppingDetail(status.json, false);
  assert.ok(statusDetail);
  assert.equal(statusDetail.status, "completed");
  assert.equal(Object.prototype.hasOwnProperty.call(status.json, "counts"), false);
  const statusWithCreated = clone(status.json);
  statusWithCreated.created = false;
  assert.equal(Identity.decodeShoppingDetail(statusWithCreated, false), null);

  process.stdout.write(JSON.stringify({ ok: true, conversation: cid, list: lid }) + "\n");
})().catch((error) => {
  process.stderr.write(String((error && error.stack) || error) + "\n");
  process.exit(1);
});
"""


def _run_inline_node(source: str, payload: dict) -> dict:
    completed = subprocess.run(
        [NODE, "-e", source],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr or completed.stdout
    return json.loads(completed.stdout.strip().splitlines()[-1])


def test_paired_actual_http_server_and_client_exact_decoder_conformance(live_continuity):
    cookie = live_continuity.sign_in_new_user("wp2 conformance")
    user_id = str(live_continuity.users["wp2 conformance"])
    # The marker delivered by the real authenticated /auth/me 200.
    status, headers, body = _get(live_continuity, "/auth/me", headers={"Cookie": cookie})
    assert status == 200
    marker = json.loads(body)["session_continuity"]
    result = _run_inline_node(
        _CONFORMANCE_SCRIPT,
        {
            "base": live_continuity.origin,
            "cookie": cookie,
            "userId": user_id,
            "marker": marker,
            "identityPath": str(Path(__file__).parent.parent / "house_helper" / "web" / "static" / "identity.js"),
        },
    )
    assert result["ok"] is True


_CLIENT_LIVE_SCRIPT = r"""
const assert = require("node:assert/strict");
const fs = require("node:fs");
const payload = JSON.parse(fs.readFileSync(0, "utf8"));
const Logic = require(payload.logicPath);

const data = {};
const storage = {
  get length() {
    return Object.keys(data).length;
  },
  key(index) {
    const keys = Object.keys(data);
    return index >= 0 && index < keys.length ? keys[index] : null;
  },
  getItem(key) {
    return Object.prototype.hasOwnProperty.call(data, key) ? data[key] : null;
  },
  setItem(key, value) {
    data[key] = String(value);
  },
  removeItem(key) {
    delete data[key];
  },
};
const wrappedFetch = async (input, init = {}) => {
  const headers = Object.assign({}, init.headers || {});
  headers.Cookie = payload.cookie;
  const method = (init.method || "GET").toUpperCase();
  if (method !== "GET" && method !== "HEAD") {
    headers.Origin = payload.base;
  }
  return fetch(payload.base + input, Object.assign({}, init, { headers }));
};
const controller = Logic.createController({
  fetch: wrappedFetch,
  storage,
  crypto: require("node:crypto").webcrypto,
  setTimeout: (fn, ms) => setTimeout(fn, ms),
  clearTimeout: (id) => clearTimeout(id),
  now: () => Date.now(),
  AbortController,
  assetGeneration: Logic.ASSET_GENERATION,
  onChange: () => {},
  announce: () => {},
});

(async () => {
  await controller.start();
  await controller.idle();
  let view = controller.getView();
  assert.equal(view.screen, "app", JSON.stringify(view.failure));
  const state = controller.continuityState();
  assert.equal(state.active, true);
  assert.equal(state.gateOpen, true);
  assert.equal(state.marker, payload.marker);
  assert.equal(state.unavailable, false);
  assert.equal(state.confirmedSeq, state.verificationSeq);

  const sent = await controller.send("борщ");
  assert.equal(sent.ok, true, JSON.stringify(sent));
  await controller.idle();
  view = controller.getView();
  const messages = view.thread.items.filter((item) => item.type === "message");
  assert.ok(messages.length >= 2, "the turn response was accepted through the exact decoder");
  assert.ok(messages.every((item) => typeof item.id === "string"), "exact state keeps string ids");
  assert.equal(controller.continuityState().gateOpen, true);
  assert.equal(controller.recoveries().length, 0, "the accepted turn resolved its pending record");
  process.stdout.write(JSON.stringify({ ok: true, ids: messages.map((m) => m.id) }) + "\n");
  process.exit(0);
})().catch((error) => {
  process.stderr.write(String((error && error.stack) || error) + "\n");
  process.exit(1);
});
"""


def test_real_http_continuity_client_boots_and_sends_over_the_continuity_form(live_continuity):
    cookie = live_continuity.sign_in_new_user("wp2 client live")
    status, headers, body = _get(live_continuity, "/auth/me", headers={"Cookie": cookie})
    assert status == 200
    marker = json.loads(body)["session_continuity"]
    result = _run_inline_node(
        _CLIENT_LIVE_SCRIPT,
        {
            "base": live_continuity.origin,
            "cookie": cookie,
            "marker": marker,
            "logicPath": str(Path(__file__).parent.parent / "house_helper" / "web" / "static" / "chat-logic.js"),
        },
    )
    assert result["ok"] is True
    assert all(isinstance(value, str) for value in result["ids"])
