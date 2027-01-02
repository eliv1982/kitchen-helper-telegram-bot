"""R3.4 executable scenarios/counterexamples for the Garden RG-1 reference model.

Expectations express approved Owner/Teya Q1-Q17 decisions and the mandatory
Model Validation counterexamples.  Failure prints the ordered event sequence,
initial state and final state.
"""

from __future__ import annotations

from dataclasses import replace

from garden_rg1_http import (
    ROUTE_SESSION, ROUTE_DELETE, ROUTE_CARD, ROUTE_REQUESTS,
    ResponseView, classify_http,
    first_validation_error, bootstrap_precheck,
    UNREADABLE_OR_INFRASTRUCTURE, CONFIRMED_SUCCESS,
)
from garden_rg1_model import (
    DeferredContext, Event, State, get_req, step,
)
from scenario_support import (
    Runner, bootstrap_event, http_event, local_event, queue_event,
    to_active, to_batch_inflight, to_create_submitting, to_create_uncertain,
    to_form_modified, to_revision_active, to_revision_ready, transport_event,
)

SCENARIOS = []


def scenario(fn):
    SCENARIOS.append(fn)
    return fn


def _to_retrying(r: Runner) -> None:
    to_create_uncertain(r)
    r.expect(local_event("LOOKUP_CREATE"), disposition="TRANSITION",
             rules_include=("T10",), label="lookup")
    r.expect(http_event(r.s, "LOOKUP", status=200, lookup_status="not_found"),
             disposition="TRANSITION", rules_include=("T17",),
             label="lookup-not-found")
    r.expect(local_event("CREATE_RETRY"), disposition="TRANSITION",
             rules_include=("T19",), label="explicit-retry")
    r.check(r.s.creation == "C_retrying", "expected C_retrying")


def _to_lookup_ready_with_right(r: Runner) -> None:
    to_create_uncertain(r)
    r.expect(local_event("LOOKUP_CREATE"), disposition="TRANSITION")
    r.expect(http_event(r.s, "LOOKUP", status=200, lookup_status="not_found"),
             disposition="TRANSITION", rules_include=("T17",))
    r.check(r.s.creation == "C_lookup_not_found_ready"
            and r.s.create_retry_right, "retry right precondition")


# ===========================================================================
# Q1 / Q2 / Q15 / Q16 — HTTP catalogue & validation
# ===========================================================================


@scenario
def r2_q1_session_invalid_query_bootstrap_unconfirmed():
    r = Runner("Q1 GET /session invalid_query")
    r.expect(local_event("INIT_DOCUMENT"), disposition="TRANSITION")
    r.expect(http_event(r.s, "BOOTSTRAP", status=400,
                        detail="invalid_query", body="envelope"),
             disposition="TRANSITION", rules_include=("S06",),
             rules_none=("S05",))
    r.check(r.s.session == "session_revalidating"
            and r.s.binding == "NONE" and r.s.session != "signed_out",
            "invalid bootstrap does not confirm absence of session")
    r.check(r.s.reqs == (), "S06 clears bootstrap request; explicit retry needed")
    r.expect(local_event("EXPLICIT_RETRY_BOOTSTRAP"),
             disposition="TRANSITION", rules_include=("S07",))
    r.expect(bootstrap_event(r.s, "B1"), disposition="TRANSITION",
             rules_include=("S04",))
    r.check(r.s.session == "session_active", "valid retry succeeds")
    # classification and validation order checks
    cls = classify_http(ROUTE_SESSION, ResponseView(
        status=400, detail="invalid_query", body="envelope"))
    r.check(cls == "CONFIRMED_REFUSAL",
            f"session invalid_query classification {cls}")
    r.check(first_validation_error(ROUTE_SESSION, query_present=True)
            == "invalid_query", "GET /session query rejected")
    r.check(first_validation_error(ROUTE_SESSION, query_present=False) == "ok",
            "GET /session without query ok")


@scenario
def r2_q16_logout_validation_order_and_delete_foreign_code():
    r = Runner("Q16 logout order + DELETE catalogue")
    r.check(first_validation_error("POST /garden/api/session/logout",
                                   query_present=True, json_valid=False,
                                   binding_status="invalid") == "invalid_query",
            "logout query before JSON/binding")
    r.check(first_validation_error("POST /garden/api/session/logout",
                                   query_present=False, json_valid=True,
                                   binding_status="invalid") == "invalid_request",
            "logout binding format after JSON")
    r.check(first_validation_error("POST /garden/api/session/logout",
                                   query_present=False, json_valid=True,
                                   binding_status="mismatch")
            == "garden_session_changed", "logout binding mismatch")
    r.check(first_validation_error("PATCH /garden/api/seed-batches/{id}",
                                   query_present=True, json_valid=False,
                                   domain_status="invalid") == "invalid_query",
            "PATCH query before JSON")
    # Q2: invalid_query valid on GET card and POST review
    from garden_rg1_http import REFUSALS, ROUTE_CARD, ROUTE_REVIEW
    r.check("invalid_query" in REFUSALS[ROUTE_CARD], "card invalid_query")
    r.check("invalid_query" in REFUSALS[ROUTE_REVIEW], "review invalid_query")
    # R2 negative-control guard: a foreign error code is not admissible on DELETE
    from garden_rg1_http import ROUTE_DELETE as RD
    v = ResponseView(status=409, detail="garden_seed_batch_version_exhausted",
                     body="envelope")
    r.check(classify_http(RD, v) == "UNREADABLE_OR_INFRASTRUCTURE",
            "version_exhausted is foreign to DELETE route")
    # valid protected 503 is ONLY VALID_503_PRE_MUTATION
    v503 = ResponseView(status=503, detail="temporarily_unavailable",
                        body="envelope")
    from garden_rg1_http import VALID_503_PRE_MUTATION
    r.check(classify_http(RD, v503) == VALID_503_PRE_MUTATION,
            "valid 503 single class")


@scenario
def r2_http_classes_terminal_refusals_and_delete_effect():
    # every class has an applicable transition on real model
    r = Runner("R2 terminal refusals")
    for detail, fresh_rule, retry_rule, state in (
        ("garden_seed_batch_key_reused", "T05", "T23", "C_resolved_conflict"),
        ("garden_seed_batch_deleted", "T06", "T24", "C_resolved_deleted"),
    ):
        r = Runner(f"terminal {detail} fresh")
        to_active(r)
        to_create_submitting(r)
        r.expect(http_event(r.s, "CREATE", status=409, detail=detail),
                 disposition="TRANSITION", rules_include=(fresh_rule,))
        r.check(r.s.creation == state, "terminal state")
        r.expect(local_event("CREATE_RETRY"), disposition="REJECT")
        r.expect(local_event("LOOKUP_CREATE"), disposition="REJECT")

        r = Runner(f"terminal {detail} retry")
        to_active(r)
        _to_retrying(r)
        r.expect(http_event(r.s, "CREATE", status=409, detail=detail),
                 disposition="TRANSITION", rules_include=(retry_rule,))
        r.check(r.s.creation == state, "terminal state retry")

    # DELETE explicit send effect (oracle will also enforce independently)
    r = Runner("DELETE send effect")
    to_active(r)
    to_revision_active(r, items=("b1",))
    to_batch_inflight(r, op="DELETE", in_revision=True, expected=1)
    res = r.history[-1].result
    r.check("POST_DELETE" in res.effects and "DELETE_CONFIRMED" in res.effects,
            "DELETE registration must include explicit send effect")
    req = get_req(r.s, "BATCH")
    r.check(req is not None and req.cap.op == "DELETE", "DELETE request active")
    r.expect(http_event(r.s, "BATCH", status=204, body="empty", op="DELETE"),
             disposition="TRANSITION", rules_include=("M02", "R06"))
    r.check(r.s.revision == "R_active" and r.s.revision_unavailable,
            "DELETE marks current unavailable without silent advance")
    r.expect(local_event("SKIP_BATCH"), disposition="TRANSITION",
             rules_include=("R08",))

    # valid 503 fresh vs retry
    r = Runner("503 classes")
    to_active(r)
    to_create_submitting(r)
    r.expect(http_event(r.s, "CREATE", status=503,
                        detail="temporarily_unavailable"),
             disposition="TRANSITION", rules_include=("T04",))
    r = Runner("503 retry")
    to_active(r)
    _to_retrying(r)
    r.expect(http_event(r.s, "CREATE", status=503,
                        detail="temporarily_unavailable"),
             disposition="TRANSITION", rules_include=("T25",))
    r.check(r.s.creation == "C_uncertain_unchecked",
            "503 on retry preserves uncertainty")
    r = Runner("503 infra")
    to_active(r)
    to_create_submitting(r)
    r.expect(http_event(r.s, "CREATE", status=503,
                        detail="temporarily_unavailable", body="garbage"),
             disposition="TRANSITION", rules_include=("T07",))


# ===========================================================================
# RG1-37 / Q11 / Q12 — draft ownership, identity, single effect gate
# ===========================================================================


@scenario
def r2_draft_late_results_preserve_new_draft_identity_and_content():
    cases = (
        ("success", lambda s, cap: http_event(s, "CREATE", capture=cap,
                                              status=201, body="created")),
        ("refusal", lambda s, cap: http_event(s, "CREATE", capture=cap,
                                              status=400, detail="invalid_request")),
        ("timeout", lambda s, cap: transport_event(s, "CREATE", capture=cap)),
        ("500", lambda s, cap: http_event(s, "CREATE", capture=cap, status=500,
                                          detail="internal_error")),
    )
    for name, mk in cases:
        r = Runner(f"R2 late {name} preserves newer draft content")
        to_active(r)
        to_create_submitting(r, action="more")
        draft_a = r.s.draft_id
        cap_a = get_req(r.s, "CREATE").cap
        op_a = r.s.create_op_id
        r.expect(local_event("CLOSE_DRAFT"), disposition="TRANSITION")
        r.expect(local_event("CONFIRM_CLOSE_DRAFT"), disposition="TRANSITION")
        r.expect(local_event("OPEN_CREATE_FORM"), disposition="TRANSITION")
        r.expect(local_event("FIELD_CHANGED"), disposition="TRANSITION")
        draft_b = r.s.draft_id
        rev_b = r.s.draft_content_rev
        r.check(draft_b != draft_a and rev_b >= 1, "draft B precondition")
        r.expect(mk(r.s, cap_a), disposition="TRANSITION")
        r.check(r.s.draft == "draft_open_modified"
                and r.s.draft_id == draft_b
                and r.s.draft_content_rev == rev_b
                and r.s.draft_owner == "B1",
                "late result must not clear/modify newer draft B content")
        r.check(r.s.create_op_id == op_a, "old operation identity kept for T30")
        # T30 must not touch B either
        if r.s.creation in ("C_resolved_success", "C_resolved_rejected"):
            t30 = r.expect(local_event("OUTCOME_SHOWN"), disposition="TRANSITION",
                           rules_include=("T30",))
            r.check(r.s.draft == "draft_open_modified"
                    and r.s.draft_id == draft_b
                    and r.s.draft_content_rev == rev_b,
                    "T30 for A must not modify draft B")
            r.check("D13" not in t30.rules and "D14" not in t30.rules
                    and "D15" not in t30.rules,
                    "T30 must not duplicate draft result effect")

        # A final result cannot be accepted as the response of replacement B.
        r2 = Runner(f"R2 replacement request confusion ({name})")
        to_active(r2)
        to_create_submitting(r2)
        cap_a2 = get_req(r2.s, "CREATE").cap
        r2.expect(http_event(r2.s, "CREATE", status=400,
                             detail="invalid_request"),
                  disposition="TRANSITION")
        r2.expect(local_event("OUTCOME_SHOWN"), disposition="TRANSITION")
        # T04/D15 kept the form modified; close it before opening new draft B
        r2.expect(local_event("CLOSE_DRAFT"), disposition="TRANSITION")
        r2.expect(local_event("CONFIRM_CLOSE_DRAFT"), disposition="TRANSITION")
        # open new intent B
        r2.expect(local_event("OPEN_CREATE_FORM"), disposition="TRANSITION")
        r2.expect(local_event("FIELD_CHANGED"), disposition="TRANSITION")
        r2.expect(local_event("SUBMIT_CREATE", action="done"),
                  disposition="TRANSITION", rules_include=("T01",))
        cap_b = get_req(r2.s, "CREATE").cap
        r2.check(cap_b.request_id != cap_a2.request_id
                 and cap_b.op_id != cap_a2.op_id,
                 "new request id and operation id must be distinct")
        before = r2.s
        r2.expect(http_event(r2.s, "CREATE", capture=cap_a2, status=201,
                             body="created"), disposition="IGNORE_STALE")
        r2.check(r2.s == before, "old capture A must not be accepted as B")
        r2.expect(http_event(r2.s, "CREATE", capture=cap_b, status=201,
                             body="created"), disposition="TRANSITION",
                  rules_include=("T03",))
        r2.check(r2.s.creation == "C_resolved_success", "B response accepted")


@scenario
def r2_draft_single_gate_no_double_effects_and_edit_ownership():
    r = Runner("R2 single gate no double effects")
    to_active(r)
    to_create_submitting(r, action="more")
    ev = http_event(r.s, "CREATE", status=201, body="created")
    r.expect(ev, disposition="TRANSITION", rules_include=("T03", "D14"))
    r.check(r.s.creation == "C_resolved_success"
            and r.s.draft == "draft_open_clean", "D14 once")
    after = r.s
    rep = r.expect(ev, disposition="IGNORE_STALE")
    r.check(rep.state == after and rep.effects == (),
            "redelivery has no effect")
    r.expect(local_event("OUTCOME_SHOWN"), disposition="TRANSITION",
             rules_include=("T30",), rules_none=("D13", "D14", "D15"))
    settled = r.s
    r.expect(local_event("OUTCOME_SHOWN"), disposition="REJECT")
    r.check(r.s == settled and r.s.draft == "draft_open_clean",
            "T30 does not duplicate D14")

    for status, detail, mode_rules in (
        (200, "", ("M02", "D16")),
        (400, "invalid_request", ("M03", "D17")),
        (409, "garden_seed_batch_conflict", ("M03", "D18")),
    ):
        r = Runner(f"R2 late edit PATCH {status} preserves newer edit draft")
        to_active(r)
        to_form_modified(r, "edit", "b1")
        r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                             batch_id="b1", expected=1),
                 disposition="TRANSITION", rules_include=("M01",))
        draft_a = r.s.draft_id
        rev_a = r.s.draft_content_rev
        r.expect(local_event("CLOSE_DRAFT"), disposition="TRANSITION")
        r.expect(local_event("CONFIRM_CLOSE_DRAFT"), disposition="TRANSITION")
        r.expect(local_event("OPEN_EDIT_FORM", batch_id="b1"),
                 disposition="TRANSITION")
        r.expect(local_event("FIELD_CHANGED"), disposition="TRANSITION")
        draft_b = r.s.draft_id
        rev_b = r.s.draft_content_rev
        r.check(draft_b != draft_a and draft_b != 0, "new edit draft")
        if status == 200:
            ev = http_event(r.s, "BATCH", status=200, body="batch", op="PATCH")
        else:
            ev = http_event(r.s, "BATCH", status=status, detail=detail,
                            op="PATCH")
        res = r.expect(ev, disposition="TRANSITION")
        r.check(r.s.draft == "draft_open_modified"
                and r.s.draft_id == draft_b
                and r.s.draft_content_rev == rev_b,
                "late PATCH result must not modify newer edit draft content")
        r.check(not any(x in res.rules for x in ("D16", "D17", "D18")),
                "no edit draft effect on foreign draft")


# ===========================================================================
# RG1-38 / Q5-Q7 — reconciliation, deferred contexts, finish/skip/discard
# ===========================================================================


