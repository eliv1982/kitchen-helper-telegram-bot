"""GF-02 / GF-03: the Garden foundation contract.

One authenticated server route, /garden, behind the independent switch
HOUSE_HELPER_GARDEN_ENABLED (default off). These offline tests cover:

  * the switch: true/false words, and malformed values failing closed without refusal;
  * the Kitchen shell: no Garden entry or guard script when off, both when on;
  * direct access: 404 when off or malformed, 303 to the existing sign-in flow when
    signed out, 200 Russian shell for a signed-in session;
  * isolation: the Garden shell loads no Kitchen script, touches no recovery storage,
    writes no domain data, calls no provider (a synthetic offline Garden provider is
    injected through the Garden-owned seam and never accessed) and does nothing with
    Telegram;
  * the navigation guard (tests/js/run_garden_nav.js, Node): confirms before leaving
    with an unsent Kitchen draft and leaves storage untouched;
  * the schema head remains 0015.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import sqlalchemy as sa

from house_helper.web import garden as garden_web
from house_helper.web import ui
from house_helper.web.app import create_app
from house_helper.web.settings import (
    GARDEN_ENABLED_ENV,
    RECIPE_READER_ENV,
    STRUCTURED_RECIPES_ENV,
    WebSettings,
    load_garden_enabled,
    load_web_settings,
)
from tests.auth_support import ORIGIN, auth_app, logout_as, sign_in
from tests.revisions import HEAD_REVISION
from tests.web_support import serving

STATIC = Path(ui.STATIC_DIR)
GARDEN_NAV = (STATIC / "garden-nav.js").read_text(encoding="utf-8")
NODE = shutil.which("node")

TRUE_VALUES = ["1", "true", "on", "yes", "TRUE", " On ", "YES"]
FALSE_AND_MALFORMED = [
    None,
    "",
    "  ",
    "0",
    "false",
    "off",
    "no",
    "FALSE",
    "maybe",
    "enabled",
    "2",
    "1 0",
    "да",
]


class SyntheticOfflineGardenProvider:
    """A Garden-owned provider fake that touches nothing. Any access is recorded."""

    def __init__(self) -> None:
        self.accesses: list[str] = []

    @property
    def provider_id(self) -> str:
        self.accesses.append("provider_id")
        return "synthetic-offline"


def _attrs(html: str) -> list[tuple[str, dict[str, str]]]:
    from html.parser import HTMLParser

    class Parser(HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=True)
            self.tags: list[tuple[str, dict[str, str]]] = []

        def handle_starttag(self, tag, attrs):
            self.tags.append((tag, {name: value or "" for name, value in attrs}))

    parser = Parser()
    parser.feed(html)
    return parser.tags


# --- the independent switch --------------------------------------------------------------------


@pytest.mark.parametrize("value", TRUE_VALUES)
def test_only_the_documented_true_words_enable_garden(value):
    assert load_garden_enabled({GARDEN_ENABLED_ENV: value}) is True
    assert load_web_settings({GARDEN_ENABLED_ENV: value}).garden_enabled is True


@pytest.mark.parametrize("value", FALSE_AND_MALFORMED)
def test_unset_false_and_malformed_values_fail_closed_without_refusing_startup(value):
    env = {} if value is None else {GARDEN_ENABLED_ENV: value}

    assert load_garden_enabled(env) is False
    # Unlike the Kitchen feature switches, a malformed value must not stop the app.
    assert load_web_settings(env).garden_enabled is False


def test_garden_is_off_by_default_and_independent_of_the_kitchen_flags(tmp_path, database_backend):
    database = database_backend.new_database(schema="empty", tmp_path=tmp_path)
    assert WebSettings(database_url=database.url_text).garden_enabled is False
    assert load_web_settings({}).garden_enabled is False

    garden_only = load_web_settings({GARDEN_ENABLED_ENV: "1"})
    assert garden_only.garden_enabled is True
    assert garden_only.structured_recipes is False and garden_only.recipe_reader is False

    kitchen_only = load_web_settings(
        {STRUCTURED_RECIPES_ENV: "1", RECIPE_READER_ENV: "1"}
    )
    assert kitchen_only.garden_enabled is False
    assert kitchen_only.structured_recipes is True and kitchen_only.recipe_reader is True


# --- Kitchen shell: entry hidden when off, present when on --------------------------------------


def test_kitchen_shell_is_unchanged_when_garden_is_off():
    for flags in (
        {"telegram": True, "email": True},
        {"telegram": True, "email": False},
        {"telegram": False, "email": True},
        {"telegram": False, "email": False},
    ):
        for extras in (
            {},
            {"structured_recipes": True, "recipe_reader": True},
        ):
            assert ui.render_kitchen_shell(**flags, **extras, garden=False) == ui.render_shell(
                **flags, **extras
            )

    html = ui.render_shell(telegram=True, email=True)
    assert "garden-link" not in html and "garden-nav.js" not in html and "/garden" not in html


def test_kitchen_shell_draws_the_garden_entry_and_guard_only_when_enabled():
    off = ui.render_kitchen_shell(telegram=True, email=True, garden=False)
    on = ui.render_kitchen_shell(telegram=True, email=True, garden=True)

    assert 'id="garden-link"' in on
    assert re.search(
        r'<a id="garden-link" class="btn btn-secondary btn-block garden-link" href="/garden">Сад и огород</a>',
        on,
    )
    assert '<script src="/static/garden-nav.js"></script>' in on
    # The entry belongs to the signed-in application's sidebar, before the profile control.
    assert on.index('id="telegram"') < on.index('id="garden-link"') < on.index('id="profile-open"') < on.index('id="profile"')
    # Everything else about the Kitchen shell is identical; removing the two additions gives off back.
    without = on.replace(
        '      <a id="garden-link" class="btn btn-secondary btn-block garden-link" href="/garden">Сад и огород</a>\n', ""
    ).replace('<script src="/static/garden-nav.js"></script>\n', "")
    assert without == off


@pytest.mark.asyncio
async def test_the_served_kitchen_page_hides_the_entry_when_garden_is_off_even_signed_in(tmp_path):
    async with auth_app(tmp_path) as h:
        anonymous = await h.client.get("/")
        await sign_in(h.client, h.telegram)
        signed_in = await h.client.get("/")
        denied = await h.client.get("/garden")

    assert anonymous.status_code == 200 and signed_in.status_code == 200
    for page in (anonymous, signed_in):
        assert 'id="garden-link"' not in page.text
        assert "garden-nav.js" not in page.text
        assert 'href="/garden"' not in page.text
    assert denied.status_code == 404


@pytest.mark.asyncio
@pytest.mark.parametrize("value", [None, "", "off", "maybe", "2"])
async def test_the_served_page_hides_the_entry_and_denies_direct_access_for_false_or_malformed(
    tmp_path, value
):
    env = {GARDEN_ENABLED_ENV: value} if value is not None else {}
    env["HOUSE_HELPER_DATABASE_URL"] = f"sqlite:///{tmp_path / 'malformed.db'}"
    settings = load_web_settings(env)  # must not raise for a malformed value
    assert settings.garden_enabled is False

    async with serving(create_app(settings)) as client:
        page = await client.get("/")
        denied = await client.get("/garden")

    assert page.status_code == 200 and 'id="garden-link"' not in page.text
    assert denied.status_code == 404 and "Сад и огород" not in denied.text


# --- direct access: sign-in flow and the authenticated Garden shell --------------------------


@pytest.mark.asyncio
async def test_a_signed_out_visitor_is_sent_to_the_existing_sign_in_flow(tmp_path):
    async with auth_app(tmp_path, garden_enabled=True) as h:
        response = await h.client.get("/garden")
        # A signed-in page still carries the Garden entry in the Kitchen shell.
        kitchen = await h.client.get("/")

    assert response.status_code == 303
    assert response.headers["location"] == "/"
    assert response.headers["cache-control"] == "no-store"
    assert "сад и огород" not in response.text.lower()
    assert 'id="garden-link"' in kitchen.text and 'href="/garden"' in kitchen.text
    assert '<script src="/static/garden-nav.js"></script>' in kitchen.text


@pytest.mark.asyncio
async def test_an_invalid_or_revoked_session_is_sent_back_to_sign_in(tmp_path):
    async with auth_app(tmp_path, garden_enabled=True) as h:
        bogus = await h.client.get(
            "/garden", headers={"Cookie": f"{h.settings.session_cookie_name}=not-a-session"}
        )
        await sign_in(h.client, h.telegram)
        before = await h.client.get("/garden")
        out = await h.client.post("/auth/logout", headers=logout_as(h.user_id, Origin=ORIGIN))
        after = await h.client.get("/garden")

    assert before.status_code == 200
    assert bogus.status_code == 303 and bogus.headers["location"] == "/"
    assert out.status_code == 204
    assert after.status_code == 303 and after.headers["location"] == "/"


@pytest.mark.asyncio
async def test_an_authenticated_session_gets_the_russian_garden_shell(tmp_path):
    async with auth_app(tmp_path, garden_enabled=True) as h:
        await sign_in(h.client, h.telegram)
        response = await h.client.get("/garden")

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/html; charset=utf-8"
    assert response.headers["content-language"] == "ru"
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["content-security-policy"] == ui.CONTENT_SECURITY_POLICY
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "same-origin"
    assert response.headers["cross-origin-opener-policy"] == "same-origin"
    assert response.headers["cross-origin-resource-policy"] == "same-origin"
    html = response.text
    assert html.startswith("<!doctype html>") and '<html lang="ru">' in html
    assert '<meta charset="utf-8">' in html and "width=device-width" in html
    assert 'name="robots" content="noindex"' in html
    assert "<title>Сад и огород — House Helper</title>" in html
    assert re.search(r'<h1 id="garden-title"[^>]*>Сад и огород</h1>', html)
    # Shared Fedya branding and the reciprocal link back to Kitchen.
    assert html.index('class="brand-portrait fedya-portrait"') < html.index('<p class="brand">House Helper</p>')
    assert re.search(r'<a id="kitchen-link" class="btn btn-onblue" href="/">Кухня</a>', html)
    assert "/static/app.css" in html and "/static/icon.svg" in html and "/static/fedya-portrait.webp" in html
    # No inline script or style, no handler attribute, no form.
    tags = _attrs(html)
    assert all(tag != "script" and tag != "style" and tag != "form" for tag, _ in tags)
    assert not re.search(r"\son[a-z]+\s*=", html, re.I)
    assert 'style="' not in html and "<base" not in html and "<iframe" not in html.lower()
    # All references stay on this origin.
    references = [
        attrs[name] for _, attrs in tags for name in ("src", "href", "action", "formaction") if name in attrs
    ]
    assert references and all(ref.startswith("/") and not ref.startswith("//") for ref in references)
    assert "http://" not in html and "https://" not in html


@pytest.mark.asyncio
async def test_garden_answers_get_only(tmp_path):
    async with auth_app(tmp_path, garden_enabled=True) as h:
        await sign_in(h.client, h.telegram)
        for method in ("post", "put", "patch", "delete"):
            response = await getattr(h.client, method)("/garden", headers={"Origin": ORIGIN})
            assert response.status_code == 405, method


# --- isolation: no Kitchen controller, recovery storage, provider or Telegram -----------------


def test_the_garden_shell_loads_no_kitchen_controller_or_storage_script():
    html = garden_web.render_garden_shell()

    assert "<script" not in html.lower()
    for name in (
        "app.js",
        "chat-logic.js",
        "identity.js",
        "storage.js",
        "reader.js",
        "garden-nav.js",
    ):
        assert name not in html, name
    for api in ("/api/", "/auth/"):
        assert api not in html, api
    assert "sessionStorage" not in html and "localStorage" not in html
    assert "telegram" not in html.lower()


def _without_comments(source: str) -> str:
    without_blocks = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    without_lines = re.sub(r"(?m)^\s*//.*$|(?<=[;{}),])\s*//.*$", "", without_blocks)
    return without_lines


def test_the_garden_route_and_navigation_guard_do_no_provider_storage_or_telegram_work():
    route = re.sub(r'""".*?"""', "", Path(garden_web.__file__).read_text(encoding="utf-8"), flags=re.S)
    route = re.sub(r"(?m)^\s*#.*$", "", route)
    guard = _without_comments(GARDEN_NAV)

    for forbidden in (
        "sessionStorage",
        "localStorage",
        "indexedDB",
        "document.cookie",
        "fetch(",
        "XMLHttpRequest",
        "WebSocket",
        "sendBeacon",
        "innerHTML",
        "eval(",
    ):
        assert forbidden not in guard, forbidden
    for forbidden in (
        "telegram",
        "chat_api",
        "openai",
        "api_client",
        "provider_settings",
        "insert",
        "update",
        "delete",
    ):
        assert forbidden not in route.lower(), forbidden
    # The guard performs no navigation of its own: it lets the link's own navigation
    # proceed unless the person declines the confirmation.
    assert "location" not in guard and "window.open" not in guard


@pytest.mark.asyncio
async def test_garden_injects_the_owner_provider_seam_and_never_accesses_it(tmp_path):
    provider = SyntheticOfflineGardenProvider()
    async with auth_app(tmp_path, garden_enabled=True, garden_provider=provider) as h:
        assert h.app.state.garden_provider is provider
        await sign_in(h.client, h.telegram)
        response = await h.client.get("/garden")

    assert response.status_code == 200
    assert provider.accesses == []  # no provider call, no property read, no I/O


@pytest.mark.asyncio
async def test_garden_does_not_write_domain_data_or_change_the_schema(tmp_path):
    assert HEAD_REVISION == "0015_recipe_context_binding"
    statements: list[str] = []

    async with auth_app(tmp_path, garden_enabled=True) as h:
        await sign_in(h.client, h.telegram)

        engine = h.app.state.database._engine

        def record(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement)

        sa.event.listen(engine, "before_cursor_execute", record)
        try:
            response = await h.client.get("/garden")
        finally:
            sa.event.remove(engine, "before_cursor_execute", record)

    assert response.status_code == 200
    assert statements, "the authenticated read must resolve the session on the server"
    assert any(statement.lstrip().upper().startswith("SELECT") for statement in statements)
    for statement in statements:
        first = statement.lstrip().split(None, 1)[0].upper()
        assert first not in {
            "INSERT",
            "UPDATE",
            "DELETE",
            "REPLACE",
            "CREATE",
            "ALTER",
            "DROP",
            "TRUNCATE",
        }, statement


# --- the navigation guard (Node) and the shared responsive style ------------------------------


def test_garden_nav_guard_confirmations_in_node():
    if NODE is None:
        pytest.skip("Node.js is not installed")
    runner = Path(__file__).parent / "js" / "run_garden_nav.js"
    completed = subprocess.run(
        [NODE, str(runner), str(STATIC / "garden-nav.js")],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr or completed.stdout
    results = json.loads(completed.stdout.strip().splitlines()[-1])["results"]
    assert results and all(result["ok"] for result in results.values()), results


def test_the_garden_shell_reuses_the_responsive_shared_style():
    css = (STATIC / "app.css").read_text(encoding="utf-8")
    assert ".garden-page" in css and ".garden-link" in css and ".garden-main" in css
    assert re.search(r"\.garden-page\s*\{[^}]*min-height:\s*100dvh;", css)
    assert re.search(r"\.garden-main\s*\{[^}]*padding:\s*1rem;", css)
    assert re.search(r"\.garden-card\s*\{[^}]*width:\s*100%;[^}]*max-width:\s*34rem;", css)
    assert re.search(r"\.garden-link\s*\{[^}]*flex:\s*none;", css)
    assert "@media (max-width: 52rem)" in css
    assert "width=device-width" in garden_web.render_garden_shell()
    # The Garden assets are published through the same whitelist as the Kitchen ones.
    assert ui.ASSETS["garden-nav.js"] == "text/javascript; charset=utf-8"
