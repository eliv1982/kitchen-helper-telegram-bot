"""The page: the HTML shell of the kitchen web interface, and its static files.

Two routes, both public (the page holds nothing of anyone's: who the visitor is, and
what they may see, is decided by the /auth and /api routes the page calls):

  GET /                  the shell, made by the server for this request
  GET /static/<name>     one of a fixed few files: the script, the logic, the style, the icon,
                         the Fedya artwork

The shell is the one dynamic thing. It carries, as data attributes of <body>, the
non-sensitive facts the page cannot learn any other way before it has signed anyone in:
which ways of signing in are configured here (Telegram, email -- a login choice is drawn
only if it exists, so no button leads to a 503), and the limit on the length of a
message. Nothing else comes from the configuration: no secret, no URL, no client id, no
provider name, no address of a server. The same markup is drawn for everybody.

No inline script or style. The page may load script, style and the icon from this
origin, may call this origin and nothing else, may not be framed, may not submit a form
(it has no form that is submitted natively: the script handles them, and without it
nothing may leave the page), and may not set a <base>:

  default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self';
  connect-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'

Its referrer policy is same-origin, as the email pages' (see email_pages.py): for a
fetch() made with the default mode the browser sends the real Origin on a POST whatever
the policy, and the policy keeps a form-like request from sending "Origin: null". The
page never sets a fetch mode of its own for that reason.

The static files are served from memory-sized reads of the files next to this module,
by a whitelist of names (there is no path to traverse), with an ETag and
`Cache-Control: no-cache`, so a changed file is picked up on the next load and an
unchanged one costs a 304.
"""

import hashlib
import html
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Request, Response

from house_helper.core.limits import MAX_INPUT_LENGTH
from house_helper.web.greeting import GREETING_PARTS

STATIC_DIR = Path(__file__).parent / "static"

# The published name and the media type of every file under /static. Nothing else is served.
ASSETS: dict[str, str] = {
    "app.css": "text/css; charset=utf-8",
    "identity.js": "text/javascript; charset=utf-8",
    "storage.js": "text/javascript; charset=utf-8",
    "reader.js": "text/javascript; charset=utf-8",
    "chat-logic.js": "text/javascript; charset=utf-8",
    "app.js": "text/javascript; charset=utf-8",
    # GF-02 / GF-03: loaded only in the Kitchen shell when the Garden switch is on. It
    # guards the navigation to /garden and performs no API mutation or recovery-storage
    # access, so it is outside the Kitchen paired-asset generation set (JS_ASSETS).
    "garden-nav.js": "text/javascript; charset=utf-8",
    "icon.svg": "image/svg+xml",
    "fedya-full.webp": "image/webp",
    "fedya-portrait.webp": "image/webp",
}

# PP-01-A2-3 WP-2 OD-05 / WP-3: the paired asset generation. The shell and every script file
# carry the same deterministic digest of the JavaScript files (their own generation lines
# removed); a shell cached from one generation talking to scripts of another is refused
# before any exact mutation. ETags/revalidation cannot change a running tab. WP-3 adds
# reader.js; it is loaded only when the Recipe Reader switch is on, and the paired
# generation covers it in every case.
JS_ASSETS = ("identity.js", "storage.js", "reader.js", "chat-logic.js", "app.js")


def asset_generation() -> str:
    digest = hashlib.sha256()
    for name in JS_ASSETS:
        text = (STATIC_DIR / name).read_text(encoding="utf-8")
        lines = [
            line
            for line in text.splitlines()
            if line.strip() and "var ASSET_GENERATION = " not in line
        ]
        digest.update((name + "\n").encode("utf-8"))
        digest.update("\n".join(lines).encode("utf-8"))
        digest.update(b"\n")
    return digest.hexdigest()[:32]

CONTENT_SECURITY_POLICY = "; ".join(
    [
        "default-src 'none'",
        "script-src 'self'",
        "style-src 'self'",
        "img-src 'self'",
        "connect-src 'self'",
        "form-action 'none'",
        "base-uri 'none'",
        "frame-ancestors 'none'",
    ]
)

PAGE_HEADERS = {
    "Content-Security-Policy": CONTENT_SECURITY_POLICY,
    "Cache-Control": "no-store",
    "Referrer-Policy": "same-origin",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "camera=(), geolocation=(), microphone=(), payment=()",
    "Content-Language": "ru",
}

ASSET_HEADERS = {
    "Cache-Control": "no-cache",
    "X-Content-Type-Options": "nosniff",
    "Cross-Origin-Resource-Policy": "same-origin",
}

router = APIRouter()