@scenario
def r2_reconcile_conflict_bfcache_and_ready_card_preservation():
    # BFCache before GET response: no card -> explicit resume required
    r = Runner("R2 409 GET in flight then BFCache")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    to_batch_inflight(r, op="REVIEW", in_revision=True)
    r.expect(http_event(r.s, "BATCH", status=409,
                        detail="garden_seed_batch_conflict", op="REVIEW"),
             disposition="TRANSITION", rules_include=("M03", "R07"))
    r.check(r.s.revision == "R_reconciling" and r.s.recon is not None
            and r.s.recon.phase == "inflight", "auto GET in flight")
    r.expect(local_event("PAGESHOW_PERSISTED"), disposition="TRANSITION")
    r.check(r.s.revision == "R_suspended"
            and r.s.revision_suspended_from == "R_reconcile_required"
            and r.s.recon is not None and r.s.recon.phase == "required",
            "in-flight card interrupted -> required")
    r.expect(bootstrap_event(r.s, "B1"), disposition="TRANSITION",
             rules_include=("S03", "R20"))
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.recon.phase == "required"
            and get_req(r.s, "RECONCILE") is None,
            "context kept; explicit resume; no auto GET")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION",
             rules_include=("R12",))
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=3, reviewed_outside=True),
             disposition="TRANSITION", rules_include=("R13",))
    r.check(r.s.revision == "R_reconcile_ready"
            and r.s.recon.actual_version == 3, "actual card ready")
    r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
             disposition="TRANSITION", rules_include=("M10", "R16"))
    r.check(r.s.batch == "M_inflight" and r.s.batch_expected == 3,
            "explicit retry uses actual version")

    # Already obtained valid card survives BFCache + same-binding S03.
    r = Runner("R2 obtained card preserved across BFCache")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    to_batch_inflight(r, op="REVIEW", in_revision=True)
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=4), disposition="TRANSITION")
    r.check(r.s.revision == "R_reconcile_ready"
            and r.s.batch == "M_reconcile_ready"
            and r.s.recon.actual_version == 4, "card obtained")
    r.expect(local_event("PAGESHOW_PERSISTED"), disposition="TRANSITION")
    r.check(r.s.revision == "R_suspended"
            and r.s.revision_suspended_from == "R_reconcile_ready"
            and r.s.recon is not None and r.s.recon.phase == "ready"
            and r.s.recon.actual_version == 4
            and r.s.batch == "M_revalidating_pending"
            and r.s.batch_suspended_from == "M_reconcile_ready",
            "obtained card preserved in quarantine")
    r.expect(bootstrap_event(r.s, "B1"), disposition="TRANSITION",
             rules_include=("S03", "R20"))
    r.check(r.s.revision == "R_reconcile_ready"
            and r.s.recon is not None and r.s.recon.phase == "ready"
            and r.s.recon.actual_version == 4
            and r.s.batch == "M_reconcile_ready",
            "same binding restores obtained card, does not lose it")
    r.check(get_req(r.s, "RECONCILE") is None,
            "no automatic second GET after BFCache")
    r.expect(local_event("SUBMIT_BATCH", op="REVIEW", in_revision=True,
                         expected=4), disposition="REJECT")
    r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
             disposition="TRANSITION", rules_include=("M10", "R16"))
    r.check(r.s.batch_expected == 4, "retry uses preserved actual version")


@scenario
def r2_finish_during_reconciliation_deferred_context_q5():
    r = Runner("R2 Q5 finish during reconciliation")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    to_batch_inflight(r, op="REVIEW", in_revision=True)
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.recon is not None, "reconcile required precondition")
    res = r.expect(local_event("FINISH_REVISION"), disposition="TRANSITION",
                   rules_include=("R19",))
    r.check(r.s.session == "session_active" and r.s.revision == "R_none"
            and r.s.batch == "M_idle" and r.s.recon is None,
            "finish allowed during reconciliation")
    r.check(r.s.pass_checked_items == ()
            and r.s.pass_items == () and r.s.pass_id == 0,
            "unconfirmed operation NOT marked success; pass closed")
    r.check("CREDIT_REVIEW" not in res.effects,
            "no review credit on finish during reconciliation")
    d = [x for x in r.s.deferred if x.batch_id == "b1"]
    r.check(len(d) == 1 and d[0].op == "REVIEW" and d[0].expected == 1
            and d[0].trigger == "finish_during_reconcile",
            "minimal deferred context for batch b1 preserved")
    r.check("DEFER_BATCH_CONTEXT" in res.effects, "deferred effect")
    r.check(get_req(r.s, "RECONCILE") is None
            and get_req(r.s, "BATCH") is None,
            "no automatic retry")
    # deferred batch blocked; another batch is not blocked indefinitely
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                         batch_id="b1", expected=1), disposition="REJECT",
             rules_include=())
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                         batch_id="b2", expected=1),
             disposition="TRANSITION", rules_include=("M01",))
    r.check(r.s.batch_id == "b2" and r.s.batch == "M_inflight",
            "other batch not blocked by deferred b1")

    # Fresh reconciliation of deferred batch is required before writing it.
    r = Runner("R2 fresh reconcile deferred batch")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    to_batch_inflight(r, op="REVIEW", in_revision=True)
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("FINISH_REVISION"), disposition="TRANSITION")
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                         batch_id="b1", expected=1), disposition="REJECT",
             rules_include=())
    r.expect(local_event("RECONCILE_EXPLICIT", batch_id="b1"),
             disposition="TRANSITION", rules_include=("M-DEFERRED-RECONCILE",))
    r.check(r.s.batch == "M_reconciling" and r.s.recon is not None
            and r.s.recon.trigger == "deferred"
            and get_req(r.s, "RECONCILE") is not None,
            "fresh reconciliation GET started explicitly")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=5), disposition="TRANSITION",
             rules_include=("M07",))
    r.check(r.s.batch == "M_reconcile_ready"
            and r.s.recon.actual_version == 5
            and not any(x.batch_id == "b1" for x in r.s.deferred),
            "fresh card obtained; deferred lock resolved")
    r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
             disposition="TRANSITION", rules_include=("M10",))
    r.check(r.s.batch == "M_inflight" and r.s.batch_expected == 5
            and r.s.batch_op == "REVIEW", "explicit retry after fresh card")
    r.expect(http_event(r.s, "BATCH", status=200, body="batch", op="REVIEW"),
             disposition="TRANSITION", rules_include=("M02",))

    # Finish while GET is in flight also allowed; stale GET ignored.
    r = Runner("R2 finish while GET in flight")
    to_active(r)
    to_revision_active(r, items=("b1",))
    to_batch_inflight(r, op="REVIEW", in_revision=True)
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    cap_get = get_req(r.s, "RECONCILE").cap
    r.expect(local_event("FINISH_REVISION"), disposition="TRANSITION",
             rules_include=("R19",))
    r.check(r.s.revision == "R_none" and r.s.recon is None
            and get_req(r.s, "RECONCILE") is None
            and len(r.s.deferred) == 1, "context deferred; GET token revoked")
    before = r.s
    r.expect(http_event(r.s, "RECONCILE", capture=cap_get, status=200,
                        body="batch", batch_version=2, op="REVIEW"),
             disposition="IGNORE_STALE")
    r.check(r.s == before, "old GET response ignored")


@scenario
def r2_skip_after_reconcile_error_deferred_q6():
    r = Runner("R2 Q6 skip after reconcile error")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    to_batch_inflight(r, op="REVIEW", in_revision=True)
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.check(r.s.revision == "R_reconcile_required",
            "reconcile required after timeout")
    res = r.expect(local_event("SKIP_BATCH"), disposition="TRANSITION",
                   rules_include=("R08",))
    r.check(r.s.revision == "R_active" and r.s.pass_pos == 1
            and r.s.pass_skipped == ("b1",)
            and r.s.pass_checked_items == (),
            "skip allowed after reconcile error; no credit")
    r.check(r.s.batch == "M_idle" and r.s.recon is None,
            "active recon cleared")
    d = [x for x in r.s.deferred if x.batch_id == "b1"]
    r.check(len(d) == 1 and d[0].trigger == "skip_after_reconcile",
            "minimal deferred context for skipped batch")
    r.check("DEFER_BATCH_CONTEXT" in res.effects
            and not any(e.startswith("POST_") for e in res.effects),
            "deferred; no automatic retry")
    # second batch: reconcile read error then skip -> summary
    to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    r.expect(http_event(r.s, "RECONCILE", status=500,
                        detail="internal_error"), disposition="TRANSITION",
             rules_include=("R15",))
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.recon.phase == "required", "error keeps required")
    r.expect(local_event("SKIP_BATCH"), disposition="TRANSITION",
             rules_include=("R08",))
    r.check(r.s.revision == "R_summary"
            and set(r.s.pass_skipped) == {"b1", "b2"}
            and r.s.pass_checked_items == (),
            "second skip reaches summary; both deferred")
    r.check(len(r.s.deferred) == 2, "per-batch deferred contexts")
    # summary can finish; deferred contexts retained for their batches
    r.expect(local_event("FINISH_REVISION"), disposition="TRANSITION",
             rules_include=("R19",))
    r.check(r.s.revision == "R_none" and len(r.s.deferred) == 2,
            "finish preserves minimal deferred contexts")


@scenario
def r2_nonrev_discard_deferred_and_revision_start_q6_q7():
    r = Runner("R2 Q6/Q7 non-revision discard and deferred start")
    to_active(r)
    to_revision_ready(r, counter_items=("b2",))
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                         batch_id="b1", expected=1),
             disposition="TRANSITION", rules_include=("M01",))
    # only one active batch mutation (Q7)
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                         batch_id="b2", expected=1), disposition="REJECT")
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.check(r.s.batch == "M_uncertain" and r.s.recon is not None,
            "active non-rev context")
    # Q7: revision start blocked while active context exists
    r.expect(local_event("REVISION_START"), disposition="REJECT",
             rules_include=())
    # Q6: explicit refusal of retry outside revision is allowed
    res = r.expect(local_event("DISCARD_BATCH_CONTEXT"),
                   disposition="TRANSITION", rules_include=("M11",))
    r.check(r.s.batch == "M_idle" and r.s.recon is None
            and len(r.s.deferred) == 1
            and r.s.deferred[0].batch_id == "b1"
            and r.s.deferred[0].trigger == "discard"
            and "DEFER_BATCH_CONTEXT" in res.effects,
            "discard allowed; deferred minimal context")
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                         batch_id="b1", expected=1), disposition="REJECT",
             rules_include=())
    # Q7: explicitly deferred non-rev context permits revision start
    r.expect(local_event("REVISION_START"), disposition="TRANSITION",
             rules_include=("R02",))
    r.expect(queue_event(r.s, "REV_START", items=("b2",)),
             disposition="TRANSITION", rules_include=("R03",))
    r.check(r.s.revision == "R_active" and r.s.pass_items == ("b2",)
            and any(x.batch_id == "b1" for x in r.s.deferred),
            "pass active; deferred context retained")
    r.expect(local_event("FINISH_REVISION"), disposition="TRANSITION",
             rules_include=("R19",))
    r.check(r.s.revision == "R_none" and len(r.s.deferred) == 1,
            "deferred retained after pass finish")
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                         batch_id="b1", expected=1), disposition="REJECT",
             rules_include=())
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                         batch_id="b2", expected=1),
             disposition="TRANSITION", rules_include=("M01",))


@scenario
def r2_interrupt_started_reconciliation_by_revalidation():
    r = Runner("R2 interrupt reconciliation by revalidation")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    to_batch_inflight(r, op="REVIEW", in_revision=True)
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    cap_get = get_req(r.s, "RECONCILE").cap
    r.expect(local_event("LIFECYCLE_REVALIDATE"), disposition="TRANSITION")
    r.check(r.s.session == "session_revalidating"
            and r.s.revision == "R_suspended"
            and r.s.revision_suspended_from == "R_reconcile_required"
            and r.s.batch == "M_revalidating_pending"
            and r.s.recon is not None and r.s.recon.phase == "required",
            "interrupted reconciliation preserved")
    r.expect(local_event("PAGESHOW_PERSISTED"), disposition="TRANSITION")
    before = r.s
    r.expect(http_event(r.s, "RECONCILE", capture=cap_get, status=200,
                        body="batch", batch_version=2, op="REVIEW"),
             disposition="IGNORE_STALE")
    r.check(r.s == before, "old reconciliation response ignored")
    r.expect(bootstrap_event(r.s, "B1", status=503,
                             detail="temporarily_unavailable",
                             body="envelope"), disposition="TRANSITION",
             rules_include=("S06",))
    r.check(r.s.revision == "R_suspended"
            and r.s.batch == "M_revalidating_pending"
            and r.s.recon.phase == "required", "S06 keeps hidden")
    r.expect(local_event("EXPLICIT_RETRY_BOOTSTRAP"),
             disposition="TRANSITION")
    r.expect(bootstrap_event(r.s, "B1"), disposition="TRANSITION",
             rules_include=("S03", "R20", "M13"))
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.batch == "M_uncertain"
            and r.s.recon.phase == "required", "restored explicit reconcile")
    r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
             disposition="REJECT")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION",
             rules_include=("R12", "M06"))


@scenario
def r2_reconcile_invalid_card_version_cannot_reach_ready():
    r = Runner("R2 invalid reconcile card version")
    to_active(r)
    to_revision_active(r, items=("b1",))
    to_batch_inflight(r, op="REVIEW", in_revision=True)
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    res = r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                              batch_version=0, op="REVIEW"),
                   disposition="TRANSITION",
                   rules_include=("R15", "INVALID_RECONCILE_CARD"))
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.batch == "M_uncertain"
            and r.s.recon is not None and r.s.recon.phase == "required"
            and r.s.recon.actual_version == 0
            and r.s.recon.result == "",
            "non-positive version must not reach reconcile_ready")
    r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
             disposition="REJECT")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=2, op="REVIEW"),
             disposition="TRANSITION", rules_include=("R13", "M07"))
    r.check(r.s.revision == "R_reconcile_ready"
            and r.s.batch == "M_reconcile_ready"
            and r.s.recon.actual_version == 2, "positive version accepted")


# ===========================================================================
# RG1-39 / Q8-Q10 — revision lifecycle, counters, R24, R25, year changes
# ===========================================================================


@scenario
def r2_revision_start_bfcache_and_year_repeated_back_forward():
    r = Runner("R2 interrupted start BFCache")
    to_active(r)
    to_revision_ready(r, counter_items=("b1", "b2"))
    r.expect(local_event("REVISION_START"), disposition="TRANSITION")
    cap_start = get_req(r.s, "REV_START").cap
    r.expect(local_event("PAGESHOW_PERSISTED"), disposition="TRANSITION")
    r.check(r.s.revision == "R_suspended"
            and r.s.revision_suspended_from == "R_ready"
            and r.s.pass_items == (), "interrupted start suspended R_ready")
    before = r.s
    r.expect(queue_event(r.s, "REV_START", capture=cap_start,
                         items=("b1", "b2")), disposition="IGNORE_STALE")
    r.check(r.s == before, "old start response ignored")
    r.expect(bootstrap_event(r.s, "B1"), disposition="TRANSITION",
             rules_include=("S03", "R20"))
    r.check(r.s.revision == "R_ready" and r.s.pass_items == ()
            and get_req(r.s, "REV_START") is None,
            "returned R_ready without auto start")

    # Repeated and backward year changes; active pass keeps original boundary
    r = Runner("R2 year changes repeated and backward")
    to_active(r)
    to_revision_ready(r, counter_items=("b1", "b2"))
    r.expect(local_event("REVISION_START"), disposition="TRANSITION")
    cap_2026 = get_req(r.s, "REV_START").cap
    r.expect(local_event("YEAR_CHANGED", new_year=2027),
             disposition="TRANSITION", rules_include=("R23",))
    r.check(r.s.revision == "R_ready" and r.s.pass_items == ()
            and r.s.local_year == 2027, "start invalidated on year change")
    cnt_req = get_req(r.s, "REV_COUNTER")
    r.check(cnt_req is not None and cnt_req.cap.year == 2027,
            "counter refresh for new year only")
    before = r.s
    r.expect(queue_event(r.s, "REV_START", capture=cap_2026,
                         items=("b1", "b2")), disposition="IGNORE_STALE")
    r.check(r.s == before, "old-year start response ignored")
    cap_cnt_2027 = cnt_req.cap
    # backward change 2027 -> 2026
    r.expect(local_event("YEAR_CHANGED", new_year=2026),
             disposition="TRANSITION", rules_include=("R23",))
    r.check(r.s.local_year == 2026 and r.s.revision == "R_ready",
            "backward year accepted")
    cnt_req2 = get_req(r.s, "REV_COUNTER")
    r.check(cnt_req2 is not None and cnt_req2.cap.year == 2026
            and cnt_req2.cap.request_id != cap_cnt_2027.request_id,
            "new counter request identity for 2026")
    before = r.s
    r.expect(queue_event(r.s, "REV_COUNTER", capture=cap_cnt_2027,
                         items=("b1", "b2")), disposition="IGNORE_STALE")
    r.check(r.s == before, "old-year counter response ignored")
    # forward again 2026 -> 2027 (repeated change)
    r.expect(local_event("YEAR_CHANGED", new_year=2027),
             disposition="TRANSITION")
    r.expect(queue_event(r.s, "REV_COUNTER", items=("b1", "b2", "b3")),
             disposition="TRANSITION", rules_include=("R01",))
    r.check(r.s.revision == "R_ready" and r.s.catalog_counter == 3,
            "new-year catalog counter ready")
    r.expect(local_event("REVISION_START"), disposition="TRANSITION")
    r.expect(queue_event(r.s, "REV_START", items=("b1", "b2")),
             disposition="TRANSITION", rules_include=("R03",))
    r.check(r.s.revision == "R_active" and r.s.pass_year == 2027,
            "active pass fixed at 2027")
    snapshot = (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                r.s.pass_year, r.s.pass_id)
    # year changes back while pass active: snapshot boundary unchanged
    r.expect(local_event("YEAR_CHANGED", new_year=2026),
             disposition="TRANSITION", rules_include=("R23",))
    r.check((r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
             r.s.pass_year, r.s.pass_id) == snapshot,
            "active pass preserves original year boundary/snapshot")
    r.check(r.s.revision == "R_active" and r.s.local_year == 2026,
            "still active")
    req = get_req(r.s, "REV_COUNTER")
    r.check(req is not None and req.cap.year == 2026,
            "future-start counter refreshed for 2026")
    r.expect(queue_event(r.s, "REV_COUNTER", items=("b1", "b2", "b3", "b4")),
             disposition="TRANSITION", rules_include=("R01",))
    r.check(r.s.catalog_counter == 4
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                 r.s.pass_year, r.s.pass_id) == snapshot,
            "counter update does not alter active snapshot")


