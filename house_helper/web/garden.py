"""The Garden shell: the authenticated server route /garden (GF-02 / GF-03).

One route, GET /garden, answering for the Garden module foundation:

  flag off/malformed   404 (the module is hidden and direct access is denied)
  signed out           303 to "/" (the existing sign-in flow)
  signed in            200, the Russian Garden shell titled «Сад и огород»

The Garden switch (settings.garden_enabled, HOUSE_HELPER_GARDEN_ENABLED) is independent
of the Kitchen feature flags. Authentication reuses the existing session cookie and
AuthService; the check is read-only and writes no row. The shell is server-rendered
with no scripts at all, so it cannot load the Kitchen controller (app.js,
chat-logic.js, identity.js, storage.js, reader.js), read or write Kitchen recovery
storage, or write domain data. Its only external references are the shared stylesheet,
icon and Fedya portrait on this origin, plus the reciprocal link back to Kitchen ("/").

The shell calls no AI provider and performs no Telegram mirroring. The Garden-owned
provider seam (house_helper.garden.provider) is injected into the application but the
foundation calls nothing on it and ships no live adapter.
"""

import html

from fastapi import APIRouter, Request, Response
from fastapi.responses import RedirectResponse

from house_helper.web.ui import PAGE_HEADERS

GARDEN_PATH = "/garden"
KITCHEN_PATH = "/"
TITLE = "Сад и огород"

_PRIVATE_REDIRECT_HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
}

_SHELL = f"""\
<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover, interactive-widget=resizes-content">
<meta name="robots" content="noindex">
<meta name="color-scheme" content="light">
<meta name="theme-color" content="#1c3f94">
<title>{html.escape(TITLE)} — House Helper</title>
<link rel="icon" type="image/svg+xml" href="/static/icon.svg">
<link rel="stylesheet" href="/static/app.css">
</head>
<body class="garden-page">
<header class="topbar">
  <div class="brand-wrap">
    <img class="brand-portrait fedya-portrait" src="/static/fedya-portrait.webp" alt="" aria-hidden="true" width="160" height="160" decoding="async">
    <p class="brand">House Helper</p>
  </div>
  <a id="kitchen-link" class="btn btn-onblue" href="/">Кухня</a>
</header>
<main id="garden" class="garden-main" aria-labelledby="garden-title">
  <section class="card garden-card stack">
    <p class="hint">Модуль House Helper</p>
    <h1 id="garden-title" tabindex="-1">Сад и огород</h1>
    <p class="lead">Это второй раздел House Helper — рядом с кухней. Федя остаётся твоим домашним помощником.</p>
    <p class="notice">Раздел «Сад и огород» уже открыт, но пока пуст: первые инструменты для подготовки к сезону появятся здесь позже.</p>
    <p class="hint">Вернуться на кухню можно в любой момент — диалоги, избранные рецепты и списки покупок сохранятся.</p>
  </section>
</main>
</body>
</html>
"""


def render_garden_shell() -> str:
    """The Garden shell. It carries no user data: the route authenticates first."""
    return _SHELL


router = APIRouter()


def _found_not_found() -> Response:
    return Response(
        "Not Found",
        status_code=404,
        media_type="text/plain; charset=utf-8",
        headers={"Cache-Control": "no-store"},
    )


def _to_kitchen() -> Response:
    # The existing sign-in flow lives at "/" (the public shell): a signed-out visitor
    # lands on its login screen; the Garden path is not carried in a redirect target.
    return RedirectResponse(KITCHEN_PATH, status_code=303, headers=_PRIVATE_REDIRECT_HEADERS)


@router.get(GARDEN_PATH)
async def garden_page(request: Request) -> Response:
    settings = request.app.state.settings
    if not settings.garden_enabled:
        return _found_not_found()
    auth = getattr(request.app.state, "auth", None)
    if auth is None:
        return _to_kitchen()
    current = await auth.authenticate(request.cookies.get(auth.settings.session_cookie_name))
    if current is None:
        return _to_kitchen()
    return Response(render_garden_shell(), media_type="text/html", headers=PAGE_HEADERS)