# --- the shell ----------------------------------------------------------------------------

_TELEGRAM = """\
    <a id="login-telegram" class="btn btn-primary btn-block" href="/auth/telegram/login">Войти через Telegram</a>
    <p class="hint">Здесь впервые? Открой ссылку-приглашение, которую тебе прислали: она нужна только для первого входа.</p>
"""

_DIVIDER = """\
    <p class="divider"><span>или</span></p>
"""

_EMAIL = """\
    <form id="email-form" class="stack" novalidate>
      <label for="email-input">Электронная почта</label>
      <input id="email-input" name="email" type="email" inputmode="email" autocomplete="email"
             autocapitalize="none" autocorrect="off" spellcheck="false" maxlength="320"
             aria-describedby="email-hint email-result">
      <p id="email-hint" class="hint">Мы отправим на этот адрес ссылку для входа. Она действует недолго и открывается один раз.</p>
      <button id="email-submit" class="btn btn-secondary btn-block" type="submit">Получить ссылку для входа</button>
      <p id="email-result" class="notice" role="status" hidden></p>
    </form>
"""

_NO_LOGIN = """\
    <p id="login-none" class="notice notice-error">Вход пока не настроен. Обратитесь к тому, кто установил помощника.</p>
"""

# The canonical greeting as the login card shows it: the same sentences as the empty
# conversation and Telegram, in the existing single-paragraph lead mechanism.
_LOGIN_LEAD = " ".join(GREETING_PARTS)