@scenario
def r2_catalog_vs_pass_counters_and_review_refresh():
    r = Runner("R2 catalog vs pass counters")
    to_active(r)
    to_revision_active(r, items=("b1", "b2", "b3"))
    r.check(r.s.catalog_counter == 3 and r.s.pass_items == ("b1", "b2", "b3"),
            "initial")
    before_snap = (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                   r.s.pass_checked_items, r.s.pass_year, r.s.pass_id)
    # external counter refresh (b1..b5) must not change pass snapshot
    r.expect(local_event("REFRESH_REVISION_COUNTER"),
             disposition="TRANSITION")
    r.expect(queue_event(r.s, "REV_COUNTER",
                         items=("b1", "b2", "b3", "b4", "b5")),
             disposition="TRANSITION", rules_include=("R01",))
    r.check(r.s.catalog_counter == 5
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                 r.s.pass_checked_items, r.s.pass_year, r.s.pass_id)
            == before_snap,
            "catalog counter separated from pass counters/snapshot")
    # successful review refreshes catalog counter via R01 (independent)
    to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
    res = r.expect(http_event(r.s, "BATCH", status=200, body="batch",
                              op="REVIEW"), disposition="TRANSITION",
                   rules_include=("M02", "R06"))
    r.check(r.s.pass_checked_items == ("b1",) and r.s.pass_pos == 1
            and r.s.revision == "R_active", "pass progress advanced")
    r.check(r.s.pass_skipped == (), "skipped count unaffected")
    r.check("GET_COUNTER" in res.effects, "counter refresh requested after review")
    req_cnt = get_req(r.s, "REV_COUNTER")
    r.check(req_cnt is not None, "REV_COUNTER request active after review")
    # respond; catalog counter changes, pass snapshot unchanged
    r.expect(queue_event(r.s, "REV_COUNTER", items=("b1", "b2", "b3")),
             disposition="TRANSITION", rules_include=("R01",))
    r.check(r.s.catalog_counter == 3
            and r.s.pass_items == ("b1", "b2", "b3")
            and r.s.pass_checked_items == ("b1",)
            and r.s.pass_pos == 1, "counter refresh independent of pass")
    # skip second; catalog counter must not be overwritten by pass counters
    r.expect(local_event("SKIP_BATCH"), disposition="TRANSITION")
    r.check(r.s.pass_skipped == ("b2",) and r.s.pass_checked_items == ("b1",)
            and r.s.catalog_counter == 3, "skip updates pass counters only")


@scenario
def r2_return_to_skipped_same_pass_fresh_versions_q10():
    r = Runner("R2 Q10 return to skipped same pass")
    to_active(r)
    to_revision_active(r, items=("b1", "b2", "b3"))
    pass_id = r.s.pass_id
    versions = r.s.pass_original_versions
    # review b1
    to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
    r.expect(http_event(r.s, "BATCH", status=200, body="batch", op="REVIEW"),
             disposition="TRANSITION", rules_include=("M02", "R06"))
    r.expect(queue_event(r.s, "REV_COUNTER", items=("b1", "b2", "b3")),
             disposition="TRANSITION", rules_include=("R01",))
    # skip b2 and b3 -> summary
    r.expect(local_event("SKIP_BATCH"), disposition="TRANSITION")
    r.expect(local_event("SKIP_BATCH"), disposition="TRANSITION")
    r.check(r.s.revision == "R_summary"
            and r.s.pass_checked_items == ("b1",)
            and set(r.s.pass_skipped) == {"b2", "b3"}, "summary precondition")
    catalog_before = r.s.catalog_counter
    res = r.expect(local_event("RETURN_TO_SKIPPED"), disposition="TRANSITION",
                   rules_include=("R25",))
    r.check(r.s.pass_id == pass_id
            and r.s.pass_items == ("b1", "b2", "b3")
            and r.s.pass_original_versions == versions,
            "continues ORIGINAL pass/snapshot, same pass_id")
    r.check(r.s.pass_pos == 1 and r.s.pass_skipped == ("b3",)
            and r.s.pass_revisit_mode
            and r.s.pass_checked_items == ("b1",),
            "first skipped item selected; pass counters preserved separately")
    r.check(r.s.catalog_counter == catalog_before,
            "catalog counter unchanged by return to skipped")
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.recon is not None
            and r.s.recon.batch_id == "b2"
            and r.s.recon.trigger == "return_to_skipped"
            and r.s.recon.phase == "required"
            and get_req(r.s, "RECONCILE") is None,
            "fresh version reconciliation required; no auto GET")
    r.check(not any(e.startswith("POST_") for e in res.effects),
            "no automatic mutation")
    # explicit fresh reconciliation; invalid version 0 does not reach ready
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION",
             rules_include=("R12",))
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=0), disposition="TRANSITION",
             rules_include=("INVALID_RECONCILE_CARD",))
    r.check(r.s.revision == "R_reconcile_required",
            "zero version rejected; still required")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=4), disposition="TRANSITION",
             rules_include=("R13",))
    r.check(r.s.revision == "R_reconcile_ready"
            and r.s.recon.actual_version == 4
            and r.s.pass_id == pass_id, "actual version ready")
    r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
             disposition="TRANSITION", rules_include=("M10", "R16"))
    r.check(r.s.batch == "M_inflight" and r.s.batch_expected == 4
            and r.s.batch_op == "REVIEW" and r.s.revision == "R_active",
            "explicit review uses actual version")
    # review b2 success -> revisit mode picks b3, requires fresh reconcile
    r.expect(http_event(r.s, "BATCH", status=200, body="batch", op="REVIEW"),
             disposition="TRANSITION", rules_include=("M02", "R06"))
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.pass_pos == 2 and r.s.pass_skipped == ()
            and r.s.pass_checked_items == ("b1", "b2")
            and r.s.recon is not None
            and r.s.recon.batch_id == "b3"
            and r.s.recon.trigger == "return_to_skipped",
            "next revisited batch requires fresh version reconciliation")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=1), disposition="TRANSITION")
    r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
             disposition="TRANSITION")
    r.check(r.s.batch_id == "b3" and r.s.batch_expected == 1,
            "retry b3 with actual version")
    r.expect(http_event(r.s, "BATCH", status=200, body="batch", op="REVIEW"),
             disposition="TRANSITION", rules_include=("M02", "R06"))
    r.check(r.s.revision == "R_summary"
            and r.s.pass_id == pass_id
            and r.s.pass_checked_items == ("b1", "b2", "b3")
            and r.s.pass_skipped == (),
            "original pass completed; all checked")
    r.expect(local_event("RETURN_TO_SKIPPED"), disposition="REJECT")


@scenario
def r2_r24_external_changes_and_snapshot_immutability():
    r = Runner("R2 R24 external new batch")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    snap = (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
            r.s.pass_checked_items, r.s.pass_year, r.s.pass_id)
    res = r.expect(local_event("EXTERNAL_CHANGE_DETECTED",
                               affects_current=False, batch_id="b3"),
                   disposition="TRANSITION", rules_include=("R24",))
    r.check((r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
             r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap
            and r.s.revision == "R_active"
            and r.s.pass_items == ("b1", "b2"),
            "new external batch not inserted; snapshot unchanged")
    r.check("NO_NEW_BATCH_INSERTION" in res.effects
            and "GET_COUNTER" in res.effects,
            "counter refresh only; no mutation")
    req = get_req(r.s, "REV_COUNTER")
    r.check(req is not None, "future-start catalog counter refresh active")
    r.expect(queue_event(r.s, "REV_COUNTER", items=("b1", "b2", "b3")),
             disposition="TRANSITION", rules_include=("R01",))
    r.check(r.s.catalog_counter == 3
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                 r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap,
            "catalog counter updated; active snapshot unchanged")

    r = Runner("R2 R24 external change of current batch")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    res = r.expect(local_event("EXTERNAL_CHANGE_DETECTED",
                               affects_current=True, batch_id="b1"),
                   disposition="TRANSITION", rules_include=("R24",))
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.recon is not None
            and r.s.recon.trigger == "external"
            and r.s.recon.batch_id == "b1"
            and r.s.recon.phase == "required"
            and r.s.pass_items == ("b1", "b2"),
            "external change reconciled only via explicit GET")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=7), disposition="TRANSITION")
    r.check(r.s.revision == "R_reconcile_ready"
            and r.s.recon.actual_version == 7, "actual card version")
    r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
             disposition="TRANSITION")
    r.check(r.s.batch == "M_inflight" and r.s.batch_expected == 7,
            "retry uses actual version")


@scenario
def r2_read_list_suggestions_replace_and_stale():
    r = Runner("R2 list/suggestions reads")
    to_active(r)
    r.expect(local_event("REQUEST_LIST", filter_tag="all"),
             disposition="TRANSITION", rules_include=("LIST-REQ",))
    cap_a = get_req(r.s, "LIST").cap
    r.expect(local_event("REQUEST_LIST", filter_tag="unreviewed"),
             disposition="TRANSITION", rules_include=("LIST-REQ",))
    cap_b = get_req(r.s, "LIST").cap
    r.check(cap_a.request_id != cap_b.request_id
            and cap_b.filter_tag == "unreviewed",
            "replaced list request gets new identity")
    before = r.s
    r.expect(http_event(r.s, "LIST", capture=cap_a, status=200, body="list",
                        filter_tag="all"), disposition="IGNORE_STALE")
    r.check(r.s == before, "old list response not accepted as replacement")
    r.expect(http_event(r.s, "LIST", capture=cap_b, status=200, body="list"),
             disposition="TRANSITION", rules_include=("LIST-OK",))
    r.check(get_req(r.s, "LIST") is None, "list cleared after success")
    # R3/SC-REV-02: year change invalidates the "unreviewed this year" list
    # request and MANDATORILY issues a replacement with the new year/new id.
    r.expect(local_event("REQUEST_LIST", filter_tag="unreviewed"),
             disposition="TRANSITION")
    cap_old = get_req(r.s, "LIST").cap
    res = r.expect(local_event("YEAR_CHANGED", new_year=2027),
                   disposition="TRANSITION", rules_include=("R23", "R23-LIST-REFRESH"))
    new_req = get_req(r.s, "LIST")
    r.check(new_req is not None and new_req.cap.year == 2027
            and new_req.cap.filter_tag == "unreviewed"
            and new_req.cap.request_id != cap_old.request_id
            and "GET_LIST" in res.effects,
            "mandatory new-year list refresh with new request identity")
    before = r.s
    r.expect(http_event(r.s, "LIST", capture=cap_old, status=200,
                        body="list"), disposition="IGNORE_STALE")
    r.check(r.s == before, "old-year list response ignored")
    r.expect(http_event(r.s, "LIST", status=200, body="list"),
             disposition="TRANSITION", rules_include=("LIST-OK",))
    # suggestions
    r.expect(local_event("REQUEST_SUGGESTIONS", filter_tag="culture"),
             disposition="TRANSITION", rules_include=("SUGG-REQ",))
    r.expect(http_event(r.s, "SUGGESTIONS", status=200, body="suggestions"),
             disposition="TRANSITION", rules_include=("SUGG-OK",))
    r.expect(local_event("REQUEST_SUGGESTIONS", filter_tag="culture"),
             disposition="TRANSITION")
    r.expect(http_event(r.s, "SUGGESTIONS", status=200, body="suggestions",
                        echo="mismatch"), disposition="TRANSITION",
             rules_include=("S01",))
    r.check(r.s.session == "session_revalidating", "echo mismatch revalidates")


@scenario
def r2_lookup_replaced_request_and_redelivery():
    r = Runner("R2 replaced lookup / redelivery")
    to_active(r)
    to_create_uncertain(r)
    r.expect(local_event("LOOKUP_CREATE"), disposition="TRANSITION")
    cap_a = get_req(r.s, "LOOKUP").cap
    r.expect(http_event(r.s, "LOOKUP", capture=cap_a, status=200,
                        lookup_status="not_found"),
             disposition="TRANSITION", rules_include=("T17",))
    r.check(r.s.creation == "C_lookup_not_found_ready"
            and r.s.create_retry_right, "fresh not_found ready")
    # replacement lookup B
    r.expect(local_event("LOOKUP_CREATE"), disposition="TRANSITION",
             rules_include=("T20",))
    cap_b = get_req(r.s, "LOOKUP").cap
    r.check(cap_b.request_id != cap_a.request_id,
            "replacement lookup has distinct request id")
    before = r.s
    # redelivery of old lookup A result twice: both stale
    for _ in range(2):
        r.expect(http_event(r.s, "LOOKUP", capture=cap_a, status=200,
                            lookup_status="not_found"),
                 disposition="IGNORE_STALE")
        r.check(r.s == before
                and r.s.creation == "C_lookup_in_progress"
                and get_req(r.s, "LOOKUP").cap.request_id == cap_b.request_id,
                "old lookup redelivery must not resolve replacement B")
    # B resolves
    r.expect(http_event(r.s, "LOOKUP", capture=cap_b, status=200,
                        lookup_status="found"), disposition="TRANSITION",
             rules_include=("T14", "D13"))
    r.check(r.s.creation == "C_resolved_success"
            and r.s.draft == "draft_none", "B result accepted")
    after = r.s
    # duplicate redelivery of completed result B is stale
    r.expect(http_event(r.s, "LOOKUP", capture=cap_b, status=200,
                        lookup_status="found"), disposition="IGNORE_STALE")
    r.check(r.s == after, "completed lookup redelivery ignored")

    # bootstrap replacement: old bootstrap capture cannot satisfy new request
    r = Runner("R2 bootstrap replaced capture")
    r.expect(local_event("INIT_DOCUMENT"), disposition="TRANSITION")
    cap1 = get_req(r.s, "BOOTSTRAP").cap
    r.expect(local_event("PAGESHOW_PERSISTED"), disposition="TRANSITION")
    cap2 = get_req(r.s, "BOOTSTRAP").cap
    r.check(cap1.request_id != cap2.request_id
            and cap1.generation != cap2.generation
            and cap1.bootstrap_epoch != cap2.bootstrap_epoch,
            "new bootstrap distinct id and epochs")
    before = r.s
    r.expect(bootstrap_event(r.s, capture=cap1, binding="B1"),
             disposition="IGNORE_STALE")
    r.check(r.s == before, "old bootstrap response ignored")
    r.expect(bootstrap_event(r.s, capture=cap2, binding="B1"),
             disposition="TRANSITION", rules_include=("S04",))


# ===========================================================================
# RG1-40 / Q3 / Q4 / Q13 — logout quarantine, restore, clear, no auto retry
# ===========================================================================


@scenario
def r2_logout_quarantine_restore_and_t19_annulled():
    for mode in ("s11_refusal", "s10_bfcache_s03"):
        r = Runner(f"R2 Q3 logout restore {mode}")
        to_active(r)
        _to_lookup_ready_with_right(r)
        key = r.s.create_key
        op_id = r.s.create_op_id
        draft_id = r.s.draft_id
        draft_rev = r.s.draft_content_rev
        recovery = r.s.recovery
        r.check(r.s.create_retry_right, "T19 right granted before logout")
        r.expect(local_event("LOGOUT_START"), disposition="TRANSITION",
                 rules_include=("S-LOGOUT-START",))
        q = r.s
        r.check(q.session == "session_logging_out"
                and q.creation == "C_revalidating_pending"
                and q.draft == "draft_suspended"
                and [x.kind for x in q.reqs] == ["LOGOUT"]
                and q.create_key == key and q.create_op_id == op_id
                and q.recovery == recovery,
                "quarantine starts at logout; context preserved")
        r.check(not q.create_retry_right, "T19 right annulled at quarantine")
        r.check("QUARANTINE_BINDING_CONTEXT" in r.history[-1].result.effects
                and not any(e.startswith("CLEAR_")
                            for e in r.history[-1].result.effects),
                "quarantine without clearing")
        cap_logout = get_req(q, "LOGOUT").cap
        if mode == "s11_refusal":
            res = r.expect(http_event(r.s, "LOGOUT", status=400,
                                      detail="invalid_request"),
                           disposition="TRANSITION", rules_include=("S11",))
            r.check("RESTORE_QUARANTINE" in res.effects,
                    "S11 restores")
        else:
            r.expect(http_event(r.s, "LOGOUT", status=500,
                                detail="internal_error"),
                     disposition="TRANSITION", rules_include=("S10",))
            r.check(r.s.session == "session_revalidating"
                    and r.s.creation == "C_revalidating_pending",
                    "unconfirmed logout keeps quarantine")
            r.expect(bootstrap_event(r.s, "B1"), disposition="TRANSITION",
                     rules_include=("S03", "T27"))
        r.check(r.s.session == "session_active"
                and r.s.creation == "C_uncertain_unchecked"
                and not r.s.create_retry_right
                and r.s.create_key == key and r.s.create_op_id == op_id
                and r.s.draft == "draft_open_modified"
                and r.s.draft_id == draft_id
                and r.s.draft_content_rev == draft_rev
                and r.s.recovery == recovery,
                "context restored; previously granted T19 permission annulled")
        r.expect(local_event("CREATE_RETRY"), disposition="REJECT")
        r.check(get_req(r.s, "CREATE") is None, "no automatic/old POST")
        r.expect(local_event("LOOKUP_CREATE"), disposition="TRANSITION",
                 rules_include=("T10",))
        new_lookup = get_req(r.s, "LOOKUP")
        r.check(new_lookup is not None, "explicit lookup allowed")
        # redelivery of old logout response must be stale
        before = r.s
        if mode == "s11_refusal":
            r.expect(http_event(r.s, "LOGOUT", capture=cap_logout, status=200,
                                body="logout"), disposition="IGNORE_STALE")
            r.check(r.s == before, "old logout response ignored")


