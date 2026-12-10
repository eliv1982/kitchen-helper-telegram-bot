"""The exact identity protocol of PP-01-A2-3 WP-1: negotiation, grammar and guards.

One small module holds what every covered route must agree on, so the rules cannot drift
between the chat, favorites and shopping APIs:

* **Negotiation** (Contract §4). A request selects exact mode by sending exactly one
  ``X-HH-Identity-Format: string-v1`` header (case-insensitive field name, case-sensitive
  token). Absent selects legacy, except on the exact-only turn-status route. A malformed
  header is ``400 invalid_identity_format``; a well-formed unsupported token is
  ``400 unsupported_identity_format``; neither confirms. ``X-Expected-User`` is required
  on every exact request: exactly one header with a full UUID, missing/malformed is
  ``400 invalid_request``, a different account is ``409 session_mismatch``. It is a
  consistency check, never authentication.

* **The covered route register** (Contract §3.11). Only these 21 method/path
  combinations are covered; ``GET /api/attachments/{id}`` and ``/static`` are not. A
  response on a covered route always carries ``Vary: X-HH-Identity-Format`` (merged, never
  replacing an existing member), and an exact-selected response also carries
  ``X-HH-Identity-Format-Applied: string-v1`` — including errors and 204.

* **Canonical string identities** (Contract §2, §6). The five string domains M, R, S, B
  and F, and one parser for all of them: a full match of a canonical decimal string, no
  leading zeros, no sign, no whitespace, no Unicode digits, at most the domain's digit
  width and within its ceiling. ``B`` alone admits zero. Parsing returns ``None`` for
  anything else so each route can answer with its own code (a body is
  ``invalid_request``, a query is ``invalid_query``, a path keeps the route's not-found
  code). The legacy parsers are untouched and keep their own (narrower) grammar.

* **Guards** (Contract §7). A JSON write in exact mode must carry the root member
  ``"identity_format": "string-v1"``; it is validated and removed before the field-aware
  parser, and never stored, forwarded or echoed. A bodyless DELETE guards the outer
  resource UUID with the ``s1~`` prefix; the item UUID of a shopping item is unchanged.
  Neither guard is a new authorization: authentication, ownership and Origin keep their
  precedence.

No schema, model, migration, feature flag or dependency is involved.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, FrozenSet, Iterable, Optional, Tuple, Union

from house_helper.web.auth import EXPECTED_USER_HEADER, _USER_ID
from house_helper.web.diagnostics import ApiError

# --- the wire names --------------------------------------------------------------------

FORMAT_HEADER = "X-HH-Identity-Format"
APPLIED_HEADER = "X-HH-Identity-Format-Applied"
EXPECTED_USER = EXPECTED_USER_HEADER
EXACT_TOKEN = "string-v1"

# The header grammar of Contract §4.3: one occurrence, outer SP/HTAB trimmed, full match.
_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}")

# --- the string identity domains (Contract §2.1, §6.3) ---------------------------------

M_MAX = 9223372036854775807  # 2**63 - 1, 19 digits
F_MAX = 4611686018427387904  # 2**62, 19 digits
R_MAX = 999999999999999999  # 18 digits
S_MAX = 9007199254740991  # 2**53 - 1, 16 digits
B_MAX = 9007199254740991  # 2**53 - 1, 16 digits

# domain -> (low, high, max digits, zero allowed)
DOMAINS: dict[str, Tuple[int, int, int, bool]] = {
    "M": (1, M_MAX, 19, False),
    "R": (1, R_MAX, 18, False),
    "S": (1, S_MAX, 16, False),
    "B": (0, B_MAX, 16, True),
    "F": (1, F_MAX, 19, False),
}

_POSITIVE = re.compile(r"[1-9][0-9]*")
_ZERO_OR_POSITIVE = re.compile(r"0|[1-9][0-9]*")


# Returned/snapshot Favorite version domain (Contract §2.2, §3.8, §3.9). Versions are
# ordinary JSON integers, not string identities, so they are not part of DOMAINS.
RETURNED_VERSION_MIN = 1
RETURNED_VERSION_MAX = 2147483647


def require_projected_identity(value: Any, domain: str) -> int:
    """An exact-output identity as an integer, or the existing sanitized adapter failure.

    Exact mode must not emit a string identity outside its frozen domain. The schema does
    not constrain every stored identifier (for example, a message id is bounded only by the
    BIGINT width), so a projection that cannot spell a valid identity is an adapter failure
    in the Contract §8.4 sense: it keeps the existing sanitized ``internal_error`` and never
    falls back to a legacy or coerced value. This is exact-mode only; legacy output is
    unchanged.
    """
    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or canonical(str(value), domain) is None
    ):
        raise ApiError("internal_error", category=f"ExactIdentity{domain}")
    return value


# The ordinary Shopping item position domain (Contract §2.2, §6.5): a nonnegative JSON
# integer, PostgreSQL integer maximum. It is not recipe P or a draft ingredient position.
ITEM_POSITION_MAX = 2147483647


def require_item_position(value: Any) -> int:
    """An exact Shopping item position inside its ordinary numeric domain, or the
    sanitized adapter failure. Legacy output is unchanged."""
    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or not 0 <= value <= ITEM_POSITION_MAX
    ):
        raise ApiError("internal_error", category="ExactItemPosition")
    return value


def require_returned_version(value: Any) -> int:
    """An exact returned/snapshot Favorite version, or the sanitized adapter failure."""
    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or not RETURNED_VERSION_MIN <= value <= RETURNED_VERSION_MAX
    ):
        raise ApiError("internal_error", category="ExactVersion")
    return value


def canonical(value: Any, domain: str) -> Optional[int]:
    """The integer a canonical string identity of `domain` spells, or None.

    Full match only: leading zeros, signs, whitespace, exponents, fractions, Unicode
    digits, JSON numbers, booleans, ``None`` and empty strings are all None. The result is
    checked against the domain's ceiling as well as its digit width.
    """
    low, high, max_digits, zero_allowed = DOMAINS[domain]
    if not isinstance(value, str) or len(value) > max_digits:
        return None
    pattern = _ZERO_OR_POSITIVE if zero_allowed else _POSITIVE
    if pattern.fullmatch(value) is None:
        return None
    number = int(value)
    if not low <= number <= high:
        return None
    return number


# --- the covered route register (Contract §3.11) ---------------------------------------

COVERED_ROUTES: FrozenSet[Tuple[str, str]] = frozenset(
    {
        ("GET", "/api/conversations"),
        ("POST", "/api/conversations"),
        ("PATCH", "/api/conversations/{conversation_id}"),
        ("DELETE", "/api/conversations/{conversation_id}"),
        ("GET", "/api/conversations/{conversation_id}/messages"),
        ("POST", "/api/conversations/{conversation_id}/messages"),
        ("GET", "/api/conversations/{conversation_id}/messages/{message_id}/recipes/{position}"),
        ("POST", "/api/favorites"),
        ("GET", "/api/favorites"),
        ("GET", "/api/favorites/{favorite_id}"),
        ("PATCH", "/api/favorites/{favorite_id}"),
        ("DELETE", "/api/favorites/{favorite_id}"),
        ("POST", "/api/shopping-lists"),
        ("GET", "/api/shopping-lists"),
        ("GET", "/api/shopping-lists/{list_id}"),
        ("PATCH", "/api/shopping-lists/{list_id}"),
        ("DELETE", "/api/shopping-lists/{list_id}"),
        ("POST", "/api/shopping-lists/{list_id}/items"),
        ("PATCH", "/api/shopping-lists/{list_id}/items/{item_id}"),
        ("DELETE", "/api/shopping-lists/{list_id}/items/{item_id}"),
        ("GET", "/api/conversations/{conversation_id}/turn-status"),
    }
)


def is_covered(methods: Optional[set[str]], path: str) -> bool:
    """Whether this registered route is one of the covered method/path combinations."""
    return any((method, path) in COVERED_ROUTES for method in (methods or ()))


# --- negotiation and selection (Contract §4.4, §7.3) ------------------------------------


@dataclass(frozen=True)
class Identity:
    """The protocol a covered request selected. `exact` is the only state kept: the
    legacy surface is the route's existing behavior, unchanged."""

    exact: bool


