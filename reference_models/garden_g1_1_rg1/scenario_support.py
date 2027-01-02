"""Scenario runner and event builders for the Garden RG-1 R2 reference model."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from garden_rg1_model import (
    Event, State, StepResult, get_req, initial_state, step,
)


OBSERVED_SCENARIO_VALUES = {k: set() for k in
                            ("session", "draft", "creation", "batch",
                             "revision")}
OBSERVED_SCENARIO_STATES = []


def reset_scenario_observed() -> None:
    for s in OBSERVED_SCENARIO_VALUES.values():
        s.clear()
    OBSERVED_SCENARIO_STATES.clear()


class ScenarioFailure(AssertionError):
    def __init__(self, message, history, initial, final):
        super().__init__(message)
        self.message = message
        self.history = history
        self.initial = initial
        self.final = final


def _short_state(s: State) -> str:
    return (
        f"S={s.session}/{s.binding}/g{s.generation}/be{s.bootstrap_epoch}; "
        f"D={s.draft}#{s.draft_id}/{s.draft_kind}/rev{s.draft_content_rev}/{s.draft_resume}; "
        f"C={s.creation}/{s.create_key}/op{s.create_op_id}/right{s.create_retry_right}; "
        f"M={s.batch}/{s.batch_op}/{s.batch_id}/e{s.batch_expected}/op{s.batch_op_id}/"
        f"rev={s.batch_in_revision}/from={s.batch_suspended_from}; "
        f"R={s.revision}/pass{s.pass_id}/pos{s.pass_pos}/skip{s.pass_skipped}/"
        f"checked{s.pass_checked_items}/revisit{s.pass_revisit_mode}/"
        f"cat{s.catalog_counter}/unav={s.revision_unavailable}/from={s.revision_suspended_from}; "
        f"deferred={s.deferred}; recon={s.recon}; reqs={[(r.kind, r.cap.request_id, r.cap.op_id) for r in s.reqs]}; "
        f"rec={s.recovery}"
    )


def _short_event(ev: Event) -> str:
    if ev.kind == "LOCAL":
        bits = [f"LOCAL:{ev.name}"]
        for f in ("op", "action", "batch_id", "expected", "in_revision",
                  "new_year", "items", "total_count", "batch_version",
                  "reviewed_outside", "affects_current", "filter_tag"):
            v = getattr(ev, f)
            if v not in ("", False, 0, (), -1, None):
                bits.append(f"{f}={v!r}")
        return " ".join(bits)
    return (
        f"{ev.kind}:{ev.req_kind} status={ev.status} detail={ev.detail!r} "
        f"body={ev.body} echo={ev.echo} lookup={ev.lookup_status!r} "
        f"op={ev.op!r} transport={ev.transport} cap={ev.capture}"
    )


@dataclass
class HistoryEntry:
    label: str
    before: State
    event: Event
    result: StepResult


class Runner:
    def __init__(self, name: str):
        self.name = name
        self.initial = initial_state()
        self.s = self.initial
        self.history: list[HistoryEntry] = []

    def do(self, ev: Event, label: str = "") -> StepResult:
        r = step(self.s, ev)
        self.history.append(HistoryEntry(label or ev.name or ev.req_kind,
                                         self.s, ev, r))
        self.s = r.state
        for k in OBSERVED_SCENARIO_VALUES:
            OBSERVED_SCENARIO_VALUES[k].add(getattr(self.s, k))
        OBSERVED_SCENARIO_STATES.append(self.s)
        return r

    def local(self, name: str, label: str = "", **kw) -> StepResult:
        return self.do(Event(kind="LOCAL", name=name, **kw), label or name)

    def check(self, cond: bool, message: str) -> None:
        if not cond:
            raise ScenarioFailure(message, list(self.history),
                                  self.initial, self.s)

    def expect(self, ev: Event, *, disposition: Optional[str] = None,
               rules_include=(), rules_none=(), label: str = "") -> StepResult:
        r = self.do(ev, label)
        if disposition is not None:
            self.check(r.disposition == disposition,
                       f"expected disposition {disposition}, got "
                       f"{r.disposition} ({r.reason})")
        for rule in rules_include:
            self.check(rule in r.rules,
                       f"expected rule {rule} in {r.rules}")
        for rule in rules_none:
            self.check(rule not in r.rules,
                       f"unexpected rule {rule} in {r.rules}")
        return r


def local_event(name: str, **kw) -> Event:
    return Event(kind="LOCAL", name=name, **kw)


def bootstrap_event(s: State, binding: str = "B1", **overrides) -> Event:
    req = get_req(s, "BOOTSTRAP")
    kw = dict(
        kind="HTTP", req_kind="BOOTSTRAP",
        capture=req.cap if req else None,
        status=200, body="bootstrap", echo="match",
        bootstrap_binding=binding, gst_header_matches_body=True,
        detail="",
    )
    kw.update(overrides)
    return Event(**kw)


def _default_2xx_body(req_kind: str, op: str, status: int) -> str:
    if req_kind == "BOOTSTRAP":
        return "bootstrap"
    if req_kind == "CREATE":
        return "created" if status == 201 else "replay"
    if req_kind == "BATCH":
        return "empty" if op == "DELETE" else "batch"
    if req_kind in ("PATCH", "REVIEW", "CARD", "RECONCILE", "GET_CARD"):
        return "batch"
    if req_kind == "DELETE":
        return "empty"
    if req_kind == "LOOKUP":
        return "lookup"
    if req_kind in ("REV_START", "REV_COUNTER", "REV_QUEUE"):
        return "revision_queue"
    if req_kind == "LOGOUT":
        return "logout"
    if req_kind == "LIST":
        return "list"
    if req_kind == "SUGGESTIONS":
        return "suggestions"
    return "envelope"


def http_event(s: State, req_kind: str, *, capture=None, status: int = 200,
               detail: str = "", body: Optional[str] = None,
               echo: str = "match", op: str = "", **overrides) -> Event:
    req = get_req(s, req_kind)
    cap = capture if capture is not None else (req.cap if req else None)
    if not op and req is not None:
        op = req.cap.op
    if body is None:
        if 200 <= status < 300:
            body = _default_2xx_body(req_kind, op, status)
        else:
            body = "envelope"
    kw = dict(
        kind="HTTP", req_kind=req_kind, capture=cap, status=status,
        detail=detail, body=body, echo=echo, op=op,
        batch_version=overrides.pop("batch_version", 1),
    )
    if req_kind == "CREATE" and status == 200 and body == "replay":
        kw["replay_header"] = True
    if req_kind == "LOGOUT":
        kw["logout_binding_matches"] = overrides.pop(
            "logout_binding_matches", True)
    kw.update(overrides)
    return Event(**kw)


def transport_event(s: State, req_kind: str, *, capture=None) -> Event:
    req = get_req(s, req_kind)
    return Event(
        kind="TRANSPORT", req_kind=req_kind,
        capture=capture if capture is not None else (req.cap if req else None),
        transport=True,
    )


# ---------------------------------------------------------------------------
# High-level setup helpers
# ---------------------------------------------------------------------------


def to_active(r: Runner, binding: str = "B1") -> None:
    r.expect(local_event("INIT_DOCUMENT"), disposition="TRANSITION",
             rules_include=("S07",), label="init")
    r.expect(bootstrap_event(r.s, binding), disposition="TRANSITION",
             rules_include=("S04",), label="bootstrap-ok")
    r.check(r.s.session == "session_active" and r.s.binding == binding,
            "session did not become active with binding")


def to_form_modified(r: Runner, kind: str = "create", batch_id: str = "b1") -> None:
    if kind == "create":
        r.expect(local_event("OPEN_CREATE_FORM"), disposition="TRANSITION",
                 rules_include=("D01",), label="open-create")
    else:
        r.expect(local_event("OPEN_EDIT_FORM", batch_id=batch_id),
                 disposition="TRANSITION", rules_include=("D02",),
                 label="open-edit")
    r.expect(local_event("FIELD_CHANGED"), disposition="TRANSITION",
             rules_include=("D03",), label="field-change")


def to_create_submitting(r: Runner, action: str = "done") -> None:
    to_form_modified(r, "create")
    r.expect(local_event("SUBMIT_CREATE", action=action),
             disposition="TRANSITION", rules_include=("T01",),
             label="submit-create")


def to_create_uncertain(r: Runner) -> None:
    to_create_submitting(r)
    r.expect(transport_event(r.s, "CREATE"), disposition="TRANSITION",
             rules_include=("T07",), label="create-timeout")
    r.check(r.s.creation == "C_uncertain_unchecked",
            "expected C_uncertain_unchecked")


def queue_event(s: State, req_kind: str, items=("b1", "b2"),
                total_count: Optional[int] = None, **overrides) -> Event:
    if total_count is None:
        total_count = len(items)
    versions = overrides.pop("versions", tuple((x, 1) for x in items))
    return http_event(
        s, req_kind, status=200, body="revision_queue",
        items=tuple(items), total_count=total_count, versions=versions,
        **overrides,
    )


def to_revision_ready(r: Runner, counter_items=("b1", "b2")) -> None:
    if r.s.binding == "NONE":
        to_active(r)
    r.expect(local_event("REFRESH_REVISION_COUNTER"),
             disposition="TRANSITION", rules_include=("R01-REQUEST",),
             label="refresh-counter")
    r.expect(queue_event(r.s, "REV_COUNTER", items=counter_items),
             disposition="TRANSITION", rules_include=("R01",),
             label="counter-response")
    r.check(r.s.revision == "R_ready",
            "expected R_ready after counter response")


def to_revision_active(r: Runner, items=("b1", "b2")) -> None:
    to_revision_ready(r, counter_items=items)
    r.expect(local_event("REVISION_START"), disposition="TRANSITION",
             rules_include=("R02",), label="revision-start")
    r.expect(queue_event(r.s, "REV_START", items=items),
             disposition="TRANSITION", rules_include=("R03",),
             label="revision-start-response")
    r.check(r.s.revision == "R_active" and r.s.pass_items == tuple(items),
            "expected R_active with fixed snapshot")


def to_batch_inflight(r: Runner, op: str = "REVIEW", in_revision: bool = True,
                      batch_id: str = "", expected: int = 1) -> None:
    r.expect(local_event("SUBMIT_BATCH", op=op, in_revision=in_revision,
                         batch_id=batch_id, expected=expected),
             disposition="TRANSITION", rules_include=("M01",),
             label=f"submit-{op}")