@scenario
def r2_logout_confirmed_clears_all_and_revalidation_branches():
    # S09 clears every binding context; no Set-Cookie; recovery inert.
    r = Runner("R2 S09 clear all")
    to_active(r)
    to_create_submitting(r)
    r.expect(local_event("REFRESH_REVISION_COUNTER"),
             disposition="TRANSITION")
    r.expect(queue_event(r.s, "REV_COUNTER", items=("b1", "b2")),
             disposition="TRANSITION")
    # create deferred context too (via non-rev timeout/discard on b9? use b1)
    # current batch idle; use revision deferred? simply create via logout earlier
    recovery = r.s.recovery
    r.expect(local_event("LOGOUT_START"), disposition="TRANSITION")
    r.check(r.s.draft == "draft_suspended"
            and r.s.creation == "C_revalidating_pending"
            and r.s.revision == "R_suspended"
            and r.s.revision_suspended_from == "R_ready",
            "quarantine at logout start")
    res = r.expect(http_event(r.s, "LOGOUT", status=200, body="logout"),
                   disposition="TRANSITION", rules_include=("S09",))
    r.check(r.s.session == "session_revalidating"
            and r.s.draft == "draft_none" and r.s.creation == "C_idle"
            and r.s.batch == "M_idle" and r.s.revision == "R_none"
            and r.s.pass_id == 0 and r.s.recon is None
            and r.s.catalog_counter is None and r.s.deferred == (),
            "confirmed logout clears all binding-scoped automata")
    r.check(r.s.recovery == recovery,
            "old recovery record preserved inert, not deleted")
    r.check([x.kind for x in r.s.reqs] == ["BOOTSTRAP"],
            "revalidation started; no auto logout")
    r.check("SET_COOKIE" not in res.effects
            and "POST_LOGOUT" not in res.effects,
            "no Set-Cookie / auto retry")
    r.expect(bootstrap_event(r.s, "B1", status=401,
                             detail="not_authenticated", body="envelope"),
             disposition="TRANSITION", rules_include=("S05",))
    r.check(r.s.session == "signed_out" and r.s.binding == "NONE"
            and r.s.reqs == ()
            and r.s.recovery == recovery, "S05 signed_out; no loop")
    r.expect(local_event("LIFECYCLE_REVALIDATE"), disposition="REJECT")
    r.expect(local_event("PAGESHOW_PERSISTED"), disposition="REJECT")

    # Q13 invalid logout confirmation -> S10 revalidation WITHOUT clearing
    r = Runner("R2 Q13 invalid logout confirmation")
    to_active(r)
    to_create_submitting(r)
    r.expect(local_event("LOGOUT_START"), disposition="TRANSITION")
    pre = r.s
    cap_logout = get_req(pre, "LOGOUT").cap
    r.expect(http_event(r.s, "LOGOUT", status=200, body="logout",
                        logout_binding_matches=False),
             disposition="TRANSITION", rules_include=("S10",),
             rules_none=("S09",))
    r.check(r.s.session == "session_revalidating"
            and r.s.creation == "C_revalidating_pending"
            and r.s.draft == "draft_suspended"
            and r.s.recovery == pre.recovery,
            "invalid confirmation does not clear buffers")
    r.check(get_req(r.s, "LOGOUT") is None
            and [x.kind for x in r.s.reqs] == ["BOOTSTRAP"],
            "no auto logout retry")
    before = r.s
    r.expect(http_event(r.s, "LOGOUT", capture=cap_logout, status=200,
                        body="logout"), disposition="IGNORE_STALE")
    r.check(r.s == before, "invalid/old logout redelivery ignored")
    r.expect(bootstrap_event(r.s, "B1"), disposition="TRANSITION",
             rules_include=("S03", "T27", "D10"))
    r.check(r.s.creation == "C_uncertain_unchecked"
            and r.s.draft == "draft_open_modified",
            "same binding restores")
    r.expect(local_event("CREATE_RETRY"), disposition="REJECT")

    # S04 new binding clears; deferred contexts cleared
    r = Runner("R2 S04 clears deferred")
    to_active(r)
    to_revision_active(r, items=("b1",))
    to_batch_inflight(r, op="REVIEW", in_revision=True)
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("FINISH_REVISION"), disposition="TRANSITION")
    r.check(len(r.s.deferred) == 1, "deferred precondition")
    r.expect(local_event("PAGESHOW_PERSISTED"), disposition="TRANSITION")
    r.expect(bootstrap_event(r.s, "B2"), disposition="TRANSITION",
             rules_include=("S04",))
    r.check(r.s.binding == "B2" and r.s.deferred == ()
            and r.s.revision == "R_none", "new binding clears deferred")

    # S08 observed existing /auth/logout 204 -> revalidate no clear
    r = Runner("R2 S08 no clear")
    to_active(r)
    to_create_submitting(r)
    r.expect(local_event("AUTH_LOGOUT_204_OBSERVED"),
             disposition="TRANSITION", rules_include=("S08",))
    r.check(r.s.session == "session_revalidating"
            and r.s.creation == "C_revalidating_pending",
            "S08 revalidates without clearing")
    r.expect(bootstrap_event(r.s, "B1"), disposition="TRANSITION",
             rules_include=("S03", "T27"))
    r.check(r.s.creation == "C_uncertain_unchecked",
            "same binding restored")


@scenario
def r2_logout_preserves_obtained_ready_card_and_refusal_restores():
    r = Runner("R2 logout refusal preserves obtained ready card")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    to_batch_inflight(r, op="REVIEW", in_revision=True)
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=6), disposition="TRANSITION")
    r.check(r.s.revision == "R_reconcile_ready"
            and r.s.batch == "M_reconcile_ready"
            and r.s.recon.actual_version == 6, "ready precondition")
    r.expect(local_event("LOGOUT_START"), disposition="TRANSITION")
    r.check(r.s.revision == "R_suspended"
            and r.s.revision_suspended_from == "R_reconcile_ready"
            and r.s.recon is not None and r.s.recon.phase == "ready"
            and r.s.recon.actual_version == 6
            and r.s.batch == "M_revalidating_pending"
            and r.s.batch_suspended_from == "M_reconcile_ready",
            "obtained card quarantined, not discarded")
    r.expect(http_event(r.s, "LOGOUT", status=403,
                        detail="forbidden_origin"), disposition="TRANSITION",
             rules_include=("S11",))
    r.check(r.s.session == "session_active"
            and r.s.revision == "R_reconcile_ready"
            and r.s.batch == "M_reconcile_ready"
            and r.s.recon is not None and r.s.recon.phase == "ready"
            and r.s.recon.actual_version == 6,
            "S11 restores ready card and allowed states")
    r.check(get_req(r.s, "RECONCILE") is None, "no auto GET")
    r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
             disposition="TRANSITION", rules_include=("M10", "R16"))
    r.check(r.s.batch_expected == 6, "explicit retry uses preserved version")


# ===========================================================================
# Preservation scenarios (closed/applicable requirements)
# ===========================================================================


@scenario
def r2_f5_recovery_single_slot_and_anchor():
    r = Runner("R2 F5 recovery")
    to_active(r, "B1")
    to_create_submitting(r)
    key = r.s.create_key
    r.expect(local_event("F5_NEW_DOCUMENT"), disposition="TRANSITION")
    r.check(r.s.session == "session_revalidating"
            and r.s.draft == "draft_none" and r.s.creation == "C_idle"
            and r.s.recovery is not None and r.s.recovery.key == key,
            "memory lost; recovery slot preserved")
    r.expect(bootstrap_event(r.s, "B1"), disposition="TRANSITION",
             rules_include=("S04", "T02"))
    r.check(r.s.creation == "C_uncertain_unchecked"
            and r.s.create_key == key
            and not r.s.create_retry_right and r.s.draft_id == 0,
            "T02 restores uncertain intent without draft")
    r.check(r.s.reqs == (), "no automatic lookup/POST")
    r.expect(local_event("CREATE_RETRY"), disposition="REJECT",
             rules_include=())

    # occupied slot by old binding stays untouched; new binding writes memory
    r = Runner("R2 occupied recovery slot")
    to_active(r, "B1")
    to_create_submitting(r)
    old_record = r.s.recovery
    r.expect(local_event("F5_NEW_DOCUMENT"), disposition="TRANSITION")
    r.expect(bootstrap_event(r.s, "B2"), disposition="TRANSITION",
             rules_include=("S04",))
    r.check(r.s.binding == "B2" and r.s.creation == "C_idle"
            and r.s.recovery == old_record, "old record inert")
    to_form_modified(r, "create")
    r.expect(local_event("SUBMIT_CREATE", action="done"),
             disposition="TRANSITION", rules_include=("T01",))
    r.check(r.s.recovery == old_record
            and r.s.creation == "C_submitting_fresh",
            "foreign record never overwritten")
    r.expect(http_event(r.s, "CREATE", status=201, body="created"),
             disposition="TRANSITION", rules_include=("T03",))
    r.check(r.s.recovery == old_record,
            "terminal cleanup does not delete foreign record")


@scenario
def r2_preserved_draft_close_rules_and_edit_conflict():
    r = Runner("R2 draft close rules")
    to_active(r)
    r.expect(local_event("OPEN_CREATE_FORM"), disposition="TRANSITION")
    r.expect(local_event("CLOSE_DRAFT"), disposition="TRANSITION",
             rules_include=("D05",))
    r.check(r.s.draft == "draft_none", "clean closes immediately")
    to_form_modified(r, "create")
    rev = r.s.draft_content_rev
    r.expect(local_event("CLOSE_DRAFT"), disposition="TRANSITION",
             rules_include=("D06",))
    r.expect(local_event("CANCEL_CLOSE_DRAFT"), disposition="TRANSITION",
             rules_include=("D08",))
    r.check(r.s.draft == "draft_open_modified"
            and r.s.draft_content_rev == rev, "cancel keeps draft")
    r.expect(local_event("FIELDS_REVERTED"), disposition="TRANSITION",
             rules_include=("D04",))
    r.expect(local_event("CLOSE_DRAFT"), disposition="TRANSITION",
             rules_include=("D05",))

    r = Runner("R2 edit PATCH conflict")
    to_active(r)
    to_form_modified(r, "edit", "b1")
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                         batch_id="b1", expected=1),
             disposition="TRANSITION", rules_include=("M01",))
    r.expect(http_event(r.s, "BATCH", status=409,
                        detail="garden_seed_batch_conflict", op="PATCH"),
             disposition="TRANSITION", rules_include=("M03", "D18"))
    r.check(r.s.session == "session_active" and r.s.batch == "M_idle"
            and r.s.draft == "draft_open_modified"
            and get_req(r.s, "RECONCILE") is None,
            "domain conflict keeps session and data; no auto reconcile")


@scenario
def r2_preserved_revision_exhausted_delete_max_and_lookup_gating():
    r = Runner("R2 exhausted delete max")
    to_active(r)
    to_revision_active(r, items=("b1",))
    to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
    r.expect(http_event(r.s, "BATCH", status=409,
                        detail="garden_seed_batch_version_exhausted",
                        op="REVIEW"), disposition="TRANSITION",
             rules_include=("M03", "R10"))
    r.check(r.s.revision == "R_exhausted", "exhausted")
    res = r.expect(local_event("DELETE_EXHAUSTED"), disposition="TRANSITION",
                   rules_include=("R17", "M01"))
    req = get_req(r.s, "BATCH")
    r.check(req is not None and req.cap.expected == 2147483647
            and req.cap.op == "DELETE"
            and "POST_DELETE" in res.effects,
            "delete at max version with explicit send effect")
    r.expect(http_event(r.s, "BATCH", status=204, body="empty", op="DELETE"),
             disposition="TRANSITION", rules_include=("M02", "R06"))
    r.check(r.s.revision == "R_active" and r.s.revision_unavailable,
            "unavailable without silent advance")
    r.expect(local_event("SKIP_BATCH"), disposition="TRANSITION")
    r.check(r.s.revision == "R_summary", "explicit skip")

    # lookup gating & retry
    r = Runner("R2 lookup gating")
    to_active(r)
    to_create_uncertain(r)
    r.expect(local_event("CREATE_RETRY"), disposition="REJECT",
             rules_include=())
    r.expect(local_event("LOOKUP_CREATE"), disposition="TRANSITION")
    r.expect(http_event(r.s, "LOOKUP", status=500,
                        detail="internal_error"), disposition="TRANSITION",
             rules_include=("T18",))
    r.check(r.s.creation == "C_uncertain_unchecked"
            and not r.s.create_retry_right, "T18 keeps uncertainty")
    r.expect(local_event("CREATE_RETRY"), disposition="REJECT")
    r.expect(local_event("LOOKUP_CREATE"), disposition="TRANSITION")
    r.expect(http_event(r.s, "LOOKUP", status=200, lookup_status="not_found"),
             disposition="TRANSITION", rules_include=("T17",))
    r.check(r.s.creation == "C_lookup_not_found_ready"
            and r.s.create_retry_right, "fresh not_found grants right")
    r.expect(local_event("CREATE_RETRY"), disposition="TRANSITION",
             rules_include=("T19",))
    r.expect(transport_event(r.s, "CREATE"), disposition="TRANSITION",
             rules_include=("T26",))
    r.expect(local_event("CANCEL_CREATE"), disposition="TRANSITION",
             rules_include=("T12",))
    r.check(r.s.creation == "C_cancelled" and r.s.recovery is None,
            "cancel clears own recovery")
    r.expect(local_event("CREATE_RETRY"), disposition="REJECT")


# ===========================================================================
# R3 targeted corrections (independent Model Validation audit R2)
# ===========================================================================


@scenario
def r3_counter_mandatory_refresh_replaces_old_request():
    r = Runner("R3 counter refresh replaces old request")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    r.check(get_req(r.s, "REV_COUNTER") is None, "no counter req initially")
    r.expect(local_event("REFRESH_REVISION_COUNTER"),
             disposition="TRANSITION", rules_include=("R01-REQUEST",))
    old_cap = get_req(r.s, "REV_COUNTER").cap
    to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
    res = r.expect(http_event(r.s, "BATCH", status=200, body="batch",
                              op="REVIEW"), disposition="TRANSITION",
                   rules_include=("M02", "R06"))
    r.check("GET_COUNTER" in res.effects, "mandatory counter refresh effect")
    new_req = get_req(r.s, "REV_COUNTER")
    r.check(new_req is not None and new_req.cap.request_id != old_cap.request_id,
            "mandatory refresh replaces old counter request with new id")
    before = r.s
    r.expect(queue_event(r.s, "REV_COUNTER", capture=old_cap,
                         items=("b1", "b2")), disposition="IGNORE_STALE")
    r.check(r.s == before, "old counter response cannot update new counter")
    r.expect(queue_event(r.s, "REV_COUNTER", items=("b1", "b2")),
             disposition="TRANSITION", rules_include=("R01",))
    r.check(r.s.catalog_counter == 2
            and r.s.pass_items == ("b1", "b2"), "new response applied only once")


@scenario
def r3_reconcile_command_wrong_batch_rejected():
    r = Runner("R3 reconcile b2 cannot GET b1")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.recon is not None and r.s.recon.batch_id == "b1",
            "busy reconciliation for b1")
    before = r.s
    r.expect(local_event("RECONCILE_EXPLICIT", batch_id="b2"),
             disposition="REJECT")
    r.check(r.s == before and get_req(r.s, "RECONCILE") is None
            and r.s.recon.batch_id == "b1",
            "wrong-batch command must not send GET for b1")
    r.expect(local_event("RECONCILE_EXPLICIT", batch_id="b1"),
             disposition="TRANSITION", rules_include=("R12",))
    r.check(get_req(r.s, "RECONCILE") is not None
            and get_req(r.s, "RECONCILE").cap.batch_id == "b1",
            "correct-batch command sends GET for b1 only")

    # same for non-revision occupied context
    r = Runner("R3 non-rev reconcile wrong batch")
    to_active(r)
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                         batch_id="b1", expected=1),
             disposition="TRANSITION")
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    before = r.s
    r.expect(local_event("RECONCILE_EXPLICIT", batch_id="b2"),
             disposition="REJECT")
    r.check(r.s == before and get_req(r.s, "RECONCILE") is None,
            "b2 command rejected while b1 context busy")
    r.expect(local_event("RECONCILE_EXPLICIT", batch_id="b1"),
             disposition="TRANSITION", rules_include=("M06",))


