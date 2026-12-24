"""Synthetic U-17 session-continuity fixtures for the server tests.

The reference derivation below is written independently of the production module (from
Contract §12.4.1's canonical formula) so the marker tests compare the server's output
against the normative construction, not against itself. Everything is local: isolated
per-test databases, a FakeTelegram transport and a FakeMailer; no provider or network.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
from uuid import UUID

import sqlalchemy as sa

from house_helper.persistence.authn import hash_secret
from house_helper.persistence.models import Session as LoginSession
from house_helper.web.session_continuity import ContinuityKey

FORMAT = "X-HH-Identity-Format"
APPLIED = "X-HH-Identity-Format-Applied"
CONTINUITY = "X-HH-Session-Continuity"
CONTINUITY_TOKEN = "string-v1-continuity"
EXACT_TOKEN = "string-v1"

KEY_ID = "k1"
KEY_BYTES = bytes(range(32))
KEY_ENCODED = base64.urlsafe_b64encode(KEY_BYTES).rstrip(b"=").decode("ascii")

OTHER_KEY_ID = "k2"
OTHER_KEY_BYTES = bytes(range(1, 33))
OTHER_KEY_ENCODED = base64.urlsafe_b64encode(OTHER_KEY_BYTES).rstrip(b"=").decode("ascii")

MARKER = re.compile(r"c1\.[a-z0-9][a-z0-9_-]{0,15}\.[A-Za-z0-9_-]{43}")
CORRELATION = re.compile(r"hh-[0-9a-f]{16}")


def key(key_id: str = KEY_ID, raw: bytes = KEY_BYTES) -> ContinuityKey:
    return ContinuityKey(key_id, raw)


def other_key() -> ContinuityKey:
    return ContinuityKey(OTHER_KEY_ID, OTHER_KEY_BYTES)


def reference_marker(
    key_id: str, raw: bytes, session_id: UUID, user_id: UUID
) -> str:
    """The Contract §12.4.1 marker, computed here independently of server code."""
    message = (
        b"hh.session-continuity.v1\x00"
        + key_id.encode("ascii")
        + b"\x00"
        + session_id.bytes
        + user_id.bytes
    )
    mac = hmac.new(raw, message, hashlib.sha256).digest()
    encoded = base64.urlsafe_b64encode(mac).rstrip(b"=").decode("ascii")
    return f"c1.{key_id}.{encoded}"


def unequal_canonical_marker(marker: str) -> str:
    """A different but canonically spelled marker (always well-formed, unequal 409)."""
    prefix, mac = marker.rsplit(".", 1)
    # Mutate the first MAC character; the 43rd character (which carries the unused
    # trailing bits) stays untouched, so the result remains canonical base64url.
    replacement = "B" if mac[0] != "B" else "C"
    return f"{prefix}.{replacement}{mac[1:]}"


def noncanonical_marker(key_id: str = KEY_ID) -> str:
    """43 characters in the right alphabet with non-zero unused trailing bits.

    ``B`` is base64url index 1; the last character of a 32-byte MAC must be a multiple
    of 4 (only four significant bits), so this spelling is noncanonical and is refused
    as 400 invalid_request before comparison.
    """
    return f"c1.{key_id}." + "A" * 42 + "B"


def session_of(harness, client):
    """The live session row behind `client`'s cookie."""
    token = client.cookies.get(
        getattr(harness.settings, "session_cookie_name", "__Host-hh_session")
    )
    assert token, "the client has no session cookie"
    with harness.factory() as db:
        return db.scalars(
            sa.select(LoginSession).where(LoginSession.token_hash == hash_secret(token))
        ).one()


async def me_body(harness, client) -> dict:
    response = await client.get("/auth/me")
    assert response.status_code == 200, response.text
    return response.json()


async def active_marker(harness, client=None) -> str:
    body = await me_body(harness, client or harness.client)
    marker = body["session_continuity"]
    assert MARKER.fullmatch(marker), marker
    return marker


def continuity_headers(
    user_id,
    marker: str | None,
    *,
    key: str | None = None,
    origin: str | None = None,
    token: str | None = CONTINUITY_TOKEN,
    extra: dict[str, str] | None = None,
) -> dict[str, str] | list[tuple[str, str]]:
    headers: dict[str, str] = {}
    if token is not None:
        headers[FORMAT] = token
    if user_id is not None:
        headers["X-Expected-User"] = str(user_id)
    if marker is not None:
        headers[CONTINUITY] = marker
    if origin is not None:
        headers["Origin"] = origin
    if key is not None:
        headers["Idempotency-Key"] = key
    if extra:
        headers.update(extra)
    return headers


def assert_confirmed_continuity(response) -> None:
    assert response.headers.get(APPLIED) == CONTINUITY_TOKEN, response.headers
    assert "X-HH-Identity-Format" in response.headers.get("vary", ""), response.headers
    assert response.headers.get("cache-control") == "no-store"
    assert response.headers.get("referrer-policy") == "no-referrer"
    assert CORRELATION.fullmatch(response.headers["x-correlation-id"])
    assert CONTINUITY not in response.headers


def assert_unconfirmed(response) -> None:
    assert APPLIED not in response.headers
    assert CONTINUITY not in response.headers


CONTINUITY_ERRORS = {
    "session_continuity_mismatch": (
        409,
        "Сессия изменилась. Обновите страницу.",
        False,
    ),
    "continuity_unavailable": (
        503,
        "Проверка сессии сейчас недоступна. Попробуйте еще раз чуть позже.",
        True,
    ),
    "invalid_identity_format": (400, "Формат идентификаторов указан неверно.", False),
    "unsupported_identity_format": (
        400,
        "Этот формат идентификаторов не поддерживается.",
        False,
    ),
    "identity_guard_required": (
        400,
        "В запросе нет обязательного признака формата идентификаторов.",
        False,
    ),
    "invalid_request": (400, "Запрос не удалось разобрать.", False),
    "session_mismatch": (409, "Сессия не совпадает с ожидаемым аккаунтом.", False),
}


def assert_error(
    response,
    code: str,
    *,
    applied: str | None = None,
    correlation: bool = True,
) -> dict:
    status, message, retryable = CONTINUITY_ERRORS[code]
    assert response.status_code == status, (code, response.text)
    body = response.json()
    assert set(body) == {"detail", "message", "retryable", "correlation_id"}, body
    assert body["detail"] == code
    assert body["message"] == message
    assert body["retryable"] is retryable
    if correlation:
        assert CORRELATION.fullmatch(body["correlation_id"])
        assert body["correlation_id"] == response.headers["x-correlation-id"]
    assert "retry_after_seconds" not in body
    assert "Retry-After" not in response.headers
    assert response.headers.get("cache-control") == "no-store"
    assert response.headers.get("referrer-policy") == "no-referrer"
    assert response.headers.get("content-type", "").startswith("application/json")
    if applied is None:
        assert APPLIED not in response.headers
    else:
        assert response.headers.get(APPLIED) == applied
        assert "X-HH-Identity-Format" in response.headers.get("vary", "")
    assert CONTINUITY not in response.headers
    return body
