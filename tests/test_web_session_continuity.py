"""PP-01-A2-3 U-17 server foundation: independent continuity key, marker and auth flows.

These are server-side tests of the bounded U-17 foundation on the real application, real
migrated per-test databases and synthetic Telegram/email fixtures. No provider, network
or browser is involved. They pin:

* independent key configuration and canonical marker derivation (Contract §12.4.1);
* authenticated ``/auth/me`` marker delivery and its absence on 401/503/config-off;
* ``string-v1-continuity`` negotiation, guards, confirmation and the exact error
  catalogue/precedence (Contract §4, §5, §7.6);
* preservation of legacy/``string-v1`` behavior and the credential cookie;
* server-side Telegram-only authentication (ordinary, invitation, bot listener disabled)
  and optional email magic-link fallback, each with a valid marker.
"""

from __future__ import annotations

import logging
from uuid import UUID

import pytest
import sqlalchemy as sa

from house_helper.persistence.models import Conversation
from house_helper.persistence.models import IdentityLink as IdentityLinkModel
from house_helper.web import session_continuity
from house_helper.web.diagnostics import CATALOGUE, CONTINUITY_CATALOGUE
from house_helper.web.settings import (
    DATABASE_URL_ENV,
    SESSION_CONTINUITY_KEY_ENV,
    SESSION_CONTINUITY_KEY_ID_ENV,
    WebConfigError,
    WebSettings,
    load_web_settings,
)
from tests import backend_support
from tests.auth_support import (
    ORIGIN,
    SUBJECT,
    app_log_text,
    auth_app,
    begin_sign_in,
    cookie_attributes,
    database_text,
    logout_as,
    seed_user,
    sign_in,
)
from tests.continuity_support import (
    APPLIED,
    CONTINUITY,
    CONTINUITY_TOKEN,
    EXACT_TOKEN,
    FORMAT,
    KEY_BYTES,
    KEY_ENCODED,
    KEY_ID,
    MARKER,
    OTHER_KEY_BYTES,
    OTHER_KEY_ID,
    assert_confirmed_continuity,
    assert_error,
    assert_unconfirmed,
    continuity_headers,
    key,
    me_body,
    noncanonical_marker,
    other_key,
    reference_marker,
    session_of,
    unequal_canonical_marker,
)
from tests.email_support import ADDRESS, email_app
from tests.invite_support import MOTHER_SUB, enroll, entries_of, follow
from tests.chat_support import ScriptedBackend, chat_app, error_of, log_text, post_headers

pytestmark = pytest.mark.asyncio

DB = "sqlite:///unused.db"
SESSION_COOKIE = "__Host-hh_session"
PRIVATE = {"cache-control": "no-store", "referrer-policy": "no-referrer"}


def _continuity_env(key_id=KEY_ID, encoded=KEY_ENCODED):
    return {
        DATABASE_URL_ENV: DB,
        SESSION_CONTINUITY_KEY_ID_ENV: key_id,
        SESSION_CONTINUITY_KEY_ENV: encoded,
    }


# --- independent key configuration and canonical derivation ----------------------------


def test_the_contract_derivation_matches_an_independent_reference_and_has_one_shape():
    session_id = UUID("12345678-1234-4234-8234-123456789abc")
    user_id = UUID("87654321-4321-4321-8321-cba987654321")
    marker = session_continuity.derive_marker(key(), session_id, user_id)

    assert marker == reference_marker(KEY_ID, KEY_BYTES, session_id, user_id)
    assert MARKER.fullmatch(marker) and marker.startswith(f"c1.{KEY_ID}.")
    mac = marker.rsplit(".", 1)[1]
    assert len(mac) == 43 and "=" not in mac
    assert session_continuity.is_well_formed_marker(marker)
    assert session_continuity.marker_matches(key(), marker, session_id, user_id)

    # Different session, user, key id or key bytes produce a different marker.
    assert marker != session_continuity.derive_marker(
        key(), UUID("12345678-1234-4234-8234-123456789abd"), user_id
    )
    assert marker != session_continuity.derive_marker(
        key(), session_id, UUID("87654321-4321-4321-8321-cba987654322")
    )
    assert marker != session_continuity.derive_marker(other_key(), session_id, user_id)
    assert marker != session_continuity.derive_marker(
        session_continuity.ContinuityKey(KEY_ID, bytes(range(1, 33))),
        session_id,
        user_id,
    )
    assert not session_continuity.marker_matches(other_key(), marker, session_id, user_id)
    # A well-formed marker with the wrong key id or a changed MAC does not match.
    wrong_id = f"c1.{OTHER_KEY_ID}.{mac}"
    canonical_unequal = unequal_canonical_marker(marker)
    assert session_continuity.is_well_formed_marker(wrong_id)
    assert session_continuity.is_well_formed_marker(canonical_unequal)
    assert not session_continuity.marker_matches(key(), wrong_id, session_id, user_id)
    assert not session_continuity.marker_matches(
        key(), canonical_unequal, session_id, user_id
    )
    # A 43-character noncanonical base64url spelling is malformed, never compared.
    noncanonical = noncanonical_marker(KEY_ID)
    assert len(noncanonical.rsplit(".", 1)[1]) == 43
    assert not session_continuity.is_well_formed_marker(noncanonical)
    assert not session_continuity.marker_matches(
        key(), noncanonical, session_id, user_id
    )
    # The canonical spelling of the same 42 'A' characters (last index multiple of 4)
    # is well formed and simply unequal.
    canonical_tail = f"c1.{KEY_ID}." + "A" * 42 + "E"
    assert session_continuity.is_well_formed_marker(canonical_tail)
    assert not session_continuity.marker_matches(
        key(), canonical_tail, session_id, user_id
    )