@scenario
def r3_deferred_current_batch_resumed_in_active_pass():
    r = Runner("R3 deferred current batch resume in active pass")
    to_active(r)
    r.expect(local_event("REFRESH_REVISION_COUNTER"),
             disposition="TRANSITION")
    r.expect(queue_event(r.s, "REV_COUNTER", items=("b1", "b2")),
             disposition="TRANSITION", rules_include=("R01",))
    # create deferred context for b1 before starting the pass
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                         batch_id="b1", expected=1),
             disposition="TRANSITION")
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("DISCARD_BATCH_CONTEXT"), disposition="TRANSITION",
             rules_include=("M11",))
    r.check(any(d.batch_id == "b1" for d in r.s.deferred),
            "b1 deferred precondition")
    r.expect(local_event("REVISION_START"), disposition="TRANSITION")
    r.expect(queue_event(r.s, "REV_START", items=("b1", "b2")),
             disposition="TRANSITION", rules_include=("R03",))
    r.check(r.s.revision == "R_active"
            and r.s.pass_items[r.s.pass_pos] == "b1"
            and any(d.batch_id == "b1" for d in r.s.deferred),
            "active pass current b1 is deferred")
    before = r.s
    r.expect(local_event("RECONCILE_EXPLICIT", batch_id="b2"),
             disposition="REJECT")
    r.check(r.s == before, "command for b2 cannot GET current b1")
    res = r.expect(local_event("RECONCILE_EXPLICIT", batch_id="b1"),
                   disposition="TRANSITION",
                   rules_include=("M-DEFERRED-RECONCILE", "R12"))
    r.check(r.s.revision == "R_reconciling"
            and r.s.recon is not None
            and r.s.recon.batch_id == "b1"
            and r.s.recon.trigger == "deferred"
            and r.s.recon.in_revision
            and get_req(r.s, "RECONCILE") is not None
            and get_req(r.s, "RECONCILE").cap.batch_id == "b1"
            and "GET_RECONCILE" in res.effects
            and not any(d.batch_id == "b1" for d in r.s.deferred),
            "direct resume of deferred current batch inside active pass")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=5), disposition="TRANSITION",
             rules_include=("R13",))
    r.check(r.s.revision == "R_reconcile_ready"
            and r.s.recon.actual_version == 5, "fresh card ready")
    r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
             disposition="TRANSITION", rules_include=("M10", "R16"))
    r.check(r.s.batch == "M_inflight" and r.s.batch_op == "PATCH"
            and r.s.batch_expected == 5 and r.s.batch_in_revision
            and r.s.revision == "R_active",
            "explicit retry of resumed deferred operation in pass")


@scenario
def r3_repeated_skip_finishes_to_summary_not_cycle():
    r = Runner("R3 repeated skip summary")
    to_active(r)
    to_revision_active(r, items=("b1", "b2", "b3"))
    # review b1
    to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
    r.expect(http_event(r.s, "BATCH", status=200, body="batch", op="REVIEW"),
             disposition="TRANSITION", rules_include=("M02", "R06"))
    r.expect(queue_event(r.s, "REV_COUNTER", items=("b1", "b2", "b3")),
             disposition="TRANSITION", rules_include=("R01",))
    r.expect(local_event("SKIP_BATCH"), disposition="TRANSITION")
    r.expect(local_event("SKIP_BATCH"), disposition="TRANSITION")
    r.check(r.s.revision == "R_summary"
            and set(r.s.pass_skipped) == {"b2", "b3"}, "summary precondition")
    pass_id = r.s.pass_id
    r.expect(local_event("RETURN_TO_SKIPPED"), disposition="TRANSITION",
             rules_include=("R25",))
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.pass_pos == 1 and r.s.pass_revisit_mode,
            "revisit round starts at b2 with fresh version reconcile")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=4), disposition="TRANSITION")
    r.check(r.s.revision == "R_reconcile_ready", "b2 card ready")
    # repeated skip of returned batch b2 must finish with summary, not cycle
    res = r.expect(local_event("SKIP_BATCH"), disposition="TRANSITION",
                   rules_include=("R08",))
    r.check(r.s.revision == "R_summary"
            and not r.s.pass_revisit_mode
            and r.s.pass_pos == len(r.s.pass_items)
            and set(r.s.pass_skipped) == {"b2", "b3"}
            and r.s.pass_checked_items == ("b1",)
            and r.s.pass_id == pass_id,
            "repeated skip ends revisit traversal in summary (no cycle)")
    r.check(not any(e.startswith("POST_") for e in res.effects),
            "no automatic mutation on repeated skip")
    # new round only by explicit action
    r.expect(local_event("RETURN_TO_SKIPPED"), disposition="TRANSITION",
             rules_include=("R25",))
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.pass_revisit_mode and r.s.pass_pos == 1,
            "new revisit round only on explicit RETURN_TO_SKIPPED")


@scenario
def r3_external_and_year_force_counter_and_list_refresh():
    r = Runner("R3 external change mandatory refresh")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    r.expect(local_event("REQUEST_LIST", filter_tag="unreviewed"),
             disposition="TRANSITION")
    old_list = get_req(r.s, "LIST").cap
    r.expect(local_event("REFRESH_REVISION_COUNTER"),
             disposition="TRANSITION")
    old_cnt = get_req(r.s, "REV_COUNTER").cap
    snap = (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
            r.s.pass_checked_items, r.s.pass_year, r.s.pass_id)
    res = r.expect(local_event("EXTERNAL_CHANGE_DETECTED",
                               affects_current=False, batch_id="b3"),
                   disposition="TRANSITION", rules_include=("R24",))
    r.check("GET_COUNTER" in res.effects and "GET_LIST" in res.effects,
            "external change mandates counter and list refresh")
    r.check((r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
             r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap
            and r.s.revision == "R_active",
            "external change leaves active snapshot unchanged")
    new_cnt = get_req(r.s, "REV_COUNTER").cap
    new_list = get_req(r.s, "LIST").cap
    r.check(new_cnt.request_id != old_cnt.request_id
            and new_list.request_id != old_list.request_id,
            "both refresh requests replaced with new identities")
    before = r.s
    r.expect(queue_event(r.s, "REV_COUNTER", capture=old_cnt,
                         items=("b1", "b2")), disposition="IGNORE_STALE")
    r.expect(http_event(r.s, "LIST", capture=old_list, status=200,
                        body="list"), disposition="IGNORE_STALE")
    r.check(r.s == before, "old refresh responses ignored")
    r.expect(queue_event(r.s, "REV_COUNTER", items=("b1", "b2", "b3")),
             disposition="TRANSITION", rules_include=("R01",))
    r.expect(http_event(r.s, "LIST", status=200, body="list"),
             disposition="TRANSITION", rules_include=("LIST-OK",))
    r.check(r.s.catalog_counter == 3
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                 r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap,
            "mandatory refreshes applied; snapshot unchanged")

    # year change while unreviewed list active: counter + list replaced
    r = Runner("R3 year mandatory counter+list refresh")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    r.expect(local_event("REQUEST_LIST", filter_tag="unreviewed"),
             disposition="TRANSITION")
    old_list2 = get_req(r.s, "LIST").cap
    r.expect(local_event("REFRESH_REVISION_COUNTER"),
             disposition="TRANSITION")
    old_cnt2 = get_req(r.s, "REV_COUNTER").cap
    res = r.expect(local_event("YEAR_CHANGED", new_year=2027),
                   disposition="TRANSITION",
                   rules_include=("R23", "R23-COUNTER-REFRESH",
                                  "R23-LIST-REFRESH"))
    r.check("GET_COUNTER" in res.effects and "GET_LIST" in res.effects,
            "year change mandates counter and unreviewed list refresh")
    new_cnt2 = get_req(r.s, "REV_COUNTER").cap
    new_list2 = get_req(r.s, "LIST").cap
    r.check(new_cnt2.year == 2027 and new_list2.year == 2027
            and new_list2.filter_tag == "unreviewed"
            and new_cnt2.request_id != old_cnt2.request_id
            and new_list2.request_id != old_list2.request_id
            and r.s.pass_year == 2026,
            "new year refresh identities; active pass boundary preserved")
    before = r.s
    r.expect(queue_event(r.s, "REV_COUNTER", capture=old_cnt2,
                         items=("b1", "b2")), disposition="IGNORE_STALE")
    r.expect(http_event(r.s, "LIST", capture=old_list2, status=200,
                        body="list"), disposition="IGNORE_STALE")
    r.check(r.s == before, "old-year responses ignored")
    r.expect(queue_event(r.s, "REV_COUNTER", items=("b1", "b2")),
             disposition="TRANSITION", rules_include=("R01",))
    r.expect(http_event(r.s, "LIST", status=200, body="list"),
             disposition="TRANSITION", rules_include=("LIST-OK",))
    r.check(r.s.pass_year == 2026 and r.s.pass_items == ("b1", "b2"),
            "active snapshot untouched by new-year refreshes")


@scenario
def r3_version_range_and_r16_separate_delete():
    # expected_version range 1..2147483647
    for expected, should in ((0, False), (2147483648, False),
                             (1, True), (2147483647, True)):
        r = Runner(f"R3 expected_version {expected}")
        to_active(r)
        if should:
            r.expect(local_event("SUBMIT_BATCH", op="PATCH",
                                 in_revision=False, batch_id="b1",
                                 expected=expected),
                     disposition="TRANSITION", rules_include=("M01",))
            r.check(r.s.batch_expected == expected
                    and get_req(r.s, "BATCH").cap.expected == expected,
                    "valid expected_version accepted exactly")
        else:
            before = r.s
            r.expect(local_event("SUBMIT_BATCH", op="PATCH",
                                 in_revision=False, batch_id="b1",
                                 expected=expected),
                     disposition="REJECT")
            r.check(r.s == before and get_req(r.s, "BATCH") is None,
                    "invalid expected_version rejected without request")

    # reconcile card version upper bound
    for version, ready in ((2147483648, False), (2147483647, True)):
        r = Runner(f"R3 reconcile card version {version}")
        to_active(r)
        to_revision_active(r, items=("b1",))
        to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
        r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
        r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
        r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                            batch_version=version), disposition="TRANSITION")
        if ready:
            r.check(r.s.revision == "R_reconcile_ready"
                    and r.s.recon.actual_version == version,
                    "max valid version reaches ready")
        else:
            r.check(r.s.revision == "R_reconcile_required"
                    and r.s.recon.phase == "required"
                    and r.s.recon.actual_version == 0
                    and r.s.batch == "M_uncertain",
                    "version above 2147483647 is not confirmed success")

    # R16 separate confirmed DELETE after reconciliation must send DELETE
    r = Runner("R3 R16 explicit DELETE after reconcile")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=5), disposition="TRANSITION")
    r.check(r.s.batch == "M_reconcile_ready"
            and r.s.batch_op == "REVIEW", "prior op REVIEW ready")
    res = r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE", op="DELETE"),
                   disposition="TRANSITION",
                   rules_include=("M10", "R16", "R16-DELETE"))
    req = get_req(r.s, "BATCH")
    r.check(r.s.batch_op == "DELETE" and r.s.batch_expected == 5
            and req is not None and req.cap.op == "DELETE"
            and req.cap.expected == 5
            and "POST_DELETE" in res.effects
            and "DELETE_CONFIRMED" in res.effects
            and "POST_REVIEW" not in res.effects,
            "separate confirmed DELETE sends DELETE with actual version")
    r.expect(http_event(r.s, "BATCH", status=204, body="empty", op="DELETE"),
             disposition="TRANSITION", rules_include=("M02", "R06"))
    r.check(r.s.revision == "R_active" and r.s.revision_unavailable
            and r.s.pass_checked_items == ()
            and r.s.pass_pos == 0,
            "DELETE success: unavailable, no credit, no silent advance")


@scenario
def r3_e1_e3_route_comes_from_captured_request():
    # Active captured DELETE; external event.op='REVIEW' must not reroute.
    r = Runner("R3 captured DELETE vs spoofed op REVIEW")
    to_active(r)
    to_revision_active(r, items=("b1",))
    to_batch_inflight(r, op="DELETE", in_revision=True, expected=1)
    cap = get_req(r.s, "BATCH").cap
    r.check(cap.op == "DELETE", "captured op DELETE")
    ev = Event(kind="HTTP", req_kind="BATCH", capture=cap, status=200,
               body="batch", op="REVIEW", echo="match")
    r.expect(ev, disposition="TRANSITION")
    r.check(r.s.batch == "M_uncertain"
            and r.s.revision == "R_reconcile_required"
            and r.s.recon is not None
            and get_req(r.s, "BATCH") is None,
            "DELETE route rejects 200 batch as unreadable, never success")

    # Active captured REVIEW; external event.op='DELETE' 204 must not succeed.
    r = Runner("R3 captured REVIEW vs spoofed op DELETE")
    to_active(r)
    to_revision_active(r, items=("b1",))
    to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
    cap = get_req(r.s, "BATCH").cap
    ev = Event(kind="HTTP", req_kind="BATCH", capture=cap, status=204,
               body="empty", op="DELETE", echo="match")
    r.expect(ev, disposition="TRANSITION")
    r.check(r.s.batch == "M_uncertain"
            and r.s.revision == "R_reconcile_required"
            and r.s.pass_checked_items == ()
            and r.s.revision_unavailable is False,
            "REVIEW route rejects 204 empty as unreadable, not success")


@scenario
def r3_bootstrap_order_flags_query_cookie():
    r = Runner("R3 bootstrap flags->query->cookie_auth")
    r.check(bootstrap_precheck(flags_enabled=False, query_present=True,
                               cookie_valid=False) == "404_plain",
            "flags fail-closed first")
    r.check(bootstrap_precheck(flags_enabled=True, query_present=True,
                               cookie_valid=False) == "invalid_query",
            "query checked before cookie authentication")
    r.check(bootstrap_precheck(flags_enabled=True, query_present=False,
                               cookie_valid=False) == "not_authenticated",
            "cookie auth after query")
    r.check(bootstrap_precheck(flags_enabled=True, query_present=False,
                               cookie_valid=True) == "ok",
            "valid bootstrap path")
    # Executable client outcomes: invalid_query -> S06 (not signed_out);
    # valid 401 -> S05 signed_out.
    r.expect(local_event("INIT_DOCUMENT"), disposition="TRANSITION")
    r.expect(http_event(r.s, "BOOTSTRAP", status=400, detail="invalid_query",
                        body="envelope"), disposition="TRANSITION",
             rules_include=("S06",), rules_none=("S05",))
    r.check(r.s.session == "session_revalidating"
            and r.s.binding == "NONE", "invalid query is unconfirmed, not signed_out")
    r.expect(local_event("EXPLICIT_RETRY_BOOTSTRAP"),
             disposition="TRANSITION")
    r.expect(bootstrap_event(r.s, "B1", status=401,
                             detail="not_authenticated", body="envelope"),
             disposition="TRANSITION", rules_include=("S05",))
    r.check(r.s.session == "signed_out", "valid 401 confirms no session")


@scenario
def r3_deep_ten_step_s11_audit_trace():
    """Explicit deep 10-event S11 trace from independent Model Validation."""
    r = Runner("R3 deep 10-step S11 trace")
    trace = []
    def step_expect(ev, *, label, disp="TRANSITION", rules=()):
        res = r.expect(ev, disposition=disp, rules_include=rules, label=label)
        trace.append(label)
        return res

    step_expect(local_event("INIT_DOCUMENT"), label="1:init", rules=("S07",))
    step_expect(bootstrap_event(r.s, "B1"), label="2:bootstrap", rules=("S04",))
    step_expect(local_event("OPEN_CREATE_FORM"), label="3:open", rules=("D01",))
    step_expect(local_event("FIELD_CHANGED"), label="4:edit", rules=("D03",))
    step_expect(local_event("SUBMIT_CREATE", action="done"),
                label="5:submit", rules=("T01",))
    key = r.s.create_key
    op_id = r.s.create_op_id
    draft_id = r.s.draft_id
    draft_rev = r.s.draft_content_rev
    rec = r.s.recovery
    step_expect(transport_event(r.s, "CREATE"), label="6:create-timeout",
                rules=("T07",))
    step_expect(local_event("LOOKUP_CREATE"), label="7:lookup",
                rules=("T10",))
    step_expect(http_event(r.s, "LOOKUP", status=200,
                           lookup_status="not_found"),
                label="8:lookup-not-found", rules=("T17",))
    r.check(r.s.creation == "C_lookup_not_found_ready"
            and r.s.create_retry_right, "T19 permission present before logout")
    step_expect(local_event("LOGOUT_START"), label="9:logout-start",
                rules=("S-LOGOUT-START",))
    r.check(r.s.session == "session_logging_out"
            and r.s.creation == "C_revalidating_pending"
            and r.s.draft == "draft_suspended"
            and not r.s.create_retry_right
            and [x.kind for x in r.s.reqs] == ["LOGOUT"],
            "logout start quarantines and annuls T19 right")
    cap_logout = get_req(r.s, "LOGOUT").cap
    res10 = step_expect(http_event(r.s, "LOGOUT", status=400,
                                   detail="invalid_request"),
                        label="10:logout-refused-S11", rules=("S11",))
    r.check(len(r.history) == 10 and len(trace) == 10,
            "exactly ten-step deep trace")
    r.check(r.s.session == "session_active"
            and r.s.creation == "C_uncertain_unchecked"
            and not r.s.create_retry_right
            and r.s.create_key == key and r.s.create_op_id == op_id
            and r.s.draft == "draft_open_modified"
            and r.s.draft_id == draft_id
            and r.s.draft_content_rev == draft_rev
            and r.s.recovery == rec
            and r.s.reqs == (),
            "S11 restores context; T19 permission remains annulled")
    r.check(not any(e.startswith("POST_") or e == "GET_LOOKUP"
                    for e in res10.effects),
            "no automatic retry/lookup after S11")
    r.expect(local_event("CREATE_RETRY"), disposition="REJECT")
    r.check(get_req(r.s, "CREATE") is None, "T19 retry blocked")
    before = r.s
    r.expect(http_event(r.s, "LOGOUT", capture=cap_logout, status=200,
                        body="logout"), disposition="IGNORE_STALE")
    r.check(r.s == before, "old logout capture redelivery ignored")