_SHELL = f"""\
<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover, interactive-widget=resizes-content">
<meta name="robots" content="noindex">
<meta name="color-scheme" content="light">
<meta name="theme-color" content="#1c3f94">
<title>House Helper</title>
<link rel="icon" type="image/svg+xml" href="/static/icon.svg">
<link rel="stylesheet" href="/static/app.css">
</head>
<body data-telegram="@TELEGRAM_FLAG@" data-email="@EMAIL_FLAG@" data-max-length="@MAX_LENGTH@" data-structured-recipes="@STRUCTURED_RECIPES_FLAG@" data-recipe-reader="@RECIPE_READER_FLAG@" data-asset-generation="@ASSET_GENERATION@">
<div id="announcer" class="visually-hidden" role="status" aria-live="polite" aria-atomic="true"></div>
<div id="alerter" class="visually-hidden" role="alert" aria-atomic="true"></div>
<noscript>
  <div class="card card-center"><h1>House Helper</h1>
  <p>Для работы помощника нужен включенный JavaScript. Включите его в настройках браузера и обновите страницу.</p></div>
</noscript>

<main id="gate" class="gate">
  <section id="screen-loading" class="card card-center" aria-label="Загрузка">
    <p class="loading"><span class="spinner" aria-hidden="true"></span><span id="loading-text">Загружаем…</span></p>
  </section>

  <section id="screen-unavailable" class="card card-center" aria-labelledby="unavailable-title" hidden>
    <h1 id="unavailable-title" tabindex="-1">House Helper</h1>
    <p id="unavailable-text" class="notice notice-error" role="alert"></p>
    <p id="unavailable-id" class="hint" hidden></p>
    <button id="unavailable-retry" class="btn btn-primary" type="button">Повторить</button>
  </section>

  <section id="screen-setup" class="card card-center" aria-labelledby="setup-title" hidden>
    <h1 id="setup-title" tabindex="-1">House Helper</h1>
    <p id="setup-text" class="notice">Вход пока не подключен. Мы готовим тестовую версию House Helper.</p>
  </section>

  <section id="screen-login" class="card card-center" aria-labelledby="login-title" hidden>
    <h1 id="login-title" tabindex="-1">House Helper</h1>
    <p class="lead">{_LOGIN_LEAD}</p>
    <div id="login-notice" class="notice" role="status" hidden></div>
@LOGIN@  </section>
</main>

<div id="screen-app" class="app" data-drawer="closed" hidden>
  <header class="topbar">
    <button id="drawer-toggle" class="btn btn-onblue drawer-toggle" type="button" aria-controls="sidebar" aria-expanded="false"><span class="burger" aria-hidden="true"></span>Меню</button>
    <div class="brand-wrap">
      <img class="brand-portrait fedya-portrait" src="/static/fedya-portrait.webp" alt="" aria-hidden="true" width="160" height="160" decoding="async">
      <p class="brand">House Helper</p>
    </div>
    <button id="logout" class="btn btn-onblue" type="button">Выйти</button>
  </header>
  <section id="recovery-panel" class="recovery-panel" aria-labelledby="recovery-title" hidden>
    <h2 id="recovery-title" class="visually-hidden">Незавершенные операции</h2>
    <ul id="recovery-list" class="recovery-list"></ul>
  </section>
  <div class="workspace">
    <nav id="sidebar" class="sidebar" aria-label="Диалоги, избранное, покупки и профиль">
      <div class="tabs" role="group" aria-label="Раздел">
        <button id="tab-chats" class="tab" type="button" aria-pressed="true">Диалоги</button>
        <button id="tab-favorites" class="tab" type="button" aria-pressed="false">Избранное</button>
        <button id="tab-shopping" class="tab" type="button" aria-pressed="false">Покупки</button>
      </div>
      <div id="panel-chats" class="panel">
        <button id="new-conversation" class="btn btn-secondary btn-block" type="button">Новый диалог</button>
        <p id="list-status" class="hint" role="status"></p>
        <button id="list-retry" class="btn btn-quiet btn-block" type="button" hidden>Обновить список</button>
        <ul id="conversation-list" class="conv-list"></ul>
      </div>
      <div id="panel-favorites" class="panel" hidden>
        <p id="favorites-status" class="hint" role="status"></p>
        <button id="favorites-retry" class="btn btn-quiet btn-block" type="button" hidden>Обновить избранное</button>
        <ul id="favorite-list" class="conv-list"></ul>
      </div>
      <div id="panel-shopping" class="panel" hidden>
        <p id="shopping-status" class="hint" role="status"></p>
        <button id="shopping-retry" class="btn btn-quiet btn-block" type="button" hidden>Обновить покупки</button>
        <ul id="shopping-list" class="conv-list"></ul>
      </div>
      <section id="telegram" class="telegram" aria-labelledby="telegram-title" hidden>
        <h2 id="telegram-title" class="telegram-title">Telegram</h2>
        <p id="telegram-text" class="telegram-text" role="status"></p>
        <p id="telegram-notice" class="notice" role="status" hidden></p>
        <div class="telegram-actions">
          <a id="telegram-open" class="btn btn-primary" target="_blank" rel="noopener noreferrer" hidden>Открыть Telegram</a>
          <button id="telegram-connect" class="btn btn-secondary" type="button" hidden>Подключить Telegram</button>
          <button id="telegram-disconnect" class="btn btn-quiet" type="button" hidden>Отключить</button>
          <button id="telegram-confirm" class="btn btn-danger" type="button" hidden>Да, отключить</button>
          <button id="telegram-cancel" class="btn btn-quiet" type="button" hidden>Отмена</button>
        </div>
        <details id="telegram-more" class="telegram-more" hidden>
          <summary>Что происходит с данными</summary>
          <p id="telegram-privacy" class="hint"></p>
        </details>
      </section>
@GARDEN_LINK@      <button id="profile-open" class="btn btn-secondary btn-block profile-open" type="button"
              aria-pressed="false" aria-controls="profile">Профиль</button>
    </nav>
    <div id="backdrop" class="backdrop" hidden></div>
    <main id="chat" class="chat" aria-labelledby="chat-title" hidden>
      <div class="chat-head">
        <h1 id="chat-title" class="chat-title" tabindex="-1"></h1>
        <button id="reader-return" class="btn btn-quiet reader-return" type="button" hidden>К рецепту</button>
        <button id="help-toggle" class="btn btn-quiet chat-help-toggle" type="button"
                aria-haspopup="dialog" aria-expanded="false" aria-controls="help-panel"
                aria-label="Помощь">Помощь</button>
        <div id="chat-actions" class="chat-actions" hidden>
          <button id="chat-actions-toggle" class="btn btn-quiet chat-actions-toggle" type="button"
                  aria-haspopup="menu" aria-expanded="false" aria-controls="chat-actions-menu"
                  aria-label="Действия с диалогом"><span aria-hidden="true">⋯</span></button>
          <div id="chat-actions-menu" class="chat-actions-menu" role="menu"
               aria-label="Действия с диалогом" hidden></div>
        </div>
      </div>
      <div id="chat-title-info" class="chat-title-info" hidden></div>
      <div id="chat-title-edit" class="chat-title-edit" hidden></div>
      <div id="chat-delete" class="chat-delete" hidden></div>
      <div id="banner" class="banner" hidden>
        <p id="banner-text"></p>
        <button id="banner-close" class="btn btn-quiet" type="button">Закрыть</button>
      </div>
      <div id="messages" class="messages" role="log" aria-live="off" aria-label="Сообщения диалога" tabindex="0"></div>
      <form id="composer" class="composer" novalidate>
        <div id="composer-context" class="composer-context" hidden>
          <span id="composer-context-label" class="chip"></span>
          <button id="composer-context-toggle" class="btn btn-quiet" type="button"></button>
        </div>
        <div id="composer-consent" class="composer-consent" hidden>
          <p id="composer-consent-text" class="hint"></p>
          <p id="composer-consent-recipe" class="hint" hidden></p>
          <p id="composer-consent-question" class="hint" hidden></p>
          <div class="composer-consent-actions">
            <button id="composer-consent-confirm" class="btn btn-primary" type="button">Подтвердить и спросить</button>
            <button id="composer-consent-cancel" class="btn btn-quiet" type="button">Отмена</button>
          </div>
        </div>
        <label class="visually-hidden" for="composer-input">Ваше сообщение</label>
        <div class="composer-row">
          <textarea id="composer-input" name="message" rows="1" lang="ru" autocomplete="off"
                    placeholder="Спросите о блюде…"
                    aria-describedby="composer-hint composer-error"></textarea>
          <button id="send" class="btn btn-primary btn-send" type="submit">Отправить</button>
        </div>
        <p id="composer-error" class="field-error" role="alert" hidden></p>
        <p class="composer-meta"><span><span id="composer-hint" class="hint"></span> <span class="hint hint-keys">Ctrl+Enter — отправить</span></span><span id="counter" class="hint counter" aria-hidden="true"></span></p>
      </form>
    </main>
    <section id="reader" class="chat reader-pane" aria-labelledby="reader-title" hidden>
      <div class="reader-head">
        <h1 id="reader-title" class="chat-title" tabindex="-1"></h1>
        <div class="reader-tools" role="group" aria-label="Управление рецептом">
          <button id="reader-back" class="btn btn-quiet" type="button" hidden>Назад</button>
          <button id="reader-forward" class="btn btn-quiet" type="button" hidden>Вперед</button>
          <button id="reader-chat-toggle" class="btn btn-quiet" type="button" aria-expanded="true">Диалог</button>
          <button id="reader-close" class="btn btn-quiet" type="button">Закрыть рецепт</button>
        </div>
      </div>
      <nav id="reader-nav" class="reader-nav" aria-label="История рецептов" hidden></nav>
      <p id="reader-status" class="hint reader-status" role="status"></p>
      <div id="reader-body" class="reader-body" tabindex="0"></div>
    </section>
    <section id="recipe" class="chat recipe" aria-labelledby="recipe-title" hidden>
      <h1 id="recipe-title" class="chat-title" tabindex="-1"></h1>
      <div id="recipe-body" class="recipe-body" tabindex="0"></div>
    </section>
    <section id="shopping" class="chat shopping" aria-labelledby="shopping-title" hidden>
      <h1 id="shopping-title" class="chat-title" tabindex="-1"></h1>
      <div id="shopping-body" class="shopping-body" tabindex="0"></div>
    </section>
    <section id="profile" class="chat profile" aria-labelledby="profile-title" hidden>
      <h1 id="profile-title" class="chat-title" tabindex="-1"></h1>
      <div id="profile-body" class="profile-body" tabindex="0"></div>
    </section>
  </div>
</div>

<div id="help-backdrop" class="help-backdrop" hidden></div>
<div id="help-panel" class="help-panel" role="dialog" aria-modal="true"
     aria-labelledby="help-title" aria-describedby="help-text" hidden>
  <div class="help-head">
    <h2 id="help-title" class="help-title"></h2>
    <button id="help-close" class="btn btn-quiet help-close" type="button">Закрыть</button>
  </div>
  <p id="help-text" class="hint"></p>
</div>

<script src="/static/identity.js?v=@ASSET_GENERATION@"></script>
<script src="/static/storage.js?v=@ASSET_GENERATION@"></script>
@READER_SCRIPT@<script src="/static/chat-logic.js?v=@ASSET_GENERATION@"></script>
<script src="/static/app.js?v=@ASSET_GENERATION@"></script>
@GARDEN_SCRIPT@</body>
</html>
"""