@pytest.mark.parametrize(
    "value",
    [
        "",
        "c1",
        "c1.k1",
        "c1.k1.",
        f"c1.{KEY_ID}." + "A" * 42,
        f"c1.{KEY_ID}." + "A" * 44,
        f"c1.{KEY_ID}." + "A" * 43 + "=",
        f"c1.{KEY_ID}." + "A" * 42 + "+",
        f"c1.{KEY_ID}." + "A" * 42 + "/",
        f"c1.{KEY_ID}." + "A" * 42 + "B",  # 43 chars, noncanonical trailing bits
        f"c1.{KEY_ID}." + "A" * 42 + "C",
        f"c1.{KEY_ID}." + "A" * 42 + "D",
        f"C1.{KEY_ID}." + "A" * 43,
        f"c1.{KEY_ID.upper()}." + "A" * 43,
        f"c1.K1." + "A" * 43,
        f" c1.{KEY_ID}." + "A" * 43,
        f"c1.{KEY_ID}." + "A" * 43 + " ",
        f"c1.{KEY_ID}." + "A" * 43 + "\n",
        f"c1.{KEY_ID}." + "A" * 43 + "\t",
        f"c1.{KEY_ID}." + "A" * 43 + "\x00",
        f"c1.{KEY_ID}." + "A" * 43 + "," + f"c1.{KEY_ID}." + "A" * 43,
        "c1.0123456789abcdef0." + "A" * 43,  # key id is 17 characters (max 16)
        "c1.-bad." + "A" * 43,
        "c1.bad id." + "A" * 43,
        b"c1.k1." + b"A" * 43,
        123,
        None,
    ],
)
def test_any_non_canonical_marker_is_refused_before_comparison(value):
    assert not session_continuity.is_well_formed_marker(value)
    assert not session_continuity.marker_matches(
        key(), value, UUID(int=1), UUID(int=2)
    )


def test_both_settings_together_enable_continuity_and_either_unset_disables_it():
    assert load_web_settings({DATABASE_URL_ENV: DB}).session_continuity is None
    assert load_web_settings(
        {DATABASE_URL_ENV: DB, SESSION_CONTINUITY_KEY_ID_ENV: "", SESSION_CONTINUITY_KEY_ENV: ""}
    ).session_continuity is None

    loaded = load_web_settings(_continuity_env()).session_continuity
    assert loaded == key()
    assert loaded.key_id == KEY_ID and loaded.key == KEY_BYTES
    assert KEY_ENCODED not in repr(loaded) and KEY_BYTES.hex() not in repr(loaded)


@pytest.mark.parametrize(
    "env, missing",
    [
        ({SESSION_CONTINUITY_KEY_ID_ENV: KEY_ID}, SESSION_CONTINUITY_KEY_ENV),
        ({SESSION_CONTINUITY_KEY_ENV: KEY_ENCODED}, SESSION_CONTINUITY_KEY_ID_ENV),
    ],
)
def test_a_partial_configuration_refuses_startup(env, missing):
    with pytest.raises(WebConfigError) as caught:
        load_web_settings({DATABASE_URL_ENV: DB, **env})
    assert missing in str(caught.value)
    assert KEY_ENCODED not in str(caught.value)


@pytest.mark.parametrize(
    "key_id",
    ["A", "k 1", "-k1", "k" * 17, "ключ", "k1\n", "K1", "1" * 16 + "x"],
)
def test_malformed_key_ids_are_refused_without_echoing_the_value(key_id):
    value = f"SECRET-{key_id}-VALUE"
    with pytest.raises(WebConfigError) as caught:
        load_web_settings(_continuity_env(key_id=value, encoded=KEY_ENCODED))
    assert SESSION_CONTINUITY_KEY_ID_ENV in str(caught.value)
    assert value not in str(caught.value)
    assert KEY_ENCODED not in str(caught.value)


@pytest.mark.parametrize(
    "encoded",
    [
        "",
        "A" * 42,
        "A" * 44,
        KEY_ENCODED[:-1],
        KEY_ENCODED + "=",
        KEY_ENCODED[:-1] + "+",
        "SECRET" + "A" * 36,
        "A" * 42 + "B",  # 43 chars but non-canonical trailing bits
    ],
)
def test_a_malformed_or_non_canonical_key_is_refused_without_echoing_it(encoded):
    with pytest.raises(WebConfigError) as caught:
        load_web_settings(_continuity_env(encoded=encoded))
    message = str(caught.value)
    assert SESSION_CONTINUITY_KEY_ENV in message
    if encoded:
        assert encoded not in message
    assert "SECRET" not in message


def test_hand_built_settings_cannot_skip_continuity_key_validation():
    valid = key()
    assert WebSettings(database_url=DB, session_continuity=valid).session_continuity == valid
    with pytest.raises(WebConfigError):
        WebSettings(database_url=DB, session_continuity="not-a-key")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        session_continuity.ContinuityKey("k1", b"short")
    with pytest.raises(ValueError):
        session_continuity.ContinuityKey("BAD", KEY_BYTES)


# --- /auth/me marker delivery -----------------------------------------------------------