# ===========================================================================
# R3.1 — three confirmed R3 audit defects
# ===========================================================================


@scenario
def r31_r24_external_change_preserves_deferred_patch_identity():
    r = Runner("R3.1 R24 preserves deferred PATCH")
    to_active(r)
    r.expect(local_event("REFRESH_REVISION_COUNTER"),
             disposition="TRANSITION")
    r.expect(queue_event(r.s, "REV_COUNTER", items=("b1", "b2")),
             disposition="TRANSITION", rules_include=("R01",))
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                         batch_id="b1", expected=1,
                         payload="patch-body-payload-1"),
             disposition="TRANSITION", rules_include=("M01",))
    op_id = r.s.batch_op_id
    payload = r.s.batch_payload
    operation0 = r.s.batch_operation
    r.check(operation0 is not None and operation0.op == "PATCH"
            and operation0.batch_id == "b1" and operation0.op_id == op_id
            and operation0.payload == payload,
            "R24 original OperationContext formed")
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("DISCARD_BATCH_CONTEXT"), disposition="TRANSITION")
    d = [x for x in r.s.deferred if x.batch_id == "b1"][0]
    r.check(d.op == "PATCH" and d.op_id == op_id
            and d.payload == payload and d.operation == operation0,
            "deferred PATCH identity precondition")
    r.expect(local_event("REVISION_START"), disposition="TRANSITION")
    r.expect(queue_event(r.s, "REV_START", items=("b1", "b2")),
             disposition="TRANSITION")
    r.check(r.s.revision == "R_active"
            and r.s.pass_items[r.s.pass_pos] == "b1",
            "active pass current b1")
    snap = (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
            r.s.pass_year, r.s.pass_id, r.s.pass_checked_items)
    res = r.expect(local_event("EXTERNAL_CHANGE_DETECTED",
                               affects_current=True, batch_id="b1"),
                   disposition="TRANSITION",
                   rules_include=("R24", "R24-PRESERVE-OPERATION"))
    ctx = r.s.recon
    r.check(r.s.revision == "R_reconcile_required"
            and ctx is not None and ctx.op == "PATCH"
            and ctx.op_id == op_id and ctx.payload == payload
            and ctx.expected == d.expected and ctx.operation == operation0
            and ctx.phase == "required",
            "external change preserves PATCH identity/type/payload/context")
    r.check((r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
             r.s.pass_year, r.s.pass_id, r.s.pass_checked_items) == snap,
            "active snapshot/year unchanged")
    r.check(get_req(r.s, "RECONCILE") is None
            and get_req(r.s, "BATCH") is None
            and not any(e.startswith("POST_") for e in res.effects),
            "no automatic GET for reconcile or POST")
    r.expect(local_event("RECONCILE_EXPLICIT", batch_id="b1"),
             disposition="TRANSITION", rules_include=("R12",))
    req = get_req(r.s, "RECONCILE")
    r.check(req is not None and req.cap.op == "PATCH"
            and req.cap.op_id == op_id and req.cap.payload == payload
            and req.cap.batch_id == "b1" and req.cap.operation == operation0,
            "explicit fresh reconcile keeps PATCH identity/payload")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=9), disposition="TRANSITION",
             rules_include=("R13",))
    r.check(r.s.revision == "R_reconcile_ready"
            and r.s.recon.op == "PATCH" and r.s.recon.op_id == op_id
            and r.s.recon.payload == payload
            and r.s.recon.actual_version == 9
            and get_req(r.s, "BATCH") is None,
            "fresh card ready with actual version; no auto retry")
    res_retry = r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
                         disposition="TRANSITION",
                         rules_include=("M10", "R16"))
    req_b = get_req(r.s, "BATCH")
    r.check(r.s.batch_op == "PATCH" and r.s.batch_expected == 9
            and r.s.batch_payload == payload and r.s.batch_op_id == op_id
            and r.s.batch_operation == operation0
            and req_b is not None and req_b.cap.op == "PATCH"
            and req_b.cap.payload == payload
            and req_b.cap.expected == 9 and req_b.cap.op_id == op_id
            and req_b.cap.operation == operation0
            and "POST_PATCH" in res_retry.effects
            and "POST_REVIEW" not in res_retry.effects,
            "explicit retry sends PATCH with actual version/identity/payload")


@scenario
def r31_r25_return_skipped_preserves_deferred_patch_identity():
    r = Runner("R3.1 R25 preserves deferred PATCH")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=True,
                         batch_id="b1", expected=1,
                         payload="patch-body-payload-2"),
             disposition="TRANSITION", rules_include=("M01",))
    op_id = r.s.batch_op_id
    payload = r.s.batch_payload
    operation0 = r.s.batch_operation
    r.check(operation0 is not None and operation0.op == "PATCH"
            and operation0.batch_id == "b1" and operation0.op_id == op_id
            and operation0.payload == payload,
            "R25 original OperationContext formed")
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("SKIP_BATCH"), disposition="TRANSITION")
    d = [x for x in r.s.deferred if x.batch_id == "b1"][0]
    r.check(d.op == "PATCH" and d.op_id == op_id
            and d.payload == payload and d.operation == operation0,
            "deferred PATCH after skip")
    r.expect(local_event("SKIP_BATCH"), disposition="TRANSITION")
    r.check(r.s.revision == "R_summary", "summary precondition")
    pass_id = r.s.pass_id
    res = r.expect(local_event("RETURN_TO_SKIPPED"), disposition="TRANSITION",
                   rules_include=("R25", "R25-PRESERVE-OPERATION"))
    ctx = r.s.recon
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.pass_id == pass_id
            and ctx is not None and ctx.op == "PATCH"
            and ctx.op_id == op_id and ctx.payload == payload
            and ctx.expected == d.expected and ctx.operation == operation0
            and ctx.trigger == "return_to_skipped"
            and get_req(r.s, "RECONCILE") is None
            and not any(e.startswith("POST_") for e in res.effects),
            "return to skipped preserves PATCH identity/type/payload; no auto POST")
    r.expect(local_event("RECONCILE_EXPLICIT"),
             disposition="TRANSITION", rules_include=("R12",))
    req = get_req(r.s, "RECONCILE")
    r.check(req is not None and req.cap.op == "PATCH"
            and req.cap.op_id == op_id and req.cap.payload == payload
            and req.cap.operation == operation0,
            "fresh reconcile request preserves PATCH identity/payload")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=7), disposition="TRANSITION",
             rules_include=("R13",))
    r.check(r.s.revision == "R_reconcile_ready"
            and r.s.recon.actual_version == 7
            and r.s.recon.op == "PATCH"
            and r.s.recon.payload == payload,
            "actual version ready; PATCH preserved")
    res_retry = r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
                         disposition="TRANSITION",
                         rules_include=("M10", "R16"))
    req_b = get_req(r.s, "BATCH")
    r.check(r.s.batch_op == "PATCH" and r.s.batch_expected == 7
            and r.s.batch_payload == payload and r.s.batch_op_id == op_id
            and r.s.batch_operation == operation0
            and req_b is not None and req_b.cap.op == "PATCH"
            and req_b.cap.expected == 7 and req_b.cap.payload == payload
            and req_b.cap.op_id == op_id and req_b.cap.operation == operation0
            and "POST_PATCH" in res_retry.effects
            and "POST_REVIEW" not in res_retry.effects,
            "explicit retry is PATCH with actual version, not REVIEW")


@scenario
def r31_direct_deferred_resume_preserves_identity_payload():
    r = Runner("R3.1 direct deferred resume preserves identity")
    to_active(r)
    r.expect(local_event("REFRESH_REVISION_COUNTER"),
             disposition="TRANSITION")
    r.expect(queue_event(r.s, "REV_COUNTER", items=("b1", "b2")),
             disposition="TRANSITION")
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                         batch_id="b1", expected=1,
                         payload="direct-patch-payload"),
             disposition="TRANSITION")
    op_id = r.s.batch_op_id
    payload = r.s.batch_payload
    operation0 = r.s.batch_operation
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("DISCARD_BATCH_CONTEXT"), disposition="TRANSITION")
    r.expect(local_event("REVISION_START"), disposition="TRANSITION")
    r.expect(queue_event(r.s, "REV_START", items=("b1", "b2")),
             disposition="TRANSITION")
    r.expect(local_event("RECONCILE_EXPLICIT", batch_id="b1"),
             disposition="TRANSITION",
             rules_include=("M-DEFERRED-RECONCILE", "R12"))
    ctx = r.s.recon
    r.check(ctx is not None and ctx.op == "PATCH" and ctx.op_id == op_id
            and ctx.payload == payload and ctx.expected == 1
            and ctx.operation == operation0
            and get_req(r.s, "RECONCILE").cap.operation == operation0,
            "direct resume preserves PATCH identity/type/payload/context")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=6), disposition="TRANSITION")
    res_retry = r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
                         disposition="TRANSITION")
    req_b = get_req(r.s, "BATCH")
    r.check(r.s.batch_op == "PATCH" and r.s.batch_expected == 6
            and r.s.batch_payload == payload and r.s.batch_op_id == op_id
            and r.s.batch_operation == operation0
            and req_b is not None and req_b.cap.op == "PATCH"
            and req_b.cap.payload == payload
            and req_b.cap.operation == operation0
            and "POST_PATCH" in res_retry.effects,
            "explicit retry preserves identity/payload with actual version")


@scenario
def r31_year_change_during_quarantine_preserves_refresh_obligations():
    def prepare(r):
        to_active(r)
        to_revision_active(r, items=("b1", "b2"))
        r.expect(local_event("REQUEST_LIST", filter_tag="unreviewed"),
                 disposition="TRANSITION")
        old_list = get_req(r.s, "LIST").cap
        r.expect(local_event("REFRESH_REVISION_COUNTER"),
                 disposition="TRANSITION")
        old_cnt = get_req(r.s, "REV_COUNTER").cap
        return old_list, old_cnt

    # S03 path: year changes during revalidation
    r = Runner("R3.1 year during revalidation")
    old_list, old_cnt = prepare(r)
    snap = (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
            r.s.pass_checked_items, r.s.pass_year, r.s.pass_id)
    r.expect(local_event("PAGESHOW_PERSISTED"), disposition="TRANSITION")
    r.check(r.s.session == "session_revalidating"
            and r.s.revision == "R_suspended"
            and [x.kind for x in r.s.reqs] == ["BOOTSTRAP"],
            "quarantine clears old requests")
    res = r.expect(local_event("YEAR_CHANGED", new_year=2027),
                   disposition="TRANSITION", rules_include=("R23",))
    r.check(r.s.session == "session_revalidating"
            and [x.kind for x in r.s.reqs] == ["BOOTSTRAP"]
            and r.s.counter_refresh_pending
            and r.s.list_refresh_pending
            and r.s.local_year == 2027
            and "GET_COUNTER" not in res.effects
            and "GET_LIST" not in res.effects
            and "COUNTER_REFRESH_PENDING" in res.effects
            and "LIST_REFRESH_PENDING" in res.effects
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                 r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap,
            "pending obligations recorded; no requests in quarantine; pass year intact")
    before = r.s
    r.expect(queue_event(r.s, "REV_COUNTER", capture=old_cnt,
                         items=("b1", "b2")), disposition="IGNORE_STALE")
    r.expect(http_event(r.s, "LIST", capture=old_list, status=200,
                        body="list"), disposition="IGNORE_STALE")
    r.check(r.s == before, "old responses ignored during quarantine")
    res03 = r.expect(bootstrap_event(r.s, "B1"), disposition="TRANSITION",
                     rules_include=("S03", "COUNTER-REFRESH-RESTORE",
                                    "LIST-REFRESH"))
    r.check("GET_COUNTER" in res03.effects and "GET_LIST" in res03.effects,
            "restore issues counter and list refresh")
    new_cnt = get_req(r.s, "REV_COUNTER")
    new_list = get_req(r.s, "LIST")
    r.check(new_cnt is not None and new_cnt.cap.year == 2027
            and new_cnt.cap.request_id != old_cnt.request_id
            and new_list is not None and new_list.cap.year == 2027
            and new_list.cap.filter_tag == "unreviewed"
            and new_list.cap.request_id != old_list.request_id
            and not r.s.counter_refresh_pending
            and not r.s.list_refresh_pending,
            "same-binding S03 issues new counter + current-filter list requests")
    r.check((r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
             r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap
            and r.s.pass_year == 2026,
            "active pass boundary/snapshot preserved")
    before = r.s
    r.expect(queue_event(r.s, "REV_COUNTER", capture=old_cnt,
                         items=("b1", "b2")), disposition="IGNORE_STALE")
    r.expect(http_event(r.s, "LIST", capture=old_list, status=200,
                        body="list"), disposition="IGNORE_STALE")
    r.check(r.s == before, "old responses ignored after restore")
    r.expect(queue_event(r.s, "REV_COUNTER", items=("b1", "b2", "b3")),
             disposition="TRANSITION", rules_include=("R01",))
    r.expect(http_event(r.s, "LIST", status=200, body="list"),
             disposition="TRANSITION", rules_include=("LIST-OK",))
    r.check(r.s.catalog_counter == 3
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                 r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap,
            "new responses applied; snapshot unchanged")

    # S11 path: year changes during logout quarantine
    r = Runner("R3.1 year during logout quarantine")
    old_list, old_cnt = prepare(r)
    snap = (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
            r.s.pass_checked_items, r.s.pass_year, r.s.pass_id)
    r.expect(local_event("LOGOUT_START"), disposition="TRANSITION")
    r.check(r.s.session == "session_logging_out"
            and [x.kind for x in r.s.reqs] == ["LOGOUT"],
            "logout quarantine")
    res = r.expect(local_event("YEAR_CHANGED", new_year=2027),
                   disposition="TRANSITION")
    r.check(r.s.session == "session_logging_out"
            and [x.kind for x in r.s.reqs] == ["LOGOUT"]
            and r.s.counter_refresh_pending and r.s.list_refresh_pending
            and r.s.local_year == 2027
            and "GET_COUNTER" not in res.effects
            and "GET_LIST" not in res.effects
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                 r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap,
            "no requests sent in logout quarantine; obligations retained")
    before = r.s
    r.expect(queue_event(r.s, "REV_COUNTER", capture=old_cnt,
                         items=("b1", "b2")), disposition="IGNORE_STALE")
    r.expect(http_event(r.s, "LIST", capture=old_list, status=200,
                        body="list"), disposition="IGNORE_STALE")
    r.check(r.s == before, "old responses ignored during logout quarantine")
    res11 = r.expect(http_event(r.s, "LOGOUT", status=400,
                                detail="invalid_request"),
                     disposition="TRANSITION",
                     rules_include=("S11", "COUNTER-REFRESH-RESTORE",
                                    "LIST-REFRESH"))
    r.check("GET_COUNTER" in res11.effects and "GET_LIST" in res11.effects,
            "S11 same-binding restore issues required refreshes")
    r.check(r.s.session == "session_active"
            and get_req(r.s, "REV_COUNTER") is not None
            and get_req(r.s, "REV_COUNTER").cap.year == 2027
            and get_req(r.s, "LIST") is not None
            and get_req(r.s, "LIST").cap.year == 2027
            and get_req(r.s, "LIST").cap.filter_tag == "unreviewed"
            and (r.s.pass_items, r.s.pass_pos, r.s.pass_skipped,
                 r.s.pass_checked_items, r.s.pass_year, r.s.pass_id) == snap,
            "S11 restore refreshes counter/list; pass boundary unchanged")
    r.expect(queue_event(r.s, "REV_COUNTER", items=("b1", "b2")),
             disposition="TRANSITION", rules_include=("R01",))
    r.expect(http_event(r.s, "LIST", status=200, body="list"),
             disposition="TRANSITION", rules_include=("LIST-OK",))

    # S04 new binding must NOT inherit obligations; no requests issued
    r = Runner("R3.1 new binding clears pending refresh obligations")
    prepare(r)
    r.expect(local_event("PAGESHOW_PERSISTED"), disposition="TRANSITION")
    r.expect(local_event("YEAR_CHANGED", new_year=2027),
             disposition="TRANSITION")
    res04 = r.expect(bootstrap_event(r.s, "B2"), disposition="TRANSITION",
                     rules_include=("S04",))
    r.check(r.s.session == "session_active" and r.s.binding == "B2"
            and not r.s.counter_refresh_pending
            and not r.s.list_refresh_pending
            and get_req(r.s, "REV_COUNTER") is None
            and get_req(r.s, "LIST") is None
            and "GET_COUNTER" not in res04.effects
            and "GET_LIST" not in res04.effects,
            "new binding clears obligations without sending old-binding requests")


@scenario
def r31_invalid_card_classified_unreadable_before_success():
    r = Runner("R3.1 invalid card classification")
    for version in (0, 2147483648):
        r = Runner(f"R3.1 invalid card version {version}")
        to_active(r)
        to_revision_active(r, items=("b1",))
        to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
        r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
        r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
        res = r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                                  batch_version=version),
                       disposition="TRANSITION",
                       rules_include=("INVALID_RECONCILE_CARD",))
        r.check(res.classification == UNREADABLE_OR_INFRASTRUCTURE
                and res.classification != CONFIRMED_SUCCESS,
                "invalid card classified UNREADABLE before success")
        r.check(r.s.revision == "R_reconcile_required"
                and r.s.batch == "M_uncertain"
                and r.s.recon is not None and r.s.recon.phase == "required"
                and r.s.recon.actual_version == 0
                and get_req(r.s, "BATCH") is None,
                "no reconcile_ready, no write permission")
        r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
                 disposition="REJECT")
        direct = classify_http(ROUTE_CARD, ResponseView(
            status=200, body="batch", batch_version=version))
        r.check(direct == UNREADABLE_OR_INFRASTRUCTURE,
                "classifier returns UNREADABLE for invalid version")
    # max valid version remains acceptable
    r = Runner("R3.1 max valid card version")
    to_active(r)
    to_revision_active(r, items=("b1",))
    to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    res = r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                              batch_version=2147483647),
                   disposition="TRANSITION", rules_include=("R13", "M07"))
    r.check(res.classification == CONFIRMED_SUCCESS
            and r.s.revision == "R_reconcile_ready"
            and r.s.recon.actual_version == 2147483647,
            "2147483647 remains valid card version")
    direct = classify_http(ROUTE_CARD, ResponseView(
        status=200, body="batch", batch_version=2147483647))
    r.check(direct == CONFIRMED_SUCCESS, "classifier accepts max version")


