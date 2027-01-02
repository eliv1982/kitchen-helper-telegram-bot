"""Garden G1.1 RG-1 reference model R3.4 (R2 Q1-Q17 + R3/R3.1/R3.2/R3.3/R3.4 fixes).

Standard-library specification reference model; NOT production code.
R2 changes:
  * distinct request/capture identifiers and operation identities;
  * separate bootstrap and generation epochs; independent session bindings;
  * per-batch deferred contexts, one active batch mutation/reconciliation;
  * separate catalog counter vs pass progress; R24 external changes; R25
    return-to-skipped on the same pass with fresh version reconciliation;
  * ready-card preservation across BFCache/logout revalidation;
  * single draft-effect application gate keyed by draft_id + operation
    identity + binding (+ content revision);
  * LIST/SUGGESTIONS reads, repeated/backward local year changes, deferred
    reconciliation, explicit DELETE send effects, validated reconcile cards.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Callable, Optional

from garden_rg1_http import (
    CONFIRMED_REFUSAL, CONFIRMED_SUCCESS, ECHO_MISMATCH,
    ROUTE_BY_REQUEST_KIND, SESSION_ERROR, TRANSPORT_UNCONFIRMED,
    UNREADABLE_OR_INFRASTRUCTURE, VALID_500_UNCONFIRMED,
    VALID_503_PRE_MUTATION, ResponseView, classify_http, valid_delete_wire,
    valid_queue_versions, valid_version,
)

# ---------------------------------------------------------------------------
# State vocabularies
# ---------------------------------------------------------------------------

SESSION_STATES = (
    "session_initial", "session_active", "session_logging_out",
    "session_revalidating", "signed_out",
)
DRAFT_STATES = (
    "draft_none", "draft_open_clean", "draft_open_modified",
    "draft_confirm_close", "draft_suspended",
)
CREATION_STATES = (
    "C_idle", "C_submitting_fresh", "C_retrying", "C_uncertain_unchecked",
    "C_lookup_in_progress", "C_lookup_not_found_ready",
    "C_revalidating_pending", "C_resolved_success", "C_resolved_rejected",
    "C_resolved_conflict", "C_resolved_deleted", "C_cancelled",
)
BATCH_STATES = (
    "M_idle", "M_inflight", "M_uncertain", "M_reconciling",
    "M_reconcile_ready", "M_revalidating_pending",
)
REVISION_STATES = (
    "R_none", "R_ready", "R_starting", "R_active",
    "R_reconcile_required", "R_reconciling", "R_reconcile_ready",
    "R_exhausted", "R_suspended", "R_summary",
)

BINDINGS = ("NONE", "B1", "B2")
MAX_VERSION = 2147483647

CREATION_UNRESOLVED = frozenset({
    "C_submitting_fresh", "C_retrying", "C_uncertain_unchecked",
    "C_lookup_in_progress", "C_lookup_not_found_ready",
})
CREATION_RESOLVED = frozenset({
    "C_resolved_success", "C_resolved_rejected", "C_resolved_conflict",
    "C_resolved_deleted", "C_cancelled",
})
BATCH_ACTIVE_STATES = frozenset({
    "M_inflight", "M_uncertain", "M_reconciling", "M_reconcile_ready",
})
REVISION_NEEDS_PASS = frozenset({
    "R_active", "R_reconcile_required", "R_reconciling",
    "R_reconcile_ready", "R_exhausted", "R_summary",
})
REVISION_VISIBLE = frozenset({
    "R_ready", "R_active", "R_reconcile_required", "R_reconciling",
    "R_reconcile_ready", "R_exhausted", "R_summary",
})

TRANSITION = "TRANSITION"
COALESCE = "COALESCE"
IGNORE_STALE = "IGNORE_STALE"
REJECT = "REJECT"


# ---------------------------------------------------------------------------
# Records
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OperationContext:
    """Immutable original ownership/identity of a batch operation (R3.2)."""
    binding: str
    batch_id: str
    op_id: int
    op: str
    payload: str = ""
    draft_id: int = 0
    draft_rev: int = 0


@dataclass(frozen=True)
class Capture:
    request_id: int = 0
    op_id: int = 0
    generation: int = 0
    bootstrap_epoch: int = 0
    binding: str = "NONE"
    draft_id: int = 0
    draft_content_rev: int = 0
    year: int = 0
    batch_id: str = ""
    expected: int = 0
    pass_id: int = 0
    position: int = -1
    key: str = ""
    fingerprint: str = ""
    op: str = ""
    action: str = ""
    filter_tag: str = ""
    payload: str = ""
    operation: Optional[OperationContext] = None


@dataclass(frozen=True)
class Req:
    kind: str
    cap: Capture


@dataclass(frozen=True)
class RecoveryRecord:
    key: str
    fingerprint: str
    binding: str


@dataclass(frozen=True)
class DeferredContext:
    """Minimal per-batch context of a deferred operation (Q5-Q7)."""
    batch_id: str
    op: str
    expected: int
    trigger: str
    op_id: int = 0
    payload: str = ""
    operation: Optional[OperationContext] = None


@dataclass(frozen=True)
class ReconContext:
    """Single active reconciliation context (RG1-38)."""
    batch_id: str
    op: str
    expected: int
    pass_id: int
    position: int
    skipped: tuple
    origin: str          # "R" | "M"
    trigger: str         # conflict | uncertain | interrupted | external | return_to_skipped | deferred
    phase: str           # required | inflight | ready
    result: str          # "" | "batch" | "unavailable"
    actual_version: int
    reviewed_outside: bool
    in_revision: bool
    op_id: int = 0
    payload: str = ""
    operation: Optional[OperationContext] = None


@dataclass(frozen=True)
class DraftEffectRequest:
    """Pending draft effect computed by a handler; applied exactly once by the
    single gate in step().  Ownership uses draft_id + operation identity +
    binding (+ content revision); never a rule annotation."""
    kind: str            # "create" | "edit"
    mode: str            # close | more | preserve | preserve_modified
    rule: str            # D13/D14/D15/D16/D17/D18
    op_id: int
    draft_id: int
    draft_content_rev: int
    binding: str
    batch_id: str = ""
    key: str = ""
    action: str = ""


@dataclass(frozen=True)
class State:
    # Session
    session: str = "session_initial"
    binding: str = "NONE"
    generation: int = 0
    bootstrap_epoch: int = 0
    doc_fresh: bool = True
    req_seq: int = 0
    op_seq: int = 0

    # Draft (content_rev changes on open/field edit/revert; preserved by late
    # results that do not own this draft)
    draft: str = "draft_none"
    draft_seq: int = 0
    draft_id: int = 0
    draft_kind: str = ""
    draft_origin_batch: str = ""
    draft_owner: str = ""
    draft_resume: str = ""
    draft_content_rev: int = 0

    # Creation
    creation: str = "C_idle"
    key_seq: int = 0
    create_key: str = ""
    create_fp: str = ""
    create_op_id: int = 0
    create_draft_id: int = 0
    create_draft_content_rev: int = 0
    create_owner: str = ""
    create_retry_right: bool = False
    create_action: str = "done"

    # Batch mutation (one active batch context at a time)
    batch: str = "M_idle"
    batch_op: str = ""
    batch_id: str = ""
    batch_expected: int = 0
    batch_owner: str = ""
    batch_op_id: int = 0
    batch_draft_id: int = 0
    batch_draft_content_rev: int = 0
    batch_in_revision: bool = False
    batch_suspended_from: str = ""
    batch_payload: str = ""
    batch_operation: Optional[OperationContext] = None

    # Revision / pass
    revision: str = "R_none"
    pass_seq: int = 0
    pass_id: int = 0
    pass_items: tuple = ()
    pass_pos: int = 0
    pass_skipped: tuple = ()
    pass_checked_items: tuple = ()
    pass_revisit_mode: bool = False
    pass_year: int = 0
    pass_owner: str = ""
    pass_original_versions: tuple = ()
    revision_unavailable: bool = False
    revision_suspended_from: str = ""

    # Catalog counter (revision-queue total_count) — independent of pass counters
    catalog_counter: Optional[int] = None
    counter_year: int = 0
    counter_owner: str = ""
    local_year: int = 2026

    # Catalog list filter / mandatory list refresh (contract SC-REV-02).
    list_filter: str = "all"          # all | unreviewed | zero
    list_refresh_pending: bool = False
    counter_refresh_pending: bool = False

    # Per-batch deferred contexts (minimal; sorted by batch_id)
    deferred: tuple = ()

    # Single active reconciliation context
    recon: Optional[ReconContext] = None

    # Active requests (at most one per kind)
    reqs: tuple = ()

    # Recovery slot
    recovery: Optional[RecoveryRecord] = None


@dataclass(frozen=True)
class Event:
    kind: str                         # LOCAL | HTTP | TRANSPORT
    name: str = ""
    req_kind: str = ""
    capture: Optional[Capture] = None
    op: str = ""
    status: Optional[int] = None
    detail: str = ""
    body: str = "envelope"
    echo: str = "match"
    error_has_gst: bool = False
    replay_header: bool = False
    lookup_status: str = ""
    transport: bool = False
    bootstrap_binding: str = ""
    gst_header_matches_body: bool = True
    logout_binding_matches: bool = True
    has_set_cookie: bool = False
    action: str = ""
    new_year: int = 0
    batch_id: str = ""
    expected: int = 0
    in_revision: bool = False
    items: tuple = ()
    total_count: int = -1
    batch_version: int = 0
    reviewed_outside: bool = False
    versions: tuple = ()
    affects_current: bool = False
    filter_tag: str = ""
    payload: str = ""


@dataclass(frozen=True)
class StepResult:
    disposition: str
    state: State
    rules: tuple = ()
    effects: tuple = ()
    reason: str = ""
    classification: Optional[str] = None
    draft_effect: str = ""
    pending_draft: Optional[DraftEffectRequest] = None


# ---------------------------------------------------------------------------
# Immutable helpers
# ---------------------------------------------------------------------------


def get_req(s: State, kind: str) -> Optional[Req]:
    for r in s.reqs:
        if r.kind == kind:
            return r
    return None


def add_req(s: State, req: Req) -> State:
    kept = tuple(r for r in s.reqs if r.kind != req.kind)
    seq = max([s.req_seq, req.cap.request_id] + [r.cap.request_id for r in kept])
    return replace(s, reqs=tuple(sorted(kept + (req,), key=lambda r: r.kind)),
                   req_seq=seq)


def del_req(s: State, kind: str) -> State:
    return replace(s, reqs=tuple(r for r in s.reqs if r.kind != kind))


def _alloc_req(s: State, kind: str, **fields) -> tuple[State, Capture]:
    """Allocate a request with a globally distinct request_id and snapshot the
    current generation/bootstrap epochs/binding.

    R3.3 R07: BATCH/RECONCILE captures must take their original draft_id and
    draft_content_rev directly from the immutable OperationContext; callers
    are forbidden from supplying independent duplicate capture fields.
    """
    if kind in ("BATCH", "RECONCILE"):
        if "draft_id" in fields or "draft_content_rev" in fields:
            raise ValueError(
                f"{kind} capture draft ownership must come only from "
                "OperationContext")
        operation = fields.get("operation")
        fields["draft_id"] = operation.draft_id if operation is not None else 0
        fields["draft_content_rev"] = (
            operation.draft_rev if operation is not None else 0)
        # R3.4 SC-DEL-01: every outgoing DELETE branch funnels through here.
        if kind == "BATCH" and fields.get("op") == "DELETE":
            if (operation is None or operation.op != "DELETE"
                    or operation.payload != ""
                    or not valid_delete_wire(fields.get("payload", ""),
                                             fields.get("expected"))):
                raise ValueError(
                    "SC-DEL-01: DELETE body must be 0 bytes, expected_version "
                    "only in query, and no previous payload inherited")
        if kind == "RECONCILE" and operation is not None \
                and operation.op == "DELETE":
            if (operation.payload != ""
                    or fields.get("payload", "") != ""):
                raise ValueError(
                    "SC-DEL-01: DELETE operation payload must remain empty")
    req_id = s.req_seq + 1
    cap = Capture(
        request_id=req_id,
        generation=s.generation,
        bootstrap_epoch=s.bootstrap_epoch,
        binding=s.binding,
        **fields,
    )
    ns = replace(s, req_seq=req_id)
    ns = add_req(ns, Req(kind, cap))
    return ns, cap


def _alloc_op(s: State) -> tuple[State, int]:
    op_id = s.op_seq + 1
    return replace(s, op_seq=op_id), op_id


def clear_draft(s: State) -> State:
    return replace(
        s, draft="draft_none", draft_id=0, draft_kind="",
        draft_origin_batch="", draft_owner="", draft_resume="",
        draft_content_rev=0,
    )


def clear_creation(s: State) -> State:
    return replace(
        s, creation="C_idle", create_key="", create_fp="", create_op_id=0,
        create_draft_id=0, create_draft_content_rev=0, create_owner="",
        create_retry_right=False, create_action="done",
    )


def clear_batch(s: State) -> State:
    return replace(
        s, batch="M_idle", batch_op="", batch_id="", batch_expected=0,
        batch_owner="", batch_op_id=0, batch_draft_id=0,
        batch_draft_content_rev=0, batch_in_revision=False,
        batch_suspended_from="", batch_payload="",
        batch_operation=None,
    )


def clear_revision_pass(s: State) -> State:
    return replace(
        s, pass_id=0, pass_items=(), pass_pos=0, pass_skipped=(),
        pass_checked_items=(), pass_revisit_mode=False, pass_year=0,
        pass_owner="", pass_original_versions=(),
        revision_unavailable=False, revision_suspended_from="",
    )


def clear_counter(s: State) -> State:
    return replace(s, catalog_counter=None, counter_year=0, counter_owner="")


def clear_all_contexts(s: State) -> State:
    ns = clear_draft(s)
    ns = clear_creation(ns)
    ns = clear_batch(ns)
    ns = clear_revision_pass(ns)
    ns = clear_counter(ns)
    return replace(ns, revision="R_none", recon=None, deferred=(),
                   list_filter="all", list_refresh_pending=False,
                   counter_refresh_pending=False)


def write_recovery(s: State, key: str, fp: str, binding: str) -> State:
    if s.recovery is None:
        return replace(s, recovery=RecoveryRecord(key, fp, binding))
    if s.recovery.binding == binding and s.recovery.key == key:
        return replace(s, recovery=RecoveryRecord(key, fp, binding))
    return s


def delete_own_recovery(s: State) -> State:
    r = s.recovery
    if r is not None and r.binding == s.create_owner and r.key == s.create_key:
        return replace(s, recovery=None)
    return s


def add_deferred(s: State, batch_id: str, op: str, expected: int,
                 trigger: str, op_id: int = 0, payload: str = "",
                 operation: Optional[OperationContext] = None) -> State:
    kept = tuple(d for d in s.deferred if d.batch_id != batch_id)
    ctx = DeferredContext(batch_id, op, expected, trigger, op_id, payload,
                          operation)
    return replace(s, deferred=tuple(sorted(kept + (ctx,),
                                           key=lambda d: d.batch_id)))


def get_deferred(s: State, batch_id: str) -> Optional[DeferredContext]:
    for d in s.deferred:
        if d.batch_id == batch_id:
            return d
    return None


def remove_deferred(s: State, batch_id: str) -> State:
    return replace(s, deferred=tuple(d for d in s.deferred
                                     if d.batch_id != batch_id))


def _is_deferred(s: State, batch_id: str) -> bool:
    return get_deferred(s, batch_id) is not None


def _snapshot_version(s: State, batch_id: str) -> int:
    for b, v in s.pass_original_versions:
        if b == batch_id:
            return v
    return 0


def _schedule_counter_refresh(s: State) -> tuple[State, bool]:
    """Mandatory read-only revision-queue refresh; never alters the active pass
    snapshot.  Replaces a previously started request so its old response can
    never count as the result of the new refresh.  During revalidation/logout
    quarantine it records a pending obligation instead of sending anything."""
    if s.session in ("session_revalidating", "session_logging_out") \
            and s.binding != "NONE":
        return replace(s, counter_refresh_pending=True), False
    if (s.session != "session_active" or s.binding == "NONE"
            or s.revision in ("R_starting", "R_suspended")):
        return s, False
    ns = del_req(s, "REV_COUNTER")
    ns, _ = _alloc_req(ns, "REV_COUNTER", year=ns.local_year)
    return replace(ns, counter_refresh_pending=False), True


def _refresh_list(s: State) -> tuple[State, bool]:
    """Mandatory/current catalog list refresh; replaces any older LIST request
    with a new request id.  If session is not active, records pending refresh
    to be issued when the same binding is restored; new binding clears it."""
    if s.session != "session_active" or s.binding == "NONE":
        return replace(s, list_refresh_pending=True), False
    ns = del_req(s, "LIST")
    ns, _ = _alloc_req(ns, "LIST", year=ns.local_year,
                       filter_tag=ns.list_filter or "all", op="refresh")
    return replace(ns, list_refresh_pending=False), True


# ---------------------------------------------------------------------------
# Capture / E1 identity
# ---------------------------------------------------------------------------


def capture_matches(req_cap: Capture, ev_cap: Optional[Capture], kind: str,
                    state: State) -> bool:
    if ev_cap is None:
        return False
    if req_cap.request_id == 0 or req_cap.request_id != ev_cap.request_id:
        return False
    if req_cap.generation != ev_cap.generation \
            or ev_cap.generation != state.generation:
        return False
    if req_cap.bootstrap_epoch != ev_cap.bootstrap_epoch \
            or ev_cap.bootstrap_epoch != state.bootstrap_epoch:
        return False
    if req_cap.binding != ev_cap.binding:
        return False
    if kind == "BOOTSTRAP":
        return True
    if kind == "CREATE":
        return (req_cap.op_id == ev_cap.op_id
                and req_cap.key == ev_cap.key
                and req_cap.fingerprint == ev_cap.fingerprint
                and req_cap.action == ev_cap.action)
    if kind == "LOOKUP":
        return (req_cap.op_id == ev_cap.op_id
                and req_cap.key == ev_cap.key
                and req_cap.fingerprint == ev_cap.fingerprint)
    if kind == "BATCH":
        return (req_cap.op_id == ev_cap.op_id
                and req_cap.op == ev_cap.op
                and req_cap.batch_id == ev_cap.batch_id
                and req_cap.expected == ev_cap.expected
                and req_cap.pass_id == ev_cap.pass_id
                and req_cap.position == ev_cap.position
                and req_cap.payload == ev_cap.payload
                and req_cap.draft_id == ev_cap.draft_id
                and req_cap.draft_content_rev == ev_cap.draft_content_rev
                and req_cap.operation == ev_cap.operation)
    if kind == "RECONCILE":
        return (req_cap.op_id == ev_cap.op_id
                and req_cap.batch_id == ev_cap.batch_id
                and req_cap.expected == ev_cap.expected
                and req_cap.op == ev_cap.op
                and req_cap.pass_id == ev_cap.pass_id
                and req_cap.position == ev_cap.position
                and req_cap.payload == ev_cap.payload
                and req_cap.draft_id == ev_cap.draft_id
                and req_cap.draft_content_rev == ev_cap.draft_content_rev
                and req_cap.operation == ev_cap.operation)
    if kind in ("REV_START", "REV_COUNTER"):
        return req_cap.year == ev_cap.year and ev_cap.year == state.local_year
    if kind == "LIST":
        if req_cap.filter_tag != ev_cap.filter_tag:
            return False
        if req_cap.filter_tag == "unreviewed":
            return req_cap.year == ev_cap.year == state.local_year
        # Only the "unreviewed this year" list carries unreviewed_since/year.
        return True
    if kind == "SUGGESTIONS":
        return req_cap.filter_tag == ev_cap.filter_tag
    if kind == "LOGOUT":
        return True
    return False


# ---------------------------------------------------------------------------
# Quarantine / restore helpers
# ---------------------------------------------------------------------------


def _revision_target(s: State) -> str:
    r = s.revision
    if r == "R_none":
        return "R_none"
    if r == "R_suspended":
        return s.revision_suspended_from or "R_active"
    if r == "R_starting":
        return "R_ready"
    if r == "R_reconcile_ready":
        return ("R_reconcile_ready"
                if s.recon is not None and s.recon.phase == "ready"
                else "R_reconcile_required")
    if r in ("R_reconcile_required", "R_reconciling"):
        return ("R_reconcile_ready"
                if s.recon is not None and s.recon.phase == "ready"
                else "R_reconcile_required")
    if r == "R_active":
        interrupted = (
            (s.batch in BATCH_ACTIVE_STATES and s.batch_in_revision)
            or (s.recon is not None and s.recon.origin == "R")
        )
        return "R_reconcile_required" if interrupted else "R_active"
    return r


def _make_recon_from_batch(s: State, trigger: str) -> ReconContext:
    in_rev = s.batch_in_revision
    return ReconContext(
        batch_id=s.batch_id, op=s.batch_op, expected=s.batch_expected,
        pass_id=s.pass_id if in_rev else 0,
        position=s.pass_pos if in_rev else 0,
        skipped=s.pass_skipped if in_rev else (),
        origin="R" if in_rev else "M", trigger=trigger,
        phase="required", result="", actual_version=0,
        reviewed_outside=False, in_revision=in_rev, op_id=s.batch_op_id,
        payload=s.batch_payload, operation=s.batch_operation,
    )


def _ensure_pending_recon(s: State, rev_target: str) -> State:
    ns = s
    preserve_ready = (
        (rev_target == "R_reconcile_ready"
         or ns.batch_suspended_from == "M_reconcile_ready")
        and ns.recon is not None and ns.recon.phase == "ready"
    )
    if ns.recon is None:
        if ns.batch in BATCH_ACTIVE_STATES or \
                ns.batch == "M_revalidating_pending":
            if ns.batch_op and ns.batch_id:
                ns = replace(ns, recon=_make_recon_from_batch(ns, "interrupted"))
        elif rev_target == "R_reconcile_required" and ns.pass_items \
                and ns.pass_pos < len(ns.pass_items):
            cur = ns.pass_items[ns.pass_pos]
            d = get_deferred(ns, cur)
            if d is not None:
                op, op_id, payload = d.op, d.op_id, d.payload
                expected, operation = d.expected, d.operation
            else:
                op, op_id, payload = "REVIEW", 0, ""
                expected, operation = _snapshot_version(ns, cur), None
            ns = replace(ns, recon=ReconContext(
                batch_id=cur, op=op, expected=expected,
                pass_id=ns.pass_id, position=ns.pass_pos,
                skipped=ns.pass_skipped, origin="R", trigger="interrupted",
                phase="required", result="", actual_version=0,
                reviewed_outside=False, in_revision=True, op_id=op_id,
                payload=payload, operation=operation,
            ))
    if ns.recon is not None and not preserve_ready:
        if ns.recon.phase != "required" or ns.recon.result \
                or ns.recon.actual_version:
            ns = replace(ns, recon=replace(
                ns.recon, phase="required", result="", actual_version=0,
                reviewed_outside=False,
            ))
    return ns


def quarantine_contexts(s: State, *, for_logout_start: bool = False) -> State:
    ns = s
    rev_target = _revision_target(s)

    if ns.draft in ("draft_open_clean", "draft_open_modified",
                    "draft_confirm_close"):
        resume = ("clean" if ns.draft == "draft_open_clean"
                  else ("confirm" if (ns.draft == "draft_confirm_close"
                                      and for_logout_start) else "modified"))
        ns = replace(ns, draft="draft_suspended", draft_resume=resume)

    if ns.creation in CREATION_UNRESOLVED:
        ns = replace(ns, creation="C_revalidating_pending",
                     create_retry_right=False)

    if ns.batch in BATCH_ACTIVE_STATES:
        if (ns.batch == "M_reconcile_ready" and ns.recon is not None
                and ns.recon.phase == "ready"):
            sfrom = "M_reconcile_ready"
        else:
            sfrom = "M_uncertain"
        ns = replace(ns, batch="M_revalidating_pending",
                     batch_suspended_from=sfrom)

    if ns.revision != "R_none":
        ns = replace(ns, revision="R_suspended",
                     revision_suspended_from=rev_target)

    ns = _ensure_pending_recon(ns, rev_target)
    return ns


def _restore_quarantined(s: State, *, allow_confirm: bool) -> tuple[State, list[str]]:
    rules: list[str] = []
    ns = s

    if ns.draft == "draft_suspended":
        if ns.draft_resume == "clean":
            st = "draft_open_clean"
        elif ns.draft_resume == "confirm" and allow_confirm:
            st = "draft_confirm_close"
        else:
            st = "draft_open_modified"
        ns = replace(ns, draft=st, draft_resume="")
        rules.append("D10")

    if ns.creation == "C_revalidating_pending":
        # Q3: context restored, previously granted T19 permission annulled.
        ns = replace(ns, creation="C_uncertain_unchecked",
                     create_retry_right=False)
        rules.append("T27")

    if ns.batch == "M_revalidating_pending":
        target = ns.batch_suspended_from or "M_uncertain"
        if target not in ("M_uncertain", "M_reconcile_ready"):
            target = "M_uncertain"
        ns = replace(ns, batch=target, batch_suspended_from="")
        rules.append("M13")
        if target == "M_reconcile_ready":
            if ns.recon is None or ns.recon.phase != "ready":
                # cannot be ready without a ready context; fall back safely
                ns = replace(ns, batch="M_uncertain")
                target = "M_uncertain"
            else:
                ns = replace(ns, recon=ns.recon)
        if target == "M_uncertain" and ns.recon is None and ns.batch_op:
            ns = replace(ns, recon=_make_recon_from_batch(ns, "interrupted"))

    if ns.revision == "R_suspended":
        target = ns.revision_suspended_from or "R_active"
        if target == "R_reconcile_ready":
            if ns.recon is None or ns.recon.phase != "ready":
                target = "R_reconcile_required"
        if target == "R_reconcile_required" and ns.recon is None:
            ns = replace(ns, revision="R_reconcile_required")
            ns = _ensure_pending_recon(ns, "R_reconcile_required")
        ns = replace(ns, revision=target, revision_suspended_from="")
        rules.append("R20")

    if ns.recon is not None:
        keep_ready = (
            ns.recon.phase == "ready"
            and (ns.revision == "R_reconcile_ready"
                 or ns.batch == "M_reconcile_ready")
        )
        if not keep_ready and (ns.recon.phase != "required"
                               or ns.recon.result
                               or ns.recon.actual_version):
            ns = replace(ns, recon=replace(
                ns.recon, phase="required", result="", actual_version=0,
                reviewed_outside=False,
            ))

    ns = replace(ns, session="session_active", doc_fresh=False, reqs=())
    if ns.counter_refresh_pending:
        ns, added = _schedule_counter_refresh(ns)
        if added:
            rules.append("COUNTER-REFRESH-RESTORE")
    if ns.list_refresh_pending:
        ns, added = _refresh_list(ns)
        if added:
            rules.append("LIST-REFRESH")
    return ns, rules


def _send_bootstrap(s: State) -> State:
    """Start a bootstrap with new generation+bootstrap epochs and distinct id."""
    ns = replace(s, reqs=(), generation=s.generation + 1,
                 bootstrap_epoch=s.bootstrap_epoch + 1,
                 session="session_revalidating")
    ns, _ = _alloc_req(ns, "BOOTSTRAP")
    return ns


def start_revalidation_core(s: State) -> State:
    ns = quarantine_contexts(s)
    return _send_bootstrap(ns)


# ---------------------------------------------------------------------------
# Single draft-effect gate (Q11/Q12)
# ---------------------------------------------------------------------------


def _apply_draft_effect_once(before: State, res: StepResult, ev: Event
                             ) -> StepResult:
    req = res.pending_draft
    if res.disposition != TRANSITION or req is None:
        return res
    after = res.state
    cap = ev.capture
    ok = True
    if req.kind == "create":
        # draft_id + operation identity + binding (+ content revision)
        if not (before.create_op_id == req.op_id != 0
                and before.create_owner == req.binding == before.binding
                and before.create_draft_id == req.draft_id
                and before.create_draft_content_rev == req.draft_content_rev
                and (not req.key or before.create_key == req.key)):
            ok = False
        if cap is not None:
            if not (cap.op_id == req.op_id and cap.binding == req.binding
                    and cap.draft_id == req.draft_id
                    and cap.draft_content_rev == req.draft_content_rev
                    and cap.binding == before.binding):
                ok = False
        elif ev.name != "OUTCOME_SHOWN":
            ok = False
        if not (after.draft_id == req.draft_id != 0
                and after.draft_kind == "create"
                and after.draft_owner == req.binding == after.binding
                and after.draft_content_rev == req.draft_content_rev
                and after.draft in ("draft_open_clean", "draft_open_modified")):
            ok = False
        if not ok:
            return replace(res, pending_draft=None)
        rules = list(res.rules) + [req.rule]
        if req.mode == "close":
            ns = clear_draft(after)
        elif req.mode == "more":
            ns = replace(after, draft="draft_open_clean", draft_resume="",
                         draft_content_rev=req.draft_content_rev + 1)
        elif req.mode == "preserve":
            ns = replace(after, draft="draft_open_modified", draft_resume="")
        else:
            return replace(res, pending_draft=None)
        return replace(res, state=ns, rules=tuple(rules), pending_draft=None,
                       draft_effect="result")

    if req.kind == "edit":
        if not (before.batch_op_id == req.op_id != 0
                and before.batch_owner == req.binding == before.binding
                and before.batch_draft_id == req.draft_id
                and before.batch_draft_content_rev == req.draft_content_rev
                and before.batch_id == req.batch_id):
            ok = False
        if cap is None or not (
                cap.op_id == req.op_id and cap.binding == req.binding
                and cap.draft_id == req.draft_id
                and cap.draft_content_rev == req.draft_content_rev
                and cap.batch_id == req.batch_id
                and cap.binding == before.binding):
            ok = False
        if not (after.draft_id == req.draft_id != 0
                and after.draft_kind == "edit"
                and after.draft_origin_batch == req.batch_id
                and after.draft_owner == req.binding == after.binding
                and after.draft_content_rev == req.draft_content_rev
                and after.draft in ("draft_open_clean", "draft_open_modified")):
            ok = False
        if not ok:
            return replace(res, pending_draft=None)
        rules = list(res.rules) + [req.rule]
        if req.mode == "close":
            ns = clear_draft(after)
        elif req.mode == "preserve_modified":
            ns = replace(after, draft="draft_open_modified", draft_resume="")
        else:
            return replace(res, pending_draft=None)
        return replace(res, state=ns, rules=tuple(rules), pending_draft=None,
                       draft_effect="result")

    return replace(res, pending_draft=None)


def _create_draft_request(s: State, mode: str, rule: str
                          ) -> Optional[DraftEffectRequest]:
    if s.create_op_id == 0 or s.create_draft_id == 0:
        return None
    return DraftEffectRequest(
        kind="create", mode=mode, rule=rule, op_id=s.create_op_id,
        draft_id=s.create_draft_id,
        draft_content_rev=s.create_draft_content_rev,
        binding=s.create_owner, key=s.create_key, action=s.create_action,
    )


def _edit_draft_request(s: State, mode: str, rule: str
                        ) -> Optional[DraftEffectRequest]:
    if s.batch_op_id == 0 or s.batch_draft_id == 0:
        return None
    return DraftEffectRequest(
        kind="edit", mode=mode, rule=rule, op_id=s.batch_op_id,
        draft_id=s.batch_draft_id,
        draft_content_rev=s.batch_draft_content_rev,
        binding=s.batch_owner, batch_id=s.batch_id,
    )


# ---------------------------------------------------------------------------
# Result constructors
# ---------------------------------------------------------------------------


def _ignore(s: State, reason: str = "E1 stale / inactive request capture") -> StepResult:
    return StepResult(IGNORE_STALE, s, reason=reason)


def _reject(s: State, reason: str, rules: tuple = ()) -> StepResult:
    return StepResult(REJECT, s, rules=rules, reason=reason)


def _transition(s: State, ns: State, rules, effects=(), *, cls=None,
                pending: Optional[DraftEffectRequest] = None,
                reason: str = "") -> StepResult:
    return StepResult(TRANSITION, ns, tuple(rules), tuple(effects), reason,
                      cls, "", pending)


def _coalesce(s: State, rule: str, reason: str) -> StepResult:
    return StepResult(COALESCE, s, (rule,), (), reason)


# ---------------------------------------------------------------------------
# Bootstrap / logout
# ---------------------------------------------------------------------------


def _handle_bootstrap(s: State, ev: Event, cls: str) -> StepResult:
    req = get_req(s, "BOOTSTRAP")
    if req is None or not capture_matches(req.cap, ev.capture, "BOOTSTRAP", s):
        return _ignore(s)
    base = del_req(s, "BOOTSTRAP")

    if cls == CONFIRMED_SUCCESS:
        new_b = ev.bootstrap_binding
        if s.binding != "NONE" and new_b == s.binding:
            ns, rules = _restore_quarantined(base, allow_confirm=False)
            eff = ["RESTORE_QUARANTINE"]
            if "COUNTER-REFRESH-RESTORE" in rules:
                eff.append("GET_COUNTER")
            if "LIST-REFRESH" in rules:
                eff.append("GET_LIST")
            return _transition(s, ns, ("S03",) + tuple(rules), eff)
        old_fresh = s.doc_fresh
        old_binding = s.binding
        ns = clear_all_contexts(base)
        ns = replace(ns, session="session_active", binding=new_b,
                     doc_fresh=False, reqs=())
        rules: list[str] = ["S04"]
        if old_binding != "NONE" and old_binding != new_b:
            rules.extend(["D12", "T28", "M14", "R21"])
        if old_fresh and ns.recovery is not None and ns.recovery.binding == new_b:
            ns, op_id = _alloc_op(ns)
            ns = replace(
                ns, creation="C_uncertain_unchecked",
                create_key=ns.recovery.key,
                create_fp=ns.recovery.fingerprint,
                create_op_id=op_id, create_draft_id=0,
                create_draft_content_rev=0, create_owner=new_b,
                create_retry_right=False, create_action="done",
            )
            rules.append("T02")
        return _transition(s, ns, rules, ("ACCEPT_BINDING", "CLEAR_OLD_BINDING"))

    if (cls == SESSION_ERROR and ev.status == 401
            and ev.detail == "not_authenticated"):
        ns = clear_all_contexts(base)
        ns = replace(ns, session="signed_out", binding="NONE",
                     doc_fresh=False, reqs=())
        return _transition(s, ns, ("S05", "D12", "T28", "M14", "R21"),
                           ("CLEAR_ALL_BINDING_CONTEXT",))

    # S06: any unconfirmed bootstrap outcome, including Q1 invalid_query 400.
    ns = base
    return _transition(s, ns, ("S06",), ("BOOTSTRAP_UNCONFIRMED",), cls=cls)


def _handle_logout_response(s: State, ev: Event, cls: str) -> StepResult:
    req = get_req(s, "LOGOUT")
    if req is None or not capture_matches(req.cap, ev.capture, "LOGOUT", s):
        return _ignore(s)
    if s.session != "session_logging_out":
        return _ignore(s)

    # Client never clears buffers on a defective/invalid confirmation.  The
    # absence of Set-Cookie is additionally asserted server-side (Q13).
    if ev.has_set_cookie:
        ns = start_revalidation_core(s)
        return _transition(
            s, ns, ("S10", "DEFECT_SET_COOKIE"),
            ("UNCONFIRMED_LOGOUT", "KEEP_QUARANTINE", "START_REVALIDATION"),
            cls=cls, reason="Set-Cookie forbidden on Garden logout",
        )

    if cls == CONFIRMED_SUCCESS:
        ns = clear_all_contexts(s)
        ns = del_req(ns, "LOGOUT")
        ns = start_revalidation_core(ns)
        return _transition(
            s, ns, ("S09", "T28", "M14", "D12", "R21"),
            ("CLEAR_BINDING_CONTEXT", "START_REVALIDATION"), cls=cls,
        )

    if cls in (CONFIRMED_REFUSAL, VALID_503_PRE_MUTATION):
        # S11: confirmed non-execution; restore context; T19 right annulled.
        base = del_req(s, "LOGOUT")
        ns, rules = _restore_quarantined(base, allow_confirm=True)
        eff = ["RESTORE_QUARANTINE"]
        if "COUNTER-REFRESH-RESTORE" in rules:
            eff.append("GET_COUNTER")
        if "LIST-REFRESH" in rules:
            eff.append("GET_LIST")
        return _transition(s, ns, ("S11",) + tuple(rules), eff, cls=cls)

    if cls == SESSION_ERROR:
        ns = start_revalidation_core(s)
        return _transition(
            s, ns, ("S12", "T08", "M12", "D09", "R18"),
            ("KEEP_QUARANTINE", "START_REVALIDATION"), cls=cls,
        )

    # S10: invalid confirmation / 500 / unreadable / transport / echo mismatch
    # -> revalidation WITHOUT clearing (Q13).
    ns = start_revalidation_core(s)
    return _transition(
        s, ns, ("S10", "T08", "M12", "D09", "R18"),
        ("HIDE_QUARANTINE", "START_REVALIDATION"), cls=cls,
    )


# ---------------------------------------------------------------------------
# Create / Lookup
# ---------------------------------------------------------------------------


def _handle_create_response(s: State, ev: Event, cls: str) -> StepResult:
    req = get_req(s, "CREATE")
    if req is None or not capture_matches(req.cap, ev.capture, "CREATE", s):
        return _ignore(s)
    fresh = s.creation == "C_submitting_fresh"
    retry = s.creation == "C_retrying"
    if not (fresh or retry):
        return _ignore(s)

    if cls == ECHO_MISMATCH:
        ns = start_revalidation_core(s)
        return _transition(s, ns, ("S01", "T08"), ("START_REVALIDATION",),
                           cls=cls)
    if cls == SESSION_ERROR:
        ns = start_revalidation_core(s)
        return _transition(s, ns, ("S02", "T08"), ("START_REVALIDATION",),
                           cls=cls)

    base = del_req(s, "CREATE")
    rule_unc = "T07" if fresh else "T26"

    if cls in (VALID_500_UNCONFIRMED, UNREADABLE_OR_INFRASTRUCTURE,
               TRANSPORT_UNCONFIRMED):
        ns = replace(base, creation="C_uncertain_unchecked",
                     create_retry_right=False)
        return _transition(s, ns, (rule_unc,), ("PRESERVE_INTENT",), cls=cls)

    if cls == VALID_503_PRE_MUTATION:
        if fresh:
            ns0 = delete_own_recovery(base)
            ns = replace(ns0, creation="C_resolved_rejected",
                         create_retry_right=False)
            return _transition(
                s, ns, ("T04",), ("CLEAR_OWN_RECOVERY",), cls=cls,
                pending=_create_draft_request(s, "preserve", "D15"),
            )
        ns = replace(base, creation="C_uncertain_unchecked",
                     create_retry_right=False)
        return _transition(s, ns, ("T25",), ("PRESERVE_INTENT",), cls=cls)

    if cls == CONFIRMED_REFUSAL:
        detail = ev.detail
        if detail == "garden_seed_batch_key_reused":
            ns0 = delete_own_recovery(base)
            ns = replace(ns0, creation="C_resolved_conflict",
                         create_retry_right=False)
            return _transition(s, ns, ("T05" if fresh else "T23",),
                               ("CLEAR_OWN_RECOVERY",), cls=cls)
        if detail == "garden_seed_batch_deleted":
            ns0 = delete_own_recovery(base)
            ns = replace(ns0, creation="C_resolved_deleted",
                         create_retry_right=False)
            return _transition(s, ns, ("T06" if fresh else "T24",),
                               ("CLEAR_OWN_RECOVERY",), cls=cls)
        if fresh:
            ns0 = delete_own_recovery(base)
            ns = replace(ns0, creation="C_resolved_rejected",
                         create_retry_right=False)
            return _transition(
                s, ns, ("T04",), ("CLEAR_OWN_RECOVERY",), cls=cls,
                pending=_create_draft_request(s, "preserve", "D15"),
            )
        ns = replace(base, creation="C_uncertain_unchecked",
                     create_retry_right=False)
        return _transition(s, ns, ("T25",), ("PRESERVE_INTENT",), cls=cls)

    if cls == CONFIRMED_SUCCESS and not valid_version(ev.batch_version):
        ns = replace(base, creation="C_uncertain_unchecked",
                     create_retry_right=False)
        return _transition(s, ns, (rule_unc,), ("PRESERVE_INTENT",),
                           cls=UNREADABLE_OR_INFRASTRUCTURE)

    if cls == CONFIRMED_SUCCESS:
        ns0 = delete_own_recovery(base)
        ns = replace(ns0, creation="C_resolved_success",
                     create_retry_right=False)
        mode = "more" if s.create_action == "more" else "close"
        rule_d = "D14" if mode == "more" else "D13"
        return _transition(
            s, ns, ("T03" if fresh else "T22",),
            ("CLEAR_OWN_RECOVERY", "CLEAR_CREATE_REQ"), cls=cls,
            pending=_create_draft_request(s, mode, rule_d),
        )

    return _transition(s, base, ("CREATE-UNCLASSIFIED",), (), cls=cls)


def _handle_lookup_response(s: State, ev: Event, cls: str) -> StepResult:
    req = get_req(s, "LOOKUP")
    if req is None or not capture_matches(req.cap, ev.capture, "LOOKUP", s):
        return _ignore(s)
    if s.creation != "C_lookup_in_progress":
        return _ignore(s)

    if cls == ECHO_MISMATCH:
        ns = start_revalidation_core(s)
        return _transition(s, ns, ("S01", "T08"), ("START_REVALIDATION",),
                           cls=cls)
    if cls == SESSION_ERROR:
        ns = start_revalidation_core(s)
        return _transition(s, ns, ("S02", "T08"), ("START_REVALIDATION",),
                           cls=cls)

    base = del_req(s, "LOOKUP")

    if cls == CONFIRMED_SUCCESS:
        status = ev.lookup_status
        if status == "found":
            # R3.3: nested Batch card version is normative; invalid version
            # must never complete the intent or clear own recovery.
            if not valid_version(ev.batch_version):
                ns = replace(base, creation="C_uncertain_unchecked",
                             create_retry_right=False)
                return _transition(s, ns, ("T18",), ("PRESERVE_INTENT",),
                                   cls=UNREADABLE_OR_INFRASTRUCTURE)
            ns0 = delete_own_recovery(base)
            ns = replace(ns0, creation="C_resolved_success",
                         create_retry_right=False)
            return _transition(
                s, ns, ("T14",), ("CLEAR_OWN_RECOVERY", "SHOW_BATCH"),
                cls=cls,
                pending=_create_draft_request(s, "close", "D13"),
            )
        if status == "deleted":
            ns0 = delete_own_recovery(base)
            ns = replace(ns0, creation="C_resolved_deleted",
                         create_retry_right=False)
            return _transition(s, ns, ("T15",), ("CLEAR_OWN_RECOVERY",),
                               cls=cls)
        if status == "key_reused":
            ns0 = delete_own_recovery(base)
            ns = replace(ns0, creation="C_resolved_conflict",
                         create_retry_right=False)
            return _transition(s, ns, ("T16",), ("CLEAR_OWN_RECOVERY",),
                               cls=cls)
        if status == "not_found":
            ns = replace(base, creation="C_lookup_not_found_ready",
                         create_retry_right=True)
            return _transition(s, ns, ("T17",), ("GRANT_RETRY_RIGHT",),
                               cls=cls)
        return _transition(s, base, ("LOOKUP-UNCLASSIFIED",), (), cls=cls)

    if cls in (VALID_500_UNCONFIRMED, VALID_503_PRE_MUTATION,
               CONFIRMED_REFUSAL, UNREADABLE_OR_INFRASTRUCTURE,
               TRANSPORT_UNCONFIRMED):
        ns = replace(base, creation="C_uncertain_unchecked",
                     create_retry_right=False)
        return _transition(s, ns, ("T18",), ("PRESERVE_INTENT",), cls=cls)

    return _transition(s, base, ("LOOKUP-UNCLASSIFIED",), (), cls=cls)


# ---------------------------------------------------------------------------
# Pass progression helpers (Q10)
# ---------------------------------------------------------------------------


def _next_pass_state(s: State, current: str, *, reviewed: bool,
                     skipped: bool) -> State:
    """Update checked/skipped sets and advance position within the SAME pass.

    - Normal mode scans forward for the next item not checked/skipped.
    - Revisit mode (after RETURN_TO_SKIPPED) picks the next item still marked
      skipped (never the just-processed current item).
    The snapshot, original versions, pass_id, pass_year and catalog counter are
    never modified here.
    """
    checked = tuple(s.pass_checked_items)
    skipped_set = tuple(s.pass_skipped)
    if reviewed and current not in checked:
        checked = checked + (current,)
    if skipped and current not in skipped_set:
        skipped_set = skipped_set + (current,)

    if s.pass_revisit_mode:
        if skipped:
            # R3: repeated skip while traversing returned batches finishes the
            # revisit round with the summary; no cyclic re-selection.  A new
            # round starts only by an explicit RETURN_TO_SKIPPED.
            return replace(
                s, pass_checked_items=checked, pass_skipped=skipped_set,
                pass_pos=len(s.pass_items), pass_revisit_mode=False,
                revision="R_summary", revision_unavailable=False, recon=None,
            )
        candidates = [
            (i, it) for i, it in enumerate(s.pass_items)
            if it in skipped_set and it != current
        ]
        if candidates:
            idx, nxt = candidates[0]
            skipped_set = tuple(x for x in skipped_set if x != nxt)
            # Q10/R3.2: each revisited skipped batch gets fresh version
            # reconciliation before a mutation; preserve any deferred original
            # OperationContext instead of synthesizing REVIEW.
            d = get_deferred(s, nxt)
            if d is not None:
                op, op_id, payload = d.op, d.op_id, d.payload
                expected, operation = d.expected, d.operation
            else:
                op, op_id, payload = "REVIEW", 0, ""
                expected, operation = _snapshot_version(s, nxt), None
            ctx = ReconContext(
                batch_id=nxt, op=op, expected=expected,
                pass_id=s.pass_id, position=idx, skipped=skipped_set,
                origin="R", trigger="return_to_skipped", phase="required",
                result="", actual_version=0, reviewed_outside=False,
                in_revision=True, op_id=op_id, payload=payload,
                operation=operation,
            )
            return replace(
                s, pass_checked_items=checked, pass_skipped=skipped_set,
                pass_pos=idx, pass_revisit_mode=True,
                revision="R_reconcile_required", revision_unavailable=False,
                recon=ctx,
            )
        return replace(s, pass_checked_items=checked,
                       pass_skipped=skipped_set,
                       pass_pos=len(s.pass_items), pass_revisit_mode=False,
                       revision="R_summary", revision_unavailable=False,
                       recon=None)

    # Normal forward scan
    for i in range(s.pass_pos + 1, len(s.pass_items)):
        it = s.pass_items[i]
        if it not in checked and it not in skipped_set:
            return replace(s, pass_checked_items=checked,
                           pass_skipped=skipped_set, pass_pos=i,
                           pass_revisit_mode=False, revision="R_active",
                           revision_unavailable=False)
    return replace(s, pass_checked_items=checked,
                   pass_skipped=skipped_set,
                   pass_pos=len(s.pass_items), pass_revisit_mode=False,
                   revision="R_summary", revision_unavailable=False)


# ---------------------------------------------------------------------------
# Batch mutation response
# ---------------------------------------------------------------------------


def _handle_batch_response(s: State, ev: Event, cls: str) -> StepResult:
    req = get_req(s, "BATCH")
    if req is None or not capture_matches(req.cap, ev.capture, "BATCH", s):
        return _ignore(s)
    if s.batch != "M_inflight":
        return _ignore(s)

    op = s.batch_op
    in_rev = s.batch_in_revision
    batch_id = s.batch_id
    expected = s.batch_expected
    op_id = s.batch_op_id
    draft_pending_preserve = (
        _edit_draft_request(s, "preserve_modified",
                            "D17" if ev.detail.startswith("invalid_") else "D18")
        if op == "PATCH" else None
    )

    if cls == ECHO_MISMATCH:
        ns = start_revalidation_core(s)
        return _transition(
            s, ns, ("S01", "M04", "M12", "D09") + (("R18",) if in_rev else ()),
            ("PRESERVE_INTENT", "START_REVALIDATION"), cls=cls,
        )

    if cls == SESSION_ERROR:
        ns_clear = del_req(clear_batch(s), "BATCH")
        ns = start_revalidation_core(ns_clear)
        rules = ["S02", "M05", "D09"] + (["R18"] if in_rev else [])
        return _transition(
            s, ns, rules,
            ("CONFIRMED_NON_EXECUTION", "CLEAR_BATCH_CONTEXT",
             "START_REVALIDATION"), cls=cls,
        )

    base = del_req(s, "BATCH")

    if cls in (VALID_500_UNCONFIRMED, UNREADABLE_OR_INFRASTRUCTURE,
               TRANSPORT_UNCONFIRMED):
        ns = replace(base, batch="M_uncertain")
        if in_rev:
            ctx = ReconContext(
                batch_id=batch_id, op=op, expected=expected,
                pass_id=s.pass_id, position=s.pass_pos,
                skipped=s.pass_skipped, origin="R", trigger="uncertain",
                phase="required", result="", actual_version=0,
                reviewed_outside=False, in_revision=True, op_id=op_id,
                payload=s.batch_payload, operation=s.batch_operation,
            )
            ns = replace(ns, revision="R_reconcile_required", recon=ctx,
                         revision_unavailable=False)
            rules = ["M04", "R11"]
        else:
            ctx = ReconContext(
                batch_id=batch_id, op=op, expected=expected, pass_id=0,
                position=0, skipped=(), origin="M", trigger="uncertain",
                phase="required", result="", actual_version=0,
                reviewed_outside=False, in_revision=False, op_id=op_id,
                payload=s.batch_payload, operation=s.batch_operation,
            )
            ns = replace(ns, recon=ctx)
            rules = ["M04"]
        return _transition(s, ns, rules, ("PRESERVE_INTENT",), cls=cls,
                           pending=draft_pending_preserve)

    if cls == VALID_503_PRE_MUTATION:
        ns = clear_batch(base)
        ns = replace(ns, batch="M_idle")
        if in_rev:
            ns = replace(ns, revision=("R_exhausted"
                                       if s.revision == "R_exhausted"
                                       else "R_active"), recon=None)
        return _transition(s, ns, ("M03",), ("CONFIRMED_NON_EXECUTION",),
                           cls=cls, pending=draft_pending_preserve)

    if cls == CONFIRMED_REFUSAL:
        detail = ev.detail
        if detail == "garden_seed_batch_conflict":
            if in_rev:
                ctx = ReconContext(
                    batch_id=batch_id, op=op, expected=expected,
                    pass_id=s.pass_id, position=s.pass_pos,
                    skipped=s.pass_skipped, origin="R", trigger="conflict",
                    phase="inflight", result="", actual_version=0,
                    reviewed_outside=False, in_revision=True, op_id=op_id,
                    payload=s.batch_payload,
                    operation=s.batch_operation,
                )
                ns = clear_batch(base)
                ns = replace(ns, batch="M_idle", revision="R_reconciling",
                             recon=ctx, revision_unavailable=False)
                ns, _ = _alloc_req(
                    ns, "RECONCILE", op_id=op_id, batch_id=batch_id,
                    expected=expected, pass_id=s.pass_id,
                    position=s.pass_pos, op=op, payload=s.batch_payload,
                    operation=s.batch_operation,
                )
                return _transition(
                    s, ns, ("M03", "R07"),
                    ("GET_RECONCILE", "CONFLICT_RECONCILE"),
                    cls=cls,
                    pending=_edit_draft_request(s, "preserve_modified", "D18")
                    if op == "PATCH" else None,
                )
            ns = clear_batch(base)
            ns = replace(ns, batch="M_idle", recon=None)
            return _transition(
                s, ns, ("M03",), ("SHOW_CONFLICT",), cls=cls,
                pending=_edit_draft_request(s, "preserve_modified", "D18")
                if op == "PATCH" else None,
            )

        if detail == "garden_seed_batch_version_exhausted":
            ns = clear_batch(base)
            ns = replace(ns, batch="M_idle", recon=None)
            if in_rev:
                ns = replace(ns, revision="R_exhausted")
                rules = ("M03", "R10")
            else:
                rules = ("M03",)
            return _transition(
                s, ns, rules, ("SHOW_VERSION_EXHAUSTED",), cls=cls,
                pending=_edit_draft_request(s, "preserve_modified", "D18")
                if op == "PATCH" else None,
            )

        if detail == "garden_seed_batch_not_found":
            ns = clear_batch(base)
            ns = replace(ns, batch="M_idle", recon=None)
            if in_rev:
                ns = replace(ns, revision="R_active",
                             revision_unavailable=True)
                rules = ("M03", "R09")
            else:
                rules = ("M03",)
            return _transition(s, ns, rules, ("SHOW_BATCH_UNAVAILABLE",),
                               cls=cls,
                               pending=_edit_draft_request(
                                   s, "preserve_modified", "D18")
                               if op == "PATCH" else None)

        ns = clear_batch(base)
        ns = replace(ns, batch="M_idle", recon=None)
        if in_rev:
            ns = replace(ns, revision=("R_exhausted"
                                       if s.revision == "R_exhausted"
                                       else "R_active"))
        rule_edit = ("D17" if detail.startswith("invalid_") else "D18")
        return _transition(
            s, ns, ("M03",), ("SHOW_REFUSAL",), cls=cls,
            pending=_edit_draft_request(s, "preserve_modified", rule_edit)
            if op == "PATCH" else None,
        )

    if cls == CONFIRMED_SUCCESS:
        if op == "DELETE":
            ns = clear_batch(base)
            ns = replace(ns, batch="M_idle", recon=None)
            if in_rev:
                ns = replace(ns, revision="R_active",
                             revision_unavailable=True)
                ns, added = _schedule_counter_refresh(ns)
                eff = ["DELETE_NO_CREDIT", "BLOCK_CURRENT_UNTIL_CHOICE"]
                if added:
                    eff.append("GET_COUNTER")
                return _transition(s, ns, ("M02", "R06"), eff, cls=cls)
            ns, added = _schedule_counter_refresh(ns)
            eff = ["SHOW_DELETED"] + (["GET_COUNTER"] if added else [])
            return _transition(s, ns, ("M02",), eff, cls=cls)

        if op == "PATCH":
            ns = clear_batch(base)
            ns = replace(ns, batch="M_idle", recon=None)
            if in_rev:
                ns = replace(ns, revision="R_active",
                             revision_unavailable=False)
                rules = ("M02", "R06")
            else:
                rules = ("M02",)
            return _transition(
                s, ns, rules, ("APPLY_PATCH",), cls=cls,
                pending=_edit_draft_request(s, "close", "D16")
                if op == "PATCH" else None,
            )

        if op == "REVIEW":
            ns = clear_batch(base)
            ns = replace(ns, batch="M_idle", recon=None)
            if in_rev:
                current = s.pass_items[s.pass_pos]
                ns = _next_pass_state(ns, current, reviewed=True,
                                      skipped=False)
                ns, added = _schedule_counter_refresh(ns)
                eff = ["CREDIT_REVIEW", "ADVANCE_POSITION"]
                if added:
                    eff.append("GET_COUNTER")
                return _transition(s, ns, ("M02", "R06"), eff, cls=cls)
            ns, added = _schedule_counter_refresh(ns)
            eff = ["SHOW_REVIEWED"] + (["GET_COUNTER"] if added else [])
            return _transition(s, ns, ("M02",), eff, cls=cls)

        return _transition(s, base, ("BATCH-UNCLASSIFIED",), (), cls=cls)

    return _transition(s, base, ("BATCH-UNCLASSIFIED",), (), cls=cls)


# ---------------------------------------------------------------------------
# Reconciliation response
# ---------------------------------------------------------------------------


def _handle_reconcile_response(s: State, ev: Event, cls: str) -> StepResult:
    req = get_req(s, "RECONCILE")
    if req is None or not capture_matches(req.cap, ev.capture, "RECONCILE", s):
        return _ignore(s)
    if s.recon is None or s.recon.phase != "inflight":
        return _ignore(s)

    if cls == ECHO_MISMATCH:
        ns = start_revalidation_core(s)
        return _transition(
            s, ns, ("S01", "D09", "M12", "R18"),
            ("KEEP_RECON_CONTEXT", "START_REVALIDATION"), cls=cls)
    if cls == SESSION_ERROR:
        ns = start_revalidation_core(s)
        return _transition(
            s, ns, ("S02", "D09", "M12", "R18"),
            ("KEEP_RECON_CONTEXT", "START_REVALIDATION"), cls=cls)

    base = del_req(s, "RECONCILE")
    ctx = base.recon
    assert ctx is not None

    if cls == CONFIRMED_REFUSAL and ev.detail == "garden_seed_batch_not_found":
        new_ctx = replace(ctx, phase="ready", result="unavailable",
                          actual_version=0, reviewed_outside=False)
        ns = replace(remove_deferred(base, ctx.batch_id), recon=new_ctx)
        rules = []
        if s.revision == "R_reconciling":
            ns = replace(ns, revision="R_reconcile_ready")
            rules.append("R14")
        if s.batch == "M_reconciling":
            ns = replace(ns, batch="M_reconcile_ready")
            rules.append("M08")
        if not rules:
            rules = ["R15"]
        return _transition(s, ns, rules,
                           ("SHOW_BATCH_UNAVAILABLE",
                            "BLOCK_WRITE_UNTIL_CHOICE"), cls=cls)

    if cls == CONFIRMED_SUCCESS and valid_version(ev.batch_version):
        # R3: valid card version range is 1..2147483647; otherwise the card is
        # not a confirmed reconcile success.
        new_ctx = replace(ctx, phase="ready", result="batch",
                          actual_version=ev.batch_version,
                          reviewed_outside=ev.reviewed_outside)
        ns = replace(remove_deferred(base, ctx.batch_id), recon=new_ctx)
        rules = []
        if s.revision == "R_reconciling":
            ns = replace(ns, revision="R_reconcile_ready")
            rules.append("R13")
        if s.batch == "M_reconciling":
            ns = replace(ns, batch="M_reconcile_ready")
            rules.append("M07")
        if not rules:
            rules = ["R15"]
        eff = ["SHOW_ACTUAL_CARD", "BLOCK_WRITE_UNTIL_CHOICE"]
        if ev.reviewed_outside:
            eff.append("SHOW_REVIEWED_ELSEWHERE_NOT_CREDITED")
        return _transition(s, ns, rules, eff, cls=cls)

    # R15/M09: read error or invalid card (missing/out-of-range version).
    new_ctx = replace(ctx, phase="required", result="",
                      actual_version=0, reviewed_outside=False)
    ns = replace(base, recon=new_ctx)
    rules = []
    if s.revision == "R_reconciling":
        ns = replace(ns, revision="R_reconcile_required")
        rules.append("R15")
    if s.batch == "M_reconciling":
        ns = replace(ns, batch="M_uncertain")
        rules.append("M09")
    if not rules:
        rules = ["R15"]
    card_invalid = (ev.status == 200 and ev.body == "batch"
                    and not valid_version(ev.batch_version))
    if card_invalid:
        rules.append("INVALID_RECONCILE_CARD")
    return _transition(s, ns, rules, ("KEEP_RECON_CONTEXT",), cls=cls)


# ---------------------------------------------------------------------------
# Revision start / counter / reads
# ---------------------------------------------------------------------------


def _handle_rev_counter_response(s: State, ev: Event, cls: str) -> StepResult:
    req = get_req(s, "REV_COUNTER")
    if req is None or not capture_matches(req.cap, ev.capture,
                                          "REV_COUNTER", s):
        return _ignore(s)
    if cls == ECHO_MISMATCH:
        ns = start_revalidation_core(s)
        return _transition(s, ns, ("S01", "D09", "M12", "R18"),
                           ("START_REVALIDATION",), cls=cls)
    if cls == SESSION_ERROR:
        ns = start_revalidation_core(s)
        return _transition(s, ns, ("S02", "D09", "M12", "R18"),
                           ("START_REVALIDATION",), cls=cls)

    base = del_req(s, "REV_COUNTER")
    valid_queue = (cls == CONFIRMED_SUCCESS and ev.total_count >= 0
                   and ev.total_count == len(ev.items)
                   and valid_queue_versions(ev.items, ev.versions))
    if not valid_queue:
        # R01-ERROR is an explicit TRANSITION (never REJECT); catalog counter
        # preserved, active pass snapshot untouched, no auto retry.
        return _transition(s, base, ("R01-ERROR",),
                           ("SHOW_COUNTER_ERROR",), cls=cls)

    ns = replace(base, catalog_counter=ev.total_count,
                 counter_year=base.local_year, counter_owner=base.binding)
    if base.revision == "R_none":
        ns = replace(ns, revision="R_ready")
    # Active pass snapshot / position / skipped / pass_year are NEVER touched.
    return _transition(s, ns, ("R01",), ("UPDATE_COUNTER_ONLY",), cls=cls)


def _handle_rev_start_response(s: State, ev: Event, cls: str) -> StepResult:
    req = get_req(s, "REV_START")
    if req is None or not capture_matches(req.cap, ev.capture,
                                          "REV_START", s):
        return _ignore(s)
    if s.revision != "R_starting":
        return _ignore(s)
    if cls == ECHO_MISMATCH:
        ns = start_revalidation_core(s)
        return _transition(s, ns, ("S01", "D09", "M12", "R18"),
                           ("START_REVALIDATION",), cls=cls)
    if cls == SESSION_ERROR:
        ns = start_revalidation_core(s)
        return _transition(s, ns, ("S02", "D09", "M12", "R18"),
                           ("START_REVALIDATION",), cls=cls)

    base = del_req(s, "REV_START")
    if cls != CONFIRMED_SUCCESS:
        return _transition(s, replace(base, revision="R_ready"), ("R04",),
                           ("NO_PASS_OPENED",), cls=cls)
    # R3.3: every queue item Batch.version must be valid before any pass opens.
    if not valid_queue_versions(ev.items, ev.versions):
        return _transition(s, replace(base, revision="R_ready"), ("R04",),
                           ("INVALID_QUEUE_SNAPSHOT",),
                           cls=UNREADABLE_OR_INFRASTRUCTURE)
    if ev.total_count < 0 or ev.total_count != len(ev.items):
        return _transition(s, replace(base, revision="R_ready"), ("R04",),
                           ("INVALID_QUEUE_SNAPSHOT",), cls=cls)
    if ev.total_count == 0:
        ns = replace(base, revision="R_ready", catalog_counter=0,
                     counter_year=base.local_year,
                     counter_owner=base.binding)
        return _transition(s, ns, ("R03",), ("NO_PASS_EMPTY",), cls=cls)

    new_seq = base.pass_seq + 1
    ns = replace(
        base, revision="R_active", pass_seq=new_seq, pass_id=new_seq,
        pass_items=tuple(ev.items), pass_pos=0, pass_skipped=(),
        pass_checked_items=(), pass_revisit_mode=False,
        pass_year=base.local_year, pass_owner=base.binding,
        pass_original_versions=tuple(ev.versions),
        revision_unavailable=False, revision_suspended_from="",
        catalog_counter=ev.total_count, counter_year=base.local_year,
        counter_owner=base.binding, recon=None,
    )
    return _transition(s, ns, ("R03",),
                       ("FIX_SNAPSHOT", "NO_AUTO_START",
                        "NO_NEW_BATCH_INSERTION"), cls=cls)


def _handle_read_response(s: State, ev: Event, cls: str) -> StepResult:
    kind = ev.req_kind
    req = get_req(s, kind)
    if req is None or not capture_matches(req.cap, ev.capture, kind, s):
        return _ignore(s)
    ok_rule = "LIST-OK" if kind == "LIST" else "SUGG-OK"
    err_rule = "LIST-ERROR" if kind == "LIST" else "SUGG-ERROR"
    if cls == ECHO_MISMATCH:
        ns = start_revalidation_core(s)
        return _transition(s, ns, ("S01", "D09", "M12", "R18"),
                           ("START_REVALIDATION",), cls=cls)
    if cls == SESSION_ERROR:
        ns = start_revalidation_core(s)
        return _transition(s, ns, ("S02", "D09", "M12", "R18"),
                           ("START_REVALIDATION",), cls=cls)
    base = del_req(s, kind)
    if cls == CONFIRMED_SUCCESS:
        if kind == "LIST" and not valid_queue_versions(ev.items, ev.versions):
            return _transition(s, base, (err_rule,), ("SHOW_READ_ERROR",),
                               cls=UNREADABLE_OR_INFRASTRUCTURE)
        return _transition(s, base, (ok_rule,),
                           ("APPLY_LIST" if kind == "LIST"
                            else "APPLY_SUGGESTIONS",), cls=cls)
    return _transition(s, base, (err_rule,), ("SHOW_READ_ERROR",), cls=cls)


# ---------------------------------------------------------------------------
# HTTP dispatcher (E1-E5)
# ---------------------------------------------------------------------------


def _handle_http(s: State, ev: Event) -> StepResult:
    req = get_req(s, ev.req_kind)
    if req is None or not capture_matches(req.cap, ev.capture, ev.req_kind, s):
        return _ignore(s)

    # R3 E1/E3: route/method are taken EXCLUSIVELY from the captured request
    # identity, never from an external event field.
    kind_for_route = req.cap.op if ev.req_kind == "BATCH" else ev.req_kind
    route = ROUTE_BY_REQUEST_KIND[kind_for_route]
    view = ResponseView(
        status=None if (ev.kind == "TRANSPORT" or ev.transport) else ev.status,
        body=ev.body, detail=ev.detail, echo=ev.echo,
        error_has_gst=ev.error_has_gst, replay_header=ev.replay_header,
        lookup_status=ev.lookup_status,
        transport=(ev.kind == "TRANSPORT" or ev.transport),
        bootstrap_binding=ev.bootstrap_binding,
        gst_header_matches_body=ev.gst_header_matches_body,
        logout_binding_matches=ev.logout_binding_matches,
        has_set_cookie=ev.has_set_cookie,
        batch_version=ev.batch_version,
        items=tuple(ev.items), versions=tuple(ev.versions),
    )
    cls = classify_http(route, view)

    if ev.req_kind == "BOOTSTRAP":
        return _handle_bootstrap(s, ev, cls)
    if ev.req_kind == "LOGOUT":
        return _handle_logout_response(s, ev, cls)
    if ev.req_kind == "CREATE":
        return _handle_create_response(s, ev, cls)
    if ev.req_kind == "LOOKUP":
        return _handle_lookup_response(s, ev, cls)
    if ev.req_kind == "BATCH":
        return _handle_batch_response(s, ev, cls)
    if ev.req_kind == "RECONCILE":
        return _handle_reconcile_response(s, ev, cls)
    if ev.req_kind == "REV_START":
        return _handle_rev_start_response(s, ev, cls)
    if ev.req_kind == "REV_COUNTER":
        return _handle_rev_counter_response(s, ev, cls)
    if ev.req_kind in ("LIST", "SUGGESTIONS"):
        return _handle_read_response(s, ev, cls)
    return _reject(s, f"unknown HTTP request kind {ev.req_kind}",
                   ("HTTP-UNKNOWN",))


# ---------------------------------------------------------------------------
# Local event handlers
# ---------------------------------------------------------------------------


def _handle_year_changed(s: State, ev: Event) -> StepResult:
    # Q9 / R3: ANY local year change (forward, backward, repeated) invalidates
    # an unfinished start; an active pass preserves its original boundary year.
    # Contract SC-REV-02: counter is always refreshed; the list is refreshed
    # when the active filter is "Не проверенные в этом году" (unreviewed).
    if ev.new_year == s.local_year:
        return _reject(s, "not a year change", ("R23-REJECT",))
    old_filter = s.list_filter or "all"
    quarantine = (s.session in ("session_revalidating", "session_logging_out")
                  and s.binding != "NONE")
    ns = replace(s, local_year=ev.new_year)
    ns = del_req(ns, "REV_START")
    ns = del_req(ns, "REV_COUNTER")
    if quarantine or old_filter == "unreviewed":
        ns = del_req(ns, "LIST")
    ns = clear_counter(ns)
    rules = ["R23"]
    effects = ["INVALIDATE_OLD_YEAR_REQUESTS"]

    if ns.revision == "R_starting":
        ns = replace(ns, revision="R_ready", revision_suspended_from="")
        rules.append("R23-START-INTERRUPTED")
        effects.append("NO_AUTO_START")
    elif ns.revision in REVISION_VISIBLE and ns.pass_items:
        effects.append("SNAPSHOT_UNCHANGED")
    elif ns.revision == "R_suspended":
        effects.append("SUSPENDED_SNAPSHOT_UNCHANGED")

    if quarantine:
        # R3.1: during revalidation/logout NO requests are sent.  The counter
        # and current-filter list refresh obligations are preserved and issued
        # after same-binding S03/S11 restoration.
        ns = replace(ns, counter_refresh_pending=True,
                     list_refresh_pending=True)
        rules.extend(["R23-COUNTER-REFRESH", "R23-LIST-REFRESH"])
        effects.extend(["COUNTER_REFRESH_PENDING", "LIST_REFRESH_PENDING"])
        return _transition(s, ns, rules, effects)

    ns, added = _schedule_counter_refresh(ns)
    if added:
        effects.append("GET_COUNTER")
        rules.append("R23-COUNTER-REFRESH")

    if old_filter == "unreviewed":
        ns, added_list = _refresh_list(ns)
        rules.append("R23-LIST-REFRESH")
        if added_list:
            effects.append("GET_LIST")
        else:
            effects.append("LIST_REFRESH_PENDING")
    return _transition(s, ns, rules, effects)


def _start_logout(s: State) -> StepResult:
    if s.session != "session_active" or s.binding == "NONE":
        return _reject(s, "Garden logout only from session_active",
                       ("LOGOUT-REJECT",))
    if get_req(s, "LOGOUT") is not None:
        return _reject(s, "logout already in flight", ("LOGOUT-REJECT",))
    # Q3/Q4: quarantine starts at logout, generation bumped to invalidate all
    # prior captures; bootstrap_epoch is a separate epoch and is unchanged.
    ns = quarantine_contexts(s, for_logout_start=True)
    ns, op_id = _alloc_op(ns)
    ns = replace(ns, reqs=(), generation=s.generation + 1,
                 session="session_logging_out")
    ns, _ = _alloc_req(ns, "LOGOUT", op_id=op_id)
    return _transition(
        s, ns, ("S-LOGOUT-START",),
        ("QUARANTINE_BINDING_CONTEXT", "POST_LOGOUT", "NO_SET_COOKIE"),
    )


@dataclass(frozen=True)
class ExecutableRule:
    """Single executable rule used directly by the local dispatcher and by
    the checker (guard + action are one and the same definition)."""
    id: str
    event_name: str
    guard: Callable[[State, Event], bool]
    action: Callable[[State, Event], StepResult]
    outcome: str = "transition"   # "transition" | "coalesce"


# ------------------------- executable actions ------------------------------


def _act_init(s: State, ev: Event) -> StepResult:
    ns = _send_bootstrap(s)
    return _transition(s, ns, ("S07",), ("START_BOOTSTRAP",))


def _act_f5(s: State, ev: Event) -> StepResult:
    ns = State(recovery=s.recovery, local_year=s.local_year,
               key_seq=s.key_seq, req_seq=s.req_seq, op_seq=s.op_seq,
               doc_fresh=True)
    ns = _send_bootstrap(ns)
    return _transition(s, ns, ("S07", "F5-MEMORY-LOST"),
                       ("START_BOOTSTRAP", "PRESERVE_RECOVERY_RECORD"))


def _act_pageshow(s: State, ev: Event) -> StepResult:
    ns = start_revalidation_core(s)
    return _transition(
        s, ns, ("S07",),
        ("INVALIDATE_CONTEXTS", "START_BOOTSTRAP", "NO_AUTO_OPERATION"),
    )


def _act_lifecycle(s: State, ev: Event) -> StepResult:
    return _transition(s, start_revalidation_core(s), ("S07",),
                       ("START_BOOTSTRAP",))


def _act_coalesce_s07(s: State, ev: Event) -> StepResult:
    return _coalesce(s, "S07", "coalesce with current bootstrap")


def _act_new_login(s: State, ev: Event) -> StepResult:
    ns = replace(s, doc_fresh=False)
    ns = _send_bootstrap(ns)
    return _transition(s, ns, ("S07",), ("START_BOOTSTRAP",))


def _act_s08(s: State, ev: Event) -> StepResult:
    return _transition(
        s, start_revalidation_core(s),
        ("S08", "D09", "T08", "M12", "R18"),
        ("REVALIDATE_WITHOUT_CLEARING", "START_BOOTSTRAP"),
    )


def _act_logout_start(s: State, ev: Event) -> StepResult:
    return _start_logout(s)


def _act_year(s: State, ev: Event) -> StepResult:
    return _handle_year_changed(s, ev)


def _act_open_create(s: State, ev: Event) -> StepResult:
    seq = s.draft_seq + 1
    ns = replace(
        s, draft="draft_open_clean", draft_seq=seq, draft_id=seq,
        draft_kind="create", draft_origin_batch="",
        draft_owner=s.binding, draft_resume="", draft_content_rev=0,
    )
    return _transition(s, ns, ("D01",), ("OPEN_CREATE_FORM",))


def _act_open_edit(s: State, ev: Event) -> StepResult:
    seq = s.draft_seq + 1
    ns = replace(
        s, draft="draft_open_clean", draft_seq=seq, draft_id=seq,
        draft_kind="edit", draft_origin_batch=ev.batch_id,
        draft_owner=s.binding, draft_resume="", draft_content_rev=0,
    )
    return _transition(s, ns, ("D02",), ("OPEN_EDIT_FORM",))


def _act_field_changed(s: State, ev: Event) -> StepResult:
    return _transition(
        s, replace(s, draft="draft_open_modified",
                   draft_content_rev=s.draft_content_rev + 1),
        ("D03",), ("MARK_MODIFIED", "CHANGE_DRAFT_CONTENT"),
    )


def _act_fields_reverted(s: State, ev: Event) -> StepResult:
    return _transition(
        s, replace(s, draft="draft_open_clean",
                   draft_content_rev=s.draft_content_rev + 1),
        ("D04",), ("CLEAR_MODIFIED", "CHANGE_DRAFT_CONTENT"),
    )


def _act_close_clean(s: State, ev: Event) -> StepResult:
    return _transition(s, clear_draft(s), ("D05",),
                       ("CLOSE_CLEAN_DRAFT",))


def _act_close_modified(s: State, ev: Event) -> StepResult:
    return _transition(s, replace(s, draft="draft_confirm_close"), ("D06",),
                       ("SHOW_CLOSE_CONFIRM",))


def _act_confirm_close(s: State, ev: Event) -> StepResult:
    return _transition(s, clear_draft(s), ("D07",),
                       ("DISCARD_DRAFT_ONLY",))


def _act_cancel_close(s: State, ev: Event) -> StepResult:
    return _transition(s, replace(s, draft="draft_open_modified"), ("D08",),
                       ("KEEP_DRAFT",))


def _act_submit_create(s: State, ev: Event) -> StepResult:
    action = ev.action or "done"
    key_seq = s.key_seq + 1
    key = f"K{key_seq}"
    fp = f"FP-{key}"
    ns, op_id = _alloc_op(replace(s, key_seq=key_seq))
    ns = replace(
        ns, creation="C_submitting_fresh", create_key=key,
        create_fp=fp, create_op_id=op_id,
        create_draft_id=ns.draft_id,
        create_draft_content_rev=ns.draft_content_rev,
        create_owner=ns.binding, create_retry_right=False,
        create_action=action,
    )
    ns = write_recovery(ns, key, fp, ns.binding)
    ns, _ = _alloc_req(
        ns, "CREATE", op_id=op_id, key=key, fingerprint=fp,
        action=action, draft_id=ns.create_draft_id,
        draft_content_rev=ns.create_draft_content_rev,
    )
    return _transition(s, ns, ("T01",),
                       ("TRY_WRITE_RECOVERY", "POST_CREATE"))


def _act_lookup(s: State, ev: Event, rule: str) -> StepResult:
    ns = replace(s, creation="C_lookup_in_progress",
                 create_retry_right=False)
    ns, _ = _alloc_req(
        ns, "LOOKUP", op_id=ns.create_op_id, key=ns.create_key,
        fingerprint=ns.create_fp, draft_id=ns.create_draft_id,
        draft_content_rev=ns.create_draft_content_rev,
    )
    return _transition(s, ns, (rule,), ("GET_LOOKUP", "NO_AUTO_POST"))


def _act_lookup_uncertain(s: State, ev: Event) -> StepResult:
    return _act_lookup(s, ev, "T10")


def _act_lookup_ready(s: State, ev: Event) -> StepResult:
    return _act_lookup(s, ev, "T20")


def _act_create_retry(s: State, ev: Event) -> StepResult:
    ns = replace(s, creation="C_retrying", create_retry_right=False)
    ns = write_recovery(ns, ns.create_key, ns.create_fp, ns.binding)
    ns, _ = _alloc_req(
        ns, "CREATE", op_id=ns.create_op_id, key=ns.create_key,
        fingerprint=ns.create_fp, action=ns.create_action,
        draft_id=ns.create_draft_id,
        draft_content_rev=ns.create_draft_content_rev,
    )
    return _transition(
        s, ns, ("T19",),
        ("CONSUME_RETRY_RIGHT", "TRY_WRITE_RECOVERY", "POST_CREATE"),
    )


def _act_cancel(s: State, ev: Event, rule: str) -> StepResult:
    ns = replace(delete_own_recovery(s), creation="C_cancelled",
                 create_retry_right=False)
    return _transition(s, ns, (rule,),
                       ("CANCEL_CLIENT_RETRY", "CLEAR_OWN_RECOVERY"))


def _act_cancel_uncertain(s: State, ev: Event) -> StepResult:
    return _act_cancel(s, ev, "T12")


def _act_cancel_lookup_ready(s: State, ev: Event) -> StepResult:
    return _act_cancel(s, ev, "T21")


def _act_outcome_shown(s: State, ev: Event) -> StepResult:
    pending = None
    rules = ["T30"]
    effects = ["DISMISS_RESOLVED_OUTCOME"]
    if s.creation in ("C_resolved_conflict", "C_resolved_deleted",
                      "C_cancelled"):
        pending = _create_draft_request(s, "close", "D13")
        effects.append("CLOSE_OWN_DRAFT")
    ns = clear_creation(s)
    return _transition(s, ns, rules, effects, pending=pending)


def _act_submit_batch(s: State, ev: Event) -> StepResult:
    return _local_submit_batch(s, ev)


def _act_delete_exhausted(s: State, ev: Event) -> StepResult:
    return _local_delete_exhausted(s, ev)


def _act_retry_batch(s: State, ev: Event) -> StepResult:
    return _local_retry_batch(s, ev)


def _act_reconcile_explicit(s: State, ev: Event) -> StepResult:
    return _local_reconcile_explicit(s, ev)


def _act_discard_batch(s: State, ev: Event) -> StepResult:
    return _local_discard_batch(s)


def _act_skip_batch(s: State, ev: Event) -> StepResult:
    return _local_skip_batch(s)


def _act_finish_revision(s: State, ev: Event) -> StepResult:
    return _local_finish_revision(s)


def _act_return_to_skipped(s: State, ev: Event) -> StepResult:
    return _local_return_to_skipped(s)


def _act_revision_start(s: State, ev: Event) -> StepResult:
    ns = replace(s, revision="R_starting")
    ns, _ = _alloc_req(ns, "REV_START", year=ns.local_year)
    return _transition(s, ns, ("R02",), ("GET_REV_START",))


def _act_refresh_counter(s: State, ev: Event) -> StepResult:
    ns, _ = _alloc_req(s, "REV_COUNTER", year=s.local_year)
    return _transition(s, ns, ("R01-REQUEST",), ("GET_COUNTER",))


def _act_coalesce_counter(s: State, ev: Event) -> StepResult:
    return _coalesce(s, "R01", "counter request already in flight")


def _act_request_list(s: State, ev: Event) -> StepResult:
    filt = ev.filter_tag or "all"
    ns = replace(s, list_filter=filt, list_refresh_pending=False)
    ns, _ = _alloc_req(ns, "LIST", year=ns.local_year,
                       filter_tag=filt, op=ev.op)
    return _transition(s, ns, ("LIST-REQ",), ("GET_LIST",))


def _act_request_suggestions(s: State, ev: Event) -> StepResult:
    ns, _ = _alloc_req(s, "SUGGESTIONS",
                       filter_tag=ev.filter_tag or "culture", op=ev.op)
    return _transition(s, ns, ("SUGG-REQ",), ("GET_SUGGESTIONS",))


def _act_external_change(s: State, ev: Event) -> StepResult:
    return _local_external_change(s, ev)


# ------------------------- executable guards -------------------------------


def _g_active(s: State, ev: Event) -> bool:
    return s.session == "session_active" and s.binding != "NONE"


def _g_submit_batch(s: State, ev: Event) -> bool:
    op = ev.op
    if (not _g_active(s, ev) or s.batch != "M_idle"
            or op not in ("PATCH", "REVIEW", "DELETE")):
        return False
    if not valid_version(ev.expected):
        return False
    if op == "DELETE" and ev.payload != "":
        return False
    in_rev = bool(ev.in_revision)
    bid = ev.batch_id
    if in_rev:
        if (s.revision != "R_active" or not s.pass_items
                or s.pass_pos >= len(s.pass_items)
                or s.revision_unavailable or s.recon is not None):
            return False
        cur = s.pass_items[s.pass_pos]
        if bid and bid != cur:
            return False
        bid = cur
        return not _is_deferred(s, bid)
    if s.revision in ("R_starting", "R_reconciling", "R_reconcile_required",
                      "R_reconcile_ready", "R_exhausted", "R_active"):
        return False
    if not bid:
        return False
    if s.recon is not None and s.recon.batch_id == bid:
        return False
    return not _is_deferred(s, bid)


def _g_delete_exhausted(s: State, ev: Event) -> bool:
    return (s.session == "session_active" and s.revision == "R_exhausted"
            and s.batch == "M_idle" and bool(s.pass_items)
            and s.pass_pos < len(s.pass_items) and s.binding != "NONE"
            and ev.payload == ""
            and not _is_deferred(s, s.pass_items[s.pass_pos]))


def _g_retry_batch(s: State, ev: Event) -> bool:
    ctx = s.recon
    if (not _g_active(s, ev) or ctx is None
            or ctx.phase != "ready" or ctx.result != "batch"
            or not valid_version(ctx.actual_version)):
        return False
    if ev.batch_id and ev.batch_id != ctx.batch_id:
        return False
    if ctx.origin == "R":
        if not (s.revision == "R_reconcile_ready"
                and s.batch in ("M_reconcile_ready", "M_idle")):
            return False
    else:
        if not (s.batch == "M_reconcile_ready"
                and s.revision not in REVISION_NEEDS_PASS):
            return False
    prior = ctx.op if ctx.op in ("PATCH", "REVIEW", "DELETE") else s.batch_op
    if ev.op:
        if ev.op not in ("PATCH", "REVIEW", "DELETE"):
            return False
        if ev.op != prior and ev.op != "DELETE":
            return False
        op = ev.op
    else:
        op = prior
    if op not in ("PATCH", "REVIEW", "DELETE"):
        return False
    r16_delete = (ev.op == "DELETE" and prior != "DELETE")
    if op == "DELETE":
        if ev.payload != "":
            return False
        if not r16_delete and ctx.operation is not None \
                and ctx.operation.payload != "":
            return False
    if op == prior and not r16_delete and ctx.operation is not None:
        if (ctx.operation.binding != s.binding
                or ctx.operation.op != op
                or ctx.operation.batch_id != ctx.batch_id):
            return False
    return True


def _g_r12(s: State, ev: Event) -> bool:
    return (s.session == "session_active" and s.binding != "NONE"
            and get_req(s, "RECONCILE") is None
            and s.revision == "R_reconcile_required" and s.pass_id
            and s.recon is not None and s.recon.phase == "required"
            and s.batch in ("M_idle", "M_uncertain", "M_reconcile_ready")
            and (not ev.batch_id or ev.batch_id == s.recon.batch_id))


def _g_m06(s: State, ev: Event) -> bool:
    return (s.session == "session_active" and s.binding != "NONE"
            and get_req(s, "RECONCILE") is None
            and s.batch == "M_uncertain" and not s.batch_in_revision
            and s.revision not in REVISION_NEEDS_PASS
            and s.recon is not None and s.recon.phase == "required"
            and (not ev.batch_id or ev.batch_id == s.recon.batch_id))


def _g_deferred_active(s: State, ev: Event) -> bool:
    if (s.session != "session_active" or s.binding == "NONE"
            or get_req(s, "RECONCILE") is not None
            or s.revision != "R_active" or s.batch != "M_idle"
            or s.recon is not None or not s.pass_items
            or s.pass_pos >= len(s.pass_items)):
        return False
    cur = s.pass_items[s.pass_pos]
    return (_is_deferred(s, cur)
            and (not ev.batch_id or ev.batch_id == cur))


def _g_deferred_outside(s: State, ev: Event) -> bool:
    return (s.session == "session_active" and s.binding != "NONE"
            and get_req(s, "RECONCILE") is None
            and bool(ev.batch_id) and s.batch == "M_idle"
            and s.recon is None and s.revision in ("R_none", "R_ready")
            and _is_deferred(s, ev.batch_id))


def _g_discard(s: State, ev: Event) -> bool:
    return (s.session == "session_active" and not s.batch_in_revision
            and s.batch in ("M_uncertain", "M_reconcile_ready")
            and s.revision in ("R_none", "R_ready")
            and bool(s.batch_id) and bool(s.batch_op))


def _g_skip(s: State, ev: Event) -> bool:
    if (s.session != "session_active" or s.binding == "NONE"
            or s.revision not in ("R_active", "R_reconcile_required",
                                  "R_reconcile_ready", "R_exhausted")
            or not s.pass_items or s.pass_pos >= len(s.pass_items)):
        return False
    if s.recon is not None and s.recon.phase == "inflight":
        return False
    if s.batch not in ("M_idle", "M_uncertain", "M_reconcile_ready"):
        return False
    if s.batch == "M_reconcile_ready" and s.recon is None:
        return False
    return True


def _g_finish(s: State, ev: Event) -> bool:
    return (s.session == "session_active"
            and s.revision in ("R_active", "R_exhausted",
                               "R_reconcile_required", "R_reconciling",
                               "R_reconcile_ready", "R_summary")
            and s.batch != "M_inflight")


def _g_return(s: State, ev: Event) -> bool:
    return (s.session == "session_active" and s.revision == "R_summary"
            and s.binding != "NONE" and bool(s.pass_skipped)
            and s.batch == "M_idle" and s.recon is None
            and bool(s.pass_items))


def _g_revision_start(s: State, ev: Event) -> bool:
    return (s.session == "session_active" and s.revision == "R_ready"
            and s.binding != "NONE" and s.catalog_counter is not None
            and s.catalog_counter > 0
            and get_req(s, "REV_START") is None
            and s.batch == "M_idle" and s.recon is None)


def _g_refresh_transition(s: State, ev: Event) -> bool:
    return (s.session == "session_active" and s.binding != "NONE"
            and s.revision not in ("R_starting", "R_suspended")
            and get_req(s, "REV_COUNTER") is None)


def _g_refresh_coalesce(s: State, ev: Event) -> bool:
    return (s.session == "session_active" and s.binding != "NONE"
            and s.revision not in ("R_starting", "R_suspended")
            and get_req(s, "REV_COUNTER") is not None)


def _g_list(s: State, ev: Event) -> bool:
    return (_g_active(s, ev)
            and (ev.filter_tag or "all") in ("all", "unreviewed", "zero"))


def _g_sugg(s: State, ev: Event) -> bool:
    return _g_active(s, ev)


def _g_external(s: State, ev: Event) -> bool:
    return (s.session == "session_active" and s.revision == "R_active"
            and s.binding != "NONE" and bool(s.pass_items))


def _r(rid, name, guard, action, outcome="transition"):
    return ExecutableRule(rid, name, guard, action, outcome)


LOCAL_RULES = [
    _r("S07", "INIT_DOCUMENT",
       lambda s, e: s.session == "session_initial", _act_init),
    _r("S07", "F5_NEW_DOCUMENT", lambda s, e: True, _act_f5),
    _r("S07", "PAGESHOW_PERSISTED",
       lambda s, e: s.session != "signed_out", _act_pageshow),
    _r("S07", "LIFECYCLE_REVALIDATE",
       lambda s, e: s.session not in ("signed_out", "session_logging_out")
       and not (s.session == "session_revalidating"
                and get_req(s, "BOOTSTRAP") is not None), _act_lifecycle),
    _r("S07", "LIFECYCLE_REVALIDATE",
       lambda s, e: s.session == "session_revalidating"
       and get_req(s, "BOOTSTRAP") is not None,
       _act_coalesce_s07, "coalesce"),
    _r("S07", "EXPLICIT_RETRY_BOOTSTRAP",
       lambda s, e: s.session == "session_revalidating"
       and get_req(s, "BOOTSTRAP") is None, _act_lifecycle),
    _r("S07", "EXPLICIT_RETRY_BOOTSTRAP",
       lambda s, e: s.session == "session_revalidating"
       and get_req(s, "BOOTSTRAP") is not None,
       _act_coalesce_s07, "coalesce"),
    _r("S07", "EXPLICIT_NEW_LOGIN",
       lambda s, e: s.session == "signed_out", _act_new_login),
    _r("S08", "AUTH_LOGOUT_204_OBSERVED",
       lambda s, e: s.session != "signed_out", _act_s08),
    _r("S-LOGOUT-START", "LOGOUT_START",
       lambda s, e: s.session == "session_active" and s.binding != "NONE"
       and get_req(s, "LOGOUT") is None, _act_logout_start),
    _r("R23", "YEAR_CHANGED", lambda s, e: e.new_year != s.local_year,
       _act_year),
    _r("D01", "OPEN_CREATE_FORM",
       lambda s, e: s.session == "session_active"
       and s.draft == "draft_none", _act_open_create),
    _r("D02", "OPEN_EDIT_FORM",
       lambda s, e: s.session == "session_active"
       and s.draft == "draft_none" and bool(e.batch_id), _act_open_edit),
    _r("D03", "FIELD_CHANGED",
       lambda s, e: s.session == "session_active"
       and s.draft in ("draft_open_clean", "draft_open_modified"),
       _act_field_changed),
    _r("D04", "FIELDS_REVERTED",
       lambda s, e: s.session == "session_active"
       and s.draft == "draft_open_modified", _act_fields_reverted),
    _r("D05", "CLOSE_DRAFT",
       lambda s, e: s.session == "session_active"
       and s.draft == "draft_open_clean", _act_close_clean),
    _r("D06", "CLOSE_DRAFT",
       lambda s, e: s.session == "session_active"
       and s.draft == "draft_open_modified", _act_close_modified),
    _r("D07", "CONFIRM_CLOSE_DRAFT",
       lambda s, e: s.session == "session_active"
       and s.draft == "draft_confirm_close", _act_confirm_close),
    _r("D08", "CANCEL_CLOSE_DRAFT",
       lambda s, e: s.session == "session_active"
       and s.draft == "draft_confirm_close", _act_cancel_close),
    _r("T01", "SUBMIT_CREATE",
       lambda s, e: _g_active(s, e) and s.creation == "C_idle"
       and s.draft == "draft_open_modified" and s.draft_kind == "create"
       and (e.action or "done") in ("done", "more"), _act_submit_create),
    _r("T10", "LOOKUP_CREATE",
       lambda s, e: s.session == "session_active"
       and s.creation == "C_uncertain_unchecked", _act_lookup_uncertain),
    _r("T20", "LOOKUP_CREATE",
       lambda s, e: s.session == "session_active"
       and s.creation == "C_lookup_not_found_ready", _act_lookup_ready),
    _r("T19", "CREATE_RETRY",
       lambda s, e: s.session == "session_active"
       and s.creation == "C_lookup_not_found_ready"
       and s.create_retry_right and s.binding != "NONE", _act_create_retry),
    _r("T12", "CANCEL_CREATE",
       lambda s, e: s.session == "session_active"
       and s.creation == "C_uncertain_unchecked", _act_cancel_uncertain),
    _r("T21", "CANCEL_CREATE",
       lambda s, e: s.session == "session_active"
       and s.creation == "C_lookup_not_found_ready",
       _act_cancel_lookup_ready),
    _r("T30", "OUTCOME_SHOWN",
       lambda s, e: s.session == "session_active"
       and s.creation in CREATION_RESOLVED, _act_outcome_shown),
    _r("M01", "SUBMIT_BATCH", _g_submit_batch, _act_submit_batch),
    _r("R17", "DELETE_EXHAUSTED", _g_delete_exhausted, _act_delete_exhausted),
    _r("M10", "RETRY_BATCH_AFTER_RECONCILE", _g_retry_batch,
       _act_retry_batch),
    _r("R12", "RECONCILE_EXPLICIT", _g_r12, _act_reconcile_explicit),
    _r("M06", "RECONCILE_EXPLICIT", _g_m06, _act_reconcile_explicit),
    _r("M-DEFERRED-RECONCILE", "RECONCILE_EXPLICIT",
       _g_deferred_active, _act_reconcile_explicit),
    _r("M-DEFERRED-RECONCILE", "RECONCILE_EXPLICIT",
       _g_deferred_outside, _act_reconcile_explicit),
    _r("M11", "DISCARD_BATCH_CONTEXT", _g_discard, _act_discard_batch),
    _r("R08", "SKIP_BATCH", _g_skip, _act_skip_batch),
    _r("R19", "FINISH_REVISION", _g_finish, _act_finish_revision),
    _r("R25", "RETURN_TO_SKIPPED", _g_return, _act_return_to_skipped),
    _r("R02", "REVISION_START", _g_revision_start, _act_revision_start),
    _r("R01-REQUEST", "REFRESH_REVISION_COUNTER", _g_refresh_transition,
       _act_refresh_counter),
    _r("R01", "REFRESH_REVISION_COUNTER", _g_refresh_coalesce,
       _act_coalesce_counter, "coalesce"),
    _r("LIST-REQ", "REQUEST_LIST", _g_list, _act_request_list),
    _r("SUGG-REQ", "REQUEST_SUGGESTIONS", _g_sugg,
       _act_request_suggestions),
    _r("R24", "EXTERNAL_CHANGE_DETECTED", _g_external,
       _act_external_change),
]


def applicable_local_rules(s: State, ev: Event,
                           rules: Optional[list] = None) -> list:
    """THE single executable rule matcher used by dispatcher and checker."""
    pool = LOCAL_RULES if rules is None else rules
    return [r for r in pool
            if r.event_name == ev.name and r.guard(s, ev)]


def _dispatch_local(s: State, ev: Event) -> StepResult:
    matches = applicable_local_rules(s, ev)
    if len(matches) == 0:
        return _reject(s,
                       f"no applicable executable rule for local event {ev.name}",
                       ("LOCAL-NO-RULE",))
    if len(matches) > 1:
        ids = tuple(r.id for r in matches)
        return StepResult("AMBIGUOUS_RULE", s, ids, (),
                          f"competing executable rules: {ids}")
    rule = matches[0]
    res = rule.action(s, ev)
    expected_disp = (TRANSITION if rule.outcome == "transition"
                     else COALESCE)
    if res.disposition != expected_disp or not res.rules \
            or res.rules[0] != rule.id:
        return StepResult(
            "RULE_MISMATCH", res.state, res.rules, res.effects,
            f"executable rule {rule.id} expected {rule.outcome}/"
            f"{rule.id}, action returned {res.disposition}/"
            f"{res.rules[:1]}",
        )
    return res



# ---------------------------------------------------------------------------
# Batch local handlers
# ---------------------------------------------------------------------------


def _local_submit_batch(s: State, ev: Event) -> StepResult:
    op = ev.op
    if (s.session != "session_active" or s.batch != "M_idle"
            or s.binding == "NONE" or op not in ("PATCH", "REVIEW", "DELETE")):
        return _reject(s, "batch mutation submit preconditions",
                       ("M01-REJECT",))
    if not valid_version(ev.expected):
        return _reject(s, "expected_version must be an integer in 1..2147483647",
                       ("M01-REJECT",))
    if op == "DELETE" and ev.payload != "":
        return _reject(s, "SC-DEL-01: DELETE body must be 0 bytes",
                       ("M01-REJECT",))
    in_rev = bool(ev.in_revision)
    batch_id = ev.batch_id
    if in_rev:
        if (s.revision != "R_active" or not s.pass_items
                or s.pass_pos >= len(s.pass_items)
                or s.revision_unavailable or s.recon is not None):
            return _reject(s, "write blocked by revision state",
                           ("M01-REJECT",))
        cur = s.pass_items[s.pass_pos]
        if batch_id and batch_id != cur:
            return _reject(s, "revision op must target current snapshot item",
                           ("M01-REJECT",))
        batch_id = cur
        if _is_deferred(s, batch_id):
            return _reject(s, "fresh reconciliation required for deferred batch",
                           ("M01-REJECT",))
    else:
        if s.revision in ("R_starting", "R_reconciling",
                          "R_reconcile_required", "R_reconcile_ready",
                          "R_exhausted", "R_active"):
            return _reject(s, "non-revision write blocked while pass owns batch",
                           ("M01-REJECT",))
        if not batch_id:
            return _reject(s, "batch id required", ("M01-REJECT",))
        if s.recon is not None and s.recon.batch_id == batch_id:
            return _reject(s, "write blocked until reconciliation choice",
                           ("M01-REJECT",))
        if _is_deferred(s, batch_id):
            return _reject(
                s,
                "fresh reconciliation required for deferred batch",
                ("M01-DEFERRED",),
            )

    expected = ev.expected
    draft_match = (
        op == "PATCH" and s.draft_kind == "edit"
        and s.draft_origin_batch == batch_id and s.draft_id != 0
        and s.draft in ("draft_open_clean", "draft_open_modified")
        and s.draft_owner == s.binding
    )
    batch_draft_id = s.draft_id if draft_match else 0
    batch_draft_rev = s.draft_content_rev if draft_match else 0

    ns, op_id = _alloc_op(s)
    operation = OperationContext(
        binding=ns.binding, batch_id=batch_id, op_id=op_id, op=op,
        payload=("" if op == "DELETE" else ev.payload),
        draft_id=batch_draft_id, draft_rev=batch_draft_rev,
    )
    ns = replace(
        ns, batch="M_inflight", batch_op=operation.op,
        batch_id=operation.batch_id, batch_expected=expected,
        batch_owner=ns.binding, batch_op_id=operation.op_id,
        batch_draft_id=operation.draft_id,
        batch_draft_content_rev=operation.draft_rev,
        batch_in_revision=in_rev, batch_suspended_from="",
        batch_payload=operation.payload, batch_operation=operation,
    )
    ns, _ = _alloc_req(
        ns, "BATCH", op_id=operation.op_id, op=operation.op,
        batch_id=operation.batch_id, expected=expected,
        pass_id=s.pass_id if in_rev else 0,
        position=s.pass_pos if in_rev else -1,
        payload=operation.payload, operation=operation,
    )
    rules = ["M01"] + (["R05"] if in_rev else [])
    effects = ["POST_" + op]
    if op == "DELETE":
        effects.append("DELETE_CONFIRMED")
    return _transition(s, ns, rules, effects)


def _local_delete_exhausted(s: State, ev: Event) -> StepResult:
    if (s.session != "session_active" or s.revision != "R_exhausted"
            or s.batch != "M_idle" or not s.pass_items
            or s.pass_pos >= len(s.pass_items) or s.binding == "NONE"):
        return _reject(s, "delete from exhausted not allowed",
                       ("R17-REJECT",))
    cur = s.pass_items[s.pass_pos]
    if _is_deferred(s, cur):
        return _reject(s, "fresh reconciliation required for deferred batch",
                       ("R17-REJECT",))
    if ev.payload != "":
        return _reject(s, "SC-DEL-01: DELETE body must be 0 bytes",
                       ("R17-REJECT",))
    expected = 2147483647
    ns, op_id = _alloc_op(s)
    operation = OperationContext(
        binding=ns.binding, batch_id=cur, op_id=op_id, op="DELETE",
        payload="", draft_id=0, draft_rev=0,
    )
    ns = replace(
        ns, batch="M_inflight", batch_op="DELETE", batch_id=cur,
        batch_expected=expected, batch_owner=ns.binding,
        batch_op_id=op_id, batch_draft_id=0, batch_draft_content_rev=0,
        batch_in_revision=True, batch_suspended_from="",
        batch_payload=operation.payload, batch_operation=operation,
    )
    ns, _ = _alloc_req(
        ns, "BATCH", op_id=op_id, op="DELETE", batch_id=cur,
        expected=expected, pass_id=s.pass_id, position=s.pass_pos,
        payload=operation.payload, operation=operation,
    )
    return _transition(s, ns, ("R17", "M01"),
                       ("DELETE_CONFIRMED", "POST_DELETE"))


def _local_retry_batch(s: State, ev: Event) -> StepResult:
    ctx = s.recon
    if (s.session != "session_active" or ctx is None
            or ctx.phase != "ready" or ctx.result != "batch"
            or not valid_version(ctx.actual_version)
            or s.binding == "NONE"):
        return _reject(s, "explicit retry requires ready actual card",
                       ("M10-REJECT",))
    if ev.batch_id and ev.batch_id != ctx.batch_id:
        return _reject(s, "command for another batch cannot retry this "
                       "reconciliation context", ("M10-BATCH-MISMATCH",))
    if ctx.origin == "R":
        if s.revision != "R_reconcile_ready":
            return _reject(s, "revision retry only from reconcile_ready",
                           ("R16-REJECT",))
        if s.batch not in ("M_reconcile_ready", "M_idle"):
            return _reject(s, "batch context not reconcile_ready",
                           ("R16-REJECT",))
        in_rev = True
    else:
        if s.batch != "M_reconcile_ready":
            return _reject(s, "non-revision retry only from M_reconcile_ready",
                           ("M10-REJECT",))
        if s.revision in REVISION_NEEDS_PASS:
            return _reject(s, "revision pass active; not a non-revision retry",
                           ("M10-REJECT",))
        in_rev = False

    # R3/R16: the user's explicit choice of a separate confirmed DELETE must
    # send DELETE, never substitute the previously selected operation.
    prior = ctx.op if ctx.op in ("PATCH", "REVIEW", "DELETE") else s.batch_op
    if ev.op:
        if ev.op not in ("PATCH", "REVIEW", "DELETE"):
            return _reject(s, "invalid explicit op for retry", ("M10-REJECT",))
        if ev.op != prior and ev.op != "DELETE":
            return _reject(s, "R16 allows repeat of prior op or explicit DELETE",
                           ("R16-REJECT",))
        op = ev.op
    else:
        op = prior
    if op not in ("PATCH", "REVIEW", "DELETE"):
        return _reject(s, "no mutation op for retry", ("M10-REJECT",))
    r16_delete = (ev.op == "DELETE" and prior != "DELETE")
    if op == "DELETE":
        if ev.payload != "":
            return _reject(s, "SC-DEL-01: DELETE body must be 0 bytes",
                           ("R16-REJECT",))
        if not r16_delete and ctx.operation is not None \
                and ctx.operation.payload != "":
            return _reject(s, "SC-DEL-01: prior DELETE payload must be empty",
                           ("R16-REJECT",))
    # R3.2: immutable OperationContext. A repeat of the restored operation
    # preserves the ORIGINAL binding/batch/op_id/type/payload/draft ownership;
    # only request_id and expected_version are updated.  An explicit separate
    # DELETE (or a context with no original operation) forms a new operation.
    batch_id = ctx.batch_id
    expected = ctx.actual_version
    if op == prior and not r16_delete and ctx.operation is not None:
        if ctx.operation.binding != s.binding:
            return _reject(s, "operation binding does not match session",
                           ("M10-REJECT",))
        if ctx.operation.op != op or ctx.operation.batch_id != batch_id:
            return _reject(s, "operation context/type mismatch",
                           ("M10-REJECT",))
        operation = ctx.operation
        batch_draft_id = operation.draft_id
        batch_draft_rev = operation.draft_rev
    else:
        draft_match = (
            op == "PATCH" and s.draft_kind == "edit"
            and s.draft_origin_batch == batch_id and s.draft_id != 0
            and s.draft in ("draft_open_clean", "draft_open_modified")
            and s.draft_owner == s.binding
        )
        batch_draft_id = s.draft_id if draft_match else 0
        batch_draft_rev = s.draft_content_rev if draft_match else 0
        # R3.4 SC-DEL-01: an explicit DELETE never inherits a previous PATCH
        # payload (nor any body); expected_version travels only via query.
        payload_new = "" if op == "DELETE" else ev.payload
        draft_id_new = batch_draft_id if op == "PATCH" else 0
        draft_rev_new = batch_draft_rev if op == "PATCH" else 0
        operation = None  # created after op_id allocation below

    ns = replace(s, recon=None)
    ns = clear_batch(ns)
    if operation is None:
        ns, op_id = _alloc_op(ns)
        operation = OperationContext(
            binding=ns.binding, batch_id=batch_id, op_id=op_id, op=op,
            payload=payload_new, draft_id=draft_id_new,
            draft_rev=draft_rev_new,
        )
        batch_draft_id = operation.draft_id
        batch_draft_rev = operation.draft_rev
    else:
        op_id = operation.op_id
    ns = replace(
        ns, batch="M_inflight", batch_op=operation.op,
        batch_id=operation.batch_id, batch_expected=expected,
        batch_owner=ns.binding, batch_op_id=operation.op_id,
        batch_draft_id=operation.draft_id,
        batch_draft_content_rev=operation.draft_rev,
        batch_in_revision=in_rev, batch_suspended_from="",
        batch_payload=operation.payload, batch_operation=operation,
    )
    if in_rev:
        ns = replace(ns, revision="R_active", revision_unavailable=False,
                     pass_pos=ctx.position)
    ns, _ = _alloc_req(
        ns, "BATCH", op_id=operation.op_id, op=operation.op,
        batch_id=operation.batch_id, expected=expected,
        pass_id=ctx.pass_id if in_rev else 0,
        position=ctx.position if in_rev else -1,
        payload=operation.payload, operation=operation,
    )
    rules = ["M10"] + (["R16"] if in_rev else [])
    if r16_delete:
        rules.append("R16-DELETE")
    effects = ["POST_" + op]
    if op == "DELETE":
        effects.append("DELETE_CONFIRMED")
    return _transition(s, ns, rules, effects)


def _local_reconcile_explicit(s: State, ev: Event) -> StepResult:
    if (s.session != "session_active" or s.binding == "NONE"
            or get_req(s, "RECONCILE") is not None):
        return _reject(s, "explicit reconciliation not available",
                       ("RECONCILE-REJECT",))

    # 1) Revision-owned required context (R12).
    if (s.revision == "R_reconcile_required" and s.pass_id
            and s.recon is not None):
        if ev.batch_id and ev.batch_id != s.recon.batch_id:
            return _reject(s, "command for another batch cannot send GET for "
                           "the busy reconciliation context",
                           ("R12-BATCH-MISMATCH",))
        if s.recon.phase != "required" or s.batch == "M_inflight":
            return _reject(s, "context not in required phase",
                           ("R12-REJECT",))
        ctx = replace(s.recon, phase="inflight", result="",
                      actual_version=0, reviewed_outside=False)
        ns = replace(s, recon=ctx, revision="R_reconciling")
        rules = ["R12"]
        if s.batch in ("M_uncertain", "M_reconcile_ready"):
            ns = replace(ns, batch="M_reconciling")
            rules.append("M06")
        elif s.batch != "M_idle":
            return _reject(s, "batch state blocks reconciliation",
                           ("R12-REJECT",))
        ns, _ = _alloc_req(
            ns, "RECONCILE", op_id=ctx.op_id, batch_id=ctx.batch_id,
            expected=ctx.expected, op=ctx.op, pass_id=ctx.pass_id,
            position=ctx.position, payload=ctx.payload,
            operation=ctx.operation,
        )
        return _transition(s, ns, rules, ("GET_RECONCILE", "NO_AUTO_RETRY"))

    # 2) Non-revision M_uncertain (M06).
    if (s.batch == "M_uncertain" and not s.batch_in_revision
            and s.revision not in REVISION_NEEDS_PASS
            and s.recon is not None and s.recon.phase == "required"):
        if ev.batch_id and ev.batch_id != s.recon.batch_id:
            return _reject(s, "command for another batch cannot send GET for "
                           "the busy reconciliation context",
                           ("M06-BATCH-MISMATCH",))
        ctx = replace(s.recon, phase="inflight", result="",
                      actual_version=0, reviewed_outside=False)
        ns = replace(s, recon=ctx, batch="M_reconciling")
        ns, _ = _alloc_req(
            ns, "RECONCILE", op_id=ctx.op_id, batch_id=ctx.batch_id,
            expected=ctx.expected, op=ctx.op, pass_id=0, position=-1,
            payload=ctx.payload, operation=ctx.operation,
        )
        return _transition(s, ns, ("M06",), ("GET_RECONCILE", "NO_AUTO_RETRY"))

    # 3a) R3: direct resume of a deferred CURRENT batch inside an active pass.
    if (s.revision == "R_active" and s.batch == "M_idle"
            and s.recon is None and s.pass_items
            and s.pass_pos < len(s.pass_items)):
        cur = s.pass_items[s.pass_pos]
        if _is_deferred(s, cur):
            if ev.batch_id and ev.batch_id != cur:
                return _reject(s, "command for another batch cannot send GET "
                               "for the current deferred batch",
                               ("M-DEFERRED-BATCH-MISMATCH",))
            d = get_deferred(s, cur)
            assert d is not None
            ns = remove_deferred(s, cur)
            ctx = ReconContext(
                batch_id=cur, op=d.op, expected=d.expected,
                pass_id=s.pass_id, position=s.pass_pos,
                skipped=s.pass_skipped, origin="R", trigger="deferred",
                phase="inflight", result="", actual_version=0,
                reviewed_outside=False, in_revision=True,
                op_id=d.op_id, payload=d.payload, operation=d.operation,
            )
            ns = replace(ns, recon=ctx, revision="R_reconciling",
                         revision_unavailable=False)
            ns, _ = _alloc_req(
                ns, "RECONCILE", op_id=d.op_id, batch_id=cur,
                expected=d.expected, op=d.op, pass_id=s.pass_id,
                position=s.pass_pos, payload=d.payload,
                operation=d.operation,
            )
            return _transition(s, ns, ("M-DEFERRED-RECONCILE", "R12"),
                               ("GET_RECONCILE", "NO_AUTO_RETRY"))

    # 3) Fresh reconciliation of a deferred batch outside a pass (Q5-Q7).
    if (ev.batch_id and s.batch == "M_idle" and s.recon is None
            and s.revision in ("R_none", "R_ready")
            and _is_deferred(s, ev.batch_id)):
        d = get_deferred(s, ev.batch_id)
        assert d is not None
        ns = remove_deferred(s, d.batch_id)
        operation = d.operation
        if operation is None:
            # Pure version-check deferred context: form the operation context
            # at the explicit start of this deferred reconciliation operation.
            ns, new_op_id = _alloc_op(ns)
            operation = OperationContext(
                binding=ns.binding, batch_id=d.batch_id, op_id=new_op_id,
                op=d.op, payload=d.payload, draft_id=0, draft_rev=0,
            )
        ctx = ReconContext(
            batch_id=d.batch_id, op=operation.op, expected=d.expected,
            pass_id=0, position=0, skipped=(), origin="M",
            trigger="deferred", phase="inflight", result="",
            actual_version=0, reviewed_outside=False, in_revision=False,
            op_id=operation.op_id, payload=operation.payload,
            operation=operation,
        )
        ns = replace(ns, recon=ctx, batch="M_reconciling",
                     batch_op=operation.op,
                     batch_id=operation.batch_id, batch_expected=d.expected,
                     batch_owner=ns.binding, batch_op_id=operation.op_id,
                     batch_draft_id=operation.draft_id,
                     batch_draft_content_rev=operation.draft_rev,
                     batch_in_revision=False, batch_suspended_from="",
                     batch_payload=operation.payload,
                     batch_operation=operation)
        ns, _ = _alloc_req(
            ns, "RECONCILE", op_id=operation.op_id,
            batch_id=operation.batch_id,
            expected=d.expected, op=operation.op, pass_id=0, position=-1,
            payload=operation.payload, operation=operation,
        )
        return _transition(s, ns, ("M-DEFERRED-RECONCILE",),
                           ("GET_RECONCILE", "NO_AUTO_RETRY"))

    return _reject(s, "explicit reconciliation not allowed in this state",
                   ("RECONCILE-REJECT",))


def _local_discard_batch(s: State) -> StepResult:
    if (s.session != "session_active" or s.batch_in_revision
            or s.batch not in ("M_uncertain", "M_reconcile_ready")
            or s.revision not in ("R_none", "R_ready")):
        return _reject(s, "discard only for non-revision deferred context",
                       ("M11-REJECT",))
    # Q6: explicit refusal of retry outside revision is allowed; minimal
    # per-batch deferred context is preserved; fresh reconcile required later.
    if not s.batch_id or not s.batch_op:
        return _reject(s, "no batch context to defer", ("M11-REJECT",))
    ns = add_deferred(s, s.batch_id, s.batch_op, s.batch_expected,
                      "discard", op_id=s.batch_op_id,
                      payload=s.batch_payload,
                      operation=s.batch_operation)
    ns = clear_batch(ns)
    ns = replace(ns, batch="M_idle", recon=None)
    return _transition(s, ns, ("M11",),
                       ("DEFER_BATCH_CONTEXT", "DISCARD_BATCH_CONTEXT"))


def _local_skip_batch(s: State) -> StepResult:
    if (s.session != "session_active" or s.binding == "NONE"
            or s.revision not in ("R_active", "R_reconcile_required",
                                  "R_reconcile_ready", "R_exhausted")
            or not s.pass_items or s.pass_pos >= len(s.pass_items)):
        return _reject(s, "skip not available in this state",
                       ("R08-REJECT",))
    if s.recon is not None and s.recon.phase == "inflight":
        return _reject(s, "skip unavailable while reconcile GET in flight",
                       ("R08-REJECT",))
    if s.batch not in ("M_idle", "M_uncertain", "M_reconcile_ready") \
            and not (s.batch == "M_idle"):
        return _reject(s, "mutation in flight", ("R08-REJECT",))
    if s.batch == "M_reconcile_ready" and s.recon is None:
        return _reject(s, "inconsistent reconcile state", ("R08-REJECT",))

    current = s.pass_items[s.pass_pos]
    ns = s
    rules = ["R08"]
    effects = ["MARK_SKIPPED", "ADVANCE_NO_MUTATION"]
    # Q5/Q6: leaving an unfinished reconciliation via skip preserves minimal
    # per-batch deferred context; the unconfirmed operation is NOT credited.
    if s.recon is not None and s.recon.phase in ("required", "ready"):
        ns = add_deferred(ns, s.recon.batch_id, s.recon.op,
                          s.recon.expected, "skip_after_reconcile",
                          op_id=s.recon.op_id, payload=s.recon.payload,
                          operation=s.recon.operation)
        rules.append("DEFER-BATCH-CONTEXT")
        effects.append("DEFER_BATCH_CONTEXT")
    elif s.batch in ("M_uncertain", "M_reconcile_ready") and s.batch_id:
        ns = add_deferred(ns, s.batch_id, s.batch_op or "REVIEW",
                          s.batch_expected, "skip_after_reconcile",
                          op_id=s.batch_op_id, payload=s.batch_payload,
                          operation=s.batch_operation)
        rules.append("DEFER-BATCH-CONTEXT")
        effects.append("DEFER_BATCH_CONTEXT")

    ns = clear_batch(ns)
    ns = replace(ns, batch="M_idle", recon=None)
    ns = _next_pass_state(ns, current, reviewed=False, skipped=True)
    return _transition(s, ns, rules, effects)


def _local_finish_revision(s: State) -> StepResult:
    if (s.session != "session_active"
            or s.revision not in ("R_active", "R_exhausted",
                                  "R_reconcile_required", "R_reconciling",
                                  "R_reconcile_ready", "R_summary")):
        return _reject(s, "no active revision to finish", ("R19-REJECT",))
    if s.batch == "M_inflight":
        return _reject(s, "cannot finish while mutation is in flight",
                       ("R19-REJECT",))
    # Q5: finishing during reconciliation is allowed, but the unconfirmed
    # operation is NOT marked success and minimal per-batch context is kept.
    ns = s
    rules = ["R19"]
    effects = ["FINISH_REVISION", "KEEP_SERVER_REVIEWS"]
    deferred_ctx = None
    if s.recon is not None:
        deferred_ctx = (s.recon.batch_id, s.recon.op, s.recon.expected,
                        s.recon.op_id, s.recon.payload, s.recon.operation)
    elif s.batch in ("M_uncertain", "M_reconcile_ready") and s.batch_id:
        deferred_ctx = (s.batch_id, s.batch_op or "REVIEW",
                        s.batch_expected, s.batch_op_id, s.batch_payload,
                        s.batch_operation)
    if deferred_ctx is not None:
        ns = add_deferred(ns, deferred_ctx[0], deferred_ctx[1],
                          deferred_ctx[2], "finish_during_reconcile",
                          op_id=deferred_ctx[3], payload=deferred_ctx[4],
                          operation=deferred_ctx[5])
        rules.append("DEFER-BATCH-CONTEXT")
        effects.append("DEFER_BATCH_CONTEXT")
    ns = clear_batch(ns)
    ns = del_req(ns, "RECONCILE")
    ns = del_req(ns, "REV_START")
    ns = replace(ns, batch="M_idle", recon=None, revision="R_none")
    ns = clear_revision_pass(ns)
    ns = clear_counter(ns)
    ns, added = _schedule_counter_refresh(ns)
    if added:
        effects.append("GET_COUNTER")
    return _transition(s, ns, rules, effects)


def _local_return_to_skipped(s: State) -> StepResult:
    # Q10: continue the ORIGINAL pass, same snapshot/order/versions/pass_id,
    # at the first skipped item, requiring fresh version reconciliation.
    if (s.session != "session_active" or s.revision != "R_summary"
            or s.binding == "NONE" or not s.pass_skipped
            or s.batch != "M_idle" or s.recon is not None
            or not s.pass_items):
        return _reject(s, "return to skipped requires summary with skipped items",
                       ("R25-REJECT",))
    idx = None
    for i, it in enumerate(s.pass_items):
        if it in s.pass_skipped:
            idx = i
            break
    if idx is None:
        return _reject(s, "no skipped snapshot item", ("R25-REJECT",))
    current = s.pass_items[idx]
    remaining_skipped = tuple(x for x in s.pass_skipped if x != current)
    # R3.1: preserve the original deferred operation identity/type/payload;
    # only fall back to REVIEW when there is no deferred operation at all.
    d = get_deferred(s, current)
    if d is not None:
        op, op_id, payload, expected, operation = (d.op, d.op_id, d.payload,
                                                   d.expected, d.operation)
    else:
        op, op_id, payload, operation = "REVIEW", 0, "", None
        expected = _snapshot_version(s, current)
    ctx = ReconContext(
        batch_id=current, op=op, expected=expected,
        pass_id=s.pass_id, position=idx, skipped=remaining_skipped,
        origin="R", trigger="return_to_skipped", phase="required",
        result="", actual_version=0, reviewed_outside=False,
        in_revision=True, op_id=op_id, payload=payload,
        operation=operation,
    )
    # Same pass_id, pass_items, pass_year, pass_checked_items, catalog_counter.
    ns = replace(
        s, pass_pos=idx, pass_skipped=remaining_skipped,
        pass_revisit_mode=True, revision="R_reconcile_required",
        revision_unavailable=False, recon=ctx,
    )
    rules = ("R25",) + (("R25-PRESERVE-OPERATION",) if d is not None else ())
    return _transition(
        s, ns, rules,
        ("START_REVISIT_REQUIRE_FRESH_RECONCILE", "NO_AUTO_MUTATION",
         "NO_AUTO_GET"),
    )


def _local_external_change(s: State, ev: Event) -> StepResult:
    if (s.session != "session_active" or s.revision != "R_active"
            or s.binding == "NONE" or not s.pass_items):
        return _reject(s, "external change handling only in R_active",
                       ("R24-REJECT",))
    # R3: external change obligatorily refreshes the catalog counter and the
    # visible catalog list (replacing older in-flight requests by new ids).
    base, c_added = _schedule_counter_refresh(s)
    base, l_added = _refresh_list(base)
    refresh_rules = ["R24-COUNTER-REFRESH", "R24-LIST-REFRESH"]
    refresh_eff = []
    if c_added:
        refresh_eff.append("GET_COUNTER")
    if l_added:
        refresh_eff.append("GET_LIST")
    if ev.affects_current:
        cur = s.pass_items[s.pass_pos] if s.pass_pos < len(s.pass_items) else ""
        can_reconcile = (s.batch == "M_idle" and s.recon is None
                         and not s.revision_unavailable and cur != "")
        if can_reconcile:
            # R3.1: preserve an existing deferred operation's identity, type and
            # payload; never turn PATCH into REVIEW.
            d = get_deferred(s, cur)
            if d is not None:
                op, op_id, payload = d.op, d.op_id, d.payload
                expected, operation = d.expected, d.operation
            else:
                op, op_id, payload, operation = "REVIEW", 0, "", None
                expected = _snapshot_version(s, cur)
            ctx = ReconContext(
                batch_id=cur, op=op, expected=expected,
                pass_id=s.pass_id, position=s.pass_pos,
                skipped=s.pass_skipped, origin="R", trigger="external",
                phase="required", result="", actual_version=0,
                reviewed_outside=False, in_revision=True,
                op_id=op_id, payload=payload, operation=operation,
            )
            ns = replace(base, revision="R_reconcile_required", recon=ctx,
                         revision_unavailable=False)
            rules_extra = ["R24-PRESERVE-OPERATION"] if d is not None else []
            return _transition(
                s, ns, ("R24",) + tuple(refresh_rules) + tuple(rules_extra),
                ("EXTERNAL_CHANGE_RECORDED", "EXTERNAL_RECONCILE_REQUIRED",
                 "SNAPSHOT_UNCHANGED", "NO_AUTO_GET") + tuple(refresh_eff),
            )
        return _transition(
            s, base, ("R24",) + tuple(refresh_rules),
            ("EXTERNAL_CHANGE_OBSERVED", "SNAPSHOT_UNCHANGED")
            + tuple(refresh_eff),
        )
    # New batch / other external event: snapshot/order/position unchanged.
    return _transition(
        s, base, ("R24",) + tuple(refresh_rules),
        ("EXTERNAL_CHANGE_OBSERVED", "SNAPSHOT_UNCHANGED",
         "NO_NEW_BATCH_INSERTION") + tuple(refresh_eff),
    )


# ---------------------------------------------------------------------------
# Public step (single dispatch + single draft-effect gate)
# ---------------------------------------------------------------------------


def _dispatch(s: State, ev: Event) -> StepResult:
    if ev.kind in ("HTTP", "TRANSPORT"):
        return _handle_http(s, ev)
    if ev.kind == "LOCAL":
        return _dispatch_local(s, ev)
    return _reject(s, f"unknown event kind {ev.kind}", ("EVENT-UNKNOWN",))


def step(s: State, ev: Event) -> StepResult:
    """Deterministic single-event step.  Draft effects pass through ONE gate
    (`_apply_draft_effect_once`) after dispatch, exactly once."""
    res = _dispatch(s, ev)
    if res.disposition == TRANSITION and res.pending_draft is not None:
        res = _apply_draft_effect_once(s, res, ev)
    return res


def initial_state() -> State:
    return State()