async def test_auth_me_delivers_the_marker_only_for_a_live_session_with_key_configured(tmp_path):
    async with auth_app(tmp_path, continuity=key()) as h:
        signed_in = await sign_in(h.client, h.telegram)
        assert signed_in.status_code == 303
        body = await me_body(h, h.client)
        session = session_of(h, h.client)

        assert set(body) == {"user_id", "session_expires_at", "session_continuity"}
        assert body["user_id"] == str(h.user_id) == str(session.user_id)
        assert body["session_continuity"] == reference_marker(
            KEY_ID, KEY_BYTES, session.id, session.user_id
        )
        assert body["session_continuity"] == await session_continuity_marker(h, h.client)
        response = await h.client.get("/auth/me")
        for name, value in PRIVATE.items():
            assert response.headers[name] == value
        assert "set-cookie" not in response.headers
        # The marker is derived, not stored or delivered as a credential.
        marker = body["session_continuity"]
        token = h.client.cookies.get(SESSION_COOKIE)
        assert marker != token
        assert marker != session.token_hash
        assert marker != str(session.id)
        assert marker not in database_text(h)

        # The same session keeps the same marker across requests.
        assert await session_continuity_marker(h, h.client) == marker

        # A second user/session has a different marker.
        other = h.new_client()
        assert (await sign_in(other, h.telegram)).status_code == 303
        other_body = await me_body(h, other)
        assert other_body["session_continuity"] != marker
        assert other_body["session_continuity"] == await session_continuity_marker(h, other)

        # Without a cookie / after logout the 401 carries no marker.
        anonymous = h.new_client()
        refused = await anonymous.get("/auth/me")
        assert refused.status_code == 401
        assert "session_continuity" not in refused.text
        ended = await h.client.post(
            "/auth/logout", headers=logout_as(h.user_id, origin=ORIGIN)
        )
        assert ended.status_code == 204
        after = await h.client.get("/auth/me")
        assert after.status_code == 401 and "session_continuity" not in after.text
        assert marker not in after.text


async def session_continuity_marker(harness, client):
    response = await client.get("/auth/me")
    assert response.status_code == 200
    return response.json()["session_continuity"]


async def test_without_key_material_auth_me_is_unchanged_and_carries_no_marker(tmp_path):
    async with auth_app(tmp_path) as h:
        assert (await sign_in(h.client, h.telegram)).status_code == 303
        body = await me_body(h, h.client)
        assert set(body) == {"user_id", "session_expires_at"}
        assert "session_continuity" not in body


async def test_login_unavailable_503_and_static_page_carry_no_marker(
    tmp_path, database_backend
):
    from house_helper.web.app import create_app
    from tests.web_support import serving

    database = database_backend.new_database(schema="empty", tmp_path=tmp_path)
    app = create_app(
        WebSettings(
            database_url=database.url_text,
            session_continuity=key(),
        )
    )
    try:
        async with serving(app) as client:
            refused = await client.get("/auth/me")
            assert refused.status_code == 503
            assert refused.json() == {"detail": "login_unavailable"}
            assert "session_continuity" not in refused.text
            assert CONTINUITY not in refused.headers
            page = await client.get("/")
            assert page.status_code == 200
            assert "session_continuity" not in page.text
    finally:
        database.close()


# --- negotiation, guards, errors and precedence -----------------------------------------


async def test_matching_continuity_form_is_confirmed_and_string_v1_legacy_stay_unchanged(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(), continuity=key()) as chat:
        marker = await session_continuity_marker(chat.base, chat.client)

        capability = await chat.client.get(
            "/api/conversations",
            headers=continuity_headers(chat.user_id, marker),
        )
        assert capability.status_code == 200, capability.text
        assert_confirmed_continuity(capability)

        created = await chat.client.post(
            "/api/conversations",
            json={"identity_format": CONTINUITY_TOKEN},
            headers=continuity_headers(chat.user_id, marker, origin=ORIGIN),
        )
        assert created.status_code == 201, created.text
        assert_confirmed_continuity(created)
        assert "identity_format" not in created.text

        # string-v1 keeps its exact behavior and needs no marker; a stray continuity
        # header is ignored there and on legacy.
        exact = await chat.client.get(
            "/api/conversations",
            headers={FORMAT: EXACT_TOKEN, "X-Expected-User": str(chat.user_id),
                     CONTINUITY: "garbage"},
        )
        assert exact.status_code == 200
        assert exact.headers.get(APPLIED) == EXACT_TOKEN
        assert CONTINUITY not in exact.headers
        legacy = await chat.client.get(
            "/api/conversations", headers={CONTINUITY: marker}
        )
        assert legacy.status_code == 200
        assert_unconfirmed(legacy)
        assert "X-HH-Identity-Format" in legacy.headers.get("vary", "")


async def test_continuity_guard_refusals_have_the_exact_catalogue_and_no_side_effects(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend(), continuity=key()) as chat:
        marker = await session_continuity_marker(chat.base, chat.client)
        url = "/api/conversations"

        missing = await chat.client.get(
            url, headers=continuity_headers(chat.user_id, None)
        )
        assert_error(missing, "invalid_request", applied=CONTINUITY_TOKEN)

        repeated = await chat.client.get(
            url,
            headers=[
                (FORMAT, CONTINUITY_TOKEN),
                ("X-Expected-User", str(chat.user_id)),
                (CONTINUITY, marker),
                (CONTINUITY, marker),
            ],
        )
        assert_error(repeated, "invalid_request", applied=CONTINUITY_TOKEN)

        malformed_values = [
            "",
            f"c1.{KEY_ID}." + "A" * 42,
            f"c1.{KEY_ID}." + "A" * 44,
            f"c1.{KEY_ID}." + "A" * 43 + "=",
            f"c1.{KEY_ID}." + "A" * 42 + "+",
            noncanonical_marker(),
            f"C1.{KEY_ID}." + "A" * 43,
            f"c1.{KEY_ID.upper()}." + "A" * 43,
            f"c1.{KEY_ID}." + "A" * 43 + "," + marker,
        ]
        for value in malformed_values:
            refused = await chat.client.get(
                url, headers=continuity_headers(chat.user_id, value)
            )
            assert_error(refused, "invalid_request", applied=CONTINUITY_TOKEN)
            if value:
                assert value not in refused.text

        wrong_key = f"c1.{OTHER_KEY_ID}." + marker.rsplit(".", 1)[1]
        wrong_mac = unequal_canonical_marker(marker)
        for value in (wrong_key, wrong_mac):
            refused = await chat.client.get(
                url, headers=continuity_headers(chat.user_id, value)
            )
            assert_error(refused, "session_continuity_mismatch", applied=CONTINUITY_TOKEN)
            assert value not in refused.text
            assert marker not in refused.text

        # Another live session of the same account has a different marker.
        other = chat.base.new_client()
        assert (await sign_in(other, chat.base.telegram)).status_code == 303
        other_marker = await session_continuity_marker(chat.base, other)
        assert other_marker != marker
        crossed = await chat.client.get(
            url, headers=continuity_headers(chat.user_id, other_marker)
        )
        assert_error(crossed, "session_continuity_mismatch", applied=CONTINUITY_TOKEN)

        # No conversation was created by any refusal.
        assert chat.rows(Conversation) == []