# ===========================================================================
# R3.2 — immutable OperationContext, strict version validation, lifecycle invariants
# ===========================================================================


@scenario
def r32_operation_context_first_and_subsequent_pass_items():
    r = Runner("R3.2 operation context first and subsequent pass items")
    to_active(r)
    to_revision_active(r, items=("b1", "b2", "b3"))
    # skip first item b1
    r.expect(local_event("SKIP_BATCH"), disposition="TRANSITION")
    r.check(r.s.revision == "R_active" and r.s.pass_pos == 1
            and r.s.pass_skipped == ("b1",), "b1 skipped, current b2")
    # review second item b2
    to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
    r.expect(http_event(r.s, "BATCH", status=200, body="batch", op="REVIEW"),
             disposition="TRANSITION", rules_include=("M02", "R06"))
    r.expect(queue_event(r.s, "REV_COUNTER", items=("b1", "b2", "b3")),
             disposition="TRANSITION", rules_include=("R01",))
    r.check(r.s.pass_pos == 2 and r.s.pass_checked_items == ("b2",),
            "b2 reviewed, current b3")
    # defer a PATCH on third item b3
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=True,
                         batch_id="b3", expected=1,
                         payload="subsequent-patch-payload"),
             disposition="TRANSITION", rules_include=("M01",))
    op_id = r.s.batch_op_id
    payload = r.s.batch_payload
    operation0 = r.s.batch_operation
    r.check(operation0 is not None and operation0.op == "PATCH"
            and operation0.batch_id == "b3" and operation0.op_id == op_id
            and operation0.payload == payload
            and operation0.draft_id == 0 and operation0.draft_rev == 0,
            "original OperationContext formed on first submit")
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("SKIP_BATCH"), disposition="TRANSITION")
    r.check(r.s.revision == "R_summary"
            and set(r.s.pass_skipped) == {"b1", "b3"}, "summary with b1,b3")
    d3 = [x for x in r.s.deferred if x.batch_id == "b3"][0]
    r.check(d3.operation == operation0, "deferred b3 keeps OperationContext")
    # return to skipped starts at first snapshot skipped item b1 (no operation)
    r.expect(local_event("RETURN_TO_SKIPPED"), disposition="TRANSITION")
    r.check(r.s.recon is not None and r.s.recon.batch_id == "b1"
            and r.s.recon.op == "REVIEW"
            and r.s.recon.operation is None,
            "return to b1 has no original operation")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=2), disposition="TRANSITION")
    r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
             disposition="TRANSITION")
    r.check(r.s.batch_op == "REVIEW" and r.s.batch_operation is not None
            and r.s.batch_operation.op == "REVIEW"
            and r.s.batch_operation.op_id == r.s.batch_op_id,
            "explicit review b1 forms its own new OperationContext")
    # review b1 succeeds -> _next_pass_state moves to deferred b3 with identity
    r.expect(http_event(r.s, "BATCH", status=200, body="batch", op="REVIEW"),
             disposition="TRANSITION", rules_include=("M02", "R06"))
    ctx = r.s.recon
    r.check(r.s.revision == "R_reconcile_required"
            and r.s.pass_pos == 2 and r.s.pass_revisit_mode
            and ctx is not None and ctx.batch_id == "b3"
            and ctx.op == "PATCH" and ctx.op_id == op_id
            and ctx.payload == payload
            and ctx.operation == operation0
            and get_req(r.s, "RECONCILE") is None,
            "_next_pass_state preserves deferred PATCH OperationContext on "
            "subsequent item")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    req = get_req(r.s, "RECONCILE")
    r.check(req is not None and req.cap.operation == operation0
            and req.cap.op == "PATCH" and req.cap.op_id == op_id
            and req.cap.payload == payload,
            "reconcile capture carries same OperationContext")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=7), disposition="TRANSITION")
    r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
             disposition="TRANSITION")
    r.check(r.s.batch_operation == operation0
            and r.s.batch_op == "PATCH" and r.s.batch_expected == 7
            and r.s.batch_draft_id == 0 and r.s.batch_payload == payload
            and get_req(r.s, "BATCH").cap.operation == operation0,
            "explicit retry reuses original operation, new request/version")


@scenario
def r32_old_operation_not_bound_to_new_draft_same_batch():
    r = Runner("R3.2 old operation never bound to new draft")
    to_active(r)
    to_form_modified(r, "edit", "b1")
    draft_a = r.s.draft_id
    rev_a = r.s.draft_content_rev
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                         batch_id="b1", expected=1,
                         payload="edit-patch-payload"),
             disposition="TRANSITION", rules_include=("M01",))
    operation0 = r.s.batch_operation
    r.check(operation0 is not None and operation0.batch_id == "b1"
            and operation0.op == "PATCH"
            and operation0.draft_id == draft_a
            and operation0.draft_rev == rev_a
            and operation0.binding == "B1",
            "OperationContext captures original draft ownership")
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("DISCARD_BATCH_CONTEXT"), disposition="TRANSITION")
    # close original draft A, open a NEW edit draft B for the SAME batch
    r.expect(local_event("CLOSE_DRAFT"), disposition="TRANSITION")
    r.expect(local_event("CONFIRM_CLOSE_DRAFT"), disposition="TRANSITION")
    r.expect(local_event("OPEN_EDIT_FORM", batch_id="b1"),
             disposition="TRANSITION")
    r.expect(local_event("FIELD_CHANGED"), disposition="TRANSITION")
    draft_b = r.s.draft_id
    rev_b = r.s.draft_content_rev
    r.check(draft_b != draft_a and rev_b >= 1,
            "new draft B precondition")
    # resume deferred operation; operation must still reference draft A
    r.expect(local_event("RECONCILE_EXPLICIT", batch_id="b1"),
             disposition="TRANSITION")
    ctx = r.s.recon
    r.check(ctx is not None and ctx.operation == operation0
            and ctx.operation.draft_id == draft_a
            and ctx.operation.draft_rev == rev_a,
            "resumed context still bound to original draft A")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=4), disposition="TRANSITION")
    r.check(r.s.recon.operation == operation0
            and r.s.recon.actual_version == 4, "fresh version ready")
    r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
             disposition="TRANSITION")
    op_now = r.s.batch_operation
    r.check(op_now == operation0
            and r.s.batch_draft_id == draft_a
            and r.s.batch_draft_content_rev == rev_a
            and r.s.batch_draft_id != draft_b
            and get_req(r.s, "BATCH").cap.draft_id == draft_a
            and get_req(r.s, "BATCH").cap.operation == operation0
            and r.s.draft_id == draft_b
            and r.s.draft_content_rev == rev_b,
            "retry keeps original draft A ownership; never rebinds to draft B")
    # late PATCH success must not close/modify newer draft B
    res = r.expect(http_event(r.s, "BATCH", status=200, body="batch",
                              op="PATCH"), disposition="TRANSITION",
                   rules_include=("M02",))
    r.check("D16" not in res.rules
            and r.s.draft == "draft_open_modified"
            and r.s.draft_id == draft_b
            and r.s.draft_content_rev == rev_b,
            "result for old draft A cannot clear/modify new draft B")
    r.check(r.s.batch == "M_idle" and r.s.batch_operation is None,
            "operation ends; draft B preserved")


@scenario
def r32_strict_version_types_expected_and_card():
    # direct classifier strictness
    for version in (True, False, 1.0, 1.5, "1", None, 0, -1, 2147483648):
        r = Runner(f"R3.2 classifier invalid card {version!r}")
        r.check(classify_http(ROUTE_CARD, ResponseView(
                    status=200, body="batch", batch_version=version))
                == UNREADABLE_OR_INFRASTRUCTURE,
                f"invalid card type/value {version!r} classified UNREADABLE")
    r.check(classify_http(ROUTE_CARD, ResponseView(
                status=200, body="batch", batch_version=1))
            == CONFIRMED_SUCCESS, "version 1 valid")
    r.check(classify_http(ROUTE_CARD, ResponseView(
                status=200, body="batch", batch_version=2147483647))
            == CONFIRMED_SUCCESS, "version max valid")

    # expected_version strict types in SUBMIT_BATCH
    for bad in (True, 1.0, 1.5, "1", None, 0, -1, 2147483648):
        r = Runner(f"R3.2 expected_version invalid {bad!r}")
        to_active(r)
        before = r.s
        r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                             batch_id="b1", expected=bad),
                 disposition="REJECT")
        r.check(r.s == before and get_req(r.s, "BATCH") is None,
                f"invalid expected_version {bad!r} rejected without request")
    for good in (1, 2147483647):
        r = Runner(f"R3.2 expected_version valid {good}")
        to_active(r)
        r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                             batch_id="b1", expected=good),
                 disposition="TRANSITION", rules_include=("M01",))
        r.check(r.s.batch_expected == good, "valid exact version accepted")

    # reconcile card invalid types -> UNREADABLE, never ready/retry
    for version in (True, 1.0, "1", None, 0, 2147483648):
        r = Runner(f"R3.2 reconcile invalid card {version!r}")
        to_active(r)
        to_revision_active(r, items=("b1",))
        to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
        r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
        r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
        res = r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                                  batch_version=version),
                       disposition="TRANSITION")
        r.check(res.classification == UNREADABLE_OR_INFRASTRUCTURE
                and r.s.revision == "R_reconcile_required"
                and r.s.batch == "M_uncertain"
                and r.s.recon is not None and r.s.recon.phase == "required"
                and get_req(r.s, "BATCH") is None,
                f"invalid card {version!r} unreadable, no write/ready")
        r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
                 disposition="REJECT")
    # valid max card
    r = Runner("R3.2 reconcile valid max card")
    to_active(r)
    to_revision_active(r, items=("b1",))
    to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    res = r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                              batch_version=2147483647),
                   disposition="TRANSITION")
    r.check(res.classification == CONFIRMED_SUCCESS
            and r.s.revision == "R_reconcile_ready"
            and r.s.recon.actual_version == 2147483647,
            "valid max card reaches ready")


# ===========================================================================
# R3.3 — R07 capture ownership, nested/queue version validation, repeat vs R16
# ===========================================================================


@scenario
def r33_r07_capture_draft_fields_derived_from_operation():
    # Direct submit and conflict-triggered reconciliation capture fields come
    # only from OperationContext.
    r = Runner("R3.3 R07 BATCH capture from OperationContext")
    to_active(r)
    to_form_modified(r, "edit", "b1")
    draft_a = r.s.draft_id
    rev_a = r.s.draft_content_rev
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                         batch_id="b1", expected=1,
                         payload="r33-capture-payload"),
             disposition="TRANSITION", rules_include=("M01",))
    op0 = r.s.batch_operation
    cap0 = get_req(r.s, "BATCH").cap
    r.check(op0 is not None and op0.draft_id == draft_a
            and op0.draft_rev == rev_a
            and cap0.operation == op0
            and cap0.draft_id == op0.draft_id == draft_a
            and cap0.draft_content_rev == op0.draft_rev == rev_a,
            "BATCH capture draft ownership derived from OperationContext")
    # Independent duplicate capture fields are forbidden by the allocator.
    import garden_rg1_model as M
    rejected = False
    try:
        M._alloc_req(r.s, "BATCH", op_id=op0.op_id, op=op0.op,
                     batch_id=op0.batch_id, expected=5,
                     payload=op0.payload, operation=op0,
                     draft_id=999, draft_content_rev=999)
    except ValueError:
        rejected = True
    r.check(rejected, "explicit duplicate draft capture fields rejected")

    # Conflict-triggered RECONCILE capture also derives ownership from the
    # OperationContext (R07, revision path).
    rc = Runner("R3.3 R07 conflict RECONCILE capture from OperationContext")
    to_active(rc)
    to_revision_active(rc, items=("b1",))
    to_batch_inflight(rc, op="REVIEW", in_revision=True, expected=1)
    op_c = rc.s.batch_operation
    rc.expect(http_event(rc.s, "BATCH", status=409,
                         detail="garden_seed_batch_conflict", op="REVIEW"),
              disposition="TRANSITION", rules_include=("M03", "R07"))
    rec_cap = get_req(rc.s, "RECONCILE").cap
    rc.check(rc.s.recon is not None and rc.s.recon.operation == op_c
             and rec_cap.operation == op_c
             and rec_cap.draft_id == op_c.draft_id == 0
             and rec_cap.draft_content_rev == op_c.draft_rev == 0,
             "conflict RECONCILE capture derived from OperationContext")

    # Deferred PATCH timeout, new draft B of same batch: explicit reconcile and
    # retry captures keep original draft A revision from OperationContext.
    r = Runner("R3.3 R07 new draft never affects captures")
    to_active(r)
    to_form_modified(r, "edit", "b1")
    draft_a = r.s.draft_id
    rev_a = r.s.draft_content_rev
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=False,
                         batch_id="b1", expected=1,
                         payload="r33-new-draft-payload"),
             disposition="TRANSITION", rules_include=("M01",))
    op0 = r.s.batch_operation
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("DISCARD_BATCH_CONTEXT"), disposition="TRANSITION")
    r.expect(local_event("CLOSE_DRAFT"), disposition="TRANSITION")
    r.expect(local_event("CONFIRM_CLOSE_DRAFT"), disposition="TRANSITION")
    r.expect(local_event("OPEN_EDIT_FORM", batch_id="b1"),
             disposition="TRANSITION")
    r.expect(local_event("FIELD_CHANGED"), disposition="TRANSITION")
    draft_b = r.s.draft_id
    rev_b = r.s.draft_content_rev
    r.check(draft_b != draft_a, "new draft B precondition")
    r.expect(local_event("RECONCILE_EXPLICIT", batch_id="b1"),
             disposition="TRANSITION")
    rec_cap = get_req(r.s, "RECONCILE").cap
    r.check(r.s.recon.operation == op0 and rec_cap.operation == op0
            and rec_cap.draft_id == draft_a
            and rec_cap.draft_content_rev == rev_a
            and rec_cap.draft_id != draft_b,
            "RECONCILE capture binds original draft A, not new draft B")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=6), disposition="TRANSITION")
    r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
             disposition="TRANSITION")
    cap_b = get_req(r.s, "BATCH").cap
    r.check(r.s.batch_operation == op0
            and cap_b.operation == op0
            and cap_b.draft_id == draft_a
            and cap_b.draft_content_rev == rev_a
            and cap_b.draft_id != draft_b
            and r.s.draft_id == draft_b
            and r.s.draft_content_rev == rev_b,
            "retry BATCH capture keeps original draft A ownership")