def negotiate(request: Any, *, require_exact: bool = False) -> Identity:
    """Read the negotiation header and decide the mode, or refuse.

    Exactly one occurrence, outer SP/HTAB trimmed, full `[A-Za-z0-9][A-Za-z0-9._-]{0,31}`
    match. Absent selects legacy unless the route is exact-only. A malformed value or a
    repeated/coalesced header is `invalid_identity_format`; a well-formed unsupported
    token is `unsupported_identity_format`. A refusal never confirms.
    """
    values = request.headers.getlist(FORMAT_HEADER)
    if not values:
        if require_exact:
            raise ApiError("invalid_identity_format", category="MissingIdentityFormat")
        return Identity(exact=False)
    if len(values) != 1:
        raise ApiError("invalid_identity_format", category="RepeatedIdentityFormat")
    token = values[0].strip(" \t")
    if _TOKEN.fullmatch(token) is None:
        raise ApiError("invalid_identity_format", category="MalformedIdentityFormat")
    if token != EXACT_TOKEN:
        raise ApiError("unsupported_identity_format", category="UnsupportedIdentityFormat")
    return Identity(exact=True)


def expected_user(request: Any) -> Optional[Any]:
    """The `X-Expected-User` account UUID, or None for anything but exactly one full UUID.

    The grammar is the existing `_expected_user` of the logout route: one header
    occurrence, the usual written UUID form. It says which account the page means; the
    session already decided who is signed in.
    """
    values = request.headers.getlist(EXPECTED_USER)
    if len(values) != 1 or _USER_ID.fullmatch(values[0]) is None:
        return None
    from uuid import UUID

    return UUID(values[0])