async def test_noncanonical_marker_is_400_before_comparison_and_canonical_unequal_is_409(
    tmp_path, monkeypatch
):
    async with chat_app(tmp_path, ScriptedBackend(), continuity=key()) as chat:
        marker = await session_continuity_marker(chat.base, chat.client)
        comparisons = []
        real = session_continuity.marker_matches

        def spy(*args, **kwargs):
            comparisons.append((args, kwargs))
            return real(*args, **kwargs)

        monkeypatch.setattr(session_continuity, "marker_matches", spy)

        noncanonical = await chat.client.get(
            "/api/conversations",
            headers=continuity_headers(chat.user_id, noncanonical_marker()),
        )
        assert_error(noncanonical, "invalid_request", applied=CONTINUITY_TOKEN)
        assert comparisons == [], "a noncanonical marker must not reach comparison"

        canonical = await chat.client.get(
            "/api/conversations",
            headers=continuity_headers(
                chat.user_id, unequal_canonical_marker(marker)
            ),
        )
        assert_error(
            canonical, "session_continuity_mismatch", applied=CONTINUITY_TOKEN
        )
        assert len(comparisons) == 1
        assert comparisons[0][0][1] == unequal_canonical_marker(marker)


async def test_continuity_unavailable_is_503_retryable_without_retry_fields(tmp_path):
    async with chat_app(tmp_path, ScriptedBackend()) as chat:  # no key configured
        body = await me_body(chat.base, chat.client)
        assert "session_continuity" not in body
        well_formed = f"c1.{KEY_ID}." + "A" * 43
        for marker in (well_formed, None):
            refused = await chat.client.get(
                "/api/conversations",
                headers=continuity_headers(chat.user_id, marker),
            )
            assert_error(refused, "continuity_unavailable", applied=CONTINUITY_TOKEN)
            assert "Retry-After" not in refused.headers
            assert "retry_after_seconds" not in refused.json()
            if marker:
                assert marker not in refused.text

        # Expected-user precedes continuity availability, while availability precedes
        # route/path/marker handling.
        precedence = await chat.client.get(
            "/api/conversations", headers={FORMAT: CONTINUITY_TOKEN}
        )
        assert_error(precedence, "invalid_request", applied=CONTINUITY_TOKEN)
        before_path = await chat.client.get(
            "/api/conversations/not-a-uuid/messages",
            headers=continuity_headers(chat.user_id, None),
        )
        assert_error(before_path, "continuity_unavailable", applied=CONTINUITY_TOKEN)

        # legacy and string-v1 are unaffected.
        assert (await chat.client.get("/api/conversations")).status_code == 200
        assert (
            await chat.client.get(
                "/api/conversations",
                headers={FORMAT: EXACT_TOKEN, "X-Expected-User": str(chat.user_id)},
            )
        ).status_code == 200


