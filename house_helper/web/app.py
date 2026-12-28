"""The application factory and its lifespan.

create_app() builds the application and reads the configuration, but acquires
nothing: it opens no connection and creates no file, so it can be called freely
(an import, a test). The engine is created when the application starts (the
ASGI lifespan) and disposed when it stops.

The lifespan does not touch the schema. It never runs a migration and never
creates a table or a database file: the schema is changed only by Alembic
(`alembic upgrade head`, or house_helper.persistence.database.init_database in
the places that deliberately do so), which an operator or a deployment step runs.
Starting against a database that is missing or not migrated therefore succeeds,
and a database error shows when something first uses the database, not before.

The two ways to sign in exist only when configured, each on its own (see
settings.py): Telegram login (auth.py) and email login (email_auth.py); the Telegram
invitation sign-in (invite_auth.py), which links a provisioned user's Telegram identity,
is part of Telegram login and exists with it. The routes
are always there; without the configuration they answer 503, and the process neither
needs credentials nor opens an HTTP client nor a connection to a mail server. With
Telegram configured, the lifespan also creates the client used to call Telegram and
closes it on the way out. With email configured it creates the sender (which opens a
connection to the mail server only when it has a message to send).

The chat API (chat_api.py) is always routed, and answers a message only when the
assistant is configured (OPENAI_API_KEY, see settings.py): the lifespan then builds
the OpenAI backend (which loads the SDK and opens a client on the first message, not
before) and the turn runner over it. Without a key the conversations can still be
created and read, and a message is answered 503. `chat_backend` replaces the backend
in tests. On the way out the runner is stopped first (it lets running turns finish,
then cancels what is left), then the backend's client is closed, then the database.

The Telegram bot (telegram_chat.py) exists when the bot's token and username are configured
(settings.py): the lifespan then builds its Bot API client, starts its polling loop and has the
turn runner tell it about the turns of the website (to copy them to the person's Telegram).
Its pairing routes (telegram_api.py) are always routed and answer 503 without it. On the way out
it is stopped first, before the runner and the database it uses. `bot_transport` replaces the
network to the Bot API in tests.

The favorites API (favorites_api.py) and the shopping-list API (shopping_api.py) are
always routed as well: they need no assistant, only the database and a signed-in user.
The shopping-list API copies a complete ingredient snapshot from a stored recipe or a
structured favorite; it makes no provider call and parses no prose. The profile API
(profile_api.py) is in the same group: it reads and writes the account's display name and
text size and reports the identities that have signed in, and it calls no provider.

The page (ui.py) is always served too: `GET /` and the few files under /static. It is
public and static -- it holds nothing of anyone's, and every byte of user data it shows
comes from the /auth and /api routes it calls with the visitor's own cookie -- and it
draws only the ways of signing in that are configured (it reads which are running from
the services above, never from a request).

The Garden foundation (GF-02 / GF-03, garden.py) is a route of its own, `GET /garden`,
gated by its independent switch HOUSE_HELPER_GARDEN_ENABLED (default off). Off, it
answers 404 and the Kitchen shell draws no Garden entry. On, a signed-out visitor is
sent to the existing sign-in flow ("/"), and an authenticated session gets the Russian
Garden shell titled «Сад и огород», which loads no Kitchen script. The optional
Garden-owned provider adapter is injected through `garden_provider`; the foundation
calls nothing on it, ships no live adapter and makes no provider request or Telegram
mirror.
"""

import logging
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Callable, Optional

import httpx
from fastapi import FastAPI

from house_helper.core.backend import ChatBackend
from house_helper.core.openai_chat import StandaloneOpenAIBackend
from house_helper.garden import GardenProvider
from house_helper.persistence.base import utcnow
from house_helper.persistence.database import APPLICATION_NAME, create_db_engine
from house_helper.web import (
    auth,
    chat_api,
    email_auth,
    favorites_api,
    garden,
    health,
    invite_auth,
    profile_api,
    shopping_api,
    telegram_api,
    ui,
)
from house_helper.web.auth import AuthService
from house_helper.web.database import WebDatabase
from house_helper.web.email_auth import EmailLoginService
from house_helper.web.logsafety import install_access_log_redaction, install_bot_token_redaction
from house_helper.web.mailer import EmailSender, SmtpEmailSender
from house_helper.web.settings import WebSettings, load_web_settings
from house_helper.web.telegram_botapi import BotApi
from house_helper.web.telegram_chat import TelegramChat
from house_helper.web.telegram_oidc import TelegramOidc
from house_helper.web.turn_runner import WebTurnRunner

logger = logging.getLogger(__name__)

# Every request to the provider is bounded: it must not hold a login (and a
# worker's attention) for longer than a person would wait.
PROVIDER_TIMEOUT = httpx.Timeout(10.0, connect=5.0)


