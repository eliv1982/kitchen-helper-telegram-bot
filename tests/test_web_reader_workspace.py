"""PP-01-A2-3 WP-3 Adaptive Workspace UI: shell, assets, responsive CSS, logic and real HTTP.

Three layers of the Reader UI acceptance evidence:

  * the shell/asset/style contract: the Reader markup and its accessibility attributes,
    the conditional paired reader.js asset, the responsive split/breakpoint rules, and no
    new schema, dependency or third flag;
  * the registered Node scenarios (tests/js/reader_scenarios.js), run through the existing
    runner (run_scenarios.js --only=wp3_): navigation, restoration pointer, contextual
    composer and bound send, consent, freshness, source glass, Reader-disabled degradation
    and captured-target Favorite removal;
  * the Reader's actual HTTP data path on the real application with a real migrated SQLite
    database and the scripted assistant: history recipes, Recipe Read `?measures=1`
    (canonical + measures block, target/source-glass echo, reader_disabled degradation,
    read-only), and the exact-source Favorite/Shopping writes from a stored recipe tuple.

No provider is called and no browser runs here; rendered browser evidence remains a
release/WP-3 acceptance limitation recorded separately.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import sqlalchemy as sa

from house_helper.core.backend import BackendReply
from house_helper.core.recipes import Ingredient, Recipe, render_recipe
from house_helper.persistence.models import FavoriteRecipe, Message, MessageRecipe, ShoppingList, TurnRequest
from house_helper.web import ui
from tests.chat_support import ScriptedBackend, chat_app, error_of, post_headers

ROOT = Path(__file__).parent.parent
STATIC = Path(ui.STATIC_DIR)
JS_DIR = Path(__file__).parent / "js"
NODE = shutil.which("node")

SHELL_READER = ui.render_shell(telegram=True, email=True, recipe_reader=True, structured_recipes=True)
SHELL_READER_PLAIN = ui.render_shell(telegram=True, email=True, recipe_reader=True, structured_recipes=False)
READER_JS = (STATIC / "reader.js").read_text(encoding="utf-8")
CSS = (STATIC / "app.css").read_text(encoding="utf-8")


# --- the shell, the paired asset and no new flag/dependency/schema -----------------------


def test_the_reader_script_is_paired_and_loaded_only_when_the_reader_switch_is_on():
    generation = ui.asset_generation()
    assert ui.ASSETS["reader.js"] == "text/javascript; charset=utf-8"
    assert len(generation) == 32 and re.fullmatch(r"[0-9a-f]{32}", generation)
    assert f'var ASSET_GENERATION = "{generation}";' in READER_JS
    assert f'<script src="/static/reader.js?v={generation}"></script>' in SHELL_READER
    assert "/static/reader.js" not in ui.render_shell(telegram=True, email=True)
    order = [
        SHELL_READER.index(f'<script src="/static/{name}?v={generation}"></script>')
        for name in ("identity.js", "storage.js", "reader.js", "chat-logic.js", "app.js")
    ]
    assert order == sorted(order)
    assert 'data-recipe-reader="1"' in SHELL_READER
    assert 'data-recipe-reader="0"' in ui.render_shell(telegram=True, email=True)
    app = (STATIC / "app.js").read_text(encoding="utf-8")
    assert "Reader.ASSET_GENERATION === Logic.ASSET_GENERATION" in app
    assert "typeof Reader.createState === \"function\"" in app


def test_the_reader_markup_is_hidden_accessible_and_russian_only():
    html = SHELL_READER
    page_ids = set(re.findall(r'\bid="([^"]+)"', html))
    expected = {
        "reader",
        "reader-title",
        "reader-body",
        "reader-status",
        "reader-nav",
        "reader-back",
        "reader-forward",
        "reader-chat-toggle",
        "reader-close",
        "reader-return",
        "composer-context",
        "composer-context-label",
        "composer-context-toggle",
        "composer-consent",
        "composer-consent-text",
        "composer-consent-recipe",
        "composer-consent-question",
        "composer-consent-confirm",
        "composer-consent-cancel",
    }
    assert expected <= page_ids
    # The Reader pane starts closed and is named by its own heading; the composer prompts start hidden.
    reader_pane = re.search(r'<section id="reader".*?</section>', html, re.S).group(0)
    assert "hidden" in reader_pane
    assert 'aria-labelledby="reader-title"' in reader_pane
    assert 'id="reader-title"' in reader_pane and 'tabindex="-1"' in reader_pane
    for control in ("reader-back", "reader-forward", "reader-chat-toggle", "reader-close", "reader-return"):
        tag = re.search(rf'<button id="{control}"[^>]*>', html).group(0)
        assert 'type="button"' in tag, control
    # The conversation's return control starts hidden and carries Russian copy (never ё).
    return_tag = re.search(r'<button id="reader-return"[^>]*>([^<]*)</button>', html)
    assert return_tag is not None and "hidden" in return_tag.group(0)
    assert return_tag.group(1) == "К рецепту"
    for consent_line in ("composer-consent-recipe", "composer-consent-question"):
        assert f'id="{consent_line}"' in html
    assert not re.search(r"[ёЁ]", READER_JS)
    for identifier in ("composer-context", "composer-consent"):
        block = re.search(rf'<div id="{identifier}".*?</div>', html, re.S).group(0)
        assert "hidden" in block
    for confirm in ("composer-consent-confirm", "composer-consent-cancel"):
        tag = re.search(rf'<button id="{confirm}"[^>]*>', html).group(0)
        assert 'type="button"' in tag, confirm
    # No Latin words in the Reader's own new static copy or attributes (the existing names stay).
    reader_words = {
        word
        for word in re.findall(r"[A-Za-z][A-Za-z+]*", re.sub(r"<[^>]+>", " ", reader_pane))
    }
    assert reader_words <= {"Reader"}, reader_words
    assert not re.search(r"[ёЁ]", reader_pane), "Russian copy keeps е, never ё"
    assert not re.search(r"[ёЁ]", READER_JS), "Reader copy keeps е, never ё"
    assert "no-referrer" not in html.lower()
    assert '<section id="reader"' in html and "onload" not in reader_pane.lower()


def test_the_reader_layout_is_measurable_and_responsive_with_explicit_transitions():
    # Wide desktop: recipe-first Reader and secondary collapsible conversation.
    assert ".app.reader-open .workspace" in CSS
    assert "grid-template-columns: 21rem minmax(0, 1fr) minmax(0, 1.5fr);" in CSS
    assert ".app.reader-open.reader-chat-hidden #chat" in CSS
    assert ".reader-body" in CSS and "overflow-y: auto;" in CSS
    assert ".reader-nav-item" in CSS and "min-height: 2.75rem;" in CSS
    assert ".reader-pane" in CSS and "min-width: 0;" in CSS
    # Narrow: full-screen Reader and explicit transitions only (no automatic switch).
    narrow = CSS[CSS.index("@media (max-width: 52rem)") :]
    assert ".app.reader-open .workspace" in narrow
    assert "grid-template-columns: minmax(0, 1fr);" in narrow
    assert ".app.reader-open #reader" in narrow
    assert ".app.reader-open #chat" in narrow
    assert ".app.reader-open.reader-chat-visible #chat" in narrow
    assert ".app.reader-open.reader-chat-visible #reader" in narrow
    assert ".app.reader-open.reader-chat-visible .reader-return" in narrow
    assert ".reader-return" in CSS and "display: none;" in CSS
    # Speech/accessibility primitives stay: visible focus, reduced motion, hidden surfaces excluded.
    assert ":focus-visible" in CSS
    assert "@media (prefers-reduced-motion: reduce)" in CSS
    assert "[hidden]" in CSS and "display: none !important" in CSS
    assert '"(max-width: 52rem)"' in (STATIC / "app.js").read_text(encoding="utf-8")


def test_the_reader_adds_no_schema_migration_flag_dependency_or_third_switch():
    # The new asset is client-only; the existing two independent switches are unchanged.
    assert "reader.js" in ui.ASSETS
    settings = (ROOT / "house_helper" / "web" / "settings.py").read_text(encoding="utf-8")
    assert settings.count("HOUSE_HELPER_RECIPE_READER") >= 1
    # No browser storage other than the continuity-scoped versioned pointer goes through the
    # provided storage; the logic modules never touch globals directly.
    def code_of(name: str) -> str:
        text = (STATIC / name).read_text(encoding="utf-8")
        without_blocks = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
        return re.sub(r"(?m)^\s*//.*$|(?<=[;{}),])\s*//.*$", "", without_blocks)

    for name in ("reader.js", "chat-logic.js", "identity.js", "storage.js"):
        code = code_of(name)
        assert "localStorage" not in code and "indexedDB" not in code, name
    assert "sessionStorage" not in code_of("reader.js")
    assert "sessionStorage" not in code_of("chat-logic.js")
    # No Cooking Mode, timers, wake lock, voice or editing controls in the Reader module.
    for forbidden in ("requestWakeLock", "speechSynthesis", "SpeechRecognition", "setInterval", "beginEdit"):
        assert forbidden not in READER_JS, forbidden


# --- the registered Reader scenarios through the existing runner ----------------------------


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_the_registered_wp3_scenarios_all_pass():
    completed = subprocess.run(
        [NODE, str(JS_DIR / "run_scenarios.js"), "--only=wp3_"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=240,
    )
    assert completed.returncode == 0, completed.stderr or completed.stdout
    payload = json.loads(completed.stdout.strip().splitlines()[-1])
    results = payload["results"]
    assert len(results) >= 17
    failures = {name: value.get("error") for name, value in results.items() if not value["ok"]}
    assert failures == {}
    # The scenario module is registered through the existing entry point, not merely present.
    runner = (JS_DIR / "run_scenarios.js").read_text(encoding="utf-8")
    assert 'require("./reader_scenarios.js")' in runner
    assert (JS_DIR / "reader_scenarios.js").exists()


# --- the real HTTP Reader data path ---------------------------------------------------------

INGREDIENTS = (Ingredient("вода", "1 стакан"), Ingredient("мука", "500 мл"))
STEPS = ("Влейте 500 мл воды.", "Добавьте муку.")
RECIPE = Recipe(index=0, title="Тесто", servings="2 порции", ingredients=INGREDIENTS, steps=STEPS)


def _backend() -> ScriptedBackend:
    reply = BackendReply(text=render_recipe(RECIPE), recipes=(RECIPE,))
    return ScriptedBackend(reply, reply)


@pytest.mark.asyncio
async def test_reader_recipe_read_measures_and_echoes_over_real_http_without_writes(tmp_path):
    async with chat_app(tmp_path, _backend(), recipe_reader=True) as chat:
        conversation = await chat.create()
        sent = await chat.send(conversation, "Что приготовить?", "k-1")
        assert sent.status_code == 201, sent.text
        message = sent.json()["assistant_message"]["id"]
        history = (await chat.history(conversation)).json()
        recipes = [
            recipe
            for item in history["messages"]
            if item["role"] == "assistant"
            for recipe in item.get("recipes", [])
        ]
        assert recipes == [{"position": 0, "title": "Тесто"}]

        # The person's target measure is echoed from the profile on the next read.
        changed = await chat.client.patch(
            "/api/profile", json={"measures": {"glass_ml": 333}}, headers=post_headers()
        )
        assert changed.status_code == 200, changed.text
        before = (len(chat.rows(Message)), len(chat.rows(TurnRequest)), chat.backend.calls)

        default = await chat.client.get(
            f"/api/conversations/{conversation}/messages/{message}/recipes/0"
        )
        assert default.status_code == 200
        canonical = default.json()
        assert set(canonical) == {"message_id", "position", "title", "servings", "ingredients", "steps"}
        assert canonical["title"] == "Тесто"
        assert canonical["ingredients"] == [
            {"name": "вода", "amount": "1 стакан"},
            {"name": "мука", "amount": "500 мл"},
        ]

        measured = await chat.client.get(
            f"/api/conversations/{conversation}/messages/{message}/recipes/0"
            "?measures=1&source_glass_ml=200"
        )
        assert measured.status_code == 200, measured.text
        body = measured.json()
        assert body["title"] == "Тесто" and body["measures_status"] == "available"
        block = body["measures"]
        assert block["schema_version"] == 2
        assert "favorite_version" not in block
        assert block["recipe_identity"] == {
            "conversation_id": conversation,
            "message_id": message,
            "position": 0,
        }
        assert block["target"]["glass_ml"] == 333
        assert block["source_glass_ml"] == 200
        assert block["provenance"]["status"] in ("complete", "incomplete")
        assert block["analysis"]["status"] in ("complete", "incomplete")

        malformed = await chat.client.get(
            f"/api/conversations/{conversation}/messages/{message}/recipes/0?measures=0"
        )
        assert malformed.status_code == 400
        assert error_of(malformed)["detail"] == "invalid_query"

        after = (len(chat.rows(Message)), len(chat.rows(TurnRequest)), chat.backend.calls)
        assert after == before, "the Reader's reads write nothing and call no provider"


@pytest.mark.asyncio
async def test_reader_disabled_read_keeps_canonical_access_and_no_measure_block(tmp_path):
    async with chat_app(tmp_path, _backend(), recipe_reader=False) as chat:
        conversation = await chat.create()
        sent = await chat.send(conversation, "Что приготовить?", "k-1")
        assert sent.status_code == 201, sent.text
        message = sent.json()["assistant_message"]["id"]
        response = await chat.client.get(
            f"/api/conversations/{conversation}/messages/{message}/recipes/0?measures=1"
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["title"] == "Тесто"
        assert body["measures"] is None
        assert body["measures_status"] == "reader_disabled"


@pytest.mark.asyncio
async def test_favorites_and_shopping_accept_the_reader_stored_recipe_tuple(tmp_path):
    async with chat_app(tmp_path, _backend(), recipe_reader=True) as chat:
        conversation = await chat.create()
        sent = await chat.send(conversation, "Что приготовить?", "k-1")
        assert sent.status_code == 201, sent.text
        message = sent.json()["assistant_message"]["id"]
        stored = chat.rows(MessageRecipe)
        assert len(stored) == 1

        kept = await chat.client.post(
            "/api/favorites",
            json={"conversation_id": conversation, "message_id": message, "recipe_index": 0},
            headers=post_headers("fav-1"),
        )
        assert kept.status_code == 201, kept.text
        favorite = kept.json()
        assert favorite["kind"] == "structured"
        assert favorite["message_id"] == message
        assert favorite["recipe_index"] == 0
        assert len(chat.rows(FavoriteRecipe)) == 1

        listed = await chat.client.post(
            "/api/shopping-lists",
            json={
                "source": "message",
                "conversation_id": conversation,
                "message_id": message,
                "recipe_index": 0,
                "item_states": [{"position": 0, "state": "at_home"}],
            },
            headers=post_headers("list-1"),
        )
        assert listed.status_code == 201, listed.text
        created = listed.json()
        assert created["source"] == {
            "kind": "message",
            "message_id": message,
            "recipe_index": 0,
        }
        assert [item["name"] for item in created["items"]] == ["вода", "мука"]
        assert len(chat.rows(ShoppingList)) == 1