def select(request: Any, current: Any, *, require_exact: bool = False) -> Identity:
    """Negotiate, then (in exact mode) require a matching expected user.

    The caller has already run the route's Origin and authentication dependencies, so
    this is the Contract §4.4 order: Origin, authentication, negotiation, expected user.
    The exact selection is recorded on the request *before* the expected-user check, so a
    later application error still carries the applied header; a negotiation refusal does
    not, because no exact mode was selected.
    """
    identity = negotiate(request, require_exact=require_exact)
    if identity.exact:
        request.state.identity_exact = True
        account = expected_user(request)
        if account is None:
            raise ApiError("invalid_request", category="ExpectedUser")
        if account != current.user_id:
            raise ApiError("session_mismatch")
    return identity


# --- guards (Contract §7.1, §7.2) -------------------------------------------------------

GUARD_MEMBER = "identity_format"
DELETE_GUARD_PREFIX = "s1~"


def strip_json_guard(document: dict) -> dict:
    """The exact JSON write body without its root guard, or `identity_guard_required`.

    The guard must be exactly ``"identity_format": "string-v1"``. Duplicate keys at any
    depth have already been refused by the JSON reader. The returned mapping is a new one:
    the guard is never passed to a field-aware parser, stored, forwarded or echoed.
    """
    if document.get(GUARD_MEMBER) != EXACT_TOKEN:
        raise ApiError("identity_guard_required")
    return {name: value for name, value in document.items() if name != GUARD_MEMBER}


def strip_delete_guard(raw: str) -> Optional[str]:
    """The outer resource UUID text of an exact bodyless DELETE, or None without the guard.

    The segment is the decoded path value; only the literal ``s1~`` prefix is removed (no
    intermediary stripping). The caller validates the remainder as its usual UUID.
    """
    if not raw.startswith(DELETE_GUARD_PREFIX):
        return None
    return raw[len(DELETE_GUARD_PREFIX):]


# --- response headers (Contract §4.5, §4.6) -------------------------------------------


def merged_vary(existing: Optional[Union[str, Iterable[str]]]) -> str:
    """Every existing `Vary` member with `X-HH-Identity-Format` present exactly once.

    A response may carry more than one `Vary` field line (the header is list-valued and a
    middleware, a dependency or the route may each add one). All of them are merged: a
    single line's members are never allowed to hide another line's, and the identity token
    is added once, case-insensitively. ``existing`` may be one line, several lines, or
    None; the returned value is the one comma-separated line to be written back.
    """
    if existing is None:
        lines: Tuple[str, ...] = ()
    elif isinstance(existing, str):
        lines = (existing,)
    else:
        lines = tuple(existing)
    members = [
        member.strip()
        for line in lines
        for member in line.split(",")
        if member.strip()
    ]
    # `Vary: *` is a single standalone wildcard, not a list member to extend. Keep its
    # semantics rather than constructing "*, X-HH-Identity-Format" (RA02-03).
    if any(member == "*" for member in members):
        return "*"
    # Ordinary members keep their order. The identity member is compared
    # case-insensitively: its first occurrence is kept exactly as it was written and any
    # later occurrence is discarded, so the merged line names it exactly once even when
    # two `Vary` lines each already carried it (RA02-03). Only when no line carried it is
    # the canonical token appended.
    merged: list[str] = []
    identity_seen = False
    for member in members:
        if member.lower() == FORMAT_HEADER.lower():
            if identity_seen:
                continue
            identity_seen = True
        merged.append(member)
    if not identity_seen:
        merged.append(FORMAT_HEADER)
    return ", ".join(merged)