# GF-02 / GF-03: the Garden entry is drawn only when the server's Garden switch is on.
# _render_shell keeps the public render_shell() signature unchanged and its output for
# the default (Garden off) byte-for-byte as before.
_GARDEN_LINK = (
    '      <a id="garden-link" class="btn btn-secondary btn-block garden-link" '
    'href="/garden">Сад и огород</a>\n'
)
_GARDEN_SCRIPT = '<script src="/static/garden-nav.js"></script>\n'


def _render_shell(
    *,
    telegram: bool,
    email: bool,
    max_length: int = MAX_INPUT_LENGTH,
    structured_recipes: bool = False,
    recipe_reader: bool = False,
    garden: bool = False,
) -> str:
    if telegram and email:
        login = _TELEGRAM + _DIVIDER + _EMAIL
    elif telegram:
        login = _TELEGRAM
    elif email:
        login = _EMAIL
    else:
        login = _NO_LOGIN
    reader_script = (
        '<script src="/static/reader.js?v=@ASSET_GENERATION@"></script>\n'
        if recipe_reader
        else ""
    )
    return (
        _SHELL.replace("@READER_SCRIPT@", reader_script)
        .replace("@TELEGRAM_FLAG@", "1" if telegram else "0")
        .replace("@EMAIL_FLAG@", "1" if email else "0")
        .replace("@MAX_LENGTH@", html.escape(str(int(max_length)), quote=True))
        .replace("@STRUCTURED_RECIPES_FLAG@", "1" if structured_recipes else "0")
        .replace("@RECIPE_READER_FLAG@", "1" if recipe_reader else "0")
        .replace("@GARDEN_LINK@", _GARDEN_LINK if garden else "")
        .replace("@GARDEN_SCRIPT@", _GARDEN_SCRIPT if garden else "")
        .replace("@ASSET_GENERATION@", asset_generation())
        .replace("@LOGIN@", login)
    )