async def test_refusal_precedence_is_exact_origin_auth_negotiation_expected_continuity_route(
    tmp_path,
):
    async with chat_app(tmp_path, ScriptedBackend(), continuity=key()) as chat:
        marker = await session_continuity_marker(chat.base, chat.client)
        bad_marker = unequal_canonical_marker(marker)
        anonymous = chat.base.new_client()

        # Origin precedes authentication and negotiation on a write.
        foreign = await chat.client.post(
            "/api/conversations",
            json={"identity_format": CONTINUITY_TOKEN},
            headers=continuity_headers(
                chat.user_id, bad_marker, origin="https://evil.example"
            ),
        )
        assert foreign.status_code == 403 and error_of(foreign)["detail"] == "forbidden_origin"
        assert_unconfirmed(foreign)

        # Authentication precedes negotiation and continuity; marker alone grants nothing.
        no_session = await anonymous.get(
            "/api/conversations", headers=continuity_headers(chat.user_id, marker)
        )
        assert no_session.status_code == 401 and error_of(no_session)["detail"] == "not_authenticated"
        assert_unconfirmed(no_session)
        marker_only = await anonymous.get("/auth/me", headers={CONTINUITY: marker})
        assert marker_only.status_code == 401

        # Negotiation precedes expected-user.
        malformed = await chat.client.get(
            "/api/conversations", headers={FORMAT: "bad token"}
        )
        assert_error(malformed, "invalid_identity_format")
        unsupported = await chat.client.get(
            "/api/conversations", headers={FORMAT: "string-v2"}
        )
        assert_error(unsupported, "unsupported_identity_format")
        repeated = await chat.client.get(
            "/api/conversations",
            headers=[(FORMAT, CONTINUITY_TOKEN), (FORMAT, CONTINUITY_TOKEN)],
        )
        assert_error(repeated, "invalid_identity_format")

        # Expected-user precedes continuity availability and marker validation.
        missing_expected = await chat.client.get(
            "/api/conversations",
            headers={FORMAT: CONTINUITY_TOKEN, CONTINUITY: bad_marker},
        )
        assert_error(missing_expected, "invalid_request", applied=CONTINUITY_TOKEN)
        wrong_expected = await chat.client.get(
            "/api/conversations",
            headers=continuity_headers("00000000-0000-4000-8000-000000000000", None),
        )
        assert_error(wrong_expected, "session_mismatch", applied=CONTINUITY_TOKEN)

        # Continuity guard precedes route/path/body handling.
        before_body = await chat.client.post(
            "/api/conversations",
            content=b"not json",
            headers=continuity_headers(
                chat.user_id,
                bad_marker,
                origin=ORIGIN,
                extra={"Content-Type": "text/plain"},
            ),
        )
        assert_error(before_body, "session_continuity_mismatch", applied=CONTINUITY_TOKEN)
        before_path = await chat.client.get(
            "/api/conversations/not-a-uuid/messages",
            headers=continuity_headers(chat.user_id, bad_marker),
        )
        assert_error(before_path, "session_continuity_mismatch", applied=CONTINUITY_TOKEN)
        missing_before_path = await chat.client.get(
            "/api/conversations/not-a-uuid/messages",
            headers=continuity_headers(chat.user_id, None),
        )
        assert_error(missing_before_path, "invalid_request", applied=CONTINUITY_TOKEN)

        # Body parsing precedes the strict body guard; a missing/wrong guard is
        # identity_guard_required before any mutation.
        missing_guard = await chat.client.post(
            "/api/conversations",
            json={},
            headers=continuity_headers(chat.user_id, marker, origin=ORIGIN),
        )
        assert_error(missing_guard, "identity_guard_required", applied=CONTINUITY_TOKEN)
        wrong_guard = await chat.client.post(
            "/api/conversations",
            json={"identity_format": EXACT_TOKEN},
            headers=continuity_headers(chat.user_id, marker, origin=ORIGIN),
        )
        assert_error(wrong_guard, "identity_guard_required", applied=CONTINUITY_TOKEN)
        malformed_body = await chat.client.post(
            "/api/conversations",
            content=b"{",
            headers=continuity_headers(
                chat.user_id,
                marker,
                origin=ORIGIN,
                extra={"Content-Type": "application/json"},
            ),
        )
        assert_error(malformed_body, "invalid_request", applied=CONTINUITY_TOKEN)


async def test_competing_failures_resolve_in_the_frozen_precedence_order(tmp_path):
    from uuid import uuid4

    async with chat_app(tmp_path, ScriptedBackend(), continuity=key()) as chat:
        marker = await session_continuity_marker(chat.base, chat.client)
        canonical_unequal = unequal_canonical_marker(marker)
        noncanonical = noncanonical_marker()
        anonymous = chat.base.new_client()
        json_content = {"Content-Type": "application/json"}

        # Origin wins over authentication, negotiation, expected-user, continuity,
        # path/body and guard all failing at once.
        foreign = await chat.client.post(
            "/api/conversations",
            content=b"{",
            headers={
                FORMAT: "bad token",
                "X-Expected-User": "not-a-uuid",
                CONTINUITY: "bad",
                "Origin": "https://evil.example",
                **json_content,
            },
        )
        assert foreign.status_code == 403
        assert error_of(foreign)["detail"] == "forbidden_origin"
        assert_unconfirmed(foreign)

        # Authentication wins over negotiation, continuity, path and body.
        no_session = await anonymous.get(
            "/api/conversations/not-a-uuid/messages",
            headers={FORMAT: "bad token", CONTINUITY: noncanonical},
        )
        assert no_session.status_code == 401
        assert error_of(no_session)["detail"] == "not_authenticated"
        assert_unconfirmed(no_session)

        # Negotiation wins over expected-user, continuity, path and body.
        for token, code in (
            ("bad token", "invalid_identity_format"),
            ("string-v2", "unsupported_identity_format"),
        ):
            refused = await chat.client.get(
                "/api/conversations/not-a-uuid/messages",
                headers={FORMAT: token, CONTINUITY: noncanonical},
            )
            assert_error(refused, code)

        # Expected-user wins over continuity, marker validity, path and body.
        missing_expected = await chat.client.post(
            "/api/conversations",
            content=b"{",
            headers={
                FORMAT: CONTINUITY_TOKEN,
                CONTINUITY: noncanonical,
                "Origin": ORIGIN,
                **json_content,
            },
        )
        assert_error(
            missing_expected, "invalid_request", applied=CONTINUITY_TOKEN
        )
        wrong_expected = await chat.client.post(
            "/api/conversations",
            content=b"{",
            headers=continuity_headers(
                str(uuid4()),
                noncanonical,
                origin=ORIGIN,
                extra=json_content,
            ),
        )
        assert_error(wrong_expected, "session_mismatch", applied=CONTINUITY_TOKEN)

        # Continuity guard wins over route/path/body/guard.
        for supplied, code in (
            (None, "invalid_request"),
            (noncanonical, "invalid_request"),
            (canonical_unequal, "session_continuity_mismatch"),
        ):
            refused = await chat.client.post(
                "/api/conversations",
                content=b"{",
                headers=continuity_headers(
                    chat.user_id,
                    supplied,
                    origin=ORIGIN,
                    extra=json_content,
                ),
            )
            assert_error(refused, code, applied=CONTINUITY_TOKEN)
            malformed_path = await chat.client.get(
                "/api/conversations/not-a-uuid/messages",
                headers=continuity_headers(chat.user_id, supplied),
            )
            assert_error(malformed_path, code, applied=CONTINUITY_TOKEN)

        # With a valid marker, path/body errors precede the strict guard.
        path_error = await chat.client.get(
            "/api/conversations/not-a-uuid/messages",
            headers=continuity_headers(chat.user_id, marker),
        )
        assert path_error.status_code == 404
        assert error_of(path_error)["detail"] == "conversation_not_found"
        assert_confirmed_continuity(path_error)

        body_error = await chat.client.post(
            "/api/conversations",
            content=b"{",
            headers=continuity_headers(
                chat.user_id,
                marker,
                origin=ORIGIN,
                extra=json_content,
            ),
        )
        assert_error(body_error, "invalid_request", applied=CONTINUITY_TOKEN)

        # The strict guard precedes field/domain validation.
        guard_first = await chat.client.post(
            "/api/conversations",
            json={"bogus": 1},
            headers=continuity_headers(chat.user_id, marker, origin=ORIGIN),
        )
        assert_error(guard_first, "identity_guard_required", applied=CONTINUITY_TOKEN)

        # Profile: body parsing before guard, guard before _changes, then field errors.
        profile_body = await chat.client.patch(
            "/api/profile",
            content=b"{",
            headers=continuity_headers(
                chat.user_id,
                marker,
                origin=ORIGIN,
                extra=json_content,
            ),
        )
        assert_error(profile_body, "invalid_request", applied=CONTINUITY_TOKEN)
        profile_guard = await chat.client.patch(
            "/api/profile",
            json={"display_name": ""},
            headers=continuity_headers(chat.user_id, marker, origin=ORIGIN),
        )
        assert_error(profile_guard, "identity_guard_required", applied=CONTINUITY_TOKEN)
        profile_field = await chat.client.patch(
            "/api/profile",
            json={"identity_format": CONTINUITY_TOKEN, "display_name": ""},
            headers=continuity_headers(chat.user_id, marker, origin=ORIGIN),
        )
        assert profile_field.status_code == 400
        assert error_of(profile_field)["detail"] == "invalid_display_name"
        assert_confirmed_continuity(profile_field)

        # Turn submission: body parsing before guard, guard before key/field validation,
        # then the existing key-before-message-field order.
        conversation = await chat.create()
        url = f"/api/conversations/{conversation}/messages"
        turn_body = await chat.client.post(
            url,
            content=b"{",
            headers=continuity_headers(
                chat.user_id,
                marker,
                origin=ORIGIN,
                extra=json_content,
            ),
        )
        assert_error(turn_body, "invalid_request", applied=CONTINUITY_TOKEN)
        turn_guard = await chat.client.post(
            url,
            json={},
            headers=continuity_headers(chat.user_id, marker, origin=ORIGIN),
        )
        assert_error(turn_guard, "identity_guard_required", applied=CONTINUITY_TOKEN)
        turn_key = await chat.client.post(
            url,
            json={"identity_format": CONTINUITY_TOKEN, "text": ""},
            headers=continuity_headers(chat.user_id, marker, origin=ORIGIN),
        )
        assert turn_key.status_code == 400
        assert error_of(turn_key)["detail"] == "idempotency_key_required"
        assert_confirmed_continuity(turn_key)


