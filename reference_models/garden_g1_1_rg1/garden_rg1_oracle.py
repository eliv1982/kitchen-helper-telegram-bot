"""Independent oracle of mandatory R2 transitions and effects.

The oracle checks dispositions, resulting state, active requests and required
effects directly from approved Q1-Q17 requirements.  It deliberately does NOT
trust StepResult.rules annotations as proof of correctness, and calls
``garden_rg1_model.step`` dynamically so real-model fault injection can be
verified by the checker's negative controls.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import replace

import garden_rg1_model as M

OBSERVED_RULES: Counter = Counter()
OBSERVED_EFFECTS: Counter = Counter()
OBSERVED_VALUES = {k: set() for k in
                   ("session", "draft", "creation", "batch", "revision")}
OBSERVED_STATES = []


def reset_observed() -> None:
    OBSERVED_RULES.clear()
    OBSERVED_EFFECTS.clear()
    for _s in OBSERVED_VALUES.values():
        _s.clear()
    OBSERVED_STATES.clear()


def _record_state(s: State) -> None:
    for k in OBSERVED_VALUES:
        OBSERVED_VALUES[k].add(getattr(s, k))
    OBSERVED_STATES.append(s)
from garden_rg1_http import (
    CONFIRMED_REFUSAL, CONFIRMED_SUCCESS, VALID_503_PRE_MUTATION,
    UNREADABLE_OR_INFRASTRUCTURE, ROUTE_SESSION, ROUTE_CARD, ROUTE_REQUESTS,
    ROUTE_QUEUE, ROUTE_LIST, ResponseView, classify_http, bootstrap_precheck,
)
from garden_rg1_model import (
    CREATION_RESOLVED, DeferredContext, Event, State, get_req,
)
from scenario_support import (
    bootstrap_event, http_event, local_event, queue_event, transport_event,
)


class OracleFailure(AssertionError):
    def __init__(self, case, message, history, state):
        super().__init__(message)
        self.case = case
        self.message = message
        self.history = history
        self.state = state


class OR:
    def __init__(self, case: str):
        self.case = case
        self.s = M.initial_state()
        self.initial = self.s
        _record_state(self.s)
        self.history: list[tuple[Event, object]] = []

    def do(self, ev: Event, *, must_transition: bool = False):
        r = M.step(self.s, ev)
        for rid in r.rules:
            OBSERVED_RULES[rid] += 1
        for eff in r.effects:
            OBSERVED_EFFECTS[eff] += 1
        self.history.append((ev, r))
        if must_transition and r.disposition != M.TRANSITION:
            raise OracleFailure(
                self.case,
                f"mandatory event must be TRANSITION, got {r.disposition} "
                f"({r.reason})",
                list(self.history), self.s,
            )
        if not must_transition and r.disposition not in (
                M.TRANSITION, M.REJECT, M.COALESCE, M.IGNORE_STALE):
            raise OracleFailure(self.case, f"bad disposition {r.disposition}",
                                list(self.history), self.s)
        self.s = r.state
        _record_state(self.s)
        return r

    def local(self, name: str, **kw):
        return self.do(local_event(name, **kw))

    def trans(self, ev: Event):
        return self.do(ev, must_transition=True)

    def check(self, cond: bool, msg: str):
        if not cond:
            raise OracleFailure(self.case, msg, list(self.history), self.s)

    def active(self, binding: str = "B1"):
        self.trans(local_event("INIT_DOCUMENT"))
        self.trans(bootstrap_event(self.s, binding))
        self.check(self.s.session == "session_active"
                   and self.s.binding == binding, "session active")

    def to_revision_active(self, items=("b1", "b2")):
        self.trans(local_event("REFRESH_REVISION_COUNTER"))
        self.trans(queue_event(self.s, "REV_COUNTER", items=items))
        self.trans(local_event("REVISION_START"))
        self.trans(queue_event(self.s, "REV_START", items=items))
        self.check(self.s.revision == "R_active"
                   and self.s.pass_items == tuple(items), "revision active")

    def submit(self, op: str, *, in_revision: bool, batch_id: str = "b1",
               expected: int = 1):
        return self.trans(local_event(
            "SUBMIT_BATCH", op=op, in_revision=in_revision,
            batch_id=batch_id, expected=expected,
        ))


def _deferred(s: State, batch_id: str):
    return [x for x in s.deferred if x.batch_id == batch_id]


# ---------------------------------------------------------------------------
# Oracle cases
# ---------------------------------------------------------------------------


def o_init_bootstrap():
    r = OR("O_INIT_BOOTSTRAP")
    r.trans(local_event("INIT_DOCUMENT"))
    req = get_req(r.s, "BOOTSTRAP")
    r.check(r.s.session == "session_revalidating" and req is not None
            and req.cap.request_id > 0 and r.s.generation > 0
            and r.s.bootstrap_epoch > 0, "bootstrap started with epochs")
    r.trans(bootstrap_event(r.s, "B1"))
    r.check(r.s.session == "session_active" and r.s.binding == "B1"
            and get_req(r.s, "BOOTSTRAP") is None, "bootstrap accepted")


def o_create_submit_success():
    r = OR("O_CREATE_SUBMIT_SUCCESS")
    r.active()
    r.trans(local_event("OPEN_CREATE_FORM"))
    rev0 = r.s.draft_content_rev
    r.trans(local_event("FIELD_CHANGED"))
    r.check(r.s.draft == "draft_open_modified"
            and r.s.draft_content_rev > rev0, "content rev tracked")
    res = r.trans(local_event("SUBMIT_CREATE", action="done"))
    r.check("POST_CREATE" in res.effects, "POST_CREATE required effect")
    req = get_req(r.s, "CREATE")
    r.check(r.s.creation == "C_submitting_fresh" and req is not None
            and req.cap.op_id == r.s.create_op_id > 0
            and r.s.recovery is not None, "create request/identity/recovery")
    r.trans(http_event(r.s, "CREATE", status=201, body="created"))
    r.check(r.s.creation == "C_resolved_success"
            and r.s.draft == "draft_none"
            and get_req(r.s, "CREATE") is None, "create success + D13")


def o_create_uncertain_retry_gate():
    r = OR("O_CREATE_UNCERTAIN_RETRY_GATE")
    r.active()
    r.trans(local_event("OPEN_CREATE_FORM"))
    r.trans(local_event("FIELD_CHANGED"))
    r.trans(local_event("SUBMIT_CREATE", action="done"))
    key = r.s.create_key
    r.trans(transport_event(r.s, "CREATE"))
    r.check(r.s.creation == "C_uncertain_unchecked"
            and r.s.create_key == key and r.s.recovery is not None
            and get_req(r.s, "CREATE") is None, "uncertain preserves intent")
    r.do(local_event("CREATE_RETRY"))
    r.check(M.get_req(r.s, "CREATE") is None,
            "create retry without fresh not_found must not send")
    res = r.trans(local_event("LOOKUP_CREATE"))
    r.check("GET_LOOKUP" in res.effects and get_req(r.s, "LOOKUP") is not None,
            "explicit lookup effect/request")
    r.trans(http_event(r.s, "LOOKUP", status=200, lookup_status="not_found"))
    r.check(r.s.creation == "C_lookup_not_found_ready"
            and r.s.create_retry_right, "fresh not_found grants right")
    res = r.trans(local_event("CREATE_RETRY"))
    r.check("POST_CREATE" in res.effects and r.s.creation == "C_retrying"
            and get_req(r.s, "CREATE") is not None, "explicit retry sends")
    r.trans(transport_event(r.s, "CREATE"))
    r.check(r.s.creation == "C_uncertain_unchecked"
            and not r.s.create_retry_right
            and get_req(r.s, "CREATE") is None, "retry uncertainty resets")


def o_terminal_refusals():
    for detail, state in (("garden_seed_batch_key_reused", "C_resolved_conflict"),
                          ("garden_seed_batch_deleted", "C_resolved_deleted")):
        r = OR(f"O_TERMINAL_{detail}")
        r.active()
        r.trans(local_event("OPEN_CREATE_FORM"))
        r.trans(local_event("FIELD_CHANGED"))
        r.trans(local_event("SUBMIT_CREATE", action="done"))
        r.trans(http_event(r.s, "CREATE", status=409, detail=detail))
        r.check(r.s.creation == state
                and get_req(r.s, "CREATE") is None, "terminal refusal state")
        r.do(local_event("CREATE_RETRY"))
        r.check(get_req(r.s, "CREATE") is None, "no retry POST terminal")
        r.do(local_event("LOOKUP_CREATE"))
        r.check(get_req(r.s, "LOOKUP") is None, "no lookup from resolved")


def o_lookup_replaced_redelivery():
    r = OR("O_LOOKUP_REPLACED_REDELIVERY")
    r.active()
    r.trans(local_event("OPEN_CREATE_FORM"))
    r.trans(local_event("FIELD_CHANGED"))
    r.trans(local_event("SUBMIT_CREATE", action="done"))
    r.trans(transport_event(r.s, "CREATE"))
    r.trans(local_event("LOOKUP_CREATE"))
    cap_a = get_req(r.s, "LOOKUP").cap
    r.trans(http_event(r.s, "LOOKUP", capture=cap_a, status=200,
                       lookup_status="not_found"))
    r.trans(local_event("LOOKUP_CREATE"))
    cap_b = get_req(r.s, "LOOKUP").cap
    r.check(cap_a.request_id != cap_b.request_id
            and cap_b.request_id != 0, "distinct replacement request id")
    before = r.s
    for _ in range(2):
        r.do(http_event(r.s, "LOOKUP", capture=cap_a, status=200,
                        lookup_status="found"))
        r.check(r.s == before and r.s.creation == "C_lookup_in_progress",
                "old lookup redelivery ignored")
    r.trans(http_event(r.s, "LOOKUP", capture=cap_b, status=200,
                       lookup_status="found"))
    r.check(r.s.creation == "C_resolved_success", "new lookup accepted")
    after = r.s
    r.do(http_event(r.s, "LOOKUP", capture=cap_b, status=200,
                    lookup_status="found"))
    r.check(r.s == after, "duplicate completed lookup ignored")


def o_draft_foreign_preserved():
    r = OR("O_DRAFT_FOREIGN_PRESERVED")
    r.active()
    r.trans(local_event("OPEN_CREATE_FORM"))
    r.trans(local_event("FIELD_CHANGED"))
    r.trans(local_event("SUBMIT_CREATE", action="done"))
    cap_a = get_req(r.s, "CREATE").cap
    r.trans(local_event("CLOSE_DRAFT"))
    r.trans(local_event("CONFIRM_CLOSE_DRAFT"))
    r.trans(local_event("OPEN_CREATE_FORM"))
    r.trans(local_event("FIELD_CHANGED"))
    draft_b = r.s.draft_id
    rev_b = r.s.draft_content_rev
    r.trans(http_event(r.s, "CREATE", capture=cap_a, status=201,
                       body="created"))
    r.check(r.s.draft == "draft_open_modified"
            and r.s.draft_id == draft_b
            and r.s.draft_content_rev == rev_b,
            "late result must preserve newer draft content/id")
    res = r.trans(local_event("OUTCOME_SHOWN"))
    r.check(r.s.draft == "draft_open_modified"
            and r.s.draft_id == draft_b
            and r.s.draft_content_rev == rev_b,
            "T30 must not modify newer draft")


def o_batch_delete_send_effect():
    r = OR("O_BATCH_DELETE_SEND")
    r.active()
    r.to_revision_active(("b1",))
    res = r.submit("DELETE", in_revision=True, batch_id="b1", expected=1)
    req = get_req(r.s, "BATCH")
    r.check("POST_DELETE" in res.effects
            and req is not None and req.cap.op == "DELETE"
            and r.s.batch == "M_inflight"
            and r.s.batch_op_id > 0,
            "DELETE send effect + request + operation identity required")
    r.trans(http_event(r.s, "BATCH", status=204, body="empty", op="DELETE"))
    r.check(r.s.batch == "M_idle" and r.s.revision == "R_active"
            and r.s.revision_unavailable
            and "b1" not in r.s.pass_checked_items,
            "DELETE no silent advance/no credit")


def o_reconcile_and_invalid_version():
    r = OR("O_RECONCILE_INVALID_VERSION")
    r.active()
    r.to_revision_active(("b1",))
    r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
    r.trans(transport_event(r.s, "BATCH"))
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.recon is not None
            and r.s.batch == "M_uncertain", "timeout requires reconcile")
    r.trans(local_event("RECONCILE_EXPLICIT"))
    r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                       batch_version=0))
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.recon is not None and r.s.recon.phase == "required"
            and r.s.recon.actual_version == 0
            and r.s.batch == "M_uncertain",
            "zero card version must NOT reach reconcile_ready")
    r.trans(local_event("RECONCILE_EXPLICIT"))
    r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                       batch_version=2))
    r.check(r.s.revision == "R_reconcile_ready"
            and r.s.batch == "M_reconcile_ready"
            and r.s.recon is not None and r.s.recon.actual_version == 2,
            "positive version reaches ready")
    r.trans(local_event("RETRY_BATCH_AFTER_RECONCILE"))
    r.check(r.s.batch == "M_inflight" and r.s.batch_expected == 2
            and get_req(r.s, "BATCH") is not None,
            "explicit retry uses actual version")


def o_bfcache_preserves_ready_card():
    r = OR("O_BFCACHE_READY_CARD")
    r.active()
    r.to_revision_active(("b1",))
    r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
    r.trans(transport_event(r.s, "BATCH"))
    r.trans(local_event("RECONCILE_EXPLICIT"))
    r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                       batch_version=4))
    r.trans(local_event("PAGESHOW_PERSISTED"))
    r.check(r.s.session == "session_revalidating"
            and r.s.revision == "R_suspended"
            and r.s.revision_suspended_from == "R_reconcile_ready"
            and r.s.recon is not None and r.s.recon.phase == "ready"
            and r.s.recon.actual_version == 4,
            "ready card retained in quarantine")
    r.trans(bootstrap_event(r.s, "B1"))
    r.check(r.s.revision == "R_reconcile_ready"
            and r.s.recon is not None and r.s.recon.phase == "ready"
            and r.s.recon.actual_version == 4
            and r.s.batch == "M_reconcile_ready"
            and get_req(r.s, "RECONCILE") is None,
            "same-binding revalidation restores obtained card")
    r.trans(local_event("RETRY_BATCH_AFTER_RECONCILE"))
    r.check(r.s.batch_expected == 4, "retry uses preserved version")


def o_finish_during_reconcile():
    r = OR("O_FINISH_DURING_RECONCILE")
    r.active()
    r.to_revision_active(("b1", "b2"))
    r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
    r.trans(transport_event(r.s, "BATCH"))
    res = r.trans(local_event("FINISH_REVISION"))
    r.check(r.s.revision == "R_none" and r.s.batch == "M_idle"
            and r.s.recon is None and r.s.pass_items == ()
            and r.s.pass_checked_items == ()
            and "CREDIT_REVIEW" not in res.effects
            and "DEFER_BATCH_CONTEXT" in res.effects,
            "finish during reconciliation allowed, no credit, deferred")
    d = _deferred(r.s, "b1")
    r.check(len(d) == 1 and d[0].op == "REVIEW", "minimal deferred context")
    r.do(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                     batch_id="b1", expected=1))
    r.check(r.s.batch == "M_idle" and get_req(r.s, "BATCH") is None,
            "deferred batch write blocked")
    r.trans(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                        batch_id="b2", expected=1))
    r.check(r.s.batch == "M_inflight" and r.s.batch_id == "b2",
            "other batch not blocked forever")
    # Separate bounded trace: fresh reconciliation of deferred b1 when no
    # other active batch mutation/reconciliation exists (Q7).
    r2 = OR("O_FINISH_DURING_RECONCILE_FRESH")
    r2.active()
    r2.to_revision_active(("b1", "b2"))
    r2.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
    r2.trans(transport_event(r2.s, "BATCH"))
    r2.trans(local_event("FINISH_REVISION"))
    r2.trans(local_event("RECONCILE_EXPLICIT", batch_id="b1"))
    r2.trans(http_event(r2.s, "RECONCILE", status=200, body="batch",
                        batch_version=5))
    r2.trans(local_event("RETRY_BATCH_AFTER_RECONCILE"))
    r2.check(r2.s.batch == "M_inflight" and r2.s.batch_expected == 5,
             "fresh reconcile then explicit retry")


def o_skip_after_error():
    r = OR("O_SKIP_AFTER_ERROR")
    r.active()
    r.to_revision_active(("b1", "b2"))
    res_submit = r.submit("REVIEW", in_revision=True, batch_id="b1",
                          expected=1)
    r.check("POST_REVIEW" in res_submit.effects,
            "POST_REVIEW explicit effect")
    r.trans(transport_event(r.s, "BATCH"))
    res = r.trans(local_event("SKIP_BATCH"))
    r.check(r.s.revision == "R_active" and r.s.pass_pos == 1
            and r.s.pass_skipped == ("b1",)
            and r.s.pass_checked_items == ()
            and r.s.batch == "M_idle" and r.s.recon is None
            and "DEFER_BATCH_CONTEXT" in res.effects
            and not any(e.startswith("POST_") for e in res.effects),
            "skip after reconcile error allowed with deferred context")
    d = _deferred(r.s, "b1")
    r.check(len(d) == 1, "deferred b1")
    r.submit("REVIEW", in_revision=True, batch_id="b2", expected=1)
    r.trans(transport_event(r.s, "BATCH"))
    r.trans(local_event("RECONCILE_EXPLICIT"))
    r.trans(http_event(r.s, "RECONCILE", status=500, detail="internal_error"))
    r.trans(local_event("SKIP_BATCH"))
    r.check(r.s.revision == "R_summary"
            and set(r.s.pass_skipped) == {"b1", "b2"},
            "skip after read error reaches summary")


def o_discard_and_revision_start():
    r = OR("O_DISCARD_AND_REV_START")
    r.active()
    r.trans(local_event("REFRESH_REVISION_COUNTER"))
    r.trans(queue_event(r.s, "REV_COUNTER", items=("b2",)))
    res_patch = r.submit("PATCH", in_revision=False, batch_id="b1",
                         expected=1)
    r.check("POST_PATCH" in res_patch.effects, "POST_PATCH explicit effect")
    r.trans(transport_event(r.s, "BATCH"))
    r.do(local_event("REVISION_START"))
    r.check(r.s.revision == "R_ready" and get_req(r.s, "REV_START") is None,
            "revision start blocked by active non-rev context")
    res = r.trans(local_event("DISCARD_BATCH_CONTEXT"))
    r.check(r.s.batch == "M_idle" and r.s.recon is None
            and len(_deferred(r.s, "b1")) == 1
            and "DEFER_BATCH_CONTEXT" in res.effects,
            "non-rev discard allowed, deferred context")
    r.do(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                     batch_id="b1", expected=1))
    r.check(r.s.batch == "M_idle", "deferred batch write blocked")
    res = r.trans(local_event("REVISION_START"))
    r.check("GET_REV_START" in res.effects and r.s.revision == "R_starting"
            and get_req(r.s, "REV_START") is not None,
            "deferred context permits revision start with request")


def o_year_changes():
    r = OR("O_YEAR_CHANGES")
    r.active()
    r.trans(local_event("REFRESH_REVISION_COUNTER"))
    r.trans(queue_event(r.s, "REV_COUNTER", items=("b1", "b2")))
    r.trans(local_event("REVISION_START"))
    cap_start = get_req(r.s, "REV_START").cap
    r.trans(local_event("YEAR_CHANGED", new_year=2027))
    r.check(r.s.revision == "R_ready" and r.s.pass_items == ()
            and r.s.local_year == 2027
            and get_req(r.s, "REV_COUNTER") is not None
            and get_req(r.s, "REV_COUNTER").cap.year == 2027
            and get_req(r.s, "REV_START") is None,
            "year change invalidates start; counter refresh")
    before = r.s
    r.do(queue_event(r.s, "REV_START", capture=cap_start,
                     items=("b1", "b2")))
    r.check(r.s == before, "old start response ignored")
    r.trans(local_event("YEAR_CHANGED", new_year=2026))
    r.check(r.s.local_year == 2026 and r.s.revision == "R_ready"
            and get_req(r.s, "REV_COUNTER") is not None
            and get_req(r.s, "REV_COUNTER").cap.year == 2026,
            "backward year change accepted and invalidates start/counter")
    r.trans(local_event("YEAR_CHANGED", new_year=2027))
    r.trans(queue_event(r.s, "REV_COUNTER", items=("b1", "b2", "b3")))
    r.trans(local_event("REVISION_START"))
    r.trans(queue_event(r.s, "REV_START", items=("b1", "b2")))
    snap = (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
            r.s.pass_checked_items, r.s.pass_year, r.s.pass_id)
    r.check(snap[4] == 2027, "pass boundary year fixed")
    r.trans(local_event("YEAR_CHANGED", new_year=2026))
    r.check((r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
             r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap,
            "active pass preserves original boundary year/snapshot")
    r.trans(queue_event(r.s, "REV_COUNTER", items=("b1", "b2", "b3", "b4")))
    r.check(r.s.catalog_counter == 4
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                 r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap,
            "counter refresh leaves snapshot unchanged")


def o_counter_review_refresh():
    r = OR("O_COUNTER_AFTER_REVIEW")
    r.active()
    r.to_revision_active(("b1", "b2"))
    r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
    res = r.trans(http_event(r.s, "BATCH", status=200, body="batch",
                             op="REVIEW"))
    r.check(r.s.pass_checked_items == ("b1",) and r.s.pass_pos == 1
            and r.s.pass_skipped == () and "GET_COUNTER" in res.effects
            and get_req(r.s, "REV_COUNTER") is not None,
            "successful review updates pass counters and requests counter refresh")
    snap = (r.s.pass_items, r.s.pass_pos, r.s.pass_checked_items,
            r.s.pass_skipped, r.s.pass_year, r.s.pass_id)
    r.trans(queue_event(r.s, "REV_COUNTER", items=("b1", "b2")))
    r.check(r.s.catalog_counter == 2
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_checked_items,
                 r.s.pass_skipped, r.s.pass_year, r.s.pass_id) == snap,
            "catalog counter independent of pass counters")


def o_r24_external():
    r = OR("O_R24_EXTERNAL")
    r.active()
    r.to_revision_active(("b1", "b2"))
    snap = (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
            r.s.pass_checked_items, r.s.pass_year, r.s.pass_id)
    res = r.trans(local_event("EXTERNAL_CHANGE_DETECTED",
                              affects_current=False, batch_id="b3"))
    r.check((r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
             r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap
            and r.s.pass_items == ("b1", "b2")
            and "NO_NEW_BATCH_INSERTION" in res.effects
            and get_req(r.s, "REV_COUNTER") is not None,
            "external new batch does not alter snapshot; counter refresh")
    r.trans(queue_event(r.s, "REV_COUNTER", items=("b1", "b2", "b3")))
    r.check(r.s.catalog_counter == 3
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                 r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap,
            "counter updated without snapshot change")
    res = r.trans(local_event("EXTERNAL_CHANGE_DETECTED",
                              affects_current=True, batch_id="b1"))
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.recon is not None and r.s.recon.trigger == "external"
            and r.s.pass_items == ("b1", "b2")
            and get_req(r.s, "RECONCILE") is None,
            "external current change requires explicit reconcile")


def o_r25_return_skipped():
    r = OR("O_R25_RETURN_SKIPPED")
    r.active()
    r.to_revision_active(("b1", "b2", "b3"))
    pass_id = r.s.pass_id
    versions = r.s.pass_original_versions
    r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
    r.trans(http_event(r.s, "BATCH", status=200, body="batch", op="REVIEW"))
    r.trans(queue_event(r.s, "REV_COUNTER", items=("b1", "b2", "b3")))
    r.trans(local_event("SKIP_BATCH"))
    r.trans(local_event("SKIP_BATCH"))
    r.check(r.s.revision == "R_summary", "summary precondition")
    cat = r.s.catalog_counter
    res = r.trans(local_event("RETURN_TO_SKIPPED"))
    r.check(r.s.pass_id == pass_id
            and r.s.pass_items == ("b1", "b2", "b3")
            and r.s.pass_original_versions == versions
            and r.s.pass_pos == 1 and r.s.pass_skipped == ("b3",)
            and r.s.pass_checked_items == ("b1",)
            and r.s.pass_revisit_mode
            and r.s.catalog_counter == cat
            and r.s.revision == "R_reconcile_required"
            and r.s.recon is not None
            and r.s.recon.trigger == "return_to_skipped"
            and get_req(r.s, "RECONCILE") is None
            and not any(e.startswith("POST_") for e in res.effects),
            "same pass/snapshot restored; fresh version reconcile required; "
            "catalog counter independent")
    r.trans(local_event("RECONCILE_EXPLICIT"))
    r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                       batch_version=4))
    r.trans(local_event("RETRY_BATCH_AFTER_RECONCILE"))
    r.check(r.s.batch == "M_inflight" and r.s.batch_expected == 4,
            "review uses fresh actual version")
    r.trans(http_event(r.s, "BATCH", status=200, body="batch", op="REVIEW"))
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.recon is not None and r.s.recon.batch_id == "b3"
            and r.s.pass_pos == 2 and r.s.pass_checked_items == ("b1", "b2"),
            "next revisited skipped batch requires fresh version reconcile")


def o_logout_quarantine_restore():
    r = OR("O_LOGOUT_QUARANTINE_S11")
    r.active()
    r.trans(local_event("OPEN_CREATE_FORM"))
    r.trans(local_event("FIELD_CHANGED"))
    r.trans(local_event("SUBMIT_CREATE", action="done"))
    r.trans(transport_event(r.s, "CREATE"))
    r.trans(local_event("LOOKUP_CREATE"))
    r.trans(http_event(r.s, "LOOKUP", status=200, lookup_status="not_found"))
    r.check(r.s.create_retry_right, "T19 right granted")
    key = r.s.create_key
    op_id = r.s.create_op_id
    draft_id = r.s.draft_id
    rev = r.s.draft_content_rev
    rec = r.s.recovery
    g0, be0 = r.s.generation, r.s.bootstrap_epoch
    res = r.trans(local_event("LOGOUT_START"))
    r.check(r.s.session == "session_logging_out"
            and r.s.draft == "draft_suspended"
            and r.s.creation == "C_revalidating_pending"
            and not r.s.create_retry_right
            and [x.kind for x in r.s.reqs] == ["LOGOUT"]
            and "QUARANTINE_BINDING_CONTEXT" in res.effects
            and "POST_LOGOUT" in res.effects
            and "NO_SET_COOKIE" in res.effects
            and r.s.generation == g0 + 1
            and r.s.bootstrap_epoch == be0,
            "logout start quarantine + separate generation/bootstrap epochs")
    cap_logout = get_req(r.s, "LOGOUT").cap
    r.trans(http_event(r.s, "LOGOUT", status=400, detail="invalid_request"))
    r.check(r.s.session == "session_active"
            and r.s.creation == "C_uncertain_unchecked"
            and not r.s.create_retry_right
            and r.s.create_key == key and r.s.create_op_id == op_id
            and r.s.draft == "draft_open_modified"
            and r.s.draft_id == draft_id
            and r.s.draft_content_rev == rev
            and r.s.recovery == rec,
            "S11 restores context; T19 right annulled")
    r.do(local_event("CREATE_RETRY"))
    r.check(get_req(r.s, "CREATE") is None, "T19 annulled: no retry POST")
    before = r.s
    r.do(http_event(r.s, "LOGOUT", capture=cap_logout, status=200,
                    body="logout"))
    r.check(r.s == before, "old logout capture ignored")


def o_logout_s09_and_invalid_confirmation():
    r = OR("O_LOGOUT_S09_CLEAR")
    r.active()
    r.trans(local_event("OPEN_CREATE_FORM"))
    r.trans(local_event("FIELD_CHANGED"))
    r.trans(local_event("SUBMIT_CREATE", action="done"))
    rec = r.s.recovery
    r.trans(local_event("LOGOUT_START"))
    r.trans(http_event(r.s, "LOGOUT", status=200, body="logout"))
    r.check(r.s.session == "session_revalidating"
            and r.s.binding == "B1"
            and r.s.draft == "draft_none" and r.s.creation == "C_idle"
            and r.s.batch == "M_idle" and r.s.revision == "R_none"
            and r.s.recon is None and r.s.deferred == ()
            and r.s.catalog_counter is None
            and r.s.recovery == rec
            and [x.kind for x in r.s.reqs] == ["BOOTSTRAP"],
            "S09 clears all binding context; revalidation; recovery inert")
    r.trans(bootstrap_event(r.s, "B1", status=401,
                            detail="not_authenticated", body="envelope"))
    r.check(r.s.session == "signed_out" and r.s.reqs == (),
            "S05 signed_out without loop")

    r = OR("O_LOGOUT_INVALID_CONFIRMATION")
    r.active()
    r.trans(local_event("OPEN_CREATE_FORM"))
    r.trans(local_event("FIELD_CHANGED"))
    r.trans(local_event("SUBMIT_CREATE", action="done"))
    r.trans(local_event("LOGOUT_START"))
    rec = r.s.recovery
    r.trans(http_event(r.s, "LOGOUT", status=200, body="logout",
                       logout_binding_matches=False))
    r.check(r.s.session == "session_revalidating"
            and r.s.creation == "C_revalidating_pending"
            and r.s.draft == "draft_suspended"
            and r.s.recovery == rec
            and get_req(r.s, "LOGOUT") is None
            and [x.kind for x in r.s.reqs] == ["BOOTSTRAP"],
            "invalid logout confirmation revalidates without clearing")
    r.trans(bootstrap_event(r.s, "B1"))
    r.check(r.s.creation == "C_uncertain_unchecked"
            and r.s.draft == "draft_open_modified"
            and not r.s.create_retry_right, "same binding restores")


def o_r01_error_transition():
    r = OR("O_R01_ERROR_TRANSITION")
    r.active()
    r.trans(local_event("REFRESH_REVISION_COUNTER"))
    catalog_before = r.s.catalog_counter
    req = get_req(r.s, "REV_COUNTER")
    r.check(req is not None, "counter request active")
    res = r.trans(http_event(r.s, "REV_COUNTER", status=500,
                             detail="internal_error"))
    r.check(get_req(r.s, "REV_COUNTER") is None
            and r.s.catalog_counter == catalog_before
            and r.s.revision == "R_none",
            "R01 error is explicit transition, request cleared, no auto retry")


def o_reads_list_suggestions():
    r = OR("O_READS_LIST_SUGGESTIONS")
    r.active()
    res = r.trans(local_event("REQUEST_LIST", filter_tag="all"))
    cap_a = get_req(r.s, "LIST").cap
    r.check("GET_LIST" in res.effects, "list request effect")
    r.trans(local_event("REQUEST_LIST", filter_tag="unreviewed"))
    cap_b = get_req(r.s, "LIST").cap
    r.check(cap_a.request_id != cap_b.request_id, "replacement id")
    before = r.s
    r.do(http_event(r.s, "LIST", capture=cap_a, status=200, body="list"))
    r.check(r.s == before, "old list response ignored")
    r.trans(http_event(r.s, "LIST", capture=cap_b, status=200, body="list"))
    r.check(get_req(r.s, "LIST") is None, "list response applied")
    r.trans(local_event("REQUEST_SUGGESTIONS", filter_tag="culture"))
    res = r.trans(http_event(r.s, "SUGGESTIONS", status=200,
                             body="suggestions"))
    r.check(get_req(r.s, "SUGGESTIONS") is None, "suggestions applied")


def o_q1_q15_catalogue():
    r = OR("O_Q1_Q15_CATALOGUE")
    cls = classify_http(ROUTE_SESSION, ResponseView(
        status=400, detail="invalid_query", body="envelope"))
    r.check(cls == CONFIRMED_REFUSAL, "Q1 invalid_query valid on /session")
    # Q1: invalid bootstrap (invalid_query) does not confirm absence of session
    r.trans(local_event("INIT_DOCUMENT"))
    r.trans(http_event(r.s, "BOOTSTRAP", status=400, detail="invalid_query",
                       body="envelope"))
    r.check(r.s.session == "session_revalidating"
            and r.s.binding == "NONE", "invalid_query bootstrap is S06")
    r.trans(local_event("EXPLICIT_RETRY_BOOTSTRAP"))
    r.trans(bootstrap_event(r.s, "B1"))
    r.check(r.s.session == "session_active", "explicit retry succeeds")
    v503 = ResponseView(status=503, detail="temporarily_unavailable",
                        body="envelope")
    r.check(classify_http("DELETE /garden/api/seed-batches/{id}", v503)
            == VALID_503_PRE_MUTATION,
            "Q15 valid 503 single class")
    r.trans(local_event("OPEN_CREATE_FORM"))
    r.trans(local_event("FIELD_CHANGED"))
    r.trans(local_event("SUBMIT_CREATE", action="done"))
    r.trans(http_event(r.s, "CREATE", status=503,
                       detail="temporarily_unavailable"))
    r.check(r.s.creation == "C_resolved_rejected", "503 fresh refusal")
    r.check(r.s.draft == "draft_open_modified", "D15 preserve")


def o_batch_session_error_and_logout_s12():
    r = OR("O_BATCH_SESSION_ERROR")
    r.active()
    r.to_revision_active(("b1", "b2"))
    r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
    res = r.trans(http_event(r.s, "BATCH", status=401,
                             detail="not_authenticated"))
    r.check(r.s.session == "session_revalidating"
            and r.s.batch == "M_idle"
            and r.s.revision == "R_suspended"
            and r.s.pass_items == ("b1", "b2")
            and r.s.pass_checked_items == ()
            and "CLEAR_BATCH_CONTEXT" in res.effects
            and "CONFIRMED_NON_EXECUTION" in res.effects
            and "START_REVALIDATION" in res.effects,
            "S02+M05 confirmed non-execution clears batch; pass preserved")
    r.trans(bootstrap_event(r.s, "B1"))
    r.check(r.s.revision == "R_active" and r.s.batch == "M_idle"
            and r.s.pass_items == ("b1", "b2"),
            "same-binding restore keeps pass active, no mutation")

    r = OR("O_LOGOUT_S12")
    r.active()
    r.trans(local_event("OPEN_CREATE_FORM"))
    r.trans(local_event("FIELD_CHANGED"))
    r.trans(local_event("SUBMIT_CREATE", action="done"))
    r.trans(local_event("LOGOUT_START"))
    res = r.trans(http_event(r.s, "LOGOUT", status=409,
                             detail="garden_session_changed"))
    r.check(r.s.session == "session_revalidating"
            and r.s.creation == "C_revalidating_pending"
            and r.s.draft == "draft_suspended"
            and "KEEP_QUARANTINE" in res.effects,
            "S12 session error on logout revalidates keeping quarantine")
    r.trans(bootstrap_event(r.s, "B1"))
    r.check(r.s.creation == "C_uncertain_unchecked"
            and not r.s.create_retry_right, "S03 restores without T19")


def o_s08_s06_s04():
    r = OR("O_S08_S06_S04")
    r.active()
    r.trans(local_event("OPEN_CREATE_FORM"))
    r.trans(local_event("FIELD_CHANGED"))
    r.trans(local_event("SUBMIT_CREATE", action="done"))
    r.trans(local_event("AUTH_LOGOUT_204_OBSERVED"))
    r.check(r.s.session == "session_revalidating"
            and r.s.creation == "C_revalidating_pending"
            and r.s.draft == "draft_suspended",
            "S08 revalidates without clearing")
    r.trans(bootstrap_event(r.s, "B1", status=503,
                            detail="temporarily_unavailable"))
    r.check(r.s.session == "session_revalidating"
            and r.s.creation == "C_revalidating_pending",
            "S06 keeps hidden quarantine")
    r.trans(local_event("EXPLICIT_RETRY_BOOTSTRAP"))
    r.trans(bootstrap_event(r.s, "B1"))
    r.check(r.s.session == "session_active"
            and r.s.creation == "C_uncertain_unchecked"
            and r.s.draft == "draft_open_modified",
            "same binding restores")
    r.trans(local_event("PAGESHOW_PERSISTED"))
    r.trans(bootstrap_event(r.s, "B2"))
    r.check(r.s.binding == "B2" and r.s.creation == "C_idle"
            and r.s.draft == "draft_none" and r.s.deferred == (),
            "new binding clears old context")


def o_f5_recovery():
    r = OR("O_F5_RECOVERY")
    r.active()
    r.trans(local_event("OPEN_CREATE_FORM"))
    r.trans(local_event("FIELD_CHANGED"))
    r.trans(local_event("SUBMIT_CREATE", action="done"))
    key = r.s.create_key
    r.trans(local_event("F5_NEW_DOCUMENT"))
    r.check(r.s.creation == "C_idle" and r.s.draft == "draft_none"
            and r.s.recovery is not None and r.s.recovery.key == key,
            "F5 memory lost, recovery preserved")
    r.trans(bootstrap_event(r.s, "B1"))
    r.check(r.s.creation == "C_uncertain_unchecked"
            and r.s.create_key == key and r.s.draft_id == 0
            and r.s.reqs == (), "T02 restore without auto operation")


def o_r3_counter_replace():
    r = OR("O_R3_COUNTER_REPLACE")
    r.active()
    r.to_revision_active(("b1", "b2"))
    r.trans(local_event("REFRESH_REVISION_COUNTER"))
    old = get_req(r.s, "REV_COUNTER").cap
    r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
    r.trans(http_event(r.s, "BATCH", status=200, body="batch", op="REVIEW"))
    new = get_req(r.s, "REV_COUNTER").cap
    r.check(new.request_id != old.request_id,
            "mandatory counter refresh must replace old request")
    before = r.s
    r.do(queue_event(r.s, "REV_COUNTER", capture=old, items=("b1", "b2")))
    r.check(r.s == before, "old counter response ignored")
    r.trans(queue_event(r.s, "REV_COUNTER", items=("b1", "b2")))
    r.check(r.s.catalog_counter == 2
            and r.s.pass_items == ("b1", "b2"),
            "new counter applied; snapshot unchanged")


def o_r3_reconcile_batch_mismatch():
    r = OR("O_R3_RECONCILE_BATCH_MISMATCH")
    r.active()
    r.to_revision_active(("b1", "b2"))
    r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
    r.trans(transport_event(r.s, "BATCH"))
    before = r.s
    r.do(local_event("RECONCILE_EXPLICIT", batch_id="b2"))
    r.check(r.s == before and get_req(r.s, "RECONCILE") is None,
            "command for b2 must not send GET for busy b1")
    r.trans(local_event("RECONCILE_EXPLICIT", batch_id="b1"))
    req = get_req(r.s, "RECONCILE")
    r.check(req is not None and req.cap.batch_id == "b1"
            and r.s.recon.batch_id == "b1",
            "correct batch command sends GET for b1")


def o_r3_deferred_active_pass():
    r = OR("O_R3_DEFERRED_ACTIVE_PASS")
    r.active()
    r.trans(local_event("REFRESH_REVISION_COUNTER"))
    r.trans(queue_event(r.s, "REV_COUNTER", items=("b1", "b2")))
    r.submit("PATCH", in_revision=False, batch_id="b1", expected=1)
    r.trans(transport_event(r.s, "BATCH"))
    r.trans(local_event("DISCARD_BATCH_CONTEXT"))
    r.trans(local_event("REVISION_START"))
    r.trans(queue_event(r.s, "REV_START", items=("b1", "b2")))
    r.check(r.s.revision == "R_active"
            and r.s.pass_items[r.s.pass_pos] == "b1"
            and any(d.batch_id == "b1" for d in r.s.deferred),
            "active pass current b1 deferred")
    r.do(local_event("RECONCILE_EXPLICIT", batch_id="b2"))
    r.check(r.s.revision == "R_active" and get_req(r.s, "RECONCILE") is None,
            "command for b2 rejected while current deferred b1")
    r.trans(local_event("RECONCILE_EXPLICIT", batch_id="b1"))
    req = get_req(r.s, "RECONCILE")
    r.check(r.s.revision == "R_reconciling"
            and r.s.recon is not None
            and r.s.recon.batch_id == "b1"
            and r.s.recon.trigger == "deferred"
            and r.s.recon.in_revision
            and req is not None and req.cap.batch_id == "b1"
            and not any(d.batch_id == "b1" for d in r.s.deferred),
            "direct resume of deferred current batch inside active pass")
    r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                       batch_version=5))
    r.trans(local_event("RETRY_BATCH_AFTER_RECONCILE"))
    r.check(r.s.batch == "M_inflight" and r.s.batch_op == "PATCH"
            and r.s.batch_expected == 5 and r.s.batch_in_revision,
            "explicit retry in active pass with actual version")


def o_r3_repeated_skip_summary():
    r = OR("O_R3_REPEATED_SKIP_SUMMARY")
    r.active()
    r.to_revision_active(("b1", "b2", "b3"))
    r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
    r.trans(http_event(r.s, "BATCH", status=200, body="batch", op="REVIEW"))
    r.trans(queue_event(r.s, "REV_COUNTER", items=("b1", "b2", "b3")))
    r.trans(local_event("SKIP_BATCH"))
    r.trans(local_event("SKIP_BATCH"))
    r.trans(local_event("RETURN_TO_SKIPPED"))
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.pass_pos == 1 and r.s.pass_revisit_mode,
            "revisit round required fresh reconcile")
    r.trans(local_event("RECONCILE_EXPLICIT"))
    r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                       batch_version=4))
    res = r.trans(local_event("SKIP_BATCH"))
    r.check(r.s.revision == "R_summary"
            and not r.s.pass_revisit_mode
            and r.s.pass_pos == len(r.s.pass_items)
            and set(r.s.pass_skipped) == {"b2", "b3"}
            and r.s.pass_checked_items == ("b1",)
            and not any(e.startswith("POST_") for e in res.effects),
            "repeated skip finishes revisit traversal in summary (no cycle)")
    r.trans(local_event("RETURN_TO_SKIPPED"))
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.pass_revisit_mode,
            "new revisit round only by explicit action")


def o_r3_external_year_refresh():
    r = OR("O_R3_EXTERNAL_YEAR_REFRESH")
    r.active()
    r.to_revision_active(("b1", "b2"))
    r.trans(local_event("REQUEST_LIST", filter_tag="unreviewed"))
    old_list = get_req(r.s, "LIST").cap
    r.trans(local_event("REFRESH_REVISION_COUNTER"))
    old_cnt = get_req(r.s, "REV_COUNTER").cap
    snap = (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
            r.s.pass_checked_items, r.s.pass_year, r.s.pass_id)
    res = r.trans(local_event("EXTERNAL_CHANGE_DETECTED",
                              affects_current=False, batch_id="b3"))
    new_list = get_req(r.s, "LIST").cap
    new_cnt = get_req(r.s, "REV_COUNTER").cap
    r.check("GET_COUNTER" in res.effects and "GET_LIST" in res.effects
            and new_list.request_id != old_list.request_id
            and new_cnt.request_id != old_cnt.request_id
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                 r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap,
            "external change refreshes counter+list with new ids; snapshot intact")
    before = r.s
    r.do(queue_event(r.s, "REV_COUNTER", capture=old_cnt, items=("b1", "b2")))
    r.do(http_event(r.s, "LIST", capture=old_list, status=200, body="list"))
    r.check(r.s == before, "old refresh responses ignored")
    r.trans(queue_event(r.s, "REV_COUNTER", items=("b1", "b2", "b3")))
    r.trans(http_event(r.s, "LIST", status=200, body="list"))
    r.check(r.s.catalog_counter == 3
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                 r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap,
            "new refresh responses applied independently")
    # year change: counter and unreviewed list replaced, boundary preserved
    r = OR("O_R3_YEAR_REFRESH")
    r.active()
    r.to_revision_active(("b1", "b2"))
    r.trans(local_event("REQUEST_LIST", filter_tag="unreviewed"))
    old_list = get_req(r.s, "LIST").cap
    r.trans(local_event("REFRESH_REVISION_COUNTER"))
    old_cnt = get_req(r.s, "REV_COUNTER").cap
    res = r.trans(local_event("YEAR_CHANGED", new_year=2027))
    new_list = get_req(r.s, "LIST").cap
    new_cnt = get_req(r.s, "REV_COUNTER").cap
    r.check("GET_COUNTER" in res.effects and "GET_LIST" in res.effects
            and new_list.request_id != old_list.request_id
            and new_cnt.request_id != old_cnt.request_id
            and new_list.year == 2027 and new_cnt.year == 2027
            and new_list.filter_tag == "unreviewed"
            and r.s.pass_year == 2026,
            "year change refreshes counter+unreviewed list; pass year preserved")
    before = r.s
    r.do(queue_event(r.s, "REV_COUNTER", capture=old_cnt, items=("b1", "b2")))
    r.do(http_event(r.s, "LIST", capture=old_list, status=200, body="list"))
    r.check(r.s == before, "old-year responses ignored")


def o_r3_versions_and_r16_delete():
    r = OR("O_R3_VERSIONS_AND_R16_DELETE")
    r.active()
    for bad in (0, 2147483648):
        before = r.s
        r.do(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                         batch_id="b1", expected=bad))
        r.check(r.s == before and get_req(r.s, "BATCH") is None,
                "invalid expected_version rejected")
    r.trans(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                        batch_id="b1", expected=2147483647))
    r.check(r.s.batch_expected == 2147483647,
            "max expected_version accepted")

    r = OR("O_R3_CARD_UPPER_VERSION")
    r.active()
    r.to_revision_active(("b1",))
    r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
    r.trans(transport_event(r.s, "BATCH"))
    r.trans(local_event("RECONCILE_EXPLICIT"))
    r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                       batch_version=2147483648))
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.recon.phase == "required"
            and r.s.recon.actual_version == 0,
            "out-of-range card version is not confirmed success")

    r = OR("O_R3_R16_EXPLICIT_DELETE")
    r.active()
    r.to_revision_active(("b1", "b2"))
    r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
    r.trans(transport_event(r.s, "BATCH"))
    r.trans(local_event("RECONCILE_EXPLICIT"))
    r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                       batch_version=5))
    res = r.trans(local_event("RETRY_BATCH_AFTER_RECONCILE", op="DELETE"))
    req = get_req(r.s, "BATCH")
    r.check(r.s.batch_op == "DELETE" and r.s.batch_expected == 5
            and req is not None and req.cap.op == "DELETE"
            and "POST_DELETE" in res.effects
            and "POST_REVIEW" not in res.effects,
            "R16 separate DELETE sends DELETE with actual version, not REVIEW")
    r.trans(http_event(r.s, "BATCH", status=204, body="empty", op="DELETE"))
    r.check(r.s.revision == "R_active" and r.s.revision_unavailable
            and r.s.pass_checked_items == (),
            "DELETE no credit/no silent advance")


def o_r3_e1_e3_captured_route():
    r = OR("O_R3_E1_E3_CAPTURED_ROUTE")
    r.active()
    r.to_revision_active(("b1",))
    r.submit("DELETE", in_revision=True, batch_id="b1", expected=1)
    cap = get_req(r.s, "BATCH").cap
    r.trans(Event(kind="HTTP", req_kind="BATCH", capture=cap, status=200,
                  body="batch", op="REVIEW", echo="match"))
    r.check(r.s.batch == "M_uncertain"
            and r.s.revision == "R_reconcile_required",
            "captured DELETE route rejects 200 batch (spoofed op ignored)")

    r = OR("O_R3_E1_E3_CAPTURED_ROUTE_REVIEW")
    r.active()
    r.to_revision_active(("b1",))
    r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
    cap = get_req(r.s, "BATCH").cap
    r.trans(Event(kind="HTTP", req_kind="BATCH", capture=cap, status=204,
                  body="empty", op="DELETE", echo="match"))
    r.check(r.s.batch == "M_uncertain"
            and r.s.pass_checked_items == ()
            and not r.s.revision_unavailable,
            "captured REVIEW route rejects 204 empty (spoofed op ignored)")


def o_r3_bootstrap_order():
    r = OR("O_R3_BOOTSTRAP_ORDER")
    r.check(bootstrap_precheck(flags_enabled=False, query_present=True,
                               cookie_valid=False) == "404_plain",
            "flags fail-closed first")
    r.check(bootstrap_precheck(flags_enabled=True, query_present=True,
                               cookie_valid=False) == "invalid_query",
            "query before cookie")
    r.check(bootstrap_precheck(flags_enabled=True, query_present=False,
                               cookie_valid=False) == "not_authenticated",
            "cookie auth after query")
    r.check(bootstrap_precheck(flags_enabled=True, query_present=False,
                               cookie_valid=True) == "ok", "valid path")
    r.trans(local_event("INIT_DOCUMENT"))
    r.trans(http_event(r.s, "BOOTSTRAP", status=400, detail="invalid_query",
                       body="envelope"))
    r.check(r.s.session == "session_revalidating"
            and r.s.binding == "NONE", "invalid query is unconfirmed, not signed_out")
    r.trans(local_event("EXPLICIT_RETRY_BOOTSTRAP"))
    r.trans(bootstrap_event(r.s, "B1", status=401,
                            detail="not_authenticated", body="envelope"))
    r.check(r.s.session == "signed_out", "valid 401 confirms signed_out")


def o_s11_deep_trace():
    r = OR("O_S11_DEEP_TRACE")
    r.trans(local_event("INIT_DOCUMENT"))
    r.trans(bootstrap_event(r.s, "B1"))
    r.trans(local_event("OPEN_CREATE_FORM"))
    r.trans(local_event("FIELD_CHANGED"))
    r.trans(local_event("SUBMIT_CREATE", action="done"))
    key = r.s.create_key
    op_id = r.s.create_op_id
    draft_id = r.s.draft_id
    draft_rev = r.s.draft_content_rev
    rec = r.s.recovery
    r.trans(transport_event(r.s, "CREATE"))
    r.trans(local_event("LOOKUP_CREATE"))
    r.trans(http_event(r.s, "LOOKUP", status=200, lookup_status="not_found"))
    r.check(r.s.creation == "C_lookup_not_found_ready"
            and r.s.create_retry_right, "T19 right granted at step 8")
    r.trans(local_event("LOGOUT_START"))
    r.check(r.s.session == "session_logging_out"
            and r.s.creation == "C_revalidating_pending"
            and r.s.draft == "draft_suspended"
            and not r.s.create_retry_right
            and [x.kind for x in r.s.reqs] == ["LOGOUT"],
            "step 9 quarantine; T19 annulled")
    cap_logout = get_req(r.s, "LOGOUT").cap
    res = r.trans(http_event(r.s, "LOGOUT", status=400,
                             detail="invalid_request"))
    r.check(len(r.history) == 10, "exactly 10-step deep trace")
    r.check(r.s.session == "session_active"
            and r.s.creation == "C_uncertain_unchecked"
            and not r.s.create_retry_right
            and r.s.create_key == key and r.s.create_op_id == op_id
            and r.s.draft == "draft_open_modified"
            and r.s.draft_id == draft_id
            and r.s.draft_content_rev == draft_rev
            and r.s.recovery == rec and r.s.reqs == ()
            and not any(e.startswith("POST_") or e == "GET_LOOKUP"
                        for e in res.effects),
            "step 10 S11 restores context, T19 annulled, no auto operations")
    before = r.s
    r.do(http_event(r.s, "LOGOUT", capture=cap_logout, status=200,
                    body="logout"))
    r.check(r.s == before, "old logout capture redelivery ignored")


def o_r31_r24_preserve_deferred_patch():
    r = OR("O_R31_R24_PRESERVE_PATCH")
    r.active()
    r.trans(local_event("REFRESH_REVISION_COUNTER"))
    r.trans(queue_event(r.s, "REV_COUNTER", items=("b1", "b2")))
    r.trans(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                        batch_id="b1", expected=1,
                        payload="oracle-patch-payload-24"))
    op_id = r.s.batch_op_id
    payload = r.s.batch_payload
    operation0 = r.s.batch_operation
    r.check(operation0 is not None and operation0.op == "PATCH"
            and operation0.batch_id == "b1" and operation0.op_id == op_id
            and operation0.payload == payload,
            "R24 original OperationContext formed")
    r.trans(transport_event(r.s, "BATCH"))
    r.trans(local_event("DISCARD_BATCH_CONTEXT"))
    r.trans(local_event("REVISION_START"))
    r.trans(queue_event(r.s, "REV_START", items=("b1", "b2")))
    r.trans(local_event("EXTERNAL_CHANGE_DETECTED",
                        affects_current=True, batch_id="b1"))
    ctx = r.s.recon
    r.check(r.s.revision == "R_reconcile_required"
            and ctx is not None and ctx.op == "PATCH"
            and ctx.op_id == op_id and ctx.payload == payload
            and ctx.operation == operation0
            and ctx.phase == "required" and get_req(r.s, "RECONCILE") is None,
            "R24 preserves deferred PATCH identity/type/payload; no auto GET")
    r.trans(local_event("RECONCILE_EXPLICIT", batch_id="b1"))
    req = get_req(r.s, "RECONCILE")
    r.check(req is not None and req.cap.op == "PATCH"
            and req.cap.op_id == op_id and req.cap.payload == payload
            and req.cap.operation == operation0,
            "fresh reconcile keeps PATCH identity/payload")
    r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                       batch_version=9))
    r.check(r.s.revision == "R_reconcile_ready"
            and r.s.recon.actual_version == 9
            and r.s.recon.op == "PATCH"
            and get_req(r.s, "BATCH") is None,
            "fresh version ready; no automatic retry")
    res = r.trans(local_event("RETRY_BATCH_AFTER_RECONCILE"))
    req_b = get_req(r.s, "BATCH")
    r.check(r.s.batch_op == "PATCH" and r.s.batch_expected == 9
            and r.s.batch_payload == payload and r.s.batch_op_id == op_id
            and r.s.batch_operation == operation0
            and req_b is not None and req_b.cap.op == "PATCH"
            and req_b.cap.expected == 9 and req_b.cap.payload == payload
            and req_b.cap.operation == operation0
            and "POST_PATCH" in res.effects
            and "POST_REVIEW" not in res.effects,
            "explicit retry sends PATCH with actual version and preserved identity")


def o_r31_r25_preserve_deferred_patch():
    r = OR("O_R31_R25_PRESERVE_PATCH")
    r.active()
    r.to_revision_active(("b1", "b2"))
    r.trans(local_event("SUBMIT_BATCH", op="PATCH", in_revision=True,
                        batch_id="b1", expected=1,
                        payload="oracle-patch-payload-25"))
    op_id = r.s.batch_op_id
    payload = r.s.batch_payload
    operation0 = r.s.batch_operation
    r.check(operation0 is not None and operation0.op == "PATCH"
            and operation0.batch_id == "b1" and operation0.op_id == op_id
            and operation0.payload == payload,
            "R25 original OperationContext formed")
    r.trans(transport_event(r.s, "BATCH"))
    r.trans(local_event("SKIP_BATCH"))
    r.trans(local_event("SKIP_BATCH"))
    r.check(r.s.revision == "R_summary", "summary precondition")
    pass_id = r.s.pass_id
    r.trans(local_event("RETURN_TO_SKIPPED"))
    ctx = r.s.recon
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.pass_id == pass_id
            and ctx is not None and ctx.op == "PATCH"
            and ctx.op_id == op_id and ctx.payload == payload
            and ctx.operation == operation0
            and ctx.trigger == "return_to_skipped"
            and get_req(r.s, "RECONCILE") is None,
            "R25 preserves deferred PATCH identity/type/payload; no auto GET")
    r.trans(local_event("RECONCILE_EXPLICIT"))
    req = get_req(r.s, "RECONCILE")
    r.check(req is not None and req.cap.op == "PATCH"
            and req.cap.op_id == op_id and req.cap.payload == payload
            and req.cap.operation == operation0,
            "fresh reconcile keeps PATCH identity/payload")
    r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                       batch_version=7))
    r.check(r.s.revision == "R_reconcile_ready"
            and r.s.recon.actual_version == 7
            and get_req(r.s, "BATCH") is None,
            "fresh version ready; no automatic retry")
    res = r.trans(local_event("RETRY_BATCH_AFTER_RECONCILE"))
    req_b = get_req(r.s, "BATCH")
    r.check(r.s.batch_op == "PATCH" and r.s.batch_expected == 7
            and r.s.batch_payload == payload and r.s.batch_op_id == op_id
            and r.s.batch_operation == operation0
            and req_b is not None and req_b.cap.op == "PATCH"
            and req_b.cap.expected == 7 and req_b.cap.payload == payload
            and req_b.cap.operation == operation0
            and "POST_PATCH" in res.effects
            and "POST_REVIEW" not in res.effects,
            "explicit retry sends PATCH with actual version and preserved identity")


def o_r31_direct_resume_preserve():
    r = OR("O_R31_DIRECT_RESUME_PRESERVE")
    r.active()
    r.trans(local_event("REFRESH_REVISION_COUNTER"))
    r.trans(queue_event(r.s, "REV_COUNTER", items=("b1", "b2")))
    r.trans(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                        batch_id="b1", expected=1,
                        payload="oracle-direct-payload"))
    op_id = r.s.batch_op_id
    payload = r.s.batch_payload
    operation0 = r.s.batch_operation
    r.check(operation0 is not None and operation0.op == "PATCH"
            and operation0.op_id == op_id and operation0.payload == payload,
            "direct resume original OperationContext formed")
    r.trans(transport_event(r.s, "BATCH"))
    r.trans(local_event("DISCARD_BATCH_CONTEXT"))
    r.trans(local_event("REVISION_START"))
    r.trans(queue_event(r.s, "REV_START", items=("b1", "b2")))
    r.trans(local_event("RECONCILE_EXPLICIT", batch_id="b1"))
    ctx = r.s.recon
    r.check(ctx is not None and ctx.op == "PATCH" and ctx.op_id == op_id
            and ctx.payload == payload and ctx.operation == operation0
            and get_req(r.s, "RECONCILE").cap.op == "PATCH"
            and get_req(r.s, "RECONCILE").cap.payload == payload
            and get_req(r.s, "RECONCILE").cap.operation == operation0,
            "direct resume preserves identity/type/payload/OperationContext")
    r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                       batch_version=6))
    res = r.trans(local_event("RETRY_BATCH_AFTER_RECONCILE"))
    r.check(r.s.batch_op == "PATCH" and r.s.batch_expected == 6
            and r.s.batch_payload == payload and r.s.batch_op_id == op_id
            and r.s.batch_operation == operation0
            and get_req(r.s, "BATCH").cap.operation == operation0
            and "POST_PATCH" in res.effects,
            "explicit retry uses actual version and preserves identity/payload")


def o_r31_year_quarantine_obligations():
    def prepare(r):
        r.active()
        r.to_revision_active(("b1", "b2"))
        r.trans(local_event("REQUEST_LIST", filter_tag="unreviewed"))
        old_list = get_req(r.s, "LIST").cap
        r.trans(local_event("REFRESH_REVISION_COUNTER"))
        old_cnt = get_req(r.s, "REV_COUNTER").cap
        return old_list, old_cnt

    # revalidation S03
    r = OR("O_R31_YEAR_QUARANTINE_S03")
    old_list, old_cnt = prepare(r)
    snap = (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
            r.s.pass_checked_items, r.s.pass_year, r.s.pass_id)
    r.trans(local_event("PAGESHOW_PERSISTED"))
    res = r.trans(local_event("YEAR_CHANGED", new_year=2027))
    r.check(r.s.session == "session_revalidating"
            and [x.kind for x in r.s.reqs] == ["BOOTSTRAP"]
            and r.s.counter_refresh_pending and r.s.list_refresh_pending
            and "GET_COUNTER" not in res.effects
            and "GET_LIST" not in res.effects
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                 r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap,
            "year in revalidation: pending obligations, no requests, pass year intact")
    before = r.s
    r.do(queue_event(r.s, "REV_COUNTER", capture=old_cnt, items=("b1", "b2")))
    r.do(http_event(r.s, "LIST", capture=old_list, status=200, body="list"))
    r.check(r.s == before, "old responses ignored in quarantine")
    res03 = r.trans(bootstrap_event(r.s, "B1"))
    r.check(r.s.session == "session_active"
            and "GET_COUNTER" in res03.effects and "GET_LIST" in res03.effects
            and get_req(r.s, "REV_COUNTER") is not None
            and get_req(r.s, "REV_COUNTER").cap.year == 2027
            and get_req(r.s, "REV_COUNTER").cap.request_id != old_cnt.request_id
            and get_req(r.s, "LIST") is not None
            and get_req(r.s, "LIST").cap.year == 2027
            and get_req(r.s, "LIST").cap.filter_tag == "unreviewed"
            and get_req(r.s, "LIST").cap.request_id != old_list.request_id
            and not r.s.counter_refresh_pending
            and not r.s.list_refresh_pending
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                 r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap,
            "S03 issues fresh counter + current-filter list; snapshot untouched")
    before = r.s
    r.do(queue_event(r.s, "REV_COUNTER", capture=old_cnt, items=("b1", "b2")))
    r.do(http_event(r.s, "LIST", capture=old_list, status=200, body="list"))
    r.check(r.s == before, "old responses ignored after restore")
    r.trans(queue_event(r.s, "REV_COUNTER", items=("b1", "b2", "b3")))
    r.trans(http_event(r.s, "LIST", status=200, body="list"))
    r.check(r.s.catalog_counter == 3
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                 r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap,
            "new responses applied only to counter/list")

    # logout S11
    r = OR("O_R31_YEAR_QUARANTINE_S11")
    old_list, old_cnt = prepare(r)
    snap = (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
            r.s.pass_checked_items, r.s.pass_year, r.s.pass_id)
    r.trans(local_event("LOGOUT_START"))
    res = r.trans(local_event("YEAR_CHANGED", new_year=2027))
    r.check(r.s.session == "session_logging_out"
            and [x.kind for x in r.s.reqs] == ["LOGOUT"]
            and r.s.counter_refresh_pending and r.s.list_refresh_pending
            and "GET_COUNTER" not in res.effects
            and "GET_LIST" not in res.effects
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                 r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap,
            "year in logout quarantine: pending obligations, no requests")
    before = r.s
    r.do(queue_event(r.s, "REV_COUNTER", capture=old_cnt, items=("b1", "b2")))
    r.do(http_event(r.s, "LIST", capture=old_list, status=200, body="list"))
    r.check(r.s == before, "old responses ignored in logout quarantine")
    res11 = r.trans(http_event(r.s, "LOGOUT", status=400,
                               detail="invalid_request"))
    r.check(r.s.session == "session_active"
            and "GET_COUNTER" in res11.effects and "GET_LIST" in res11.effects
            and get_req(r.s, "REV_COUNTER") is not None
            and get_req(r.s, "REV_COUNTER").cap.year == 2027
            and get_req(r.s, "LIST") is not None
            and get_req(r.s, "LIST").cap.year == 2027
            and get_req(r.s, "LIST").cap.filter_tag == "unreviewed"
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                 r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap,
            "S11 issues fresh counter + list; snapshot/year untouched")

    # S04 new binding clears obligations, no requests
    r = OR("O_R31_YEAR_QUARANTINE_S04")
    prepare(r)
    r.trans(local_event("PAGESHOW_PERSISTED"))
    r.trans(local_event("YEAR_CHANGED", new_year=2027))
    res04 = r.trans(bootstrap_event(r.s, "B2"))
    r.check(r.s.session == "session_active" and r.s.binding == "B2"
            and not r.s.counter_refresh_pending
            and not r.s.list_refresh_pending
            and get_req(r.s, "REV_COUNTER") is None
            and get_req(r.s, "LIST") is None
            and "GET_COUNTER" not in res04.effects
            and "GET_LIST" not in res04.effects,
            "S04 new binding clears obligations without old-binding requests")


def o_r31_invalid_card_classification():
    r = OR("O_R31_INVALID_CARD_CLASSIFICATION")
    for version in (0, 2147483648):
        r.check(classify_http(ROUTE_CARD, ResponseView(
                    status=200, body="batch", batch_version=version))
                == UNREADABLE_OR_INFRASTRUCTURE,
                f"classifier: version {version} -> UNREADABLE")
    r.check(classify_http(ROUTE_CARD, ResponseView(
                status=200, body="batch", batch_version=2147483647))
            == CONFIRMED_SUCCESS,
            "classifier: 2147483647 -> CONFIRMED_SUCCESS")
    for version in (0, 2147483648):
        r = OR(f"O_R31_INVALID_CARD_{version}")
        r.active()
        r.to_revision_active(("b1",))
        r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
        r.trans(transport_event(r.s, "BATCH"))
        r.trans(local_event("RECONCILE_EXPLICIT"))
        res = r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                                 batch_version=version))
        r.check(res.classification == UNREADABLE_OR_INFRASTRUCTURE
                and r.s.revision == "R_reconcile_required"
                and r.s.batch == "M_uncertain"
                and r.s.recon.phase == "required"
                and r.s.recon.actual_version == 0
                and get_req(r.s, "BATCH") is None,
                f"invalid card version {version}: UNREADABLE, no write/ready")
        r.do(local_event("RETRY_BATCH_AFTER_RECONCILE"))
        r.check(get_req(r.s, "BATCH") is None, "no retry allowed")
    r = OR("O_R31_VALID_MAX_CARD")
    r.active()
    r.to_revision_active(("b1",))
    r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
    r.trans(transport_event(r.s, "BATCH"))
    r.trans(local_event("RECONCILE_EXPLICIT"))
    res = r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                             batch_version=2147483647))
    r.check(res.classification == CONFIRMED_SUCCESS
            and r.s.revision == "R_reconcile_ready"
            and r.s.recon.actual_version == 2147483647,
            "2147483647 is valid confirmed success")


def o_r32_next_pass_context_lifecycle():
    r = OR("O_R32_NEXT_PASS_CONTEXT_LIFECYCLE")
    r.active()
    r.to_revision_active(("b1", "b2", "b3"))
    # skip first item b1
    r.trans(local_event("SKIP_BATCH"))
    r.check(r.s.pass_pos == 1 and r.s.pass_skipped == ("b1",),
            "first item skipped")
    # review second item b2 -> counter refresh -> advance to b3
    r.submit("REVIEW", in_revision=True, batch_id="b2", expected=1)
    r.trans(http_event(r.s, "BATCH", status=200, body="batch", op="REVIEW"))
    r.trans(queue_event(r.s, "REV_COUNTER", items=("b1", "b2", "b3")))
    r.check(r.s.pass_pos == 2 and r.s.pass_checked_items == ("b2",),
            "second item reviewed, current b3")
    # defer a PATCH on subsequent item b3
    r.trans(local_event("SUBMIT_BATCH", op="PATCH", in_revision=True,
                        batch_id="b3", expected=1,
                        payload="oracle-r32-pass-payload"))
    operation0 = r.s.batch_operation
    op_id = r.s.batch_op_id
    payload = r.s.batch_payload
    r.check(operation0 is not None and operation0.op_id == op_id
            and operation0.batch_id == "b3" and operation0.op == "PATCH"
            and operation0.payload == payload and operation0.draft_id == 0
            and operation0.draft_rev == 0,
            "OperationContext formed for subsequent item b3")
    r.trans(transport_event(r.s, "BATCH"))
    r.trans(local_event("SKIP_BATCH"))
    r.check(r.s.revision == "R_summary"
            and set(r.s.pass_skipped) == {"b1", "b3"}, "summary b1,b3")
    d3 = _deferred(r.s, "b3")[0]
    r.check(d3.operation == operation0, "deferred b3 keeps OperationContext")
    # return to skipped b1 (snapshot first) has no operation
    r.trans(local_event("RETURN_TO_SKIPPED"))
    r.check(r.s.recon.batch_id == "b1" and r.s.recon.op == "REVIEW"
            and r.s.recon.operation is None,
            "return to b1 starts fresh without old operation")
    r.trans(local_event("RECONCILE_EXPLICIT"))
    r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                       batch_version=2))
    r.trans(local_event("RETRY_BATCH_AFTER_RECONCILE"))
    r.check(r.s.batch_operation is not None
            and r.s.batch_operation.op == "REVIEW"
            and r.s.batch_operation.op_id == r.s.batch_op_id
            and r.s.batch_operation.op_id != op_id
            and r.s.batch_operation != operation0,
            "explicit review b1 forms its own new OperationContext")
    # review b1 succeeds -> _next_pass_state moves to deferred b3 preserving op
    r.trans(http_event(r.s, "BATCH", status=200, body="batch", op="REVIEW"))
    ctx = r.s.recon
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.pass_pos == 2 and r.s.pass_revisit_mode
            and ctx is not None and ctx.batch_id == "b3"
            and ctx.op == "PATCH" and ctx.op_id == op_id
            and ctx.payload == payload and ctx.operation == operation0
            and get_req(r.s, "RECONCILE") is None,
            "_next_pass_state preserves deferred PATCH OperationContext")
    r.trans(local_event("RECONCILE_EXPLICIT"))
    req = get_req(r.s, "RECONCILE")
    r.check(req is not None and req.cap.operation == operation0
            and req.cap.op == "PATCH" and req.cap.op_id == op_id
            and req.cap.payload == payload,
            "reconcile capture carries same OperationContext")
    r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                       batch_version=7))
    r.trans(local_event("RETRY_BATCH_AFTER_RECONCILE"))
    r.check(r.s.batch_operation == operation0
            and r.s.batch_op == "PATCH" and r.s.batch_expected == 7
            and r.s.batch_draft_id == 0 and r.s.batch_payload == payload
            and get_req(r.s, "BATCH").cap.operation == operation0
            and get_req(r.s, "BATCH").cap.request_id != 0,
            "explicit retry reuses original operation; updates request/version")


def o_r32_new_draft_never_rebound():
    r = OR("O_R32_NEW_DRAFT_NEVER_REBOUND")
    r.active()
    r.trans(local_event("OPEN_EDIT_FORM", batch_id="b1"))
    r.trans(local_event("FIELD_CHANGED"))
    draft_a = r.s.draft_id
    rev_a = r.s.draft_content_rev
    r.trans(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                        batch_id="b1", expected=1,
                        payload="oracle-r32-draft-payload"))
    operation0 = r.s.batch_operation
    r.check(operation0 is not None and operation0.draft_id == draft_a
            and operation0.draft_rev == rev_a
            and operation0.binding == "B1" and operation0.op == "PATCH"
            and operation0.batch_id == "b1",
            "OperationContext captures original draft ownership")
    r.trans(transport_event(r.s, "BATCH"))
    r.trans(local_event("DISCARD_BATCH_CONTEXT"))
    r.trans(local_event("CLOSE_DRAFT"))
    r.trans(local_event("CONFIRM_CLOSE_DRAFT"))
    r.trans(local_event("OPEN_EDIT_FORM", batch_id="b1"))
    r.trans(local_event("FIELD_CHANGED"))
    draft_b = r.s.draft_id
    rev_b = r.s.draft_content_rev
    r.check(draft_b != draft_a and rev_b >= 1, "new draft B precondition")
    r.trans(local_event("RECONCILE_EXPLICIT", batch_id="b1"))
    ctx = r.s.recon
    r.check(ctx is not None and ctx.operation == operation0
            and ctx.operation.draft_id == draft_a
            and ctx.operation.draft_rev == rev_a,
            "resumed context still bound to original draft A")
    r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                       batch_version=4))
    r.trans(local_event("RETRY_BATCH_AFTER_RECONCILE"))
    req_b = get_req(r.s, "BATCH")
    r.check(r.s.batch_operation == operation0
            and r.s.batch_draft_id == draft_a
            and r.s.batch_draft_content_rev == rev_a
            and r.s.batch_draft_id != draft_b
            and req_b is not None and req_b.cap.draft_id == draft_a
            and req_b.cap.operation == operation0
            and r.s.draft_id == draft_b and r.s.draft_content_rev == rev_b,
            "retry keeps original draft A; never rebinds old operation to B")
    res = r.trans(http_event(r.s, "BATCH", status=200, body="batch",
                             op="PATCH"))
    r.check("D16" not in res.rules
            and r.s.draft == "draft_open_modified"
            and r.s.draft_id == draft_b
            and r.s.draft_content_rev == rev_b
            and r.s.batch == "M_idle" and r.s.batch_operation is None,
            "late result for draft A preserves new draft B")


def o_r32_strict_version_types():
    r = OR("O_R32_STRICT_VERSION_TYPES")
    for version in (True, False, 1.0, 1.5, "1", None, 0, -1, 2147483648):
        r.check(classify_http(ROUTE_CARD, ResponseView(
                    status=200, body="batch", batch_version=version))
                == UNREADABLE_OR_INFRASTRUCTURE,
                f"card invalid type/value {version!r} -> UNREADABLE")
    for version in (1, 2, 2147483647):
        r.check(classify_http(ROUTE_CARD, ResponseView(
                    status=200, body="batch", batch_version=version))
                == CONFIRMED_SUCCESS,
                f"card valid version {version} -> CONFIRMED_SUCCESS")
    for bad in (True, False, 1.0, 1.5, "1", None, 0, -1, 2147483648):
        r = OR(f"O_R32_EXPECTED_INVALID_{bad!r}")
        r.active()
        before = r.s
        res = r.do(local_event("SUBMIT_BATCH", op="PATCH",
                               in_revision=False, batch_id="b1",
                               expected=bad))
        r.check(res.disposition == M.REJECT and r.s == before
                and get_req(r.s, "BATCH") is None,
                f"expected_version {bad!r} rejected without request")
    for good in (1, 2147483647):
        r = OR(f"O_R32_EXPECTED_VALID_{good}")
        r.active()
        res = r.trans(local_event("SUBMIT_BATCH", op="PATCH",
                                  in_revision=False, batch_id="b1",
                                  expected=good))
        r.check("M01" in res.rules and r.s.batch_expected == good,
                f"expected_version {good} accepted")
    for version in (True, False, 1.0, 1.5, "1", None, 0, -1, 2147483648):
        r = OR(f"O_R32_CARD_INVALID_{version!r}")
        r.active()
        r.to_revision_active(("b1",))
        r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
        r.trans(transport_event(r.s, "BATCH"))
        r.trans(local_event("RECONCILE_EXPLICIT"))
        res = r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                                 batch_version=version))
        r.check(res.classification == UNREADABLE_OR_INFRASTRUCTURE
                and r.s.revision == "R_reconcile_required"
                and r.s.batch == "M_uncertain"
                and r.s.recon is not None and r.s.recon.phase == "required"
                and get_req(r.s, "BATCH") is None,
                f"invalid card {version!r}: UNREADABLE, never ready/retry")
        r.do(local_event("RETRY_BATCH_AFTER_RECONCILE"))
        r.check(get_req(r.s, "BATCH") is None, "no retry on invalid card")
    r = OR("O_R32_CARD_VALID_MAX")
    r.active()
    r.to_revision_active(("b1",))
    r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
    r.trans(transport_event(r.s, "BATCH"))
    r.trans(local_event("RECONCILE_EXPLICIT"))
    res = r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                             batch_version=2147483647))
    r.check(res.classification == CONFIRMED_SUCCESS
            and r.s.revision == "R_reconcile_ready"
            and r.s.recon.actual_version == 2147483647,
            "2147483647 valid confirmed success")


def o_r33_r07_capture_ownership():
    r = OR("O_R33_R07_CAPTURE_OWNERSHIP")
    r.active()
    r.trans(local_event("OPEN_EDIT_FORM", batch_id="b1"))
    r.trans(local_event("FIELD_CHANGED"))
    draft_a = r.s.draft_id
    rev_a = r.s.draft_content_rev
    r.trans(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                        batch_id="b1", expected=1,
                        payload="oracle-r33-capture-payload"))
    op0 = r.s.batch_operation
    cap0 = get_req(r.s, "BATCH").cap
    r.check(op0 is not None and draft_a != 0
            and op0.draft_id == draft_a and op0.draft_rev == rev_a
            and cap0.operation == op0
            and cap0.draft_id == op0.draft_id == draft_a
            and cap0.draft_content_rev == op0.draft_rev == rev_a,
            "BATCH capture draft ownership derived from OperationContext")
    for kind in ("BATCH", "RECONCILE"):
        rejected = False
        try:
            M._alloc_req(
                r.s, kind, op_id=op0.op_id, op=op0.op,
                batch_id=op0.batch_id, expected=5, payload=op0.payload,
                operation=op0, draft_id=999, draft_content_rev=999)
        except ValueError:
            rejected = True
        r.check(rejected, f"{kind} explicit duplicate draft fields rejected")
    r.trans(transport_event(r.s, "BATCH"))
    r.trans(local_event("DISCARD_BATCH_CONTEXT"))
    r.trans(local_event("CLOSE_DRAFT"))
    r.trans(local_event("CONFIRM_CLOSE_DRAFT"))
    r.trans(local_event("OPEN_EDIT_FORM", batch_id="b1"))
    r.trans(local_event("FIELD_CHANGED"))
    draft_b = r.s.draft_id
    r.check(draft_b != draft_a, "new draft B precondition")
    r.trans(local_event("RECONCILE_EXPLICIT", batch_id="b1"))
    rec_cap = get_req(r.s, "RECONCILE").cap
    r.check(r.s.recon.operation == op0 and rec_cap.operation == op0
            and rec_cap.draft_id == draft_a
            and rec_cap.draft_content_rev == rev_a
            and rec_cap.draft_id != draft_b,
            "RECONCILE capture binds original draft A, not new draft B")
    r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                       batch_version=4))
    r.trans(local_event("RETRY_BATCH_AFTER_RECONCILE"))
    cap_b = get_req(r.s, "BATCH").cap
    r.check(r.s.batch_operation == op0 and cap_b.operation == op0
            and cap_b.draft_id == draft_a
            and cap_b.draft_content_rev == rev_a
            and cap_b.draft_id != draft_b,
            "retry BATCH capture keeps original draft A ownership")
    # Conflict-triggered RECONCILE capture (R07) derives from operation too.
    r = OR("O_R33_R07_CONFLICT_CAPTURE")
    r.active()
    r.to_revision_active(("b1",))
    r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
    opc = r.s.batch_operation
    r.trans(http_event(r.s, "BATCH", status=409,
                       detail="garden_seed_batch_conflict", op="REVIEW"))
    rec = get_req(r.s, "RECONCILE").cap
    r.check(r.s.recon.operation == opc and rec.operation == opc
            and rec.draft_id == opc.draft_id == 0
            and rec.draft_content_rev == opc.draft_rev == 0,
            "conflict RECONCILE capture derived from OperationContext")


def o_r33_response_version_validation():
    invalid = (True, False, 1.0, 1.5, "1", None, 0, -1, 2147483648)
    for ver in invalid:
        for route, view in (
            (ROUTE_REQUESTS, ResponseView(
                status=200, body="lookup", lookup_status="found",
                batch_version=ver)),
            (ROUTE_QUEUE, ResponseView(
                status=200, body="revision_queue", items=("b1",),
                versions=(("b1", ver),))),
            (ROUTE_LIST, ResponseView(
                status=200, body="list", items=("b1",),
                versions=(("b1", ver),))),
        ):
            r = OR(f"O_R33_CLASS_INVALID_{route}_{ver!r}")
            r.check(classify_http(route, view) ==
                    UNREADABLE_OR_INFRASTRUCTURE,
                    f"{route} invalid version {ver!r} unreadable")
    for ver in (1, 2147483647):
        r = OR(f"O_R33_CLASS_VALID_{ver}")
        r.check(classify_http(ROUTE_REQUESTS, ResponseView(
                    status=200, body="lookup", lookup_status="found",
                    batch_version=ver)) == CONFIRMED_SUCCESS,
                "valid lookup found nested version accepted")
        r.check(classify_http(ROUTE_QUEUE, ResponseView(
                    status=200, body="revision_queue", items=("b1",),
                    versions=(("b1", ver),))) == CONFIRMED_SUCCESS,
                "valid queue item version accepted")
    # Invalid LOOKUP found preserves intent, draft and own recovery.
    for ver in invalid:
        r = OR(f"O_R33_LOOKUP_INVALID_{ver!r}")
        r.active()
        r.trans(local_event("OPEN_CREATE_FORM"))
        r.trans(local_event("FIELD_CHANGED"))
        r.trans(local_event("SUBMIT_CREATE"))
        r.trans(transport_event(r.s, "CREATE"))
        rec0 = r.s.recovery
        draft0 = (r.s.draft, r.s.draft_id, r.s.draft_content_rev)
        r.check(rec0 is not None and draft0[0] != "draft_none",
                "recovery/draft precondition")
        r.trans(local_event("LOOKUP_CREATE"))
        res = r.trans(http_event(r.s, "LOOKUP", status=200, body="lookup",
                                 lookup_status="found",
                                 batch_version=ver))
        r.check(res.classification == UNREADABLE_OR_INFRASTRUCTURE
                and r.s.creation == "C_uncertain_unchecked"
                and r.s.recovery == rec0
                and (r.s.draft, r.s.draft_id, r.s.draft_content_rev) == draft0
                and "CLEAR_OWN_RECOVERY" not in res.effects
                and "SHOW_BATCH" not in res.effects
                and get_req(r.s, "LOOKUP") is None,
                f"invalid LOOKUP found version {ver!r} preserves intent")
    for ver in (1, 2147483647):
        r = OR(f"O_R33_LOOKUP_VALID_{ver}")
        r.active()
        r.trans(local_event("OPEN_CREATE_FORM"))
        r.trans(local_event("FIELD_CHANGED"))
        r.trans(local_event("SUBMIT_CREATE"))
        r.trans(transport_event(r.s, "CREATE"))
        r.trans(local_event("LOOKUP_CREATE"))
        res = r.trans(http_event(r.s, "LOOKUP", status=200, body="lookup",
                                 lookup_status="found",
                                 batch_version=ver))
        r.check(res.classification == CONFIRMED_SUCCESS
                and r.s.creation == "C_resolved_success"
                and r.s.recovery is None and r.s.draft == "draft_none",
                f"valid LOOKUP found version {ver} completes intent")
    # Invalid revision queue item versions never create pass/update counter.
    for ver in invalid:
        r2 = OR(f"O_R33_REV_START_INVALID_{ver!r}")
        r2.active()
        r2.trans(local_event("REFRESH_REVISION_COUNTER"))
        r2.trans(queue_event(r2.s, "REV_COUNTER", items=("b1", "b2")))
        r2.trans(local_event("REVISION_START"))
        before = r2.s
        res = r2.trans(queue_event(
            r2.s, "REV_START", items=("b1", "b2"),
            versions=(("b1", 1), ("b2", ver))))
        r2.check(res.classification == UNREADABLE_OR_INFRASTRUCTURE
                 and r2.s.revision == "R_ready"
                 and r2.s.pass_id == before.pass_id
                 and r2.s.pass_seq == before.pass_seq
                 and r2.s.pass_items == ()
                 and "FIX_SNAPSHOT" not in res.effects
                 and get_req(r2.s, "REV_START") is None,
                 f"invalid REV_START version {ver!r} creates no pass")
        r3 = OR(f"O_R33_REV_COUNTER_INVALID_{ver!r}")
        r3.active()
        r3.trans(local_event("REFRESH_REVISION_COUNTER"))
        res3 = r3.trans(queue_event(
            r3.s, "REV_COUNTER", items=("b1", "b2"),
            versions=(("b1", 1), ("b2", ver))))
        r3.check(res3.classification == UNREADABLE_OR_INFRASTRUCTURE
                 and r3.s.catalog_counter is None
                 and "UPDATE_COUNTER_ONLY" not in res3.effects,
                 f"invalid REV_COUNTER version {ver!r} no update")
    # Malformed queue metadata creates no pass.
    r = OR("O_R33_REV_START_MALFORMED")
    r.active()
    r.trans(local_event("REFRESH_REVISION_COUNTER"))
    r.trans(queue_event(r.s, "REV_COUNTER", items=("b1", "b2")))
    r.trans(local_event("REVISION_START"))
    before = r.s
    res = r.trans(queue_event(r.s, "REV_START", items=("b1", "b2"),
                              versions=(("b1", 1),)))
    r.check(res.classification == UNREADABLE_OR_INFRASTRUCTURE
            and r.s.revision == "R_ready"
            and r.s.pass_id == before.pass_id
            and r.s.pass_items == ()
            and "FIX_SNAPSHOT" not in res.effects,
            "malformed queue versions create no pass")
    # Valid boundary queue creates pass.
    r = OR("O_R33_REV_START_VALID_MAX")
    r.active()
    r.trans(local_event("REFRESH_REVISION_COUNTER"))
    r.trans(queue_event(r.s, "REV_COUNTER", items=("b1", "b2")))
    r.trans(local_event("REVISION_START"))
    res = r.trans(queue_event(
        r.s, "REV_START", items=("b1", "b2"),
        versions=(("b1", 1), ("b2", 2147483647))))
    r.check(res.classification == CONFIRMED_SUCCESS
            and r.s.revision == "R_active"
            and r.s.pass_items == ("b1", "b2")
            and r.s.pass_original_versions == (("b1", 1),
                                               ("b2", 2147483647)),
            "valid max queue version creates pass")
    # List nested card version validation.
    r = OR("O_R33_LIST_INVALID")
    r.active()
    r.trans(local_event("REQUEST_LIST", filter_tag="all"))
    res = r.trans(http_event(r.s, "LIST", status=200, body="list",
                             items=("b1",), versions=(("b1", 0),)))
    r.check(res.classification == UNREADABLE_OR_INFRASTRUCTURE
            and "APPLY_LIST" not in res.effects
            and get_req(r.s, "LIST") is None,
            "invalid LIST item version rejected")


def o_r33_retry_repeat_vs_r16_delete():
    def ready(tag):
        r = OR(tag)
        r.active()
        r.to_revision_active(("b1", "b2"))
        r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
        op = r.s.batch_operation
        r.trans(transport_event(r.s, "BATCH"))
        r.trans(local_event("RECONCILE_EXPLICIT"))
        r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                           batch_version=5))
        return r, op

    r, op0 = ready("O_R33_RETRY_REPEAT")
    r.trans(local_event("RETRY_BATCH_AFTER_RECONCILE"))
    req = get_req(r.s, "BATCH")
    r.check(r.s.batch_operation == op0
            and r.s.batch_op_id == op0.op_id
            and r.s.batch_op == "REVIEW" and r.s.batch_expected == 5
            and req is not None and req.cap.operation == op0
            and req.cap.op == "REVIEW" and req.cap.expected == 5,
            "repeat preserves exact OperationContext and uses actual version")
    r2, old = ready("O_R33_RETRY_R16_DELETE")
    res = r2.trans(local_event("RETRY_BATCH_AFTER_RECONCILE", op="DELETE"))
    new_op = r2.s.batch_operation
    req2 = get_req(r2.s, "BATCH")
    r2.check(new_op is not None and new_op != old
             and new_op.op == "DELETE"
             and new_op.op_id > old.op_id
             and new_op.op_id == r2.s.batch_op_id
             and new_op.binding == r2.s.binding
             and new_op.batch_id == "b1"
             and new_op.payload == ""
             and new_op.draft_id == 0 and new_op.draft_rev == 0
             and r2.s.batch_expected == 5 and r2.s.batch_op == "DELETE"
             and req2 is not None and req2.cap.operation == new_op
             and req2.cap.op == "DELETE" and req2.cap.expected == 5
             and req2.cap.payload == ""
             and req2.cap.draft_id == 0
             and req2.cap.draft_content_rev == 0
             and "POST_DELETE" in res.effects
             and "DELETE_CONFIRMED" in res.effects
             and "POST_REVIEW" not in res.effects,
             "R16 DELETE creates new OperationContext with actual version")


def o_r34_sc_del_01_delete_invariant():
    # R16 DELETE after reconciled PATCH with non-empty payload: payload="{}"
    # rejected without request/context loss, then empty DELETE positive.
    r = OR("O_R34_R16_DELETE_PAYLOAD")
    r.active()
    r.to_revision_active(("b1", "b2"))
    r.trans(local_event("SUBMIT_BATCH", op="PATCH", in_revision=True,
                        expected=1, payload="oracle-r34-previous-patch-payload"))
    old_op = r.s.batch_operation
    r.check(old_op is not None and old_op.op == "PATCH"
            and old_op.payload == "oracle-r34-previous-patch-payload",
            "prior PATCH payload precondition")
    r.trans(transport_event(r.s, "BATCH"))
    r.trans(local_event("RECONCILE_EXPLICIT"))
    r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                       batch_version=5))
    before = r.s
    res_bad = r.do(local_event("RETRY_BATCH_AFTER_RECONCILE", op="DELETE",
                               payload="{}"))
    r.check(res_bad.disposition == M.REJECT
            and r.s == before
            and r.s.recon is not None and r.s.recon.phase == "ready"
            and r.s.recon.actual_version == 5
            and r.s.batch_operation == old_op
            and old_op.payload == "oracle-r34-previous-patch-payload"
            and get_req(r.s, "BATCH") is None
            and "POST_DELETE" not in res_bad.effects,
            "R16 payload={} rejected without request and recon preserved")
    res = r.trans(local_event("RETRY_BATCH_AFTER_RECONCILE", op="DELETE",
                              payload=""))
    new_op = r.s.batch_operation
    req = get_req(r.s, "BATCH")
    r.check(new_op is not None and new_op != old_op
            and new_op.op == "DELETE" and new_op.payload == ""
            and new_op.draft_id == 0 and new_op.draft_rev == 0
            and old_op.payload == "oracle-r34-previous-patch-payload"
            and r.s.batch_payload == "" and r.s.batch_expected == 5
            and r.s.recon is None
            and req is not None and req.cap.op == "DELETE"
            and req.cap.payload == "" and req.cap.expected == 5
            and req.cap.operation == new_op
            and "POST_DELETE" in res.effects
            and "DELETE_CONFIRMED" in res.effects
            and "POST_PATCH" not in res.effects,
            "empty R16 DELETE has 0-byte body and no inherited payload")

    # Direct SUBMIT_BATCH DELETE branch.
    r = OR("O_R34_SUBMIT_DELETE")
    r.active()
    before = r.s
    res_bad = r.do(local_event("SUBMIT_BATCH", op="DELETE", in_revision=False,
                               batch_id="b1", expected=1,
                               payload='{"expected_version":1}'))
    r.check(res_bad.disposition == M.REJECT and r.s == before
            and get_req(r.s, "BATCH") is None,
            "non-empty direct DELETE rejected without request")
    res = r.trans(local_event("SUBMIT_BATCH", op="DELETE", in_revision=False,
                              batch_id="b1", expected=1, payload=""))
    op = r.s.batch_operation
    req = get_req(r.s, "BATCH")
    r.check(op is not None and op.op == "DELETE" and op.payload == ""
            and req is not None and req.cap.op == "DELETE"
            and req.cap.payload == "" and req.cap.expected == 1
            and req.cap.operation == op
            and "POST_DELETE" in res.effects,
            "empty direct DELETE complies with SC-DEL-01")

    # DELETE_EXHAUSTED branch.
    r = OR("O_R34_DELETE_EXHAUSTED")
    r.active()
    r.to_revision_active(("b1",))
    r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
    r.trans(http_event(r.s, "BATCH", status=409,
                       detail="garden_seed_batch_version_exhausted",
                       op="REVIEW"))
    r.check(r.s.revision == "R_exhausted", "exhausted precondition")
    before = r.s
    res_bad = r.do(local_event("DELETE_EXHAUSTED", payload="{}"))
    r.check(res_bad.disposition == M.REJECT and r.s == before
            and get_req(r.s, "BATCH") is None,
            "non-empty DELETE_EXHAUSTED rejected preserving state")
    res = r.trans(local_event("DELETE_EXHAUSTED", payload=""))
    req = get_req(r.s, "BATCH")
    op = r.s.batch_operation
    r.check(op is not None and op.op == "DELETE" and op.payload == ""
            and req is not None and req.cap.op == "DELETE"
            and req.cap.payload == "" and req.cap.expected == 2147483647
            and req.cap.operation == op
            and "POST_DELETE" in res.effects,
            "empty DELETE_EXHAUSTED complies with SC-DEL-01")

    # Repeat prior DELETE after reconciliation: non-empty rejected, empty
    # repeat reuses original empty context.
    r = OR("O_R34_REPEAT_DELETE")
    r.active()
    r.to_revision_active(("b1",))
    r.submit("DELETE", in_revision=True, batch_id="b1", expected=1)
    old_op = r.s.batch_operation
    r.trans(transport_event(r.s, "BATCH"))
    r.trans(local_event("RECONCILE_EXPLICIT"))
    r.trans(http_event(r.s, "RECONCILE", status=200, body="batch",
                       batch_version=5))
    before = r.s
    res_bad = r.do(local_event("RETRY_BATCH_AFTER_RECONCILE", payload="{}"))
    r.check(res_bad.disposition == M.REJECT and r.s == before
            and r.s.recon is not None and r.s.recon.phase == "ready"
            and get_req(r.s, "BATCH") is None,
            "non-empty repeat DELETE rejected preserving recon")
    res = r.trans(local_event("RETRY_BATCH_AFTER_RECONCILE", payload=""))
    req = get_req(r.s, "BATCH")
    r.check(r.s.batch_operation == old_op and old_op.payload == ""
            and req is not None and req.cap.op == "DELETE"
            and req.cap.payload == "" and req.cap.expected == 5
            and "POST_DELETE" in res.effects,
            "empty repeat DELETE complies with SC-DEL-01")

    # Common request formation mechanism rejects non-compliant DELETE.
    bad_body = M.OperationContext(binding="B1", batch_id="b1", op_id=99,
                                  op="DELETE", payload="")
    rejected = False
    try:
        M._alloc_req(r.s, "BATCH", op_id=99, op="DELETE", batch_id="b1",
                     expected=1, payload="{}", operation=bad_body)
    except ValueError:
        rejected = True
    r.check(rejected, "common mechanism rejects non-empty DELETE body")
    bad_op = M.OperationContext(binding="B1", batch_id="b1", op_id=99,
                                op="DELETE", payload="{}")
    rejected = False
    try:
        M._alloc_req(r.s, "BATCH", op_id=99, op="DELETE", batch_id="b1",
                     expected=1, payload="", operation=bad_op)
    except ValueError:
        rejected = True
    r.check(rejected, "common mechanism rejects non-empty DELETE operation payload")


ORACLE_CASES = [
    ("O_INIT_BOOTSTRAP", o_init_bootstrap),
    ("O_CREATE_SUBMIT_SUCCESS", o_create_submit_success),
    ("O_CREATE_UNCERTAIN_RETRY_GATE", o_create_uncertain_retry_gate),
    ("O_TERMINAL_REFUSALS", o_terminal_refusals),
    ("O_LOOKUP_REPLACED_REDELIVERY", o_lookup_replaced_redelivery),
    ("O_DRAFT_FOREIGN_PRESERVED", o_draft_foreign_preserved),
    ("O_BATCH_DELETE_SEND", o_batch_delete_send_effect),
    ("O_RECONCILE_INVALID_VERSION", o_reconcile_and_invalid_version),
    ("O_BFCACHE_READY_CARD", o_bfcache_preserves_ready_card),
    ("O_FINISH_DURING_RECONCILE", o_finish_during_reconcile),
    ("O_SKIP_AFTER_ERROR", o_skip_after_error),
    ("O_DISCARD_AND_REV_START", o_discard_and_revision_start),
    ("O_YEAR_CHANGES", o_year_changes),
    ("O_COUNTER_AFTER_REVIEW", o_counter_review_refresh),
    ("O_R24_EXTERNAL", o_r24_external),
    ("O_R25_RETURN_SKIPPED", o_r25_return_skipped),
    ("O_LOGOUT_QUARANTINE_S11", o_logout_quarantine_restore),
    ("O_LOGOUT_S09_CLEAR", o_logout_s09_and_invalid_confirmation),
    ("O_R01_ERROR_TRANSITION", o_r01_error_transition),
    ("O_READS_LIST_SUGGESTIONS", o_reads_list_suggestions),
    ("O_Q1_Q15_CATALOGUE", o_q1_q15_catalogue),
    ("O_F5_RECOVERY", o_f5_recovery),
    ("O_S08_S06_S04", o_s08_s06_s04),
    ("O_BATCH_SESSION_ERROR", o_batch_session_error_and_logout_s12),
    ("O_R3_COUNTER_REPLACE", o_r3_counter_replace),
    ("O_R3_RECONCILE_BATCH_MISMATCH", o_r3_reconcile_batch_mismatch),
    ("O_R3_DEFERRED_ACTIVE_PASS", o_r3_deferred_active_pass),
    ("O_R3_REPEATED_SKIP_SUMMARY", o_r3_repeated_skip_summary),
    ("O_R3_EXTERNAL_YEAR_REFRESH", o_r3_external_year_refresh),
    ("O_R3_VERSIONS_AND_R16_DELETE", o_r3_versions_and_r16_delete),
    ("O_R3_E1_E3_CAPTURED_ROUTE", o_r3_e1_e3_captured_route),
    ("O_R3_BOOTSTRAP_ORDER", o_r3_bootstrap_order),
    ("O_S11_DEEP_TRACE", o_s11_deep_trace),
    ("O_R31_R24_PRESERVE_PATCH", o_r31_r24_preserve_deferred_patch),
    ("O_R31_R25_PRESERVE_PATCH", o_r31_r25_preserve_deferred_patch),
    ("O_R31_DIRECT_RESUME_PRESERVE", o_r31_direct_resume_preserve),
    ("O_R31_YEAR_QUARANTINE_OBLIGATIONS", o_r31_year_quarantine_obligations),
    ("O_R31_INVALID_CARD_CLASSIFICATION", o_r31_invalid_card_classification),
    ("O_R32_NEXT_PASS_CONTEXT_LIFECYCLE", o_r32_next_pass_context_lifecycle),
    ("O_R32_NEW_DRAFT_NEVER_REBOUND", o_r32_new_draft_never_rebound),
    ("O_R32_STRICT_VERSION_TYPES", o_r32_strict_version_types),
    ("O_R33_R07_CAPTURE_OWNERSHIP", o_r33_r07_capture_ownership),
    ("O_R33_RESPONSE_VERSION_VALIDATION", o_r33_response_version_validation),
    ("O_R33_RETRY_REPEAT_VS_R16_DELETE", o_r33_retry_repeat_vs_r16_delete),
    ("O_R34_SC_DEL_01_DELETE", o_r34_sc_del_01_delete_invariant),
]


MANDATORY_EVENTS = [
    "S07_INIT_START", "S04_BOOTSTRAP_ACCEPT", "T01_SUBMIT_CREATE",
    "POST_CREATE", "T07_TIMEOUT_UNCERTAIN", "T10_LOOKUP", "T17_NOT_FOUND",
    "T19_EXPLICIT_RETRY", "T03_CREATE_SUCCESS", "T05_T06_TERMINAL",
    "OLD_LOOKUP_REDELIVERY_IGNORED", "DRAFT_FOREIGN_PRESERVED",
    "POST_DELETE", "R07_RECONCILE_GET", "INVALID_CARD_NOT_READY",
    "R13_READY_CARD", "BFCACHE_READY_CARD_PRESERVED", "R19_FINISH_DURING_RECONCILE",
    "DEFER_BATCH_CONTEXT", "R08_SKIP_AFTER_ERROR", "M11_DISCARD_DEFERRED",
    "R02_REVISION_START", "R23_YEAR_CHANGE", "R01_COUNTER_REFRESH",
    "R01_POST_REVIEW_ERROR_TRANSITION", "R06_REVIEW_SUCCESS", "GET_COUNTER",
    "R24_EXTERNAL_CHANGE", "R25_RETURN_SKIPPED", "R12_RECONCILE_EXPLICIT",
    "S-LOGOUT-START", "QUARANTINE_BINDING_CONTEXT", "POST_LOGOUT",
    "S11_RESTORE_T19_ANNULLED", "S09_CLEAR_ALL", "S10_INVALID_CONFIRMATION",
    "S08_REVALIDATE_NO_CLEAR", "F5_T02_RECOVERY", "LIST_REQ", "SUGG_REQ",
    "OLD_CAPTURE_IGNORED", "Q1_SESSION_INVALID_QUERY", "Q15_VALID503_SINGLE",
    "R3_COUNTER_REPLACE", "R3_RECONCILE_BATCH_MISMATCH",
    "R3_DEFERRED_ACTIVE_PASS", "R3_REPEATED_SKIP_SUMMARY",
    "R3_EXTERNAL_YEAR_REFRESH", "R3_VERSION_RANGE", "R3_R16_DELETE",
    "R3_E1_E3_CAPTURED_ROUTE", "R3_BOOTSTRAP_ORDER", "S11_DEEP_TRACE",
    "R31_R24_PRESERVE_OPERATION", "R31_R25_PRESERVE_OPERATION",
    "R31_DIRECT_RESUME_PRESERVE", "R31_YEAR_QUARANTINE_OBLIGATIONS",
    "R31_INVALID_CARD_CLASSIFICATION",
    "R32_NEXT_PASS_CONTEXT_LIFECYCLE", "R32_NEW_DRAFT_NEVER_REBOUND",
    "R32_STRICT_VERSION_TYPES",
    "R33_R07_CAPTURE_OWNERSHIP", "R33_RESPONSE_VERSION_VALIDATION",
    "R33_RETRY_REPEAT_VS_R16_DELETE", "R34_DELETE_INVARIANT",
]