@scenario
def r33_lookup_found_nested_version_preserves_intent_and_recovery():
    invalid = (True, False, 1.0, 1.5, "1", None, 0, -1, 2147483648)
    # Classifier strictness for nested LOOKUP found batch card.
    for ver in invalid:
        r = Runner(f"R3.3 classifier lookup found {ver!r}")
        r.check(classify_http(ROUTE_REQUESTS, ResponseView(
                    status=200, body="lookup", lookup_status="found",
                    batch_version=ver)) == UNREADABLE_OR_INFRASTRUCTURE,
                f"nested LOOKUP found version {ver!r} unreadable")
    for ver in (1, 2147483647):
        r = Runner(f"R3.3 classifier lookup found valid {ver}")
        r.check(classify_http(ROUTE_REQUESTS, ResponseView(
                    status=200, body="lookup", lookup_status="found",
                    batch_version=ver)) == CONFIRMED_SUCCESS,
                f"nested LOOKUP found version {ver} valid")
    # Model: invalid found never completes intent or clears recovery/draft.
    for ver in invalid:
        r = Runner(f"R3.3 invalid LOOKUP found {ver!r}")
        to_active(r)
        to_create_uncertain(r)
        recovery0 = r.s.recovery
        draft0 = (r.s.draft, r.s.draft_id, r.s.draft_content_rev)
        r.check(recovery0 is not None and r.s.create_op_id != 0
                and draft0[0] != "draft_none", "recovery/draft precondition")
        r.expect(local_event("LOOKUP_CREATE"), disposition="TRANSITION",
                 rules_include=("T10",))
        res = r.expect(http_event(r.s, "LOOKUP", status=200,
                                  lookup_status="found",
                                  batch_version=ver),
                       disposition="TRANSITION")
        r.check(res.classification == UNREADABLE_OR_INFRASTRUCTURE
                and r.s.creation == "C_uncertain_unchecked"
                and r.s.recovery == recovery0
                and (r.s.draft, r.s.draft_id, r.s.draft_content_rev) == draft0
                and "CLEAR_OWN_RECOVERY" not in res.effects
                and "SHOW_BATCH" not in res.effects
                and get_req(r.s, "LOOKUP") is None,
                f"invalid nested version {ver!r} preserves intent/recovery")
    # Valid boundary versions complete the intent and clear own recovery.
    for ver in (1, 2147483647):
        r = Runner(f"R3.3 valid LOOKUP found {ver}")
        to_active(r)
        to_create_uncertain(r)
        r.expect(local_event("LOOKUP_CREATE"), disposition="TRANSITION")
        res = r.expect(http_event(r.s, "LOOKUP", status=200,
                                  lookup_status="found",
                                  batch_version=ver),
                       disposition="TRANSITION", rules_include=("T14", "D13"))
        r.check(res.classification == CONFIRMED_SUCCESS
                and r.s.creation == "C_resolved_success"
                and r.s.recovery is None and r.s.draft == "draft_none"
                and "CLEAR_OWN_RECOVERY" in res.effects,
                f"valid nested version {ver} completes intent")


@scenario
def r33_revision_queue_versions_no_pass_and_counter_error():
    invalid = (True, False, 1.0, 1.5, "1", None, 0, -1, 2147483648)
    # Invalid REV_START queue elements never create a pass.
    for ver in invalid:
        r = Runner(f"R3.3 REV_START invalid {ver!r}")
        to_active(r)
        to_revision_ready(r, counter_items=("b1", "b2"))
        r.expect(local_event("REVISION_START"), disposition="TRANSITION",
                 rules_include=("R02",))
        pass_seq0 = r.s.pass_seq
        pass_id0 = r.s.pass_id
        res = r.expect(queue_event(
            r.s, "REV_START", items=("b1", "b2"),
            versions=(("b1", 1), ("b2", ver))),
            disposition="TRANSITION")
        r.check(res.classification == UNREADABLE_OR_INFRASTRUCTURE
                and r.s.revision == "R_ready"
                and r.s.pass_seq == pass_seq0
                and r.s.pass_id == pass_id0
                and r.s.pass_items == ()
                and r.s.pass_original_versions == ()
                and "NO_PASS_OPENED" in res.effects
                and "FIX_SNAPSHOT" not in res.effects
                and get_req(r.s, "REV_START") is None,
                f"invalid queue item version {ver!r} creates no pass")
    # Missing/mismatched queue version metadata also creates no pass.
    for versions in ((("b1", 1),), (("b9", 1), ("b2", 1))):
        r = Runner(f"R3.3 REV_START malformed {versions}")
        to_active(r)
        to_revision_ready(r, counter_items=("b1", "b2"))
        r.expect(local_event("REVISION_START"), disposition="TRANSITION")
        before = r.s
        res = r.expect(queue_event(
            r.s, "REV_START", items=("b1", "b2"), versions=versions),
            disposition="TRANSITION")
        r.check(res.classification == UNREADABLE_OR_INFRASTRUCTURE
                and r.s.revision == "R_ready"
                and r.s.pass_id == before.pass_id
                and r.s.pass_items == ()
                and "FIX_SNAPSHOT" not in res.effects,
                "malformed queue versions create no pass")
    # Invalid REV_COUNTER queue elements do not update the catalog counter.
    for ver in invalid:
        r = Runner(f"R3.3 REV_COUNTER invalid {ver!r}")
        to_active(r)
        r.expect(local_event("REFRESH_REVISION_COUNTER"),
                 disposition="TRANSITION", rules_include=("R01-REQUEST",))
        res = r.expect(queue_event(
            r.s, "REV_COUNTER", items=("b1", "b2"),
            versions=(("b1", 1), ("b2", ver))),
            disposition="TRANSITION", rules_include=("R01-ERROR",))
        r.check(res.classification == UNREADABLE_OR_INFRASTRUCTURE
                and r.s.catalog_counter is None
                and "UPDATE_COUNTER_ONLY" not in res.effects
                and get_req(r.s, "REV_COUNTER") is None,
                f"invalid counter queue version {ver!r} no update")
    # Valid queue with boundary max version creates the pass.
    r = Runner("R3.3 REV_START valid max element version")
    to_active(r)
    to_revision_ready(r, counter_items=("b1", "b2"))
    r.expect(local_event("REVISION_START"), disposition="TRANSITION")
    res = r.expect(queue_event(
        r.s, "REV_START", items=("b1", "b2"),
        versions=(("b1", 1), ("b2", 2147483647))),
        disposition="TRANSITION", rules_include=("R03",))
    r.check(res.classification == CONFIRMED_SUCCESS
            and r.s.revision == "R_active"
            and r.s.pass_items == ("b1", "b2")
            and r.s.pass_original_versions == (("b1", 1),
                                               ("b2", 2147483647)),
            "valid max queue version creates pass")
    # List nested Batch card version validation.
    for ver in invalid:
        r = Runner(f"R3.3 LIST invalid item version {ver!r}")
        to_active(r)
        r.expect(local_event("REQUEST_LIST", filter_tag="all"),
                 disposition="TRANSITION", rules_include=("LIST-REQ",))
        res = r.expect(http_event(
            r.s, "LIST", status=200, body="list", items=("b1",),
            versions=(("b1", ver),)),
            disposition="TRANSITION", rules_include=("LIST-ERROR",))
        r.check(res.classification == UNREADABLE_OR_INFRASTRUCTURE
                and "APPLY_LIST" not in res.effects
                and get_req(r.s, "LIST") is None,
                f"invalid LIST item version {ver!r} rejected")


@scenario
def r33_retry_repeat_vs_r16_separate_delete():
    # Strict repeat preserves the exact OperationContext and updates only
    # request id and current expected_version.
    r = Runner("R3.3 retry repeat preserves OperationContext")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
    operation0 = r.s.batch_operation
    op_id0 = r.s.batch_op_id
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=5), disposition="TRANSITION")
    r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE"),
             disposition="TRANSITION", rules_include=("M10", "R16"))
    req_b = get_req(r.s, "BATCH")
    r.check(r.s.batch_operation == operation0
            and r.s.batch_op_id == op_id0
            and r.s.batch_op == "REVIEW"
            and r.s.batch_expected == 5
            and req_b is not None and req_b.cap.operation == operation0
            and req_b.cap.expected == 5
            and req_b.cap.request_id > operation0.op_id,
            "repeat reuses original OperationContext and actual version")

    # Separately confirmed R16 DELETE creates a NEW OperationContext and uses
    # the current reconciled actual version.
    r = Runner("R3.3 R16 explicit DELETE new OperationContext")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
    operation0 = r.s.batch_operation
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=5), disposition="TRANSITION")
    r.check(r.s.batch_operation == operation0 and operation0.op_id == 1,
            "old REVIEW context precondition")
    res = r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE", op="DELETE"),
                   disposition="TRANSITION",
                   rules_include=("M10", "R16", "R16-DELETE"))
    new_op = r.s.batch_operation
    req_b = get_req(r.s, "BATCH")
    r.check(new_op is not None and new_op != operation0
            and new_op.op == "DELETE"
            and new_op.op_id > operation0.op_id
            and new_op.op_id == r.s.batch_op_id
            and new_op.binding == r.s.binding
            and new_op.batch_id == "b1"
            and new_op.payload == ""
            and new_op.draft_id == 0 and new_op.draft_rev == 0
            and r.s.batch_expected == 5 and r.s.batch_op == "DELETE"
            and req_b is not None and req_b.cap.operation == new_op
            and req_b.cap.op == "DELETE"
            and req_b.cap.expected == 5
            and req_b.cap.payload == ""
            and req_b.cap.draft_id == 0 and req_b.cap.draft_content_rev == 0
            and "POST_DELETE" in res.effects
            and "DELETE_CONFIRMED" in res.effects
            and "POST_REVIEW" not in res.effects,
            "R16 DELETE forms new OperationContext with actual version")


# ===========================================================================
# R3.4 — SC-DEL-01 outgoing DELETE invariant (0-byte body, query version,
# no PATCH payload inheritance, reject non-empty payload preserving context)
# ===========================================================================


@scenario
def r34_r16_delete_nonempty_payload_rejected_preserves_recon():
    r = Runner("R3.4 R16 DELETE payload={} rejected; empty DELETE positive")
    to_active(r)
    to_revision_active(r, items=("b1", "b2"))
    # Prior reconciled PATCH has a non-empty payload that DELETE must NOT inherit.
    r.expect(local_event("SUBMIT_BATCH", op="PATCH", in_revision=True,
                         expected=1, payload="r34-previous-patch-payload"),
             disposition="TRANSITION", rules_include=("M01",))
    old_op = r.s.batch_operation
    r.check(old_op is not None and old_op.op == "PATCH"
            and old_op.payload == "r34-previous-patch-payload",
            "prior PATCH payload precondition")
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=5), disposition="TRANSITION")
    before = r.s
    res = r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE", op="DELETE",
                               payload="{}"),
                   disposition="REJECT")
    r.check(r.s == before
            and r.s.recon is not None and r.s.recon.phase == "ready"
            and r.s.recon.actual_version == 5
            and r.s.batch == "M_reconcile_ready"
            and r.s.batch_operation == old_op
            and old_op.payload == "r34-previous-patch-payload"
            and get_req(r.s, "BATCH") is None
            and "POST_DELETE" not in res.effects
            and "DELETE_CONFIRMED" not in res.effects,
            "payload={} rejected with no request and recon context intact")
    # Empty-payload explicit R16 DELETE succeeds using actual version / query.
    res2 = r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE", op="DELETE",
                                payload=""),
                    disposition="TRANSITION",
                    rules_include=("M10", "R16", "R16-DELETE"))
    new_op = r.s.batch_operation
    req_b = get_req(r.s, "BATCH")
    r.check(new_op is not None and new_op != old_op
            and new_op.op == "DELETE" and new_op.payload == ""
            and new_op.draft_id == 0 and new_op.draft_rev == 0
            and old_op.payload == "r34-previous-patch-payload"
            and r.s.batch_payload == ""
            and r.s.batch_expected == 5
            and r.s.recon is None
            and req_b is not None and req_b.cap.op == "DELETE"
            and req_b.cap.payload == ""
            and req_b.cap.expected == 5
            and req_b.cap.operation == new_op
            and "POST_DELETE" in res2.effects
            and "DELETE_CONFIRMED" in res2.effects
            and "POST_PATCH" not in res2.effects,
            "empty DELETE sends 0-byte body, expected only in query, no inheritance")


@scenario
def r34_sc_del_01_all_delete_branches_and_common_mechanism():
    # Direct SUBMIT_BATCH DELETE: non-empty rejected, empty accepted.
    r = Runner("R3.4 SUBMIT_BATCH DELETE branch")
    to_active(r)
    before = r.s
    r.expect(local_event("SUBMIT_BATCH", op="DELETE", in_revision=False,
                         batch_id="b1", expected=1,
                         payload='{"expected_version":1}'),
             disposition="REJECT")
    r.check(r.s == before and get_req(r.s, "BATCH") is None,
            "non-empty direct DELETE payload rejected without request")
    res = r.expect(local_event("SUBMIT_BATCH", op="DELETE", in_revision=False,
                               batch_id="b1", expected=1, payload=""),
                   disposition="TRANSITION", rules_include=("M01",))
    req = get_req(r.s, "BATCH")
    op0 = r.s.batch_operation
    r.check(op0 is not None and op0.op == "DELETE" and op0.payload == ""
            and r.s.batch_payload == ""
            and req is not None and req.cap.op == "DELETE"
            and req.cap.payload == "" and req.cap.expected == 1
            and req.cap.operation == op0
            and "POST_DELETE" in res.effects
            and "DELETE_CONFIRMED" in res.effects,
            "empty direct DELETE carries 0-byte body and query expected_version")

    # DELETE_EXHAUSTED branch: non-empty rejected, empty accepted at max.
    r = Runner("R3.4 DELETE_EXHAUSTED branch")
    to_active(r)
    to_revision_active(r, items=("b1",))
    to_batch_inflight(r, op="REVIEW", in_revision=True, expected=1)
    r.expect(http_event(r.s, "BATCH", status=409,
                        detail="garden_seed_batch_version_exhausted",
                        op="REVIEW"), disposition="TRANSITION",
             rules_include=("M03", "R10"))
    r.check(r.s.revision == "R_exhausted", "exhausted precondition")
    before = r.s
    r.expect(local_event("DELETE_EXHAUSTED", payload="{}"),
             disposition="REJECT")
    r.check(r.s == before and get_req(r.s, "BATCH") is None,
            "non-empty DELETE_EXHAUSTED payload rejected preserving state")
    res = r.expect(local_event("DELETE_EXHAUSTED", payload=""),
                   disposition="TRANSITION", rules_include=("R17", "M01"))
    req = get_req(r.s, "BATCH")
    op = r.s.batch_operation
    r.check(op is not None and op.op == "DELETE" and op.payload == ""
            and req is not None and req.cap.op == "DELETE"
            and req.cap.payload == "" and req.cap.expected == 2147483647
            and req.cap.operation == op
            and "POST_DELETE" in res.effects,
            "empty DELETE_EXHAUSTED has 0-byte body and max expected_version")

    # Repeat of prior DELETE after reconciliation: non-empty payload rejected
    # keeping recon; empty repeat reuses original context.
    r = Runner("R3.4 repeat prior DELETE branch")
    to_active(r)
    to_revision_active(r, items=("b1",))
    to_batch_inflight(r, op="DELETE", in_revision=True, expected=1)
    old_op = r.s.batch_operation
    r.expect(transport_event(r.s, "BATCH"), disposition="TRANSITION")
    r.expect(local_event("RECONCILE_EXPLICIT"), disposition="TRANSITION")
    r.expect(http_event(r.s, "RECONCILE", status=200, body="batch",
                        batch_version=5), disposition="TRANSITION")
    before = r.s
    r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE", payload="{}"),
             disposition="REJECT")
    r.check(r.s == before and r.s.recon is not None
            and r.s.recon.phase == "ready"
            and get_req(r.s, "BATCH") is None,
            "non-empty repeat DELETE rejected preserving recon")
    res = r.expect(local_event("RETRY_BATCH_AFTER_RECONCILE", payload=""),
                   disposition="TRANSITION", rules_include=("M10", "R16"))
    req = get_req(r.s, "BATCH")
    r.check(r.s.batch_operation == old_op and old_op.payload == ""
            and req is not None and req.cap.op == "DELETE"
            and req.cap.payload == "" and req.cap.expected == 5
            and "POST_DELETE" in res.effects,
            "empty repeat reuses original empty DELETE context")

    # Common request formation mechanism rejects a non-compliant DELETE.
    import garden_rg1_model as M
    from garden_rg1_model import OperationContext
    bad_body = OperationContext(binding="B1", batch_id="b1", op_id=99,
                                op="DELETE", payload="")
    rejected_body = False
    try:
        M._alloc_req(r.s, "BATCH", op_id=99, op="DELETE", batch_id="b1",
                     expected=1, payload="{}", operation=bad_body)
    except ValueError:
        rejected_body = True
    r.check(rejected_body, "common mechanism rejects non-empty DELETE body")
    bad_op = OperationContext(binding="B1", batch_id="b1", op_id=99,
                              op="DELETE", payload="{}")
    rejected_op = False
    try:
        M._alloc_req(r.s, "BATCH", op_id=99, op="DELETE", batch_id="b1",
                     expected=1, payload="", operation=bad_op)
    except ValueError:
        rejected_op = True
    r.check(rejected_op, "common mechanism rejects non-empty DELETE operation payload")