async def test_continuity_codes_are_exact_only_and_never_expand_the_legacy_catalogue():
    assert "session_continuity_mismatch" in CONTINUITY_CATALOGUE
    assert "continuity_unavailable" in CONTINUITY_CATALOGUE
    assert "session_continuity_mismatch" not in CATALOGUE
    assert "continuity_unavailable" not in CATALOGUE
    mismatch = CONTINUITY_CATALOGUE["session_continuity_mismatch"]
    unavailable = CONTINUITY_CATALOGUE["continuity_unavailable"]
    assert (mismatch.status, mismatch.message, mismatch.retryable) == (
        409,
        "Сессия изменилась. Обновите страницу.",
        False,
    )
    assert (unavailable.status, unavailable.message, unavailable.retryable) == (
        503,
        "Проверка сессии сейчас недоступна. Попробуйте еще раз чуть позже.",
        True,
    )


async def test_marker_key_and_credentials_never_leak_to_logs_or_error_responses(tmp_path, caplog):
    caplog.set_level(logging.DEBUG)
    async with chat_app(tmp_path, ScriptedBackend(), continuity=key()) as chat:
        marker = await session_continuity_marker(chat.base, chat.client)
        session = session_of(chat.base, chat.client)
        token = chat.client.cookies.get(SESSION_COOKIE)
        supplied = unequal_canonical_marker(marker)

        response = await chat.client.get(
            "/api/conversations",
            headers=continuity_headers(chat.user_id, supplied),
        )
        assert_error(response, "session_continuity_mismatch", applied=CONTINUITY_TOKEN)
        logged = app_log_text(caplog) + "\n" + log_text(caplog)
        surfaces = response.text + "\n" + "\n".join(
            f"{name}: {value}" for name, value in response.headers.multi_items()
        )
        for secret in (
            supplied,
            marker,
            KEY_ENCODED,
            KEY_BYTES.hex(),
            token,
            session.token_hash,
            str(session.id),
            CONTINUITY,
        ):
            assert secret not in logged, secret
            assert secret not in surfaces, secret
        assert marker not in response.text
        assert CONTINUITY not in response.headers

        # The only marker delivery is the authenticated /auth/me 200 body.
        me = await chat.client.get("/auth/me")
        assert me.status_code == 200 and me.json()["session_continuity"] == marker
        assert CONTINUITY not in me.headers
        # Login redirect and static shell carry no marker.
        fresh = chat.base.new_client()
        started = await begin_sign_in(fresh)
        assert marker not in started.text
        assert all(marker not in value for _, value in started.headers.multi_items())
        assert marker not in started.headers.get("location", "")