@asynccontextmanager
async def _lifespan(app: FastAPI):
    settings: WebSettings = app.state.settings
    install_access_log_redaction()
    database = WebDatabase(
        create_db_engine(settings.database_url, application_name=APPLICATION_NAME)
    )
    app.state.database = database
    http: Optional[httpx.AsyncClient] = None
    bot_http: Optional[httpx.AsyncClient] = None
    backend: Optional[ChatBackend] = app.state.chat_backend
    if backend is None and settings.provider is not None:
        # The switch is read once, here: off (the default) sends exactly the prompt this
        # application has always sent and never looks for protocol blocks.
        backend = StandaloneOpenAIBackend(
            settings.provider, recipe_protocol=settings.structured_recipes
        )
    try:
        oidc: Optional[TelegramOidc] = None
        if settings.auth is not None:
            # Redirects are not followed: the endpoints are fixed, and an answer
            # that points elsewhere is a failure, not a place to go.
            http = httpx.AsyncClient(
                transport=app.state.provider_transport,
                timeout=PROVIDER_TIMEOUT,
                follow_redirects=False,
            )
            oidc = TelegramOidc(settings.auth, http, app.state.clock)
        if settings.session is not None:
            # The session and its cookie belong to the application, not to a way of
            # signing in: the service exists when either is configured.
            service = AuthService(
                settings.auth or settings.session, database, oidc, app.state.clock
            )
            app.state.auth = service
            if settings.email is not None:
                sender = app.state.email_sender
                if sender is None:
                    sender = SmtpEmailSender(settings.email)
                app.state.email = EmailLoginService(settings.email, service, sender)
        if backend is not None:
            app.state.chat = WebTurnRunner(
                database,
                backend,
                app.state.clock,
                recipe_reader_enabled=settings.recipe_reader,
                structured_recipes=settings.structured_recipes,
            )
        if settings.telegram_bot is not None:
            install_bot_token_redaction()
            bot_http = httpx.AsyncClient(
                transport=app.state.bot_transport,
                timeout=PROVIDER_TIMEOUT,
                follow_redirects=False,
            )
            telegram = TelegramChat(
                settings.telegram_bot,
                BotApi(settings.telegram_bot.token, bot_http),
                database,
                lambda: app.state.chat,
                app.state.clock,
            )
            app.state.telegram = telegram
            if app.state.chat is not None:
                app.state.chat.add_completion_hook(telegram.on_completion)
            telegram.start()
        # The backend name only: never the URL, which may hold a password.
        logger.info(
            "Web application started (database backend: %s, Telegram login: %s, "
            "email login: %s, Telegram bot: %s, Garden: %s, assistant: %s)",
            settings.database_backend,
            "on" if settings.auth is not None else "off",
            "on" if settings.email is not None else "off",
            "on" if settings.telegram_bot is not None else "off",
            "on" if settings.garden_enabled else "off",
            "on" if backend is not None else "off",
        )
        yield
    finally:
        app.state.auth = None
        app.state.email = None
        try:
            telegram, app.state.telegram = app.state.telegram, None
            if telegram is not None:
                await telegram.aclose()  # before the runner and the database it answers through
            runner, app.state.chat = app.state.chat, None
            if runner is not None:
                await runner.aclose()
            close_backend = getattr(backend, "aclose", None)
            if close_backend is not None and app.state.chat_backend is None:
                await close_backend()  # only a backend this lifespan built
        finally:
            try:
                if bot_http is not None:
                    await bot_http.aclose()
                if http is not None:
                    await http.aclose()
            finally:
                await database.aclose()
        logger.info("Web application stopped")


def create_app(
    settings: Optional[WebSettings] = None,
    *,
    provider_transport: Optional[httpx.AsyncBaseTransport] = None,
    clock: Callable[[], datetime] = utcnow,
    email_sender: Optional[EmailSender] = None,
    chat_backend: Optional[ChatBackend] = None,
    bot_transport: Optional[httpx.AsyncBaseTransport] = None,
    garden_provider: Optional[GardenProvider] = None,
) -> FastAPI:
    """A new application. `settings` defaults to the process environment.

    Raises WebConfigError if the configuration is unusable. The interactive API
    pages (/docs, /redoc, /openapi.json) are off: they are routes nobody asked
    for.

    `provider_transport`, `clock`, `email_sender`, `chat_backend`, `bot_transport` and
    `garden_provider` are seams for tests: the transport stands in for the network to
    Telegram (None: the real one), the clock is the "now" of every expiry (sessions,
    logins, links, ID token claims, chat leases and timestamps), the sender stands in
    for the mail server (None: SMTP, as configured), the backend answers chat messages
    instead of OpenAI (None: the one the settings describe, or none at all), the bot
    transport stands in for the network to the Telegram Bot API (None: the real one),
    and `garden_provider` is the Garden-owned provider adapter (None: none configured;
    the Garden foundation never calls it).
    """
    app = FastAPI(
        title="House Helper",
        lifespan=_lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.settings = settings if settings is not None else load_web_settings()
    app.state.provider_transport = provider_transport
    app.state.clock = clock
    app.state.email_sender = email_sender
    app.state.chat_backend = chat_backend
    app.state.bot_transport = bot_transport
    app.state.garden_provider = garden_provider
    app.state.auth = None
    app.state.email = None
    app.state.chat = None
    app.state.telegram = None
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(email_auth.router)
    app.include_router(invite_auth.router)
    app.include_router(chat_api.router)
    app.include_router(favorites_api.router)
    app.include_router(profile_api.router)
    app.include_router(shopping_api.router)
    app.include_router(telegram_api.router)
    app.include_router(garden.router)
    app.include_router(ui.router)
    return app
