"""U-17 server foundation: the independent session-continuity key and its marker.

The marker is a non-authenticating correlation value derived from the live session row
under its own server-side key material (PP-01-A2-3 Contract §12.4.1). It is never the
cookie authentication verifier, the session token, ``token_hash``, the account UUID, a
provider secret or a database credential, and it is never an authentication credential:
a marker alone authenticates nothing.

Configuration is two settings that go together (and are read only from configuration):

  HOUSE_HELPER_SESSION_CONTINUITY_KEY_ID  ``[a-z0-9][a-z0-9_-]{0,15}``
  HOUSE_HELPER_SESSION_CONTINUITY_KEY     unpadded base64url of exactly 32 random bytes

Both unset means the continuity form is unavailable (``/auth/me`` omits the marker and
``string-v1-continuity`` answers ``503 continuity_unavailable``). A partial or malformed
configuration refuses startup, and no error ever prints the key material. The key is
never derived from another secret and is never logged, committed or included in a
response.

Canonical derivation for a live session row:

    message = ASCII("hh.session-continuity.v1\\0") || ASCII(key_id) || 0x00
              || uuid_bytes(session.id) || uuid_bytes(session.user_id)
    mac     = HMAC-SHA-256(key = continuity_key_bytes, message)
    marker  = "c1." || key_id || "." || base64url_nopad(mac)

``uuid_bytes`` is the 16-byte canonical big-endian UUID and ``base64url_nopad`` is RFC
4648 URL-safe base64 without padding, so the marker has one spelling only: a 43-character
canonical base64url MAC.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import re
from dataclasses import dataclass, field
from uuid import UUID

KEY_ID_ENV = "HOUSE_HELPER_SESSION_CONTINUITY_KEY_ID"
KEY_ENV = "HOUSE_HELPER_SESSION_CONTINUITY_KEY"

KEY_BYTES = 32

_KEY_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,15}")
_ENCODED_KEY = re.compile(r"[A-Za-z0-9_-]{43}")
_MARKER = re.compile(r"c1\.[a-z0-9][a-z0-9_-]{0,15}\.[A-Za-z0-9_-]{43}")

_DOMAIN = b"hh.session-continuity.v1\x00"

_KEY_RULE = (
    f"{KEY_ENV} must be unpadded base64url of exactly {KEY_BYTES} random bytes"
)
_KEY_ID_RULE = f"{KEY_ID_ENV} must match [a-z0-9][a-z0-9_-]{{0,15}}"


@dataclass(frozen=True)
class ContinuityKey:
    """The validated continuity key. ``key`` is hidden from repr and errors."""

    key_id: str
    key: bytes = field(repr=False)

    def __post_init__(self) -> None:
        if not isinstance(self.key_id, str) or _KEY_ID.fullmatch(self.key_id) is None:
            raise ValueError(_KEY_ID_RULE)
        if not isinstance(self.key, (bytes, bytearray)) or len(self.key) != KEY_BYTES:
            raise ValueError(_KEY_RULE)
        object.__setattr__(self, "key", bytes(self.key))

    @classmethod
    def from_encoded(cls, key_id: object, encoded: object) -> "ContinuityKey":
        """Build the key from the two configured strings, or raise ValueError.

        The message names the setting and its rule, never the supplied value.
        """
        if not isinstance(key_id, str) or _KEY_ID.fullmatch(key_id) is None:
            raise ValueError(_KEY_ID_RULE)
        if not isinstance(encoded, str) or _ENCODED_KEY.fullmatch(encoded) is None:
            raise ValueError(_KEY_RULE)
        try:
            raw = base64.urlsafe_b64decode(encoded + "=")
        except (binascii.Error, ValueError):
            raise ValueError(_KEY_RULE) from None
        canonical = base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")
        if len(raw) != KEY_BYTES or canonical != encoded:
            raise ValueError(_KEY_RULE)
        return cls(key_id, raw)


def is_well_formed_marker(value: object) -> bool:
    """The one canonical marker grammar: ``c1.<key_id>.<43 base64url chars>``.

    No case folding, whitespace, padding, control character or alternate encoding is
    admitted, and the MAC must be canonical unpadded base64url of exactly 32 bytes: the
    43rd character may carry only its four significant bits, so a noncanonical spelling
    is refused as ``400 invalid_request`` before any comparison. Anything else is
    likewise malformed.
    """
    if not isinstance(value, str) or _MARKER.fullmatch(value) is None:
        return False
    mac = value.rsplit(".", 1)[1]
    try:
        raw = base64.urlsafe_b64decode(mac + "=")
    except (binascii.Error, ValueError):
        return False
    return (
        len(raw) == 32
        and base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii") == mac
    )


def derive_marker(key: ContinuityKey, session_id: UUID, user_id: UUID) -> str:
    """The canonical marker of one live session under `key`."""
    if not isinstance(key, ContinuityKey):
        raise TypeError("a ContinuityKey is required")
    if not isinstance(session_id, UUID) or not isinstance(user_id, UUID):
        raise TypeError("session_id and user_id must be UUIDs")
    message = (
        _DOMAIN
        + key.key_id.encode("ascii")
        + b"\x00"
        + session_id.bytes
        + user_id.bytes
    )
    mac = hmac.new(key.key, message, hashlib.sha256).digest()
    encoded = base64.urlsafe_b64encode(mac).rstrip(b"=").decode("ascii")
    return f"c1.{key.key_id}.{encoded}"


def marker_matches(
    key: ContinuityKey, marker: object, session_id: UUID, user_id: UUID
) -> bool:
    """Whether a well-formed `marker` equals the derived marker, in constant time.

    The expected marker is always derived and the full ASCII value is compared with
    ``hmac.compare_digest`` (no short-circuit on MAC bytes). Callers first reject
    anything that is not well formed as ``400 invalid_request``; a well-formed
    inequality (wrong key id or MAC) is the ``409 session_continuity_mismatch`` refusal.
    """
    if not is_well_formed_marker(marker):
        return False
    expected = derive_marker(key, session_id, user_id)
    # The grammar guarantees ASCII, so this encodes without error; compare the full
    # ASCII value in constant time.
    return hmac.compare_digest(marker.encode("ascii"), expected.encode("ascii"))
