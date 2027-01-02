"""Garden G1.1 RG-1 reference model: HTTP catalogue, validation order, server protocols.

Standard library only. This module is a *reference model* for specification
checking; it is not production code and must not be imported by application code.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
from dataclasses import dataclass
from typing import Optional

# ---------------------------------------------------------------------------
# Closed Garden error catalogue (Contract SC-ERR-01)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ErrorSpec:
    status: int
    retryable: bool
    kind: str  # "session_error" | "refusal" | "valid_500" | "valid_503"


ERROR_CATALOG = {
    "garden_session_required": ErrorSpec(400, False, "session_error"),
    "invalid_request": ErrorSpec(400, False, "refusal"),
    "invalid_query": ErrorSpec(400, False, "refusal"),
    "invalid_remaining": ErrorSpec(400, False, "refusal"),
    "invalid_expiry": ErrorSpec(400, False, "refusal"),
    "invalid_seed_batch": ErrorSpec(400, False, "refusal"),
    "not_authenticated": ErrorSpec(401, False, "session_error"),
    "forbidden_origin": ErrorSpec(403, False, "refusal"),
    "garden_seed_batch_not_found": ErrorSpec(404, False, "refusal"),
    "garden_session_changed": ErrorSpec(409, False, "session_error"),
    "garden_seed_batch_conflict": ErrorSpec(409, False, "refusal"),
    "garden_seed_batch_key_reused": ErrorSpec(409, False, "refusal"),
    "garden_seed_batch_deleted": ErrorSpec(409, False, "refusal"),
    "garden_seed_batch_version_exhausted": ErrorSpec(409, False, "refusal"),
    "internal_error": ErrorSpec(500, False, "valid_500"),
    "temporarily_unavailable": ErrorSpec(503, True, "valid_503"),
}

SESSION_ERRORS = frozenset(
    k for k, v in ERROR_CATALOG.items() if v.kind == "session_error"
)

# ---------------------------------------------------------------------------
# Routes (Contract SC-ROUTE-02 / SC-DISP-02 / SC-DISP-03)
# ---------------------------------------------------------------------------

ROUTE_SESSION = "GET /garden/api/session"
ROUTE_LIST = "GET /garden/api/seed-batches"
ROUTE_CREATE = "POST /garden/api/seed-batches"
ROUTE_CARD = "GET /garden/api/seed-batches/{id}"
ROUTE_PATCH = "PATCH /garden/api/seed-batches/{id}"
ROUTE_REVIEW = "POST /garden/api/seed-batches/{id}/review"
ROUTE_DELETE = "DELETE /garden/api/seed-batches/{id}"
ROUTE_SUGGESTIONS = "GET /garden/api/seed-batches/suggestions"
ROUTE_REQUESTS = "GET /garden/api/seed-batches/requests"
ROUTE_QUEUE = "GET /garden/api/seed-batches/revision-queue"
ROUTE_LOGOUT = "POST /garden/api/session/logout"

ALL_ROUTES = (
    ROUTE_SESSION,
    ROUTE_LIST,
    ROUTE_CREATE,
    ROUTE_CARD,
    ROUTE_PATCH,
    ROUTE_REVIEW,
    ROUTE_DELETE,
    ROUTE_SUGGESTIONS,
    ROUTE_REQUESTS,
    ROUTE_QUEUE,
    ROUTE_LOGOUT,
)

# Successful response shape by (route, status).  ``replay`` is 200 on POST
# create only with Idempotent-Replayed: true.
SUCCESS_SHAPES = {
    (ROUTE_SESSION, 200): "bootstrap",
    (ROUTE_LIST, 200): "list",
    (ROUTE_CREATE, 201): "created",
    (ROUTE_CREATE, 200): "replay",
    (ROUTE_CARD, 200): "batch",
    (ROUTE_PATCH, 200): "batch",
    (ROUTE_REVIEW, 200): "batch",
    (ROUTE_DELETE, 204): "empty",
    (ROUTE_SUGGESTIONS, 200): "suggestions",
    (ROUTE_REQUESTS, 200): "lookup",
    (ROUTE_QUEUE, 200): "revision_queue",
    (ROUTE_LOGOUT, 200): "logout",
}

# Route-admissible non-session refusals (HTTP status is checked from catalogue).
# Note the deliberate inclusion of invalid_query for ROUTE_CARD and ROUTE_REVIEW:
# both routes reject all query parameters (SC-API-07, RG1-36), although the
# frozen SC-DISP-02 table omitted them for these two rows.
REFUSALS = {
    # Q1 (Owner/Teya): GET /session rejects unknown query parameters.
    ROUTE_SESSION: frozenset({"invalid_query"}),
    ROUTE_LIST: frozenset({"invalid_query"}),
    ROUTE_CREATE: frozenset(
        {
            "invalid_request",
            "invalid_query",
            "invalid_remaining",
            "invalid_expiry",
            "invalid_seed_batch",
            "forbidden_origin",
            "garden_seed_batch_key_reused",
            "garden_seed_batch_deleted",
        }
    ),
    ROUTE_CARD: frozenset({"invalid_query", "garden_seed_batch_not_found"}),
    ROUTE_PATCH: frozenset(
        {
            "invalid_request",
            "invalid_query",
            "invalid_remaining",
            "invalid_expiry",
            "invalid_seed_batch",
            "forbidden_origin",
            "garden_seed_batch_not_found",
            "garden_seed_batch_conflict",
            "garden_seed_batch_version_exhausted",
        }
    ),
    ROUTE_REVIEW: frozenset(
        {
            "invalid_request",
            "invalid_query",
            "forbidden_origin",
            "garden_seed_batch_not_found",
            "garden_seed_batch_conflict",
            "garden_seed_batch_version_exhausted",
        }
    ),
    ROUTE_DELETE: frozenset(
        {
            "invalid_request",
            "invalid_query",
            "forbidden_origin",
            "garden_seed_batch_not_found",
            "garden_seed_batch_conflict",
        }
    ),
    ROUTE_SUGGESTIONS: frozenset({"invalid_query"}),
    ROUTE_REQUESTS: frozenset({"invalid_query"}),
    ROUTE_QUEUE: frozenset({"invalid_query"}),
    ROUTE_LOGOUT: frozenset(
        {"invalid_request", "invalid_query", "forbidden_origin"}
    ),
}

# Session errors admissible per route.
SESSION_ERRORS_BY_ROUTE = {
    ROUTE_SESSION: frozenset({"not_authenticated"}),
    **{
        r: SESSION_ERRORS
        for r in ALL_ROUTES
        if r != ROUTE_SESSION
    },
}

# Valid 500 / 503 admissibility. Bootstrap does not have a valid Garden 500/503
# (E2 classifies every non-valid-200/non-valid-401 bootstrap outcome as S06).
VALID_500_ROUTES = frozenset(r for r in ALL_ROUTES if r != ROUTE_SESSION)
VALID_503_ROUTES = frozenset(r for r in ALL_ROUTES if r != ROUTE_SESSION)

# Query validation applicability. Approved Q1 makes GET /session reject
# unknown query parameters as invalid_query, so every route is applicable.
QUERY_NOT_APPLICABLE = frozenset()

ROUTE_BY_REQUEST_KIND = {
    "BOOTSTRAP": ROUTE_SESSION,
    "LIST": ROUTE_LIST,
    "CREATE": ROUTE_CREATE,
    "CARD": ROUTE_CARD,
    "PATCH": ROUTE_PATCH,
    "REVIEW": ROUTE_REVIEW,
    "DELETE": ROUTE_DELETE,
    "SUGGESTIONS": ROUTE_SUGGESTIONS,
    "LOOKUP": ROUTE_REQUESTS,
    "REV_QUEUE": ROUTE_QUEUE,
    "REV_START": ROUTE_QUEUE,
    "REV_COUNTER": ROUTE_QUEUE,
    "RECONCILE": ROUTE_CARD,
    "LOGOUT": ROUTE_LOGOUT,
    "GET_CARD": ROUTE_CARD,
}

# ---------------------------------------------------------------------------
# Closed outcome taxonomy
# ---------------------------------------------------------------------------

CONFIRMED_SUCCESS = "CONFIRMED_SUCCESS"
CONFIRMED_REFUSAL = "CONFIRMED_REFUSAL"
SESSION_ERROR = "SESSION_ERROR"
VALID_503_PRE_MUTATION = "VALID_503_PRE_MUTATION"
VALID_500_UNCONFIRMED = "VALID_500_UNCONFIRMED"
UNREADABLE_OR_INFRASTRUCTURE = "UNREADABLE_OR_INFRASTRUCTURE"
TRANSPORT_UNCONFIRMED = "TRANSPORT_UNCONFIRMED"
LOCAL_EVENT = "LOCAL_EVENT"
# E2 disposition for a current 2xx protected response with missing/wrong/duplicate
# echo-GST (session transition S01); kept separate from E4 classes.
ECHO_MISMATCH = "ECHO_MISMATCH"

OUTCOME_CLASSES = (
    CONFIRMED_SUCCESS,
    CONFIRMED_REFUSAL,
    SESSION_ERROR,
    VALID_503_PRE_MUTATION,
    VALID_500_UNCONFIRMED,
    UNREADABLE_OR_INFRASTRUCTURE,
    TRANSPORT_UNCONFIRMED,
    LOCAL_EVENT,
    ECHO_MISMATCH,
)

# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------

LOOKUP_STATUSES = frozenset({"found", "deleted", "key_reused", "not_found"})


def valid_version(value) -> bool:
    """R3.2 strict version check: real int only (bool rejected) 1..2147483647."""
    return type(value) is int and 1 <= value <= 2147483647


def valid_delete_wire(payload, expected) -> bool:
    """SC-DEL-01 / R3.4: an outgoing DELETE has a strictly 0-byte body
    (``payload == ""``) and carries expected_version only as the separate
    query field (strict integer 1..2147483647, never inside body payload)."""
    return payload == "" and valid_version(expected)


def valid_queue_versions(items, versions) -> bool:
    """R3.3: validate every nested Batch card version in list/queue items.

    ``versions`` is the response abstraction of per-item Batch.version as
    ``(item_id, version)`` pairs in the same order as ``items``.  Missing,
    extra, mismatched or non-integer/out-of-range versions are invalid.
    """
    if not isinstance(items, (tuple, list)) or \
            not isinstance(versions, (tuple, list)):
        return False
    if len(items) != len(versions):
        return False
    for item, entry in zip(items, versions):
        if not isinstance(entry, (tuple, list)) or len(entry) != 2:
            return False
        item_id, version = entry
        if item_id != item:
            return False
        if not valid_version(version):
            return False
    return True


@dataclass(frozen=True)
class ResponseView:
    """Abstract view of a raw HTTP/transport outcome.

    body: success body shape marker for 2xx (e.g. "batch", "created", "replay",
          "empty", "lookup", "logout", "list", "suggestions", "revision_queue",
          "bootstrap"); for errors it is "envelope" when a structurally valid
          Garden error envelope is present, otherwise "garbage"/"empty".
    echo: "match" | "missing" | "mismatch" | "duplicate" | "extra"
    """

    status: Optional[int]
    body: str = "envelope"
    detail: str = ""
    echo: str = "match"
    error_has_gst: bool = False
    replay_header: bool = False
    lookup_status: str = ""
    transport: bool = False
    bootstrap_binding: str = ""
    gst_header_matches_body: bool = True
    logout_binding_matches: bool = True
    has_set_cookie: bool = False
    batch_version: int = 1
    items: tuple = ()
    versions: tuple = ()


def classify_http(route_key: str, view: ResponseView) -> str:
    """Return exactly one closed dispatcher outcome class (or raise ValueError).

    Order: transport -> E2 echo check for 2xx -> route/shape admissibility (E3)
    -> closed E4 class.  E3-inadmissible responses become
    UNREADABLE_OR_INFRASTRUCTURE (except bootstrap, which the model routes to S06).
    """
    if view.transport:
        return TRANSPORT_UNCONFIRMED

    st = view.status
    if st is None:
        return UNREADABLE_OR_INFRASTRUCTURE

    # Bootstrap is special: a valid 200 bootstrap, a valid Garden 401
    # not_authenticated, and (Q1) the valid 400 invalid_query for forbidden
    # query parameters are classified outcomes.  Q1: an invalid bootstrap
    # (including invalid_query) never confirms absence of the session; the
    # model routes invalid_query as S06 (unconfirmed), not signed_out.
    if route_key == ROUTE_SESSION:
        if st == 200 and view.body == "bootstrap" and view.gst_header_matches_body:
            if view.bootstrap_binding in ("B1", "B2", "B3"):
                return CONFIRMED_SUCCESS
            return UNREADABLE_OR_INFRASTRUCTURE
        if st == 401 and view.detail == "not_authenticated" and view.body == "envelope":
            if view.error_has_gst:
                return UNREADABLE_OR_INFRASTRUCTURE
            return SESSION_ERROR
        if (st == 400 and view.detail == "invalid_query"
                and view.body == "envelope" and not view.error_has_gst):
            return CONFIRMED_REFUSAL
        return UNREADABLE_OR_INFRASTRUCTURE

    # E2: current 2xx protected response must echo exactly the captured GST.
    if 200 <= st < 300:
        if view.echo != "match":
            return ECHO_MISMATCH
        shape = SUCCESS_SHAPES.get((route_key, st))
        if shape is None or view.body != shape:
            return UNREADABLE_OR_INFRASTRUCTURE
        if shape == "replay" and not view.replay_header:
            return UNREADABLE_OR_INFRASTRUCTURE
        if shape == "lookup" and view.lookup_status not in LOOKUP_STATUSES:
            return UNREADABLE_OR_INFRASTRUCTURE
        if shape == "logout" and not view.logout_binding_matches:
            return UNREADABLE_OR_INFRASTRUCTURE
        # R3.2/R3.3: every normative version field (top-level card, nested
        # LOOKUP found batch card, list/queue Batch items) is validated with
        # the single strict integer/range rule BEFORE CONFIRMED_SUCCESS.
        if shape in ("batch", "created", "replay") and not \
                valid_version(view.batch_version):
            return UNREADABLE_OR_INFRASTRUCTURE
        if shape == "lookup" and view.lookup_status == "found" and not \
                valid_version(view.batch_version):
            return UNREADABLE_OR_INFRASTRUCTURE
        if shape in ("revision_queue", "list") and not \
                valid_queue_versions(view.items, view.versions):
            return UNREADABLE_OR_INFRASTRUCTURE
        return CONFIRMED_SUCCESS

    # Errors >= 400: must not carry X-Garden-Session/GST, and must be a valid
    # Garden envelope for any closed-envelope classification.
    if view.error_has_gst:
        return UNREADABLE_OR_INFRASTRUCTURE
    if view.body != "envelope":
        return UNREADABLE_OR_INFRASTRUCTURE

    spec = ERROR_CATALOG.get(view.detail)
    if spec is None or spec.status != st:
        return UNREADABLE_OR_INFRASTRUCTURE

    if spec.kind == "valid_503":
        if route_key in VALID_503_ROUTES:
            return VALID_503_PRE_MUTATION
        return UNREADABLE_OR_INFRASTRUCTURE

    if spec.kind == "valid_500":
        if route_key in VALID_500_ROUTES:
            return VALID_500_UNCONFIRMED
        return UNREADABLE_OR_INFRASTRUCTURE

    if spec.kind == "session_error":
        if view.detail in SESSION_ERRORS_BY_ROUTE.get(route_key, frozenset()):
            return SESSION_ERROR
        return UNREADABLE_OR_INFRASTRUCTURE

    # Ordinary refusal
    if view.detail in REFUSALS.get(route_key, frozenset()):
        return CONFIRMED_REFUSAL
    return UNREADABLE_OR_INFRASTRUCTURE


# ---------------------------------------------------------------------------
# Validation order (server-side, after admission)
# ---------------------------------------------------------------------------

ADMISSION_ORDER = {
    "GET": ("flags", "cookie_auth"),
    "MUTATION": ("flags", "origin", "cookie_auth", "gst"),
}
ADMISSION_ORDER_BOOTSTRAP = ("flags", "cookie_auth")

# Approved Q16: admission -> query -> strict JSON -> binding for logout.
# POST/PATCH: admission -> query -> JSON -> domain.
# DELETE: admission -> body -> query -> domain (body presence before query).
# GET /session (Q1): flags -> query before cookie auth (chosen model order;
# recorded as a residual ordering note because Q1 does not name the order).
VALIDATION_ORDER = {
    ROUTE_CREATE: ("admission", "query", "json", "domain"),
    ROUTE_PATCH: ("admission", "query", "json", "domain"),
    ROUTE_LOGOUT: ("admission", "query", "json", "binding"),
    ROUTE_REVIEW: ("admission", "query", "json", "domain"),
    ROUTE_DELETE: ("admission", "body", "query", "domain"),
    ROUTE_SESSION: ("flags", "query", "cookie_auth"),
    ROUTE_LIST: ("flags", "cookie_auth", "gst", "query"),
    ROUTE_CARD: ("flags", "cookie_auth", "gst", "query"),
    ROUTE_SUGGESTIONS: ("flags", "cookie_auth", "gst", "query"),
    ROUTE_REQUESTS: ("flags", "cookie_auth", "gst", "query"),
    ROUTE_QUEUE: ("flags", "cookie_auth", "gst", "query"),
}


def bootstrap_precheck(*, flags_enabled: bool, query_present: bool,
                       cookie_valid: bool) -> str:
    """R3 fixed bootstrap order: flags -> query -> cookie_auth.

    Returns one of: 404_plain, invalid_query, not_authenticated, ok.
    Foundation contract GF-02/GF-03 specifies the Garden shell and reuse of
    existing AuthService/cookie authentication but no conflicting API query
    order; this ordering is compatible with it (flags fail-closed first,
    unknown query rejected before session lookup, invalid query never reveals
    session absence).
    """
    if not flags_enabled:
        return "404_plain"
    if query_present:
        return "invalid_query"
    if not cookie_valid:
        return "not_authenticated"
    return "ok"


def first_validation_error(
    route_key: str,
    *,
    body_nonempty: bool = False,
    query_present: bool = False,
    json_valid: bool = True,
    domain_status: str = "ok",
    binding_status: str = "ok",
) -> str:
    """Return the first error (or "ok") following the normative order.

    ``domain_status`` / ``binding_status`` are one of "ok", "invalid",
    "mismatch".  The function encodes ordering only; field classification
    details live in the Contract.
    """
    if route_key == ROUTE_DELETE:
        if body_nonempty:
            return "invalid_request"
        if query_present:
            return "invalid_query"
        return "ok"  # DELETE domain checks are ownership/version stages

    if route_key in (ROUTE_CREATE, ROUTE_PATCH, ROUTE_LOGOUT, ROUTE_REVIEW):
        if query_present:
            return "invalid_query"
        if not json_valid:
            return "invalid_request"
        if route_key == ROUTE_LOGOUT:
            if binding_status == "invalid":
                return "invalid_request"
            if binding_status == "mismatch":
                return "garden_session_changed"
            return "ok"
        if domain_status != "ok":
            # category is supplied by caller through domain_status itself
            return domain_status
        return "ok"

    # GET /session (Q1): unknown query parameters are rejected.
    if route_key == ROUTE_SESSION:
        if query_present:
            return "invalid_query"
        return "ok"
    # Other GET routes: query stage is applicable.
    if query_present:
        return "invalid_query"
    return "ok"


# ---------------------------------------------------------------------------
# Server transaction protocols (Contract SC-TX-01 / SC-TX-02 / SC-LOGOUT-02)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ServerProtocol:
    operation: str
    isolation: str
    session_lock: str
    lock_point: str
    domain_retry_budget: int
    auto_retry_after_uncertain_commit: bool
    set_cookie_allowed: bool
    notes: str


SERVER_PROTOCOLS = {
    "CREATE": ServerProtocol(
        "CREATE", "READ COMMITTED", "FOR SHARE",
        "before_first_domain_write", 2, False, False,
        "reservation-first ledger in savepoint; unique conflict -> rollback "
        "savepoint -> single new LEFT JOIN statement in READ COMMITTED",
    ),
    "PATCH": ServerProtocol(
        "PATCH", "READ COMMITTED", "FOR SHARE",
        "before_conditional_update", 2, False, False,
        "conditional UPDATE ... AND version = expected AND version < max",
    ),
    "REVIEW": ServerProtocol(
        "REVIEW", "READ COMMITTED", "FOR SHARE",
        "before_conditional_update", 2, False, False,
        "conditional UPDATE; last_reviewed_at set by server",
    ),
    "DELETE": ServerProtocol(
        "DELETE", "READ COMMITTED", "FOR SHARE",
        "before_tombstone", 2, False, False,
        "child-first tombstone UPDATE then conditional DELETE; rowcount=0 "
        "rolls back both",
    ),
    "READ": ServerProtocol(
        "READ", "READ COMMITTED or >= REPEATABLE READ snapshot", "NONE",
        "admission_snapshot", 0, False, False,
        "single read snapshot; lookup one LEFT JOIN statement",
    ),
    "LOGOUT": ServerProtocol(
        "LOGOUT", "READ COMMITTED", "FOR UPDATE",
        "before_revocation_update", 0, False, False,
        "lock sessions row by captured token_hash; recompute and compare "
        "session_binding and GST; UPDATE revoked_at ... AND revoked_at IS NULL",
    ),
}

DOMAIN_MUTATION_OPS = frozenset({"CREATE", "PATCH", "REVIEW", "DELETE"})


def transaction_retry_allowed(operation: str, *, rollback_confirmed: bool,
                              error_sqlstate: Optional[str] = None) -> bool:
    """Apply Contract SC-TX-01/02, including the special logout prohibition."""
    proto = SERVER_PROTOCOLS[operation]
    if operation == "LOGOUT":
        # Special rule overrides the general retry budget; no auto retry.
        return False
    if not rollback_confirmed:
        return False
    if proto.domain_retry_budget <= 0:
        return False
    return error_sqlstate in ("40001", "40P01")


# --- Table D: server resolution after an uncertain COMMIT ------------------

@dataclass(frozen=True)
class ResolutionInput:
    read_ok: bool
    ledger_visible: bool
    fingerprint_match: bool
    same_ledger_id: bool
    batch_present: bool


RESOLUTION_OUTPUTS = (
    "201_created", "200_replay", "409_key_reused", "409_deleted", "500_internal",
)


def resolve_uncertain_commit(x: ResolutionInput) -> str:
    if not x.read_ok:
        return "500_internal"
    if not x.ledger_visible:
        # Absence in one snapshot is point-in-time, not proof of rollback.
        return "500_internal"
    if not x.fingerprint_match:
        return "409_key_reused"
    if x.batch_present:
        return "201_created" if x.same_ledger_id else "200_replay"
    return "409_deleted"


def lookup_status(ledger_visible: bool, fingerprint_match: bool,
                  batch_present: bool) -> str:
    if not ledger_visible:
        return "not_found"
    if not fingerprint_match:
        return "key_reused"
    return "found" if batch_present else "deleted"


# ---------------------------------------------------------------------------
# Session binding test vectors (Contract §4.7)
# ---------------------------------------------------------------------------

def compute_session_binding(*, secret: str, key_id: str, session_id: str,
                            user_id: str) -> str:
    msg = (
        b"hh.garden-session-binding.v1\x00"
        + key_id.encode("ascii")
        + b"\x00"
        + session_id.encode("utf-8")
        + b"\x00"
        + user_id.lower().encode("ascii")
    )
    digest = hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


SESSION_BINDING_VECTORS = (
    ("UUT7T05Oq9u8vpWF9je9v9Aabas85TQRcbv5cq1Nji8",
     "example-garden-secret-0123456789", "k1",
     "11111111-2222-4333-8444-555555555555",
     "0f0e0d0c-0b0a-4908-8706-050403020100"),
    ("184ozHfb0iU1xEf6OQ52T7C5NegvwUVc1f3UvTbO2HQ",
     "example-garden-secret-0123456789", "k2",
     "11111111-2222-4333-8444-555555555555",
     "0f0e0d0c-0b0a-4908-8706-050403020100"),
    ("i4qPux2uyHLHxRRExyfKdAHR4mte19id9IAo3pb86yw",
     "example-garden-secret-0123456789-ALT", "k1",
     "11111111-2222-4333-8444-555555555555",
     "0f0e0d0c-0b0a-4908-8706-050403020100"),
    ("E2aWqFQ9rIp1T8uRKURrMlScFx3kn3LuR1wkBt1bS-Q",
     "example-garden-secret-0123456789", "k1",
     "11111111-2222-4333-8444-555555555556",
     "0f0e0d0c-0b0a-4908-8706-050403020100"),
    ("tjHPS9SsOfJDQb9sFjqNvCMOsWQ8ntgbJZLI89M-Pi0",
     "example-garden-secret-0123456789", "k1",
     "11111111-2222-4333-8444-555555555555",
     "0f0e0d0c-0b0a-4908-8706-050403020101"),
)


def check_session_binding_vectors() -> bool:
    for expected, secret, key_id, sid, uid in SESSION_BINDING_VECTORS:
        if compute_session_binding(
            secret=secret, key_id=key_id, session_id=sid, user_id=uid
        ) != expected:
            return False
    return True