async def test_continuity_marker_refusal_on_a_mutation_has_zero_side_effects_and_no_provider_call(
    tmp_path,
):
    from house_helper.persistence.models import Conversation, TurnRequest

    async with chat_app(
        tmp_path, ScriptedBackend(), continuity=key()
    ) as chat:
        marker = await session_continuity_marker(chat.base, chat.client)
        bad_marker = unequal_canonical_marker(marker)
        variants = (
            (None, "invalid_request"),
            (noncanonical_marker(), "invalid_request"),
            (bad_marker, "session_continuity_mismatch"),
        )
        for supplied, code in variants:
            refused = await chat.client.post(
                "/api/conversations",
                json={"identity_format": CONTINUITY_TOKEN},
                headers=continuity_headers(
                    chat.user_id, supplied, origin=ORIGIN
                ),
            )
            assert_error(refused, code, applied=CONTINUITY_TOKEN)
            assert chat.rows(Conversation) == []
        assert chat.backend.calls == 0

        created = await chat.client.post(
            "/api/conversations",
            json={"identity_format": CONTINUITY_TOKEN},
            headers=continuity_headers(chat.user_id, marker, origin=ORIGIN),
        )
        assert created.status_code == 201
        conversation = created.json()["id"]
        for supplied, code in variants:
            refused = await chat.client.post(
                f"/api/conversations/{conversation}/messages",
                json={"identity_format": CONTINUITY_TOKEN, "text": "привет"},
                headers=continuity_headers(
                    chat.user_id,
                    supplied,
                    origin=ORIGIN,
                    key="marker-refusal",
                ),
            )
            assert_error(refused, code, applied=CONTINUITY_TOKEN)
        assert chat.rows(TurnRequest) == []
        assert chat.backend.calls == 0
        assert len(chat.rows(Conversation)) == 1


async def test_invalid_expired_or_revoked_session_fails_before_marker_guard(tmp_path):
    async with auth_app(tmp_path, continuity=key()) as h:
        assert (await sign_in(h.client, h.telegram)).status_code == 303
        marker = await session_continuity_marker(h, h.client)
        url = "/api/conversations"
        headers = continuity_headers(h.user_id, marker)

        # Expired session -> 401 not_authenticated, no applied confirmation.
        h.clock.advance(days=15)
        expired = await h.client.get(url, headers=headers)
        assert expired.status_code == 401 and error_of(expired)["detail"] == "not_authenticated"
        assert_unconfirmed(expired)

        # Fresh session, then logout: old cookie/marker is 401.
        assert (await sign_in(h.client, h.telegram)).status_code == 303
        new_marker = await session_continuity_marker(h, h.client)
        ended = await h.client.post(
            "/auth/logout", headers=logout_as(h.user_id, origin=ORIGIN)
        )
        assert ended.status_code == 204
        revoked = await h.client.get(
            url, headers=continuity_headers(h.user_id, new_marker)
        )
        assert revoked.status_code == 401 and error_of(revoked)["detail"] == "not_authenticated"
        assert_unconfirmed(revoked)

        # A different account session with a valid marker still gets session_mismatch on
        # expected-user, and the marker is not treated as an owner identifier.
        other_id = seed_user(h.factory, subject="7770001112223334446", display_name="Другой")
        assert other_id != h.user_id
        other = h.new_client()
        assert (await sign_in(other, h.telegram, "7770001112223334446")).status_code == 303
        other_marker = await session_continuity_marker(h, other)
        spoof = await other.get(url, headers=continuity_headers(h.user_id, other_marker))
        assert_error(spoof, "session_mismatch", applied=CONTINUITY_TOKEN)


# --- key rotation and restart stability -------------------------------------------------


async def test_restart_with_the_same_key_is_stable_and_rotation_fails_old_markers_closed(tmp_path):
    async with auth_app(tmp_path, continuity=key()) as first:
        assert (await sign_in(first.client, first.telegram)).status_code == 303
        marker = await session_continuity_marker(first, first.client)
        token = first.client.cookies.get(SESSION_COOKIE)
        database = first.database
        user_id = first.user_id

    async with auth_app(
        tmp_path, continuity=key(), seed=False, database=database
    ) as restarted:
        client = restarted.new_client()
        client.cookies.set(SESSION_COOKIE, token, domain="kitchen.example.test", path="/")
        assert await session_continuity_marker(restarted, client) == marker
        assert (
            await client.get(
                "/api/conversations", headers=continuity_headers(user_id, marker)
            )
        ).status_code == 200

    async with auth_app(
        tmp_path, continuity=other_key(), seed=False, database=database
    ) as rotated:
        client = rotated.new_client()
        client.cookies.set(SESSION_COOKIE, token, domain="kitchen.example.test", path="/")
        new_marker = await session_continuity_marker(rotated, client)
        assert new_marker != marker
        assert new_marker.startswith(f"c1.{OTHER_KEY_ID}.")
        old = await client.get(
            "/api/conversations",
            headers=continuity_headers(user_id, marker),
        )
        assert_error(old, "session_continuity_mismatch", applied=CONTINUITY_TOKEN)
        fresh = await client.get(
            "/api/conversations",
            headers=continuity_headers(user_id, new_marker),
        )
        assert fresh.status_code == 200
        assert_confirmed_continuity(fresh)


# --- server-side authentication verification (Telegram-only, invitation, bot-off, email) --