def render_shell(
    *,
    telegram: bool,
    email: bool,
    max_length: int = MAX_INPUT_LENGTH,
    structured_recipes: bool = False,
    recipe_reader: bool = False,
) -> str:
    """The shell for a deployment with these ways of signing in. The flags are the only
    thing that varies; each draws its own markup, or nothing. `structured_recipes` tells
    the page whether to offer the per-recipe Save controls; `recipe_reader` tells it
    whether the durable recipe context (PP-01-A2) is available. Both are public feature
    flags (no user data), and every gate on what the server accepts is the server's."""
    return _render_shell(
        telegram=telegram,
        email=email,
        max_length=max_length,
        structured_recipes=structured_recipes,
        recipe_reader=recipe_reader,
        garden=False,
    )


def render_kitchen_shell(
    *,
    telegram: bool,
    email: bool,
    max_length: int = MAX_INPUT_LENGTH,
    structured_recipes: bool = False,
    recipe_reader: bool = False,
    garden: bool = False,
) -> str:
    """The shell the Kitchen route serves: render_shell's markup, plus the Garden entry
    and its navigation guard only when the Garden switch (GF-02 / GF-03) is on."""
    return _render_shell(
        telegram=telegram,
        email=email,
        max_length=max_length,
        structured_recipes=structured_recipes,
        recipe_reader=recipe_reader,
        garden=garden,
    )


def _login_methods(request: Request) -> tuple[bool, bool]:
    """(Telegram, email) as they are running now: the services the lifespan built, not
    the settings (a method whose service is not there would answer 503)."""
    auth = getattr(request.app.state, "auth", None)
    email = getattr(request.app.state, "email", None)
    return (auth is not None and auth.telegram_enabled), email is not None


@router.get("/")
def page(request: Request) -> Response:
    telegram, email = _login_methods(request)
    return Response(
        render_kitchen_shell(
            telegram=telegram,
            email=email,
            structured_recipes=request.app.state.settings.structured_recipes,
            recipe_reader=request.app.state.settings.recipe_reader,
            garden=request.app.state.settings.garden_enabled,
        ),
        media_type="text/html",
        headers=PAGE_HEADERS,
    )


# --- the static files ---------------------------------------------------------------------


def _read_asset(name: str) -> Optional[bytes]:
    if name not in ASSETS:
        return None
    try:
        return (STATIC_DIR / name).read_bytes()
    except OSError:
        return None


def _etag(content: bytes) -> str:
    return '"' + hashlib.sha256(content).hexdigest()[:32] + '"'


def _matches(header: Optional[str], etag: str) -> bool:
    """True if an If-None-Match header names `etag` (weak or strong) or says "*"."""
    if header is None:
        return False
    for candidate in header.split(","):
        candidate = candidate.strip()
        if candidate == "*" or candidate.removeprefix("W/") == etag:
            return True
    return False


@router.get("/static/{name}")
def static_file(name: str, request: Request) -> Response:
    content = _read_asset(name)
    if content is None:
        return Response(status_code=404, headers={"Cache-Control": "no-store"})
    etag = _etag(content)
    headers = {**ASSET_HEADERS, "ETag": etag}
    if _matches(request.headers.get("if-none-match"), etag):
        return Response(status_code=304, headers=headers)
    return Response(content, media_type=ASSETS[name], headers=headers)