async def test_telegram_only_ordinary_login_without_email_gets_marker_and_continuity(tmp_path):
    async with auth_app(tmp_path, continuity=key()) as h:
        assert h.app.state.email is None  # email login is not configured at all
        response = await sign_in(h.client, h.telegram)
        assert response.status_code == 303 and response.headers["location"] == "/"
        cookie = cookie_attributes(response, SESSION_COOKIE)
        assert cookie["httponly"] is True and cookie["secure"] is True
        assert cookie["samesite"].lower() == "lax" and cookie["path"] == "/"
        assert "domain" not in cookie

        body = await me_body(h, h.client)
        session = session_of(h, h.client)
        assert body["session_continuity"] == reference_marker(
            KEY_ID, KEY_BYTES, session.id, session.user_id
        )
        with h.factory() as db:
            assert [link.provider for link in db.scalars(sa.select(IdentityLinkModel))] == [
                "telegram"
            ]
        listed = await h.client.get(
            "/api/conversations",
            headers=continuity_headers(h.user_id, body["session_continuity"]),
        )
        assert listed.status_code == 200
        assert_confirmed_continuity(listed)

        # A second Telegram login gives a different session/marker; the new browser
        # refuses the old marker before any side effect, while the old session keeps
        # working with its own marker (old legitimately authenticated requests).
        second = h.new_client()
        assert (await sign_in(second, h.telegram)).status_code == 303
        second_marker = await session_continuity_marker(h, second)
        assert second_marker != body["session_continuity"]
        crossed = await second.get(
            "/api/conversations",
            headers=continuity_headers(h.user_id, body["session_continuity"]),
        )
        assert_error(crossed, "session_continuity_mismatch", applied=CONTINUITY_TOKEN)
        old_still = await h.client.get(
            "/api/conversations",
            headers=continuity_headers(h.user_id, body["session_continuity"]),
        )
        assert old_still.status_code == 200
        assert_confirmed_continuity(old_still)
        assert (
            await second.get(
                "/api/conversations",
                headers=continuity_headers(h.user_id, second_marker),
            )
        ).status_code == 200


async def test_invitation_enrollment_without_email_gets_a_valid_marker_and_continuity(tmp_path):
    async with auth_app(tmp_path, continuity=key(), seed=False) as h:
        assert h.app.state.email is None
        mother = enroll(h)
        callback = await follow(h.client, h.telegram, mother, MOTHER_SUB)
        assert callback.status_code == 303
        assert callback.headers["location"] == "/auth/invite/done"

        body = await me_body(h, h.client)
        session = session_of(h, h.client)
        assert body["user_id"] == str(mother.user_id) == str(session.user_id)
        assert body["session_continuity"] == reference_marker(
            KEY_ID, KEY_BYTES, session.id, session.user_id
        )
        assert entries_of(h, mother.user_id) == [("telegram", MOTHER_SUB, False)]
        listed = await h.client.get(
            "/api/conversations",
            headers=continuity_headers(mother.user_id, body["session_continuity"]),
        )
        assert listed.status_code == 200
        assert_confirmed_continuity(listed)


async def test_telegram_oidc_with_bot_listener_disabled_gets_marker_and_continuity(tmp_path):
    async with auth_app(tmp_path, continuity=key(), bot_settings=None) as h:
        assert h.app.state.telegram is None  # no Bot API listener, no bot token needed
        assert (await sign_in(h.client, h.telegram)).status_code == 303
        marker = await session_continuity_marker(h, h.client)
        listed = await h.client.get(
            "/api/conversations", headers=continuity_headers(h.user_id, marker)
        )
        assert listed.status_code == 200
        assert_confirmed_continuity(listed)


async def test_optional_email_magic_link_fallback_gets_an_independent_marker(tmp_path):
    async with email_app(tmp_path, continuity=key()) as h:
        # Telegram login unconfigured; email works independently.
        assert h.app.state.auth.telegram_enabled is False
        assert h.app.state.email is not None
        response = await h.sign_in()
        assert response.status_code == 303
        body = await me_body(h, h.client)
        session = session_of(h, h.client)
        assert body["session_continuity"] == reference_marker(
            KEY_ID, KEY_BYTES, session.id, session.user_id
        )
        listed = await h.client.get(
            "/api/conversations",
            headers=continuity_headers(h.user_id, body["session_continuity"]),
        )
        assert listed.status_code == 200
        assert_confirmed_continuity(listed)


async def test_both_login_methods_each_get_a_new_session_and_marker_with_no_cross_method_shortcut(
    tmp_path,
):
    from house_helper.persistence.allowlist import allow
    from house_helper.persistence.models import User

    async with email_app(tmp_path, telegram=True, continuity=key()) as h:
        assert h.app.state.email is not None and h.app.state.auth.telegram_enabled
        with h.factory() as db, db.begin():
            user = db.get(User, h.user_id)
            allow(db, user, "telegram", SUBJECT)

        # Email sign-in in browser A.
        email_client = h.new_client()
        assert (await h.sign_in(email_client)).status_code == 303
        email_marker = await session_continuity_marker(h, email_client)

        # Telegram sign-in of the same account in browser B.
        telegram_client = h.new_client()
        assert (await sign_in(telegram_client, h.telegram, SUBJECT)).status_code == 303
        telegram_marker = await session_continuity_marker(h, telegram_client)
        assert telegram_marker != email_marker
        assert telegram_marker.startswith("c1.k1.")

        # Neither marker works with the other method's session cookie.
        for client, marker in (
            (email_client, telegram_marker),
            (telegram_client, email_marker),
        ):
            refused = await client.get(
                "/api/conversations",
                headers=continuity_headers(h.user_id, marker),
            )
            assert_error(refused, "session_continuity_mismatch", applied=CONTINUITY_TOKEN)

        # Logout then login changes the marker; no same-account restore by UUID.
        ended = await email_client.post(
            "/auth/logout", headers=logout_as(h.user_id, origin=ORIGIN)
        )
        assert ended.status_code == 204
        assert (await email_client.get("/auth/me")).status_code == 401
        # The email link has its own request cooldown; a fresh login is a new session.
        h.clock.advance(minutes=15)
        assert (await h.sign_in(email_client)).status_code == 303
        relogin_marker = await session_continuity_marker(h, email_client)
        assert relogin_marker != email_marker
        assert (
            await email_client.get(
                "/api/conversations",
                headers=continuity_headers(h.user_id, email_marker),
            )
        ).status_code == 409
