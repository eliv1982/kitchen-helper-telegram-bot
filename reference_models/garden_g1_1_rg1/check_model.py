"""R3.4 machine checker for the Garden G1.1 RG-1 reference model.

Checks:
  * independent mandatory transition/effect oracle;
  * determinism AND applicable-rule uniqueness;
  * bounded reachability with trace-history captures (no synthetic stale flag);
  * state/transition invariants (identity, binding/draft/operation isolation,
    deferred contexts, counters, ready-card validity, no automatic POST);
  * full raw response catalogue at every reachable state;
  * HTTP catalogue / validation order / Q1-Q17 checks;
  * server transaction, independent same-user sessions and logout checks;
  * 15 real-model/invariant fault-injection negative controls;
  * mandatory transition/effect coverage (state count is not the criterion).

Standard library only.  Bounded exploration is not a mathematical proof.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, deque
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from unittest.mock import patch

import garden_rg1_http as H
import garden_rg1_model as M
import garden_rg1_oracle as ORACLE
import garden_rg1_scenarios as S
from garden_rg1_model import (
    BATCH_ACTIVE_STATES, BATCH_STATES, BINDINGS, CREATION_RESOLVED,
    CREATION_STATES, CREATION_UNRESOLVED, DRAFT_STATES, REJECT,
    REVISION_STATES, TRANSITION, COALESCE, IGNORE_STALE, State, Event,
    StepResult, initial_state, get_req, step, capture_matches,
)
import scenario_support as SS
from scenario_support import ScenarioFailure

YEAR_ALPHABET = (2026, 2027)


# ---------------------------------------------------------------------------
# Local events
# ---------------------------------------------------------------------------


def local_events_for(s: State) -> list[Event]:
    evs = [
        Event(kind="LOCAL", name="INIT_DOCUMENT"),
        Event(kind="LOCAL", name="F5_NEW_DOCUMENT"),
        Event(kind="LOCAL", name="PAGESHOW_PERSISTED"),
        Event(kind="LOCAL", name="LIFECYCLE_REVALIDATE"),
        Event(kind="LOCAL", name="EXPLICIT_RETRY_BOOTSTRAP"),
        Event(kind="LOCAL", name="EXPLICIT_NEW_LOGIN"),
        Event(kind="LOCAL", name="AUTH_LOGOUT_204_OBSERVED"),
        Event(kind="LOCAL", name="LOGOUT_START"),
        Event(kind="LOCAL", name="OPEN_CREATE_FORM"),
        Event(kind="LOCAL", name="OPEN_EDIT_FORM", batch_id="b1"),
        Event(kind="LOCAL", name="FIELD_CHANGED"),
        Event(kind="LOCAL", name="FIELDS_REVERTED"),
        Event(kind="LOCAL", name="CLOSE_DRAFT"),
        Event(kind="LOCAL", name="CONFIRM_CLOSE_DRAFT"),
        Event(kind="LOCAL", name="CANCEL_CLOSE_DRAFT"),
        Event(kind="LOCAL", name="SUBMIT_CREATE", action="done"),
        Event(kind="LOCAL", name="SUBMIT_CREATE", action="more"),
        Event(kind="LOCAL", name="LOOKUP_CREATE"),
        Event(kind="LOCAL", name="CREATE_RETRY"),
        Event(kind="LOCAL", name="CANCEL_CREATE"),
        Event(kind="LOCAL", name="OUTCOME_SHOWN"),
        Event(kind="LOCAL", name="SUBMIT_BATCH", op="PATCH",
              in_revision=False, batch_id="b1", expected=1,
              payload="patch-payload"),
        Event(kind="LOCAL", name="SUBMIT_BATCH", op="PATCH",
              in_revision=False, batch_id="b2", expected=1,
              payload="patch-payload-b2"),
        Event(kind="LOCAL", name="SUBMIT_BATCH", op="REVIEW",
              in_revision=False, batch_id="b1", expected=1),
        Event(kind="LOCAL", name="SUBMIT_BATCH", op="PATCH",
              in_revision=True, expected=1, payload="patch-payload-rev"),
        Event(kind="LOCAL", name="SUBMIT_BATCH", op="REVIEW",
              in_revision=True, expected=1),
        Event(kind="LOCAL", name="SUBMIT_BATCH", op="DELETE",
              in_revision=True, expected=1),
        Event(kind="LOCAL", name="SUBMIT_BATCH", op="DELETE",
              in_revision=False, batch_id="b1", expected=1),
        # R3.4 SC-DEL-01 non-empty DELETE body commands must be rejected
        # without sending a request or losing reconciliation context.
        Event(kind="LOCAL", name="SUBMIT_BATCH", op="DELETE",
              in_revision=True, expected=1, payload="{}"),
        Event(kind="LOCAL", name="SUBMIT_BATCH", op="DELETE",
              in_revision=False, batch_id="b1", expected=1, payload="{}"),
        Event(kind="LOCAL", name="DELETE_EXHAUSTED", payload="{}"),
        # R3 invalid expected_version range events (must be REJECT/no rule)
        Event(kind="LOCAL", name="SUBMIT_BATCH", op="PATCH",
              in_revision=False, batch_id="b1", expected=0),
        Event(kind="LOCAL", name="SUBMIT_BATCH", op="PATCH",
              in_revision=False, batch_id="b1", expected=2147483648),
        Event(kind="LOCAL", name="DELETE_EXHAUSTED"),
        Event(kind="LOCAL", name="RECONCILE_EXPLICIT"),
        Event(kind="LOCAL", name="RECONCILE_EXPLICIT", batch_id="b1"),
        Event(kind="LOCAL", name="RECONCILE_EXPLICIT", batch_id="b2"),
        Event(kind="LOCAL", name="RETRY_BATCH_AFTER_RECONCILE"),
        Event(kind="LOCAL", name="RETRY_BATCH_AFTER_RECONCILE",
              op="DELETE"),
        Event(kind="LOCAL", name="RETRY_BATCH_AFTER_RECONCILE",
              payload="{}"),
        Event(kind="LOCAL", name="RETRY_BATCH_AFTER_RECONCILE",
              op="DELETE", payload="{}"),
        Event(kind="LOCAL", name="DISCARD_BATCH_CONTEXT"),
        Event(kind="LOCAL", name="SKIP_BATCH"),
        Event(kind="LOCAL", name="FINISH_REVISION"),
        Event(kind="LOCAL", name="RETURN_TO_SKIPPED"),
        Event(kind="LOCAL", name="REVISION_START"),
        Event(kind="LOCAL", name="REFRESH_REVISION_COUNTER"),
        Event(kind="LOCAL", name="REQUEST_LIST", filter_tag="all"),
        Event(kind="LOCAL", name="REQUEST_LIST", filter_tag="unreviewed"),
        Event(kind="LOCAL", name="REQUEST_LIST", filter_tag="zero"),
        Event(kind="LOCAL", name="REQUEST_SUGGESTIONS",
              filter_tag="culture"),
        Event(kind="LOCAL", name="REQUEST_SUGGESTIONS",
              filter_tag="variety"),
        Event(kind="LOCAL", name="EXTERNAL_CHANGE_DETECTED",
              affects_current=False, batch_id="b3"),
        Event(kind="LOCAL", name="EXTERNAL_CHANGE_DETECTED",
              affects_current=True, batch_id="b1"),
    ]
    for y in YEAR_ALPHABET:
        if y != s.local_year:
            evs.append(Event(kind="LOCAL", name="YEAR_CHANGED", new_year=y))
    return evs


# ---------------------------------------------------------------------------
# HTTP response event builders
# ---------------------------------------------------------------------------


def make_http(s: State, req_kind: str, *, capture=None, status: int = 200,
              detail: str = "", body: Optional[str] = None,
              echo: str = "match", op: str = "", bootstrap_binding: str = "B1",
              logout_binding_matches: bool = True,
              gst_header_matches_body: bool = True,
              error_has_gst: bool = False, transport: bool = False,
              replay_header: Optional[bool] = None, lookup_status: str = "",
              items=(), total_count: int = -1, versions=(),
              batch_version: int = 1, reviewed_outside: bool = False,
              filter_tag: str = "", has_set_cookie: bool = False) -> Event:
    req = get_req(s, req_kind)
    cap = capture if capture is not None else (req.cap if req else None)
    if not op and req is not None:
        op = req.cap.op
    if body is None:
        if transport:
            body = "envelope"
        elif 200 <= status < 300:
            if req_kind == "BOOTSTRAP":
                body = "bootstrap"
            elif req_kind == "CREATE":
                body = "created" if status == 201 else "replay"
            elif req_kind == "BATCH":
                body = "empty" if op == "DELETE" else "batch"
            elif req_kind == "LOOKUP":
                body = "lookup"
            elif req_kind in ("REV_START", "REV_COUNTER"):
                body = "revision_queue"
            elif req_kind == "LOGOUT":
                body = "logout"
            elif req_kind == "LIST":
                body = "list"
            elif req_kind == "SUGGESTIONS":
                body = "suggestions"
            else:
                body = "envelope"
        else:
            body = "envelope"
    if replay_header is None:
        replay_header = (req_kind == "CREATE" and status == 200
                         and body == "replay")
    return Event(
        kind="TRANSPORT" if transport else "HTTP", req_kind=req_kind,
        capture=cap, status=status, detail=detail, body=body, echo=echo,
        error_has_gst=error_has_gst, replay_header=replay_header,
        lookup_status=lookup_status, transport=transport,
        bootstrap_binding=bootstrap_binding,
        gst_header_matches_body=gst_header_matches_body,
        logout_binding_matches=logout_binding_matches,
        has_set_cookie=has_set_cookie, op=op, items=tuple(items),
        total_count=total_count, versions=tuple(versions),
        batch_version=batch_version, reviewed_outside=reviewed_outside,
        filter_tag=filter_tag,
    )


def graph_response_events(s: State) -> list[Event]:
    evs: list[Event] = []
    kinds = {r.kind for r in s.reqs}
    if "BOOTSTRAP" in kinds:
        evs += [make_http(s, "BOOTSTRAP", status=200, bootstrap_binding=b)
                for b in ("B1", "B2")]
        evs += [
            make_http(s, "BOOTSTRAP", status=401,
                      detail="not_authenticated"),
            make_http(s, "BOOTSTRAP", status=400, detail="invalid_query",
                      body="envelope"),
            make_http(s, "BOOTSTRAP", status=503,
                      detail="temporarily_unavailable"),
            make_http(s, "BOOTSTRAP", status=200, body="garbage"),
            make_http(s, "BOOTSTRAP", status=200, body="bootstrap",
                      gst_header_matches_body=False),
            make_http(s, "BOOTSTRAP", transport=True),
        ]
    if "CREATE" in kinds:
        evs += [
            make_http(s, "CREATE", status=201),
            make_http(s, "CREATE", status=200, body="replay"),
            make_http(s, "CREATE", status=201, echo="mismatch"),
            make_http(s, "CREATE", status=400, detail="invalid_request"),
            make_http(s, "CREATE", status=400, detail="invalid_query"),
            make_http(s, "CREATE", status=403, detail="forbidden_origin"),
            make_http(s, "CREATE", status=409,
                      detail="garden_seed_batch_key_reused"),
            make_http(s, "CREATE", status=409,
                      detail="garden_seed_batch_deleted"),
            make_http(s, "CREATE", status=401, detail="not_authenticated"),
            make_http(s, "CREATE", status=500, detail="internal_error"),
            make_http(s, "CREATE", status=503,
                      detail="temporarily_unavailable"),
            make_http(s, "CREATE", status=503,
                      detail="temporarily_unavailable", body="garbage"),
            make_http(s, "CREATE", status=502, detail="internal_error"),
            make_http(s, "CREATE", transport=True),
        ]
    if "LOOKUP" in kinds:
        evs += [make_http(s, "LOOKUP", status=200, lookup_status=x)
                for x in ("found", "deleted", "key_reused", "not_found")]
        evs += [
            make_http(s, "LOOKUP", status=200, lookup_status="found",
                      echo="mismatch"),
            make_http(s, "LOOKUP", status=401, detail="not_authenticated"),
            make_http(s, "LOOKUP", status=400, detail="invalid_query"),
            make_http(s, "LOOKUP", status=500, detail="internal_error"),
            make_http(s, "LOOKUP", status=503,
                      detail="temporarily_unavailable"),
            make_http(s, "LOOKUP", status=200, body="garbage",
                      lookup_status="found"),
            make_http(s, "LOOKUP", transport=True),
        ]
        evs += [make_http(s, "LOOKUP", status=200, lookup_status="found",
                          batch_version=v)
                for v in (0, True, 1.0, "1", None, 2147483648)]
    if "BATCH" in kinds:
        op = get_req(s, "BATCH").cap.op
        ok = 204 if op == "DELETE" else 200
        evs += [
            make_http(s, "BATCH", status=ok, op=op),
            make_http(s, "BATCH", status=ok, op=op, echo="mismatch"),
            make_http(s, "BATCH", status=401, detail="not_authenticated",
                      op=op),
            make_http(s, "BATCH", status=400, detail="invalid_request",
                      op=op),
            make_http(s, "BATCH", status=403, detail="forbidden_origin",
                      op=op),
            make_http(s, "BATCH", status=404,
                      detail="garden_seed_batch_not_found", op=op),
            make_http(s, "BATCH", status=409,
                      detail="garden_seed_batch_conflict", op=op),
            make_http(s, "BATCH", status=409,
                      detail="garden_seed_batch_version_exhausted", op=op),
            make_http(s, "BATCH", status=500, detail="internal_error",
                      op=op),
            make_http(s, "BATCH", status=503,
                      detail="temporarily_unavailable", op=op),
            make_http(s, "BATCH", status=502, detail="internal_error",
                      op=op),
            make_http(s, "BATCH", transport=True),
        ]
    if "RECONCILE" in kinds:
        evs += [
            make_http(s, "RECONCILE", status=200, body="batch",
                      batch_version=2, op="REVIEW"),
            make_http(s, "RECONCILE", status=200, body="batch",
                      batch_version=4, reviewed_outside=True, op="REVIEW"),
            make_http(s, "RECONCILE", status=200, body="batch",
                      batch_version=0, op="REVIEW"),
            make_http(s, "RECONCILE", status=200, body="batch",
                      batch_version=2147483648, op="REVIEW"),
            make_http(s, "RECONCILE", status=200, body="batch",
                      batch_version=2147483647, op="REVIEW"),
            make_http(s, "RECONCILE", status=404,
                      detail="garden_seed_batch_not_found", op="REVIEW"),
            make_http(s, "RECONCILE", status=400, detail="invalid_query",
                      op="REVIEW"),
            make_http(s, "RECONCILE", status=500, detail="internal_error",
                      op="REVIEW"),
            make_http(s, "RECONCILE", status=503,
                      detail="temporarily_unavailable", op="REVIEW"),
            make_http(s, "RECONCILE", status=200, body="batch",
                      echo="mismatch", op="REVIEW"),
            make_http(s, "RECONCILE", status=401,
                      detail="not_authenticated", op="REVIEW"),
            make_http(s, "RECONCILE", status=200, body="garbage",
                      op="REVIEW"),
            make_http(s, "RECONCILE", transport=True),
        ]
    for rk in ("REV_START", "REV_COUNTER"):
        if rk in kinds:
            evs += [
                make_http(s, rk, status=200, body="revision_queue",
                          items=("b1", "b2"), total_count=2,
                          versions=(("b1", 1), ("b2", 1))),
                make_http(s, rk, status=200, body="revision_queue",
                          items=(), total_count=0, versions=()),
                make_http(s, rk, status=200, body="revision_queue",
                          items=("b1",), total_count=2,
                          versions=(("b1", 1),)),
                make_http(s, rk, status=400, detail="invalid_query"),
                make_http(s, rk, status=500, detail="internal_error"),
                make_http(s, rk, status=503,
                          detail="temporarily_unavailable"),
                make_http(s, rk, status=200, body="revision_queue",
                          echo="mismatch", items=("b1",), total_count=1,
                          versions=(("b1", 1),)),
                make_http(s, rk, status=401, detail="not_authenticated"),
                make_http(s, rk, transport=True),
            ]
            for bad in (0, True, 1.0, "1", None, 2147483648):
                evs.append(make_http(
                    s, rk, status=200, body="revision_queue",
                    items=("b1", "b2"), total_count=2,
                    versions=(("b1", 1), ("b2", bad))))
            evs.append(make_http(
                s, rk, status=200, body="revision_queue",
                items=("b1", "b2"), total_count=2,
                versions=(("b1", 1),)))
    if "LOGOUT" in kinds:
        evs += [
            make_http(s, "LOGOUT", status=200, body="logout"),
            make_http(s, "LOGOUT", status=200, body="logout",
                      logout_binding_matches=False),
            make_http(s, "LOGOUT", status=400, detail="invalid_request"),
            make_http(s, "LOGOUT", status=400, detail="invalid_query"),
            make_http(s, "LOGOUT", status=403, detail="forbidden_origin"),
            make_http(s, "LOGOUT", status=503,
                      detail="temporarily_unavailable"),
            make_http(s, "LOGOUT", status=401, detail="not_authenticated"),
            make_http(s, "LOGOUT", status=409,
                      detail="garden_session_changed"),
            make_http(s, "LOGOUT", status=400,
                      detail="garden_session_required"),
            make_http(s, "LOGOUT", status=500, detail="internal_error"),
            make_http(s, "LOGOUT", status=502, detail="internal_error"),
            make_http(s, "LOGOUT", status=200, body="garbage"),
            make_http(s, "LOGOUT", status=200, body="logout",
                      echo="mismatch"),
            make_http(s, "LOGOUT", transport=True),
        ]
    if "LIST" in kinds:
        evs += [
            make_http(s, "LIST", status=200, body="list"),
            make_http(s, "LIST", status=200, body="list", echo="mismatch"),
            make_http(s, "LIST", status=400, detail="invalid_query"),
            make_http(s, "LIST", status=401, detail="not_authenticated"),
            make_http(s, "LIST", status=500, detail="internal_error"),
            make_http(s, "LIST", status=503,
                      detail="temporarily_unavailable"),
            make_http(s, "LIST", status=200, body="garbage"),
            make_http(s, "LIST", transport=True),
        ]
    if "SUGGESTIONS" in kinds:
        evs += [
            make_http(s, "SUGGESTIONS", status=200, body="suggestions"),
            make_http(s, "SUGGESTIONS", status=200, body="suggestions",
                      echo="mismatch"),
            make_http(s, "SUGGESTIONS", status=400, detail="invalid_query"),
            make_http(s, "SUGGESTIONS", status=401,
                      detail="not_authenticated"),
            make_http(s, "SUGGESTIONS", status=500, detail="internal_error"),
            make_http(s, "SUGGESTIONS", status=503,
                      detail="temporarily_unavailable"),
            make_http(s, "SUGGESTIONS", status=200, body="garbage"),
            make_http(s, "SUGGESTIONS", transport=True),
        ]
    return evs


def full_response_events(s: State) -> list[Event]:
    """Exhaustive raw catalogue for active requests (no artificial stale
    variants; historical captures are supplied separately from trace history)."""
    evs: list[Event] = []
    for r in s.reqs:
        k = r.kind
        op = r.cap.op if k == "BATCH" else ""
        if k == "BOOTSTRAP":
            evs += [
                make_http(s, k, status=200, bootstrap_binding="B1"),
                make_http(s, k, status=200, bootstrap_binding="B2"),
                make_http(s, k, status=200, body="bootstrap",
                          gst_header_matches_body=False),
                make_http(s, k, status=200, body="garbage"),
                make_http(s, k, status=401, detail="not_authenticated"),
                make_http(s, k, status=401, body="garbage"),
                make_http(s, k, status=400, detail="invalid_query"),
                make_http(s, k, status=401, detail="not_authenticated",
                          error_has_gst=True),
                make_http(s, k, status=400, detail="invalid_query",
                          body="garbage"),
                make_http(s, k, status=500, detail="internal_error"),
                make_http(s, k, status=503,
                          detail="temporarily_unavailable"),
                make_http(s, k, status=502, detail="internal_error"),
                make_http(s, k, transport=True),
            ]
            continue
        route = H.ROUTE_BY_REQUEST_KIND[op if k == "BATCH" else k]
        if route == H.ROUTE_CREATE:
            succ = [
                make_http(s, k, status=201, body="created"),
                make_http(s, k, status=200, body="replay"),
                make_http(s, k, status=200, body="replay",
                          replay_header=False),
                make_http(s, k, status=201, body="created", echo="missing"),
                make_http(s, k, status=201, body="created", echo="mismatch"),
                make_http(s, k, status=201, body="created", echo="duplicate"),
                make_http(s, k, status=201, body="garbage"),
            ]
        elif route == H.ROUTE_REQUESTS:
            succ = [make_http(s, k, status=200, body="lookup",
                              lookup_status=st)
                    for st in ("found", "deleted", "key_reused", "not_found")]
            succ += [
                make_http(s, k, status=200, body="lookup",
                          lookup_status="found", echo="mismatch"),
                make_http(s, k, status=200, body="garbage",
                          lookup_status="found"),
                make_http(s, k, status=200, body="lookup",
                          lookup_status="bogus"),
            ]
            succ += [make_http(s, k, status=200, body="lookup",
                               lookup_status="found", batch_version=v)
                     for v in (0, True, 1.0, "1", None, 2147483648)]
        elif route in (H.ROUTE_PATCH, H.ROUTE_REVIEW):
            succ = [
                make_http(s, k, status=200, body="batch", op=op),
                make_http(s, k, status=200, body="batch", op=op,
                          echo="missing"),
                make_http(s, k, status=200, body="garbage", op=op),
                make_http(s, k, status=201, body="batch", op=op),
            ]
        elif route == H.ROUTE_DELETE:
            succ = [
                make_http(s, k, status=204, body="empty", op="DELETE"),
                make_http(s, k, status=204, body="empty", op="DELETE",
                          echo="mismatch"),
                make_http(s, k, status=204, body="batch", op="DELETE"),
                make_http(s, k, status=200, body="envelope", op="DELETE"),
            ]
        elif route == H.ROUTE_CARD:
            succ = [
                make_http(s, k, status=200, body="batch", op=op),
                make_http(s, k, status=200, body="batch", op=op,
                          echo="mismatch"),
                make_http(s, k, status=200, body="batch", op=op,
                          batch_version=0),
                make_http(s, k, status=200, body="batch", op=op,
                          batch_version=2147483648),
                make_http(s, k, status=200, body="garbage", op=op),
            ]
        elif route == H.ROUTE_QUEUE:
            succ = [
                make_http(s, k, status=200, body="revision_queue",
                          items=("b1", "b2"), total_count=2,
                          versions=(("b1", 1), ("b2", 1))),
                make_http(s, k, status=200, body="revision_queue",
                          items=(), total_count=0, versions=()),
                make_http(s, k, status=200, body="revision_queue",
                          items=("b1",), total_count=2,
                          versions=(("b1", 1),)),
                make_http(s, k, status=200, body="revision_queue",
                          echo="mismatch", items=("b1",), total_count=1,
                          versions=(("b1", 1),)),
                make_http(s, k, status=200, body="garbage"),
            ]
            succ += [make_http(s, k, status=200, body="revision_queue",
                               items=("b1", "b2"), total_count=2,
                               versions=(("b1", 1), ("b2", bad)))
                     for bad in (0, True, 1.0, "1", None, 2147483648)]
            succ.append(make_http(
                s, k, status=200, body="revision_queue",
                items=("b1", "b2"), total_count=2,
                versions=(("b1", 1),)))
        elif route == H.ROUTE_LOGOUT:
            succ = [
                make_http(s, k, status=200, body="logout"),
                make_http(s, k, status=200, body="logout",
                          logout_binding_matches=False),
                make_http(s, k, status=200, body="logout", echo="mismatch"),
                make_http(s, k, status=200, body="garbage"),
                make_http(s, k, status=201, body="logout"),
            ]
        elif route == H.ROUTE_LIST:
            succ = [
                make_http(s, k, status=200, body="list"),
                make_http(s, k, status=200, body="list", echo="mismatch"),
                make_http(s, k, status=200, body="garbage"),
                make_http(s, k, status=201, body="list"),
            ]
        elif route == H.ROUTE_SUGGESTIONS:
            succ = [
                make_http(s, k, status=200, body="suggestions"),
                make_http(s, k, status=200, body="suggestions",
                          echo="mismatch"),
                make_http(s, k, status=200, body="garbage"),
                make_http(s, k, status=201, body="suggestions"),
            ]
        else:
            succ = []
        evs += succ
        for detail, spec in H.ERROR_CATALOG.items():
            evs.append(make_http(s, k, status=spec.status, detail=detail,
                                 body="envelope", op=op))
        evs += [
            make_http(s, k, status=401, body="garbage", op=op),
            make_http(s, k, status=401, detail="not_authenticated",
                      body="garbage", op=op),
            make_http(s, k, status=401, detail="not_authenticated",
                      error_has_gst=True, op=op),
            make_http(s, k, status=400, detail="invalid_query",
                      body="garbage", op=op),
            make_http(s, k, status=404, body="garbage", op=op),
            make_http(s, k, status=405, body="garbage", op=op),
            make_http(s, k, status=302, body="garbage", op=op),
            make_http(s, k, status=502, detail="internal_error", op=op),
            make_http(s, k, status=503, detail="temporarily_unavailable",
                      body="garbage", op=op),
            make_http(s, k, status=504, detail="internal_error", op=op),
            make_http(s, k, transport=True, op=op),
        ]
    return evs


# ---------------------------------------------------------------------------
# Trace-history captures (no synthetic stale flag)
# ---------------------------------------------------------------------------


def active_pairs(s: State) -> frozenset:
    return frozenset((r.kind, r.cap) for r in s.reqs)


def historical_events(s: State, history: frozenset) -> list[Event]:
    """Build delayed/redelivered responses for captures actually issued along
    the reachable trace history, excluding identities currently active."""
    active_ids = {(r.kind, r.cap.request_id) for r in s.reqs}
    by_kind: dict[str, dict[int, object]] = {}
    for kind, cap in history:
        if (kind, cap.request_id) in active_ids:
            continue
        if cap.request_id <= 0:
            continue
        by_kind.setdefault(kind, {})[cap.request_id] = cap
    evs: list[Event] = []
    for kind, caps in by_kind.items():
        ordered = sorted(caps.items(), key=lambda kv: kv[0])[-2:]
        for _rid, cap in ordered:
            if kind == "BOOTSTRAP":
                b = cap.binding if cap.binding in ("B1", "B2") else "B1"
                evs += [
                    make_http(s, kind, capture=cap, status=200,
                              bootstrap_binding=b),
                    make_http(s, kind, capture=cap, status=401,
                              detail="not_authenticated"),
                ]
            elif kind == "CREATE":
                evs += [
                    make_http(s, kind, capture=cap, status=201,
                              body="created"),
                    make_http(s, kind, capture=cap, status=409,
                              detail="garden_seed_batch_key_reused"),
                    make_http(s, kind, capture=cap, status=400,
                              detail="invalid_request"),
                ]
            elif kind == "LOOKUP":
                evs += [
                    make_http(s, kind, capture=cap, status=200,
                              lookup_status="not_found"),
                    make_http(s, kind, capture=cap, status=200,
                              lookup_status="found"),
                ]
            elif kind == "BATCH":
                op = cap.op or "REVIEW"
                st = 204 if op == "DELETE" else 200
                body = "empty" if op == "DELETE" else "batch"
                evs += [
                    make_http(s, kind, capture=cap, status=st, body=body,
                              op=op),
                    make_http(s, kind, capture=cap, status=409,
                              detail="garden_seed_batch_conflict", op=op),
                    make_http(s, kind, capture=cap, status=400,
                              detail="invalid_request", op=op),
                ]
            elif kind == "RECONCILE":
                evs += [
                    make_http(s, kind, capture=cap, status=200, body="batch",
                              batch_version=2, op=cap.op or "REVIEW"),
                    make_http(s, kind, capture=cap, status=404,
                              detail="garden_seed_batch_not_found",
                              op=cap.op or "REVIEW"),
                ]
            elif kind in ("REV_START", "REV_COUNTER"):
                evs += [
                    make_http(s, kind, capture=cap, status=200,
                              body="revision_queue", items=("b1", "b2"),
                              total_count=2,
                              versions=(("b1", 1), ("b2", 1))),
                    make_http(s, kind, capture=cap, status=500,
                              detail="internal_error"),
                ]
            elif kind == "LOGOUT":
                evs += [
                    make_http(s, kind, capture=cap, status=200,
                              body="logout"),
                    make_http(s, kind, capture=cap, status=400,
                              detail="invalid_request"),
                ]
            elif kind == "LIST":
                evs += [make_http(s, kind, capture=cap, status=200,
                                  body="list")]
            elif kind == "SUGGESTIONS":
                evs += [make_http(s, kind, capture=cap, status=200,
                                  body="suggestions")]
    return evs


# ---------------------------------------------------------------------------
# Invariants
# ---------------------------------------------------------------------------



def _operation_issues(operation, *, state: State, batch_id: str, op: str,
                      op_id: int, payload: str, draft_id: int = None,
                      draft_rev: int = None, where: str = "") -> list[str]:
    out: list[str] = []
    if operation is None:
        return out
    if operation.binding != state.binding:
        out.append(f"{where}: operation binding differs from session binding")
    if operation.batch_id != batch_id:
        out.append(f"{where}: operation batch_id mismatch")
    if operation.op != op:
        out.append(f"{where}: operation type mismatch")
    if operation.op_id != op_id or operation.op_id <= 0:
        out.append(f"{where}: operation op_id mismatch/invalid")
    if operation.payload != payload:
        out.append(f"{where}: operation payload mismatch")
    if operation.op not in ("PATCH", "REVIEW", "DELETE"):
        out.append(f"{where}: invalid operation type")
    if operation.op == "DELETE" and operation.payload != "":
        out.append(f"{where}: DELETE OperationContext payload must be empty "
                   "(SC-DEL-01)")
    if operation.draft_id < 0 or operation.draft_rev < 0:
        out.append(f"{where}: negative operation draft identity")
    if operation.draft_id == 0 and operation.draft_rev != 0:
        out.append(f"{where}: operation draft rev without draft id")
    if draft_id is not None and operation.draft_id != draft_id:
        out.append(f"{where}: operation draft_id mismatch")
    if draft_rev is not None and operation.draft_rev != draft_rev:
        out.append(f"{where}: operation draft_rev mismatch")
    return out


def invariant_violations(s: State) -> list[str]:
    v: list[str] = []
    if s.session not in M.SESSION_STATES:
        v.append(f"bad session {s.session}")
    if s.draft not in DRAFT_STATES:
        v.append(f"bad draft {s.draft}")
    if s.creation not in CREATION_STATES:
        v.append(f"bad creation {s.creation}")
    if s.batch not in BATCH_STATES:
        v.append(f"bad batch {s.batch}")
    if s.revision not in REVISION_STATES:
        v.append(f"bad revision {s.revision}")
    if s.binding not in BINDINGS:
        v.append(f"bad binding {s.binding}")

    kinds = [r.kind for r in s.reqs]
    if len(kinds) != len(set(kinds)):
        v.append("duplicate active request kind")
    req_ids = [r.cap.request_id for r in s.reqs]
    if any(x <= 0 for x in req_ids) or len(req_ids) != len(set(req_ids)):
        v.append("active request ids must be positive and unique")
    for r in s.reqs:
        if r.cap.generation != s.generation:
            v.append(f"{r.kind} generation mismatch")
        if r.cap.bootstrap_epoch != s.bootstrap_epoch:
            v.append(f"{r.kind} bootstrap_epoch mismatch")
        if r.cap.binding != s.binding:
            v.append(f"{r.kind} binding mismatch")
    kset = set(kinds)
    if s.session == "session_revalidating":
        if not kset <= {"BOOTSTRAP"}:
            v.append(f"unexpected requests while revalidating: {kset}")
    elif s.session == "session_logging_out":
        if kset != {"LOGOUT"}:
            v.append(f"logging_out must have only LOGOUT, got {kset}")
    elif s.session == "session_active":
        if kset & {"BOOTSTRAP", "LOGOUT"}:
            v.append(f"bootstrap/logout request in active: {kset}")
        if s.binding == "NONE" and kset:
            v.append("protected request without binding")
    else:
        if kset:
            v.append(f"requests in {s.session}: {kset}")

    active = s.session == "session_active"
    quarantined = s.session in ("session_revalidating", "session_logging_out")
    if s.list_filter not in ("all", "unreviewed", "zero"):
        v.append("bad list_filter")
    if s.list_refresh_pending and not isinstance(s.list_refresh_pending, bool):
        v.append("bad list_refresh_pending")
    if s.session == "signed_out":
        if s.binding != "NONE":
            v.append("signed_out must have binding NONE")
        if (s.draft != "draft_none" or s.creation != "C_idle"
                or s.batch != "M_idle" or s.revision != "R_none"
                or s.recon is not None or s.catalog_counter is not None
                or s.deferred != () or s.list_filter != "all"
                or s.list_refresh_pending or s.counter_refresh_pending):
            v.append("signed_out must have all contexts cleared")
    if s.session == "session_initial":
        if (s.draft != "draft_none" or s.creation != "C_idle"
                or s.batch != "M_idle" or s.revision != "R_none"
                or s.recon is not None or s.reqs or s.deferred != ()):
            v.append("initial state must be empty")
    if active:
        if s.binding == "NONE":
            v.append("active state without binding")
        if s.draft == "draft_suspended":
            v.append("suspended draft visible in active state")
        if s.creation == "C_revalidating_pending":
            v.append("quarantined creation visible in active state")
        if s.batch == "M_revalidating_pending":
            v.append("quarantined batch visible in active state")
        if s.revision == "R_suspended":
            v.append("suspended revision visible in active state")
    if active and (s.list_refresh_pending or s.counter_refresh_pending):
        v.append("pending refresh obligation in active state")
    if s.session == "session_initial" and (
            s.list_refresh_pending or s.counter_refresh_pending):
        v.append("pending refresh in initial state")
    if quarantined:
        if s.draft not in ("draft_none", "draft_suspended"):
            v.append("draft not quarantined")
        if s.creation in CREATION_UNRESOLVED and \
                s.creation != "C_revalidating_pending":
            v.append("unresolved creation not quarantined")
        if s.batch in BATCH_ACTIVE_STATES:
            v.append("batch context not quarantined")
        if s.revision not in ("R_none", "R_suspended"):
            v.append("revision not quarantined")

    # Draft
    if s.draft == "draft_none":
        if (s.draft_id != 0 or s.draft_owner != "" or s.draft_kind != ""
                or s.draft_content_rev != 0):
            v.append("draft_none with residual fields")
    else:
        if s.draft_id == 0 or s.draft_owner != s.binding:
            v.append("draft without own binding/id")
        if s.draft_content_rev < 0:
            v.append("negative draft content rev")
        if s.draft == "draft_suspended" and s.draft_resume not in (
                "clean", "modified", "confirm"):
            v.append("suspended draft without resume")

    # Creation
    if s.creation == "C_idle":
        if (s.create_key or s.create_fp or s.create_owner
                or s.create_op_id or s.create_draft_id
                or s.create_draft_content_rev or s.create_retry_right):
            v.append("C_idle with residual intent fields")
    else:
        if (not s.create_key or not s.create_fp or not s.create_owner
                or s.create_op_id <= 0):
            v.append(f"{s.creation} without intent identity")
        if s.create_owner != s.binding:
            v.append("creation owner differs from binding")
        if s.create_retry_right and s.creation != "C_lookup_not_found_ready":
            v.append("retry right outside lookup_not_found_ready")
        if (s.create_draft_id == 0) != (s.create_draft_content_rev == 0):
            if s.create_draft_id != 0 and s.create_draft_content_rev == 0:
                # a clean draft could have rev 0, but submit requires modified;
                # recovered intent has both zero.
                v.append("create draft content rev zero for submitted draft")
        if s.creation == "C_retrying" and "CREATE" not in kset:
            v.append("C_retrying without active CREATE request")
        if "CREATE" in kset and s.creation not in (
                "C_submitting_fresh", "C_retrying"):
            v.append("CREATE request outside submitting/retrying")

    # Batch
    if s.batch == "M_idle":
        if (s.batch_op or s.batch_id or s.batch_owner or s.batch_expected
                or s.batch_op_id or s.batch_draft_id
                or s.batch_draft_content_rev or s.batch_in_revision
                or s.batch_suspended_from or s.batch_payload):
            v.append("M_idle with residual batch fields")
    else:
        if s.batch_op not in ("PATCH", "REVIEW", "DELETE") or not s.batch_id:
            v.append(f"{s.batch} without op/batch id")
        if not H.valid_version(s.batch_expected):
            v.append("batch expected_version must be real int in 1..2147483647")
        if s.batch_op == "DELETE":
            if not H.valid_delete_wire(s.batch_payload, s.batch_expected):
                v.append("DELETE batch state violates SC-DEL-01 "
                         "(0-byte body / expected_version only in query)")
            if s.batch_payload != "":
                v.append("DELETE batch payload must be empty")
        if s.batch_owner != s.binding:
            v.append("batch owner differs from binding")
        if s.batch_op_id <= 0:
            v.append(f"{s.batch} without operation id")
        if s.batch_draft_id == 0 and s.batch_draft_content_rev != 0:
            v.append("batch draft rev without draft id")
        if s.batch_draft_id < 0 or s.batch_draft_content_rev < 0:
            v.append("negative batch draft identity")
        if s.batch == "M_revalidating_pending" and not s.batch_suspended_from:
            v.append("pending batch without suspended_from")
        if s.batch != "M_revalidating_pending" and s.batch_suspended_from:
            v.append("suspended_from on non-pending batch")
    if "BATCH" in kset and s.batch != "M_inflight":
        v.append("BATCH request outside M_inflight")
    if s.batch == "M_inflight" and "BATCH" not in kset:
        v.append("M_inflight without BATCH request")
    if s.batch in ("M_uncertain", "M_reconciling", "M_reconcile_ready") \
            and s.recon is None:
        v.append(f"{s.batch} without reconciliation context")
    if s.batch == "M_reconciling" and "RECONCILE" not in kset:
        v.append("M_reconciling without RECONCILE request")
    if s.batch == "M_uncertain" and s.recon is not None \
            and s.recon.phase != "required":
        v.append("M_uncertain with non-required recon")
    if s.batch == "M_reconcile_ready" and s.recon is not None \
            and s.recon.phase != "ready":
        v.append("M_reconcile_ready with non-ready recon")

    # Revision/pass
    if s.revision in ("R_none", "R_ready", "R_starting"):
        if (s.pass_id != 0 or s.pass_items or s.pass_skipped
                or s.pass_checked_items or s.pass_revisit_mode):
            v.append(f"{s.revision} with residual pass snapshot")
    if s.revision in ("R_active", "R_reconcile_required", "R_reconciling",
                      "R_reconcile_ready", "R_exhausted", "R_summary"):
        if not s.pass_id or not s.pass_items or s.pass_owner != s.binding:
            v.append(f"{s.revision} without fixed pass snapshot/owner")
        if s.pass_year <= 0:
            v.append("pass without fixed boundary year")
    if s.revision != "R_suspended" and s.revision_suspended_from:
        v.append("suspended_from on non-suspended revision")
    if s.revision == "R_suspended" and not s.revision_suspended_from:
        v.append("R_suspended without suspended_from")
    if s.revision == "R_starting" and "REV_START" not in kset:
        v.append("R_starting without REV_START request")
    if "REV_START" in kset and s.revision != "R_starting":
        v.append("REV_START request outside R_starting")
    if "REV_COUNTER" in kset and s.session != "session_active":
        v.append("REV_COUNTER request outside active session")
    if s.revision in M.REVISION_NEEDS_PASS or s.revision == "R_suspended":
        if s.pass_items:
            if s.pass_pos < 0 or s.pass_pos > len(s.pass_items):
                v.append("pass position out of range")
            if any(x not in s.pass_items for x in s.pass_skipped):
                v.append("skipped item outside snapshot")
            if any(x not in s.pass_items for x in s.pass_checked_items):
                v.append("checked item outside snapshot")
            if set(s.pass_skipped) & set(s.pass_checked_items):
                v.append("checked and skipped sets overlap")
            if len(set(s.pass_items)) != len(s.pass_items):
                v.append("duplicate batch in snapshot")
            if s.pass_pos < len(s.pass_items):
                cur = s.pass_items[s.pass_pos]
                if cur in s.pass_skipped or cur in s.pass_checked_items:
                    v.append("current position points at processed/skipped item")
    if s.catalog_counter is not None:
        if s.catalog_counter < 0 or s.counter_owner != s.binding \
                or s.counter_year != s.local_year:
            v.append("catalog counter metadata inconsistent")
    if s.pass_owner and s.pass_owner != s.binding:
        v.append("pass owner differs from binding")

    # Deferred contexts
    defids = [d.batch_id for d in s.deferred]
    if defids != sorted(set(defids)):
        v.append("deferred contexts not unique/sorted")
    for d in s.deferred:
        if not d.batch_id or d.op not in ("PATCH", "REVIEW", "DELETE") \
                or not d.trigger:
            v.append("malformed deferred context")
        if s.batch != "M_idle" and s.batch_id == d.batch_id:
            v.append("active batch context duplicates deferred batch")

    # Active reconciliation alignment / ready validity
    r = s.recon
    if s.revision in ("R_reconcile_required", "R_reconciling",
                      "R_reconcile_ready") and r is None:
        v.append(f"{s.revision} without reconciliation context")
    if r is not None:
        if r.origin not in ("R", "M"):
            v.append("bad recon origin")
        if (r.origin == "R") != r.in_revision:
            v.append("recon origin/in_revision mismatch")
        if r.phase not in ("required", "inflight", "ready"):
            v.append("bad recon phase")
        if not r.batch_id or r.op not in ("PATCH", "REVIEW", "DELETE"):
            v.append("recon without batch/op")
        if r.phase == "inflight" and "RECONCILE" not in kset:
            v.append("inflight recon without RECONCILE request")
        if r.phase == "required" and "RECONCILE" in kset:
            v.append("required recon with request in flight")
        if r.phase == "ready":
            if r.result == "batch":
                if not H.valid_version(r.actual_version):
                    v.append("ready card actual_version must be real int in 1..2147483647")
            elif r.result == "unavailable":
                if r.actual_version != 0:
                    v.append("unavailable recon with version")
            else:
                v.append("ready recon without result")
            ready_state_ok = (
                s.revision == "R_reconcile_ready"
                or s.batch == "M_reconcile_ready"
                or (s.revision == "R_suspended"
                    and s.revision_suspended_from == "R_reconcile_ready")
                or (s.batch == "M_revalidating_pending"
                    and s.batch_suspended_from == "M_reconcile_ready")
            )
            if not ready_state_ok:
                v.append("ready recon without ready state")
        if s.revision == "R_reconcile_ready":
            if r.phase != "ready" or r.origin != "R":
                v.append("R_reconcile_ready with wrong recon")
        if s.revision == "R_reconcile_required":
            if r.phase != "required" or r.origin != "R" \
                    or r.position != s.pass_pos \
                    or r.skipped != s.pass_skipped:
                v.append("R_reconcile_required context mismatch")
        if s.revision == "R_reconciling":
            if r.phase != "inflight" or r.origin != "R" \
                    or "RECONCILE" not in kset:
                v.append("R_reconciling context mismatch")
        if s.batch == "M_reconcile_ready" and r.phase != "ready":
            v.append("M_reconcile_ready with non-ready recon")
        if s.batch == "M_reconciling" and r.phase != "inflight":
            v.append("M_reconciling with non-inflight recon")
    if "RECONCILE" in kset:
        if r is None or r.phase != "inflight" or not (
                s.revision == "R_reconciling"
                or s.batch == "M_reconciling"):
            v.append("RECONCILE request outside reconciliation in flight")
    if s.revision in ("R_reconcile_ready", "R_reconciling",
                      "R_reconcile_required") and r is not None:
        if r.origin != "R" or not r.in_revision:
            v.append("revision reconciliation with wrong origin")

    # Read requests
    # R3.2 OperationContext identity/ownership invariants across lifecycle
    if s.batch == "M_idle":
        if s.batch_operation is not None:
            v.append("M_idle with residual batch operation context")
    elif s.batch_operation is None:
        v.append(f"{s.batch} without immutable OperationContext")
    else:
        v.extend(_operation_issues(
            s.batch_operation, state=s, batch_id=s.batch_id, op=s.batch_op,
            op_id=s.batch_op_id, payload=s.batch_payload,
            draft_id=s.batch_draft_id, draft_rev=s.batch_draft_content_rev,
            where="batch",
        ))
    for d in s.deferred:
        if d.operation is None:
            if d.op_id != 0 or d.payload != "":
                v.append("deferred context without OperationContext must be zero/empty fallback")
        else:
            v.extend(_operation_issues(
                d.operation, state=s, batch_id=d.batch_id, op=d.op,
                op_id=d.op_id, payload=d.payload, where="deferred",
            ))
    if r is not None:
        if r.operation is None:
            if r.op_id != 0 or r.payload != "":
                v.append("recon without OperationContext must be zero/empty fallback")
        else:
            v.extend(_operation_issues(
                r.operation, state=s, batch_id=r.batch_id, op=r.op,
                op_id=r.op_id, payload=r.payload, where="recon",
            ))
        if s.batch_operation is not None and s.batch_id == r.batch_id \
                and s.batch_operation != r.operation:
            v.append("batch and recon carry different OperationContext objects")
        for d in s.deferred:
            if d.batch_id == r.batch_id and d.operation is not None \
                    and r.operation is not None and d.operation != r.operation:
                v.append("deferred and recon carry different OperationContext objects")
    for rr in s.reqs:
        if rr.kind == "BATCH":
            if rr.cap.op == "DELETE" and not H.valid_delete_wire(
                    rr.cap.payload, rr.cap.expected):
                v.append("BATCH DELETE capture violates SC-DEL-01 "
                         "(strictly 0-byte body; expected_version in query)")
            if rr.cap.operation is None:
                v.append("BATCH capture without OperationContext")
            else:
                v.extend(_operation_issues(
                    rr.cap.operation, state=s, batch_id=rr.cap.batch_id,
                    op=rr.cap.op, op_id=rr.cap.op_id,
                    payload=rr.cap.payload, draft_id=rr.cap.draft_id,
                    draft_rev=rr.cap.draft_content_rev, where="BATCH capture",
                ))
                if s.batch_operation is None or rr.cap.operation != s.batch_operation:
                    v.append("BATCH capture OperationContext differs from batch state")
        elif rr.kind == "RECONCILE":
            expected_op = r.operation if r is not None else None
            if rr.cap.operation != expected_op:
                v.append("RECONCILE capture OperationContext differs from recon state")
            if rr.cap.operation is not None:
                v.extend(_operation_issues(
                    rr.cap.operation, state=s, batch_id=rr.cap.batch_id,
                    op=rr.cap.op, op_id=rr.cap.op_id,
                    payload=rr.cap.payload, draft_id=rr.cap.draft_id,
                    draft_rev=rr.cap.draft_content_rev,
                    where="RECONCILE capture",
                ))
            elif (rr.cap.op_id != 0 or rr.cap.payload != ""
                  or rr.cap.draft_id != 0 or rr.cap.draft_content_rev != 0):
                v.append("RECONCILE capture without OperationContext has legacy "
                         "op/draft identity")
        elif rr.cap.operation is not None:
            v.append(f"{rr.kind} capture must not carry OperationContext")

    if "LIST" in kset:
        if s.session != "session_active":
            v.append("LIST request outside active session")
        else:
            lr = get_req(s, "LIST")
            if lr is not None:
                if lr.cap.filter_tag != s.list_filter:
                    v.append("LIST request filter mismatch")
                if lr.cap.filter_tag == "unreviewed" \
                        and lr.cap.year != s.local_year:
                    v.append("unreviewed LIST request with stale year")
    if "SUGGESTIONS" in kset and s.session != "session_active":
        v.append("SUGGESTIONS request outside active session")
    return v


def _state_operations(s: State):
    """All immutable OperationContext references visible in a state."""
    ops = []
    if s.batch_operation is not None:
        ops.append(("batch", s.batch_operation))
    for d in s.deferred:
        if d.operation is not None:
            ops.append((f"deferred:{d.batch_id}", d.operation))
    if s.recon is not None and s.recon.operation is not None:
        ops.append(("recon", s.recon.operation))
    for rr in s.reqs:
        if rr.kind in ("BATCH", "RECONCILE") and rr.cap.operation is not None:
            ops.append((f"{rr.kind} capture", rr.cap.operation))
    return ops


def transition_violations(before: State, ev: Event, res: StepResult) -> list[str]:
    v: list[str] = []
    if res.disposition not in (TRANSITION, COALESCE, IGNORE_STALE, REJECT):
        v.append(f"bad disposition {res.disposition}")
    if res.pending_draft is not None:
        v.append("pending_draft leaked in public StepResult")
    if res.disposition in (IGNORE_STALE, REJECT):
        if res.state != before:
            v.append(f"{res.disposition} changed state")
        if res.effects:
            v.append(f"{res.disposition} emitted effects {res.effects}")
    if res.disposition == COALESCE:
        if res.state != before or res.effects:
            v.append("COALESCE changed state or emitted effects")
    if res.disposition == TRANSITION:
        if res.state == before and not res.effects and not res.rules:
            v.append("implicit no-op TRANSITION")
        if not res.rules:
            v.append("transition without explicit rule id")
    if "DEFECT_SET_COOKIE" in res.rules or "DEFECT_SET_COOKIE" in res.effects:
        v.append("Set-Cookie defect on logout response")

    # R3: applicable executable-rule uniqueness and actual-vs-normative match.
    # The dispatcher and this check use the SAME M.LOCAL_RULES definitions.
    if ev.kind == "LOCAL":
        matches = M.applicable_local_rules(before, ev)
        if res.disposition == TRANSITION:
            if len(matches) != 1:
                v.append("applicable executable rule uniqueness: "
                         f"{len(matches)} candidates "
                         f"{[r.id for r in matches]}")
            elif (matches[0].outcome != "transition"
                  or not res.rules or res.rules[0] != matches[0].id):
                v.append("actual transition does not match normative "
                         f"executable rule {matches[0].id}: got {res.rules[:1]}")
        elif res.disposition == COALESCE:
            if len(matches) != 1:
                v.append("applicable executable coalesce-rule uniqueness: "
                         f"{len(matches)} candidates "
                         f"{[r.id for r in matches]}")
            elif (matches[0].outcome != "coalesce"
                  or not res.rules or res.rules[0] != matches[0].id):
                v.append("actual COALESCE does not match normative "
                         f"executable rule {matches[0].id}: got {res.rules[:1]}")
        else:
            if matches:
                v.append(f"{res.disposition} has applicable executable rules "
                         f"{[r.id for r in matches]}")
    elif ev.kind in ("HTTP", "TRANSPORT"):
        req = get_req(before, ev.req_kind)
        active_ok = (req is not None and M.capture_matches(
            req.cap, ev.capture, ev.req_kind, before))
        if not active_ok:
            if res.disposition != IGNORE_STALE:
                v.append("inactive/stale HTTP capture must be IGNORE_STALE, "
                         f"got {res.disposition}")
            if res.state != before or res.effects:
                v.append("stale HTTP outcome changed state/effects")
        else:
            # E1/E3 route is derived EXCLUSIVELY from the captured request.
            kind_for_route = (req.cap.op if ev.req_kind == "BATCH"
                              else ev.req_kind)
            route = H.ROUTE_BY_REQUEST_KIND[kind_for_route]
            view = H.ResponseView(
                status=None if (ev.kind == "TRANSPORT" or ev.transport)
                else ev.status,
                body=ev.body, detail=ev.detail, echo=ev.echo,
                error_has_gst=ev.error_has_gst,
                replay_header=ev.replay_header,
                lookup_status=ev.lookup_status,
                transport=(ev.kind == "TRANSPORT" or ev.transport),
                bootstrap_binding=ev.bootstrap_binding,
                gst_header_matches_body=ev.gst_header_matches_body,
                logout_binding_matches=ev.logout_binding_matches,
                has_set_cookie=ev.has_set_cookie,
                batch_version=ev.batch_version,
                items=tuple(ev.items), versions=tuple(ev.versions),
            )
            cls = H.classify_http(route, view)
            if res.disposition != TRANSITION:
                v.append(f"active HTTP request ({route}, {cls}) must be "
                         f"TRANSITION, got {res.disposition}")
            if (route == H.ROUTE_CARD and ev.status == 200
                    and ev.body == "batch"
                    and not H.valid_version(ev.batch_version)):
                if res.classification != H.UNREADABLE_OR_INFRASTRUCTURE:
                    v.append("invalid card version must be classified "
                             "UNREADABLE_OR_INFRASTRUCTURE before success")
                if res.state.revision == "R_reconcile_ready" \
                        or res.state.batch == "M_reconcile_ready":
                    v.append("invalid card version must not reach ready")
            if (route == H.ROUTE_CREATE and ev.status in (200, 201)
                    and ev.body in ("created", "replay")
                    and not H.valid_version(ev.batch_version)):
                if res.classification != H.UNREADABLE_OR_INFRASTRUCTURE:
                    v.append("invalid create card version must be classified "
                             "UNREADABLE_OR_INFRASTRUCTURE before success")
                if res.state.creation in CREATION_RESOLVED:
                    v.append("invalid create card version must not resolve intent")
            if (route == H.ROUTE_REQUESTS and ev.status == 200
                    and ev.body == "lookup" and ev.lookup_status == "found"
                    and not H.valid_version(ev.batch_version)):
                if res.classification != H.UNREADABLE_OR_INFRASTRUCTURE:
                    v.append("invalid nested LOOKUP found card version must be "
                             "classified UNREADABLE before success")
                if res.state.creation == "C_resolved_success" \
                        or "SHOW_BATCH" in res.effects \
                        or "CLEAR_OWN_RECOVERY" in res.effects:
                    v.append("invalid LOOKUP found version completed intent "
                             "or cleared recovery")
                if before.recovery is not None and \
                        res.state.recovery != before.recovery:
                    v.append("invalid LOOKUP found version deleted recovery")
            if (route in (H.ROUTE_QUEUE, H.ROUTE_LIST)
                    and ev.status == 200
                    and ev.body in ("revision_queue", "list")
                    and not H.valid_queue_versions(ev.items, ev.versions)):
                if res.classification != H.UNREADABLE_OR_INFRASTRUCTURE:
                    v.append("invalid list/queue item version must be "
                             "classified UNREADABLE before success")
                if route == H.ROUTE_QUEUE and ev.req_kind == "REV_START":
                    if (res.state.pass_id != before.pass_id
                            or res.state.pass_seq != before.pass_seq
                            or res.state.pass_items != before.pass_items
                            or res.state.revision == "R_active"
                            or "FIX_SNAPSHOT" in res.effects):
                        v.append("invalid REV_START queue created a pass")
                if route == H.ROUTE_QUEUE and ev.req_kind == "REV_COUNTER":
                    if (res.state.catalog_counter != before.catalog_counter
                            or "UPDATE_COUNTER_ONLY" in res.effects):
                        v.append("invalid REV_COUNTER queue updated counter")

    # Effects origin discipline / no automatic repeated POST
    for eff in res.effects:
        if eff == "POST_CREATE":
            if not (ev.kind == "LOCAL" and ev.name in
                    ("SUBMIT_CREATE", "CREATE_RETRY")):
                v.append(f"POST_CREATE from non-explicit event {ev.name}")
            if ev.name == "CREATE_RETRY":
                if not (before.creation == "C_lookup_not_found_ready"
                        and before.create_retry_right):
                    v.append("T19 retry without fresh not_found right")
        if eff in ("POST_PATCH", "POST_REVIEW", "POST_DELETE"):
            if not (ev.kind == "LOCAL" and ev.name in
                    ("SUBMIT_BATCH", "DELETE_EXHAUSTED",
                     "RETRY_BATCH_AFTER_RECONCILE")):
                v.append(f"{eff} from non-explicit event {ev.name}")
            if ev.op and eff != "POST_" + ev.op:
                v.append(f"send effect {eff} does not match op {ev.op}")
            if ev.op == "DELETE" and eff == "POST_DELETE":
                if get_req(res.state, "BATCH") is None \
                        or get_req(res.state, "BATCH").cap.op != "DELETE":
                    v.append("POST_DELETE without active DELETE request")
        if eff == "POST_LOGOUT":
            if not (ev.kind == "LOCAL" and ev.name == "LOGOUT_START"):
                v.append("POST_LOGOUT from non-explicit logout-start")
        if eff == "GET_LOOKUP":
            if not (ev.kind == "LOCAL" and ev.name == "LOOKUP_CREATE"):
                v.append("automatic GET_LOOKUP")
        if eff == "GET_REV_START":
            if not (ev.kind == "LOCAL" and ev.name == "REVISION_START"):
                v.append("automatic GET_REV_START")
        if eff in ("GET_LIST",):
            allowed_list = (
                (ev.kind == "LOCAL" and ev.name in
                 ("REQUEST_LIST", "YEAR_CHANGED", "EXTERNAL_CHANGE_DETECTED"))
                or (ev.kind == "HTTP" and ev.req_kind in
                    ("BOOTSTRAP", "LOGOUT"))  # same-binding restore of pending refresh
            )
            if not allowed_list:
                v.append("automatic GET_LIST")
        if eff in ("GET_SUGGESTIONS",):
            if not (ev.kind == "LOCAL" and ev.name == "REQUEST_SUGGESTIONS"):
                v.append("automatic GET_SUGGESTIONS")
        if eff == "GET_RECONCILE":
            if not ((ev.kind == "LOCAL" and ev.name == "RECONCILE_EXPLICIT")
                    or (ev.req_kind == "BATCH" and ev.status == 409)):
                v.append("GET_RECONCILE from non-explicit/non-conflict event")
    # ENTER C_retrying only by explicit T19 with right
    if res.state.creation == "C_retrying" and before.creation != "C_retrying":
        if not (ev.kind == "LOCAL" and ev.name == "CREATE_RETRY"
                and before.creation == "C_lookup_not_found_ready"
                and before.create_retry_right):
            v.append("C_retrying without fresh not_found + explicit retry")
    # Ready state requires valid card/positive version
    if res.disposition == TRANSITION and res.state.recon is not None:
        rr = res.state.recon
        if rr.phase == "ready" and rr.result == "batch" \
                and rr.actual_version <= 0:
            if not (before.recon is not None and before.recon.phase == "ready"
                    and before.recon.result == "batch"
                    and before.recon.actual_version > 0):
                v.append("entered ready state without positive card version")
    # R3.2 lifecycle OperationContext identity/ownership continuity across
    # ANY transition (branch-independent): existing op_id fields immutable;
    # newly created PATCH operation binds the draft open at creation; explicit
    # retry must reuse the immutable context held by recon.
    before_ops = {}
    for where, op in _state_operations(before):
        before_ops.setdefault(op.op_id, []).append((where, op))
    after_ops = {}
    for where, op in _state_operations(res.state):
        after_ops.setdefault(op.op_id, []).append((where, op))
    for oid, entries in after_ops.items():
        if oid in before_ops:
            base_op = before_ops[oid][0][1]
            for where, op in entries:
                if op != base_op:
                    v.append(
                        f"OperationContext op_id {oid} mutated/rebound across "
                        f"transition at {where}: {base_op} -> {op}")
        else:
            new_op = entries[0][1]
            if new_op.op_id <= 0:
                v.append("new OperationContext with non-positive op_id")
            if new_op.op == "PATCH":
                draft_match = (
                    before.draft_kind == "edit"
                    and before.draft_origin_batch == new_op.batch_id
                    and before.draft_id != 0
                    and before.draft in ("draft_open_clean",
                                         "draft_open_modified")
                    and before.draft_owner == before.binding
                )
                expected_draft = (
                    (before.draft_id, before.draft_content_rev)
                    if draft_match else (0, 0)
                )
                if (new_op.draft_id, new_op.draft_rev) != expected_draft:
                    v.append(
                        "new PATCH OperationContext draft ownership does not "
                        "match the draft open at creation")
    if (ev.kind == "LOCAL" and ev.name == "RETRY_BATCH_AFTER_RECONCILE"
            and res.disposition == TRANSITION):
        if before.recon is not None:
            ctx = before.recon
            after_op = res.state.batch_operation
            # R3.3: distinguish strict repeat (must reuse exact immutable
            # OperationContext) from the separately confirmed R16 DELETE
            # choice (must create a NEW OperationContext using actual version).
            prior_op = (ctx.op if ctx.op in ("PATCH", "REVIEW", "DELETE")
                        else before.batch_op)
            r16_separate_delete = (ev.op == "DELETE" and prior_op != "DELETE")
            if ev.batch_id and ev.batch_id != ctx.batch_id:
                pass  # model rejects mismatching command; checked via disposition
            elif r16_separate_delete:
                if after_op is None or after_op.op != "DELETE":
                    v.append("R16 explicit DELETE did not create a DELETE "
                             "OperationContext")
                else:
                    if ctx.operation is not None and \
                            after_op.op_id <= ctx.operation.op_id:
                        v.append("R16 explicit DELETE must allocate a new op_id")
                    if after_op.op_id <= 0:
                        v.append("R16 DELETE OperationContext op_id invalid")
                    if after_op.binding != res.state.binding:
                        v.append("R16 DELETE binding mismatch")
                    if after_op.batch_id != ctx.batch_id:
                        v.append("R16 DELETE batch_id mismatch")
                    if ev.payload != "" or after_op.payload != "":
                        v.append("R16 DELETE body/payload must be empty "
                                 "(SC-DEL-01)")
                    if after_op.draft_id != 0 or after_op.draft_rev != 0:
                        v.append("R16 DELETE must not bind draft ownership")
                    if res.state.batch_op_id != after_op.op_id:
                        v.append("R16 DELETE batch op id differs from context")
                if not H.valid_version(ctx.actual_version) or \
                        res.state.batch_expected != ctx.actual_version:
                    v.append("R16 DELETE must use current reconciled version")
            elif ctx.operation is not None:
                if after_op != ctx.operation:
                    v.append(
                        "explicit retry did not reuse immutable OperationContext "
                        "from recon")
                if not H.valid_version(ctx.actual_version) or \
                        res.state.batch_expected != ctx.actual_version:
                    v.append("explicit retry must use current reconciled version")

    # R3.4 SC-DEL-01: all DELETE branches reject non-empty payload without
    # request/context loss, and every outgoing DELETE carries 0-byte body and
    # expected_version only in the separate query field (never previous PATCH
    # payload inheritance).
    def _delete_command_op(st: State, e: Event) -> Optional[str]:
        if e.kind != "LOCAL":
            return None
        if e.name == "SUBMIT_BATCH":
            return e.op
        if e.name == "DELETE_EXHAUSTED":
            return "DELETE"
        if e.name == "RETRY_BATCH_AFTER_RECONCILE":
            if e.op:
                return e.op
            if st.recon is not None and st.recon.op in (
                    "PATCH", "REVIEW", "DELETE"):
                return st.recon.op
            return st.batch_op or None
        return None

    cmd_delete_op = _delete_command_op(before, ev)
    if cmd_delete_op == "DELETE" and ev.payload != "":
        if res.disposition != REJECT:
            v.append("SC-DEL-01: non-empty DELETE payload must be rejected "
                     "without sending a request")
        if res.state != before:
            v.append("SC-DEL-01: rejected non-empty DELETE payload changed "
                     "state or lost reconciliation context")
        if any(eff in res.effects for eff in ("POST_DELETE",)):
            v.append("SC-DEL-01: POST_DELETE emitted for non-empty payload")
        if get_req(res.state, "BATCH") is not None and (
                before.recon is not None
                and res.state.recon != before.recon):
            v.append("SC-DEL-01: reconciliation context lost on rejection")

    out_del_req = get_req(res.state, "BATCH")
    if out_del_req is not None and out_del_req.cap.op == "DELETE":
        if not H.valid_delete_wire(out_del_req.cap.payload,
                                   out_del_req.cap.expected):
            v.append("SC-DEL-01: outgoing DELETE capture must have 0-byte "
                     "body and valid expected_version only in query")
        out_del_op = res.state.batch_operation
        if (out_del_op is None or out_del_op.op != "DELETE"
                or out_del_op.payload != ""):
            v.append("SC-DEL-01: outgoing DELETE OperationContext payload "
                     "must be empty")
        if (res.disposition == TRANSITION
                and ev.kind == "LOCAL" and cmd_delete_op == "DELETE"
                and ev.payload != ""):
            v.append("SC-DEL-01: outgoing DELETE request from non-empty "
                     "payload command")
        if (res.disposition == TRANSITION
                and ev.kind == "LOCAL"
                and ev.name == "RETRY_BATCH_AFTER_RECONCILE"
                and before.recon is not None
                and before.recon.operation is not None
                and before.recon.operation.op != "DELETE"
                and out_del_op is not None
                and out_del_op.payload != ""
                and out_del_op.payload == before.recon.operation.payload):
            v.append("SC-DEL-01: DELETE inherited previous PATCH payload")
    if "POST_DELETE" in res.effects:
        rq = get_req(res.state, "BATCH")
        if (rq is None or rq.cap.op != "DELETE"
                or not H.valid_delete_wire(rq.cap.payload, rq.cap.expected)):
            v.append("POST_DELETE without SC-DEL-01-compliant DELETE request")

    # Draft effect ownership invariant (single gate result)
    draft_before = (before.draft, before.draft_id, before.draft_owner,
                    before.draft_kind, before.draft_origin_batch,
                    before.draft_content_rev)
    draft_after = (res.state.draft, res.state.draft_id,
                   res.state.draft_owner, res.state.draft_kind,
                   res.state.draft_origin_batch,
                   res.state.draft_content_rev)
    session_rules = {"S01", "S02", "S03", "S04", "S05", "S07", "S08",
                     "S09", "S10", "S11", "S12", "F5-MEMORY-LOST",
                     "S-LOGOUT-START"}
    result_event = (
        (ev.kind in ("HTTP", "TRANSPORT")
         and ev.req_kind not in ("BOOTSTRAP", "LOGOUT"))
        or (ev.kind == "LOCAL" and ev.name == "OUTCOME_SHOWN")
    )
    if draft_before != draft_after and res.disposition == TRANSITION:
        if result_event and not (set(res.rules) & session_rules):
            target_ok = False
            if before.draft_id != 0:
                if ev.req_kind in ("CREATE", "LOOKUP") or ev.name == "OUTCOME_SHOWN":
                    target_ok = before.draft_id == before.create_draft_id
                elif ev.req_kind == "BATCH":
                    target_ok = before.draft_id == before.batch_draft_id
            if res.draft_effect != "result" or not target_ok:
                v.append("draft changed by result without ownership/guarded effect")
    if res.draft_effect == "result" and not result_event:
        v.append("draft_effect=result on non-result event")
    return v


# ---------------------------------------------------------------------------
# Exploration with trace-history captures and rule uniqueness
# ---------------------------------------------------------------------------


def _validate(before: State, ev: Event, res: StepResult, violations: list,
              initial: State, parent: dict,
              extra_trace: Optional[Event] = None):
    state_msgs = invariant_violations(res.state)
    trans_msgs = transition_violations(before, ev, res)
    if not state_msgs and not trans_msgs:
        return
    trace = _build_trace(before, parent, extra_trace or ev)
    for msg in state_msgs:
        violations.append({"kind": "state", "msg": msg, "state": str(before),
                           "event": str(ev), "rules": res.rules,
                           "initial": str(initial), "final": str(res.state),
                           "trace": trace})
    for msg in trans_msgs:
        violations.append({"kind": "transition", "msg": msg,
                           "state": str(before), "event": str(ev),
                           "rules": res.rules, "effects": res.effects,
                           "initial": str(initial), "final": str(res.state),
                           "trace": trace})


def _summ_event(ev: Event) -> str:
    if ev.kind == "LOCAL":
        bits = [f"LOCAL:{ev.name}"]
        for f in ("op", "action", "batch_id", "expected", "in_revision",
                  "new_year", "affects_current", "filter_tag"):
            val = getattr(ev, f)
            if val not in ("", False, 0, None):
                bits.append(f"{f}={val!r}")
        return " ".join(bits)
    bits = [f"{ev.kind}:{ev.req_kind}"]
    if ev.status is not None:
        bits.append(f"status={ev.status}")
    if ev.detail:
        bits.append(f"detail={ev.detail}")
    if ev.echo != "match":
        bits.append(f"echo={ev.echo}")
    if ev.lookup_status:
        bits.append(f"lookup={ev.lookup_status}")
    if ev.transport:
        bits.append("transport=true")
    if ev.body != "envelope":
        bits.append(f"body={ev.body}")
    if ev.capture is not None:
        bits.append(f"req#{ev.capture.request_id}/op#{ev.capture.op_id}")
    return " ".join(bits)


def explore(max_depth: int = 8):
    start = initial_state()
    depth = {start: 0}
    parent = {start: None}
    history = {start: frozenset()}
    processed = {}
    work: deque = deque([(start, 0)])
    edges_checked = 0
    violations: list[dict] = []
    rules_counter: Counter = Counter()
    effects_counter: Counter = Counter()
    while work:
        s, d = work.popleft()
        hist_now = history.get(s, frozenset()) | active_pairs(s)
        history[s] = hist_now
        if processed.get(s) == hist_now:
            continue
        processed[s] = hist_now
        evs = (local_events_for(s) + graph_response_events(s)
               + historical_events(s, hist_now))
        for ev in evs:
            r = step(s, ev)
            edges_checked += 1
            _validate(s, ev, r, violations, start, parent)
            for rid in r.rules:
                rules_counter[rid] += 1
            for eff in r.effects:
                effects_counter[eff] += 1
            if r.disposition == TRANSITION:
                ns = r.state
                nh = hist_now | active_pairs(ns)
                if ns not in depth:
                    if d < max_depth:
                        depth[ns] = d + 1
                        parent[ns] = (s, ev)
                        history[ns] = nh
                        work.append((ns, d + 1))
                else:
                    merged = history.get(ns, frozenset()) | nh
                    if merged != history.get(ns, frozenset()):
                        history[ns] = merged
                        if depth[ns] < max_depth:
                            work.append((ns, depth[ns]))
    return {
        "depth": max_depth,
        "states": list(depth.keys()),
        "state_depth": depth,
        "parent": parent,
        "history": history,
        "edges_checked": edges_checked,
        "violations": violations,
        "rules_exercised": dict(sorted(rules_counter.items())),
        "effects_exercised": dict(sorted(effects_counter.items())),
    }


def coverage(states: list[State]) -> dict:
    out = {}
    for field, vals in (
        ("session", M.SESSION_STATES), ("draft", M.DRAFT_STATES),
        ("creation", M.CREATION_STATES), ("batch", M.BATCH_STATES),
        ("revision", M.REVISION_STATES),
    ):
        present = {getattr(s, field) for s in states}
        out[field] = {"total": len(vals),
                      "reached": [v for v in vals if v in present],
                      "missing": [v for v in vals if v not in present]}
    return out


def _build_trace(state: State, parent: dict, extra: Optional[Event] = None):
    seq: list[str] = []
    cur = state
    while parent.get(cur) is not None:
        prev, ev = parent[cur]
        seq.append(_summ_event(ev))
        cur = prev
    seq.reverse()
    if extra is not None:
        seq.append(_summ_event(extra))
    return seq


def full_event_completeness(states: list[State], history: dict, parent: dict
                            ) -> dict:
    start = initial_state()
    checked = 0
    violations: list[dict] = []
    digest = hashlib.sha256()
    rules_counter: Counter = Counter()
    effects_counter: Counter = Counter()
    for s in states:
        hist = history.get(s, frozenset()) | active_pairs(s)
        evs = (local_events_for(s) + full_response_events(s)
               + historical_events(s, hist))
        for ev in evs:
            r1 = step(s, ev)
            r2 = step(s, ev)
            checked += 1
            if r1 != r2:
                violations.append({
                    "kind": "determinism", "msg": "two runs differ",
                    "state": str(s), "event": str(ev),
                    "initial": str(start), "final": str(r1.state),
                    "trace": _build_trace(s, parent, ev),
                })
            _validate(s, ev, r1, violations, start, parent)
            for rid in r1.rules:
                rules_counter[rid] += 1
            for eff in r1.effects:
                effects_counter[eff] += 1
            digest.update((r1.disposition + "|" + ",".join(r1.rules) + "|"
                           + str(r1.state == s) + "|"
                           + ",".join(r1.effects) + "\n").encode())
    return {
        "events_checked": checked,
        "violations": violations,
        "digest": digest.hexdigest(),
        "rules_exercised": dict(sorted(rules_counter.items())),
        "effects_exercised": dict(sorted(effects_counter.items())),
    }


def deadlock_analysis(states: list[State]) -> dict:
    sinks = []
    for s in states:
        progress = False
        for ev in local_events_for(s) + graph_response_events(s):
            r = step(s, ev)
            if r.disposition == TRANSITION and (r.state != s or r.effects):
                progress = True
                break
        if not progress:
            sinks.append(str(s))
    return {"unintended_sinks": sinks, "sink_count": len(sinks)}


# ---------------------------------------------------------------------------
# Exhaustive properties over reachable states
# ---------------------------------------------------------------------------


def _context_sig(s: State):
    return (s.draft, s.draft_id, s.draft_kind, s.draft_origin_batch,
            s.draft_owner, s.draft_resume, s.draft_content_rev,
            s.creation, s.create_key, s.create_fp, s.create_op_id,
            s.create_draft_id, s.create_draft_content_rev, s.create_owner,
            s.create_retry_right, s.create_action, s.batch, s.batch_op,
            s.batch_id, s.batch_expected, s.batch_owner, s.batch_op_id,
            s.batch_draft_id, s.batch_draft_content_rev, s.batch_in_revision,
            s.batch_suspended_from, s.revision, s.pass_id, s.pass_items,
            s.pass_pos, s.pass_skipped, s.pass_checked_items,
            s.pass_revisit_mode, s.pass_year, s.pass_owner,
            s.pass_original_versions, s.revision_unavailable,
            s.revision_suspended_from, s.catalog_counter, s.counter_year,
            s.counter_owner, s.deferred, s.recon, s.recovery)


def property_checks(states: list[State]) -> dict:
    issues: list[dict] = []
    logout_checked = 0
    reval_checked = 0
    for s in states:
        if s.session == "session_active":
            logout_checked += 1
            r1 = step(s, Event(kind="LOCAL", name="LOGOUT_START"))
            if r1.disposition != TRANSITION:
                issues.append({"prop": "logout_start",
                               "msg": "logout start rejected in active",
                               "state": str(s)})
                continue
            q = r1.state
            if q.session != "session_logging_out" or q.binding != s.binding:
                issues.append({"prop": "logout_start",
                               "msg": "not logging_out/binding",
                               "state": str(s)})
            if q.generation != s.generation + 1 or \
                    q.bootstrap_epoch != s.bootstrap_epoch:
                issues.append({"prop": "logout_start",
                               "msg": "epochs: generation++ independent bootstrap",
                               "state": str(s)})
            if [x.kind for x in q.reqs] != ["LOGOUT"]:
                issues.append({"prop": "logout_start",
                               "msg": "only LOGOUT request", "state": str(s)})
            if q.draft not in ("draft_none", "draft_suspended") or \
                    (q.creation in CREATION_UNRESOLVED and
                     q.creation != "C_revalidating_pending") or \
                    q.batch in BATCH_ACTIVE_STATES or \
                    q.revision not in ("R_none", "R_suspended"):
                issues.append({"prop": "logout_start",
                               "msg": "context not quarantined",
                               "state": str(s)})
            if q.deferred != s.deferred:
                issues.append({"prop": "logout_start",
                               "msg": "deferred contexts lost", "state": str(s)})
            if any(e.startswith("CLEAR_") for e in r1.effects):
                issues.append({"prop": "logout_start",
                               "msg": "clears at logout start",
                               "state": str(s)})
            # confirmed 200 -> clear all binding context incl deferred
            ev_ok = make_http(q, "LOGOUT", status=200, body="logout")
            r2 = step(q, ev_ok)
            c = r2.state
            cleared = (c.draft == "draft_none" and c.draft_id == 0
                       and c.creation == "C_idle" and c.create_key == ""
                       and c.batch == "M_idle" and c.batch_id == ""
                       and c.revision == "R_none" and c.pass_id == 0
                       and c.pass_items == () and c.pass_skipped == ()
                       and c.pass_checked_items == () and c.recon is None
                       and c.catalog_counter is None and c.deferred == ()
                       and c.list_filter == "all"
                       and not c.list_refresh_pending)
            if r2.disposition != TRANSITION or not cleared:
                issues.append({"prop": "logout_confirmed",
                               "msg": "S09 not fully clearing",
                               "state": str(s), "final": str(c)})
            if c.binding != s.binding or c.session != "session_revalidating" \
                    or [x.kind for x in c.reqs] != ["BOOTSTRAP"]:
                issues.append({"prop": "logout_confirmed",
                               "msg": "must start revalidation",
                               "state": str(s)})
            if c.recovery != s.recovery:
                issues.append({"prop": "logout_confirmed",
                               "msg": "recovery record not preserved inert",
                               "state": str(s)})
            if any("SET_COOKIE" in e for e in r2.effects):
                issues.append({"prop": "logout_confirmed",
                               "msg": "Set-Cookie emitted", "state": str(s)})
            # unconfirmed 500 -> S10 preserve/no retry
            ev_500 = make_http(q, "LOGOUT", status=500,
                               detail="internal_error")
            r3 = step(q, ev_500)
            u = r3.state
            if r3.disposition != TRANSITION or \
                    _context_sig(u) != _context_sig(q):
                issues.append({"prop": "logout_unconfirmed",
                               "msg": "S10 changed/cleared quarantine",
                               "state": str(s)})
            if [x.kind for x in u.reqs] != ["BOOTSTRAP"]:
                issues.append({"prop": "logout_unconfirmed",
                               "msg": "only bootstrap after S10",
                               "state": str(s)})
            if any("POST_LOGOUT" in e for e in r3.effects):
                issues.append({"prop": "logout_unconfirmed",
                               "msg": "automatic logout retry",
                               "state": str(s)})

        if s.session == "session_revalidating" and \
                get_req(s, "BOOTSTRAP") is not None:
            reval_checked += 1
            b = s.binding if s.binding != "NONE" else "B1"
            rb = step(s, make_http(s, "BOOTSTRAP", status=200,
                                   bootstrap_binding=b))
            if rb.disposition != TRANSITION or \
                    rb.state.session != "session_active":
                issues.append({"prop": "bootstrap",
                               "msg": "valid 200 bootstrap failed",
                               "state": str(s)})
            elif any(e.startswith("POST_") or e in ("GET_LOOKUP",
                                                    "GET_RECONCILE")
                     for e in rb.effects):
                issues.append({"prop": "bootstrap",
                               "msg": "automatic operation after bootstrap",
                               "state": str(s)})
            rs = step(s, make_http(s, "BOOTSTRAP", status=200,
                                   body="garbage"))
            if rs.disposition != TRANSITION or \
                    _context_sig(rs.state) != _context_sig(s):
                issues.append({"prop": "s06",
                               "msg": "S06 changed quarantine",
                               "state": str(s)})
            r4 = step(s, make_http(s, "BOOTSTRAP", status=401,
                                   detail="not_authenticated"))
            z = r4.state
            if r4.disposition != TRANSITION or z.session != "signed_out" \
                    or z.binding != "NONE" or z.reqs != () \
                    or z.draft != "draft_none" or z.creation != "C_idle" \
                    or z.batch != "M_idle" or z.revision != "R_none" \
                    or z.recon is not None or z.deferred != () \
                    or z.catalog_counter is not None:
                issues.append({"prop": "bootstrap_401",
                               "msg": "S05 did not clear/sign out",
                               "state": str(s)})
    return {
        "logout_active_states_checked": logout_checked,
        "revalidating_bootstrap_states_checked": reval_checked,
        "issues": issues,
        "passed": not issues,
    }


# ---------------------------------------------------------------------------
# HTTP catalogue / validation checks
# ---------------------------------------------------------------------------


def check_http_catalog() -> dict:
    errors: list[str] = []
    checks: list[str] = []
    for route in H.ALL_ROUTES:
        specs = []
        for (rr, status), shape in H.SUCCESS_SHAPES.items():
            if rr != route:
                continue
            extra = {}
            if shape == "replay":
                extra["replay_header"] = True
            if shape == "lookup":
                extra["lookup_status"] = "found"
            v = H.ResponseView(status=status, body=shape, echo="match",
                               **extra)
            specs.append(v)
            if shape == "replay":
                specs.append(H.ResponseView(status=status, body=shape,
                                            echo="match",
                                            replay_header=False))
        for detail, spec in H.ERROR_CATALOG.items():
            specs.append(H.ResponseView(status=spec.status, detail=detail,
                                        body="envelope", echo="match"))
        if any(rr == route for (rr, _st) in H.SUCCESS_SHAPES):
            v = H.ResponseView(status=200, body="batch", echo="mismatch")
            if route == H.ROUTE_SESSION:
                v = H.ResponseView(status=200, body="bootstrap",
                                   gst_header_matches_body=False)
            specs.append(v)
        specs += [
            H.ResponseView(status=502, detail="internal_error",
                           body="envelope"),
            H.ResponseView(status=503, detail="temporarily_unavailable",
                           body="garbage"),
            H.ResponseView(status=401, detail="not_authenticated",
                           body="garbage"),
            H.ResponseView(status=401, detail="not_authenticated",
                           body="envelope", error_has_gst=True),
            H.ResponseView(status=404, body="garbage"),
            H.ResponseView(status=405, body="garbage"),
            H.ResponseView(status=302, body="garbage"),
            H.ResponseView(status=None, transport=True),
        ]
        for v in specs:
            c = H.classify_http(route, v)
            if not isinstance(c, str) or c not in H.OUTCOME_CLASSES:
                errors.append(f"{route}: invalid class {c!r}")
            if v.transport and c != H.TRANSPORT_UNCONFIRMED:
                errors.append(f"transport class wrong on {route}")
            if (v.detail == "temporarily_unavailable" and v.status == 503
                    and v.body == "envelope" and not v.error_has_gst
                    and route in H.VALID_503_ROUTES
                    and c != H.VALID_503_PRE_MUTATION):
                errors.append(f"valid 503 misclassified {c} on {route}")
            if (v.detail == "internal_error" and v.status == 500
                    and v.body == "envelope" and not v.error_has_gst
                    and route in H.VALID_500_ROUTES
                    and c != H.VALID_500_UNCONFIRMED):
                errors.append(f"valid 500 misclassified {c} on {route}")
            if 200 <= (v.status or 0) < 300 and v.echo != "match" \
                    and route != H.ROUTE_SESSION and c != H.ECHO_MISMATCH:
                errors.append(f"2xx wrong echo misclassified {c} on {route}")
    checks.append("every route/response variant has exactly one closed class")

    # Q1: GET /session query applicable; Q2: card/review invalid_query
    if H.QUERY_NOT_APPLICABLE:
        errors.append("QUERY_NOT_APPLICABLE must be empty under Q1")
    for route in H.ALL_ROUTES:
        if "invalid_query" not in H.REFUSALS.get(route, frozenset()):
            errors.append(f"invalid_query missing from {route}")
    v_sq = H.ResponseView(status=400, detail="invalid_query",
                          body="envelope")
    if H.classify_http(H.ROUTE_SESSION, v_sq) != H.CONFIRMED_REFUSAL:
        errors.append("Q1 /session invalid_query must be CONFIRMED_REFUSAL")
    checks.append("Q1/Q2: invalid_query included on all routes incl /session, card, review")
    pre = [
        (dict(flags_enabled=False, query_present=True, cookie_valid=False), "404_plain"),
        (dict(flags_enabled=True, query_present=True, cookie_valid=False), "invalid_query"),
        (dict(flags_enabled=True, query_present=False, cookie_valid=False), "not_authenticated"),
        (dict(flags_enabled=True, query_present=False, cookie_valid=True), "ok"),
    ]
    for kw, exp in pre:
        if H.bootstrap_precheck(**kw) != exp:
            errors.append(f"bootstrap order {kw}: {H.bootstrap_precheck(**kw)} != {exp}")
    if H.VALIDATION_ORDER.get(H.ROUTE_SESSION) != ("flags", "query", "cookie_auth"):
        errors.append("R3 bootstrap order tuple wrong")
    checks.append("R3 bootstrap order flags->query->cookie_auth; invalid query does not confirm session absence")

    # terminal refusals and 503 exclusivity
    for detail in ("garden_seed_batch_key_reused", "garden_seed_batch_deleted"):
        v = H.ResponseView(status=409, detail=detail, body="envelope")
        for route in H.ALL_ROUTES:
            c = H.classify_http(route, v)
            if route == H.ROUTE_CREATE and c != H.CONFIRMED_REFUSAL:
                errors.append(f"{detail} not refusal on create")
            if route != H.ROUTE_CREATE and c == H.CONFIRMED_SUCCESS:
                errors.append(f"{detail} success on {route}")
    for route in H.VALID_503_ROUTES:
        v = H.ResponseView(status=503, detail="temporarily_unavailable",
                           body="envelope")
        if H.classify_http(route, v) != H.VALID_503_PRE_MUTATION:
            errors.append(f"503 not exclusive on {route}")
        if "temporarily_unavailable" in H.REFUSALS.get(route, frozenset()):
            errors.append(f"503 double-classified on {route}")
    checks.append("terminal 409 key_reused/deleted; valid 503 ONLY VALID_503_PRE_MUTATION")
    for ver, exp_cls in ((0, H.UNREADABLE_OR_INFRASTRUCTURE),
                         (2147483648, H.UNREADABLE_OR_INFRASTRUCTURE),
                         (True, H.UNREADABLE_OR_INFRASTRUCTURE),
                         (1.0, H.UNREADABLE_OR_INFRASTRUCTURE),
                         ("1", H.UNREADABLE_OR_INFRASTRUCTURE),
                         (None, H.UNREADABLE_OR_INFRASTRUCTURE),
                         (2147483647, H.CONFIRMED_SUCCESS)):
        for rte in (H.ROUTE_CARD, H.ROUTE_PATCH, H.ROUTE_REVIEW):
            vv = H.ResponseView(status=200, body="batch", echo="match",
                                batch_version=ver)
            if H.classify_http(rte, vv) != exp_cls:
                errors.append(f"card version {ver} route {rte}: got "
                              f"{H.classify_http(rte, vv)} want {exp_cls}")
    checks.append("R3.1 card version range 1..2147483647 checked before CONFIRMED_SUCCESS")
    checks.append("R3.2 OperationContext immutable lifecycle + strict integer version types")
    checks.append("R3.3 R07 capture draft ownership from OperationContext; nested card/queue versions before E4")
    checks.append("R3.4 SC-DEL-01 single outgoing DELETE invariant")
    r33_verdicts = (0, 2147483648, True, False, 1.0, 1.5, "1", "2", None, -1)
    for ver in r33_verdicts:
        lv = H.ResponseView(status=200, body="lookup", echo="match",
                            lookup_status="found", batch_version=ver)
        if H.classify_http(H.ROUTE_REQUESTS, lv) != \
                H.UNREADABLE_OR_INFRASTRUCTURE:
            errors.append(f"lookup found nested version {ver!r}: not UNREADABLE")
        qv = H.ResponseView(status=200, body="revision_queue", echo="match",
                            items=("b1", "b2"),
                            versions=(("b1", 1), ("b2", ver)))
        if H.classify_http(H.ROUTE_QUEUE, qv) != \
                H.UNREADABLE_OR_INFRASTRUCTURE:
            errors.append(f"queue element version {ver!r}: not UNREADABLE")
        lsv = H.ResponseView(status=200, body="list", echo="match",
                             items=("b1",), versions=(("b1", ver),))
        if H.classify_http(H.ROUTE_LIST, lsv) != \
                H.UNREADABLE_OR_INFRASTRUCTURE:
            errors.append(f"list item version {ver!r}: not UNREADABLE")
    for ver in (1, 2147483647):
        lv = H.ResponseView(status=200, body="lookup", echo="match",
                            lookup_status="found", batch_version=ver)
        if H.classify_http(H.ROUTE_REQUESTS, lv) != H.CONFIRMED_SUCCESS:
            errors.append(f"valid lookup found version {ver} rejected")
        qv = H.ResponseView(status=200, body="revision_queue", echo="match",
                            items=("b1", "b2"),
                            versions=(("b1", 1), ("b2", ver)))
        if H.classify_http(H.ROUTE_QUEUE, qv) != H.CONFIRMED_SUCCESS:
            errors.append(f"valid queue element version {ver} rejected")
    for bad_items in (
        dict(items=("b1", "b2"), versions=(("b1", 1),)),
        dict(items=("b1",), versions=(("b2", 1),)),
        dict(items=("b1",), versions=(("b1", 1), ("b1", 1))),
    ):
        qv = H.ResponseView(status=200, body="revision_queue", echo="match",
                            **bad_items)
        if H.classify_http(H.ROUTE_QUEUE, qv) != \
                H.UNREADABLE_OR_INFRASTRUCTURE:
            errors.append(f"malformed queue versions accepted: {bad_items}")
    checks.append("R3.3 valid_version applied to nested LOOKUP found card, "
                  "list and revision-queue item versions before E4")

    # DELETE catalogue exact oracle (negative control 4 target)
    allowed = set(H.REFUSALS.get(H.ROUTE_DELETE, frozenset()))
    expected_delete = {"invalid_request", "invalid_query", "forbidden_origin",
                       "garden_seed_batch_not_found",
                       "garden_seed_batch_conflict"}
    if allowed != expected_delete:
        errors.append(f"DELETE refusal catalogue differs: {sorted(allowed)}")
    foreign_v = H.ResponseView(status=409,
                               detail="garden_seed_batch_version_exhausted",
                               body="envelope")
    if H.classify_http(H.ROUTE_DELETE, foreign_v) != \
            H.UNREADABLE_OR_INFRASTRUCTURE:
        errors.append("foreign code accepted on DELETE")
    checks.append("DELETE refusal catalogue exact; foreign codes unreadable")

    # validation order (Q16 and previous orders)
    cases = [
        (H.ROUTE_SESSION, dict(query_present=True, json_valid=False,
                               binding_status="invalid"), "invalid_query"),
        (H.ROUTE_SESSION, dict(query_present=False), "ok"),
        (H.ROUTE_CREATE, dict(query_present=True, json_valid=False,
                              domain_status="invalid"), "invalid_query"),
        (H.ROUTE_PATCH, dict(query_present=True, json_valid=False,
                             domain_status="invalid"), "invalid_query"),
        (H.ROUTE_REVIEW, dict(query_present=True, json_valid=False,
                              domain_status="invalid"), "invalid_query"),
        (H.ROUTE_LOGOUT, dict(query_present=True, json_valid=False,
                              binding_status="invalid"), "invalid_query"),
        (H.ROUTE_CREATE, dict(query_present=False, json_valid=False,
                              domain_status="invalid"), "invalid_request"),
        (H.ROUTE_CREATE, dict(query_present=False, json_valid=True,
                              domain_status="invalid"), "invalid"),
        (H.ROUTE_LOGOUT, dict(query_present=False, json_valid=True,
                              binding_status="invalid"), "invalid_request"),
        (H.ROUTE_LOGOUT, dict(query_present=False, json_valid=True,
                              binding_status="mismatch"),
         "garden_session_changed"),
        (H.ROUTE_DELETE, dict(body_nonempty=True, query_present=True,
                              domain_status="invalid"), "invalid_request"),
        (H.ROUTE_DELETE, dict(body_nonempty=False, query_present=True,
                              domain_status="invalid"), "invalid_query"),
        (H.ROUTE_DELETE, dict(body_nonempty=False, query_present=False),
         "ok"),
    ]
    for route, kwargs, exp in cases:
        got = H.first_validation_error(route, **kwargs)
        if got != exp:
            errors.append(f"validation order {route} {kwargs}: {got} != {exp}")
    expected_orders = {
        H.ROUTE_CREATE: ("admission", "query", "json", "domain"),
        H.ROUTE_PATCH: ("admission", "query", "json", "domain"),
        H.ROUTE_LOGOUT: ("admission", "query", "json", "binding"),
        H.ROUTE_DELETE: ("admission", "body", "query", "domain"),
        H.ROUTE_SESSION: ("flags", "query", "cookie_auth"),
    }
    for route, exp in expected_orders.items():
        if H.VALIDATION_ORDER.get(route) != exp:
            errors.append(f"order {route} != {exp}")
    if H.ADMISSION_ORDER["MUTATION"] != ("flags", "origin", "cookie_auth",
                                         "gst"):
        errors.append("mutation admission order wrong")
    checks.append("Q16 admission->query->JSON->binding (logout); "
                  "POST/PATCH query->JSON->domain; DELETE body->query->domain")

    class_transitions = {
        H.CONFIRMED_SUCCESS: "T03/D13",
        H.CONFIRMED_REFUSAL: "T04/D15",
        H.SESSION_ERROR: "S02/T08",
        H.VALID_503_PRE_MUTATION: "T04/T25/S11",
        H.VALID_500_UNCONFIRMED: "T07/T26/M04",
        H.UNREADABLE_OR_INFRASTRUCTURE: "T07/T26/M04",
        H.TRANSPORT_UNCONFIRMED: "T07/T26/M04",
        H.ECHO_MISMATCH: "S01/T08",
        H.LOCAL_EVENT: "S07",
    }
    if set(class_transitions) != set(H.OUTCOME_CLASSES):
        errors.append("class->transition evidence map incomplete")
    if not H.check_session_binding_vectors():
        errors.append("session_binding vectors mismatch")
    checks.append("every classification has applicable transition evidence; "
                  "session_binding vectors match")
    return {"errors": errors, "checks": checks}


# ---------------------------------------------------------------------------
# Server protocol checks (independent sessions same user, Q13/Q17)
# ---------------------------------------------------------------------------


def _live(row) -> bool:
    return (not row["revoked"] and not row["expired"]
            and not row["disabled"] and row["identity_link"]
            and row["allowlist"])


def _sessions() -> dict:
    return {
        # S1 and S2 are independent sessions of the SAME user U1, distinct
        # bindings because session_binding includes session_id.
        "S1": {"user": "U1", "binding": "B1", "revoked": False,
               "expired": False, "disabled": False, "identity_link": True,
               "allowlist": True},
        "S2": {"user": "U1", "binding": "B2", "revoked": False,
               "expired": False, "disabled": False, "identity_link": True,
               "allowlist": True},
        "S3": {"user": "U2", "binding": "B3", "revoked": False,
               "expired": False, "disabled": False, "identity_link": True,
               "allowlist": True},
    }


def simulate_logout(rows, cookie_sid, gst_sid, gst_binding,
                    expected_binding, browser_cookie_after=None):
    rows = {k: dict(v) for k, v in rows.items()}
    admitted = rows.get(cookie_sid)
    if admitted is None or not _live(admitted):
        return {"status": 401, "reason": "not_authenticated_admission",
                "revoked": None, "rows": rows,
                "server_saw_browser_cookie_change": False}
    # GST verified against admission snapshot: session + binding.
    if gst_sid != cookie_sid or gst_binding != admitted["binding"]:
        return {"status": 409, "reason": "garden_session_changed_gst",
                "revoked": None, "rows": rows,
                "server_saw_browser_cookie_change": False}
    snap_binding = admitted["binding"]
    if expected_binding != snap_binding:
        return {"status": 409, "reason": "garden_session_changed_binding",
                "revoked": None, "rows": rows,
                "server_saw_browser_cookie_change": False}
    row = rows.get(cookie_sid)  # captured token_hash at admission
    if row is None or not _live(row):
        return {"status": 401, "reason": "not_live_at_tx",
                "revoked": None, "rows": rows,
                "server_saw_browser_cookie_change": False}
    if row["binding"] != expected_binding \
            or gst_binding != row["binding"]:
        return {"status": 409, "reason": "binding_changed_at_tx",
                "revoked": None, "rows": rows,
                "server_saw_browser_cookie_change": False}
    if row["user"] != admitted["user"]:
        return {"status": 409, "reason": "user_changed_at_tx",
                "revoked": None, "rows": rows,
                "server_saw_browser_cookie_change": False}
    if row["revoked"]:
        return {"status": 401, "reason": "rowcount0",
                "revoked": None, "rows": rows,
                "server_saw_browser_cookie_change": False}
    row["revoked"] = True
    rows[cookie_sid] = row
    return {"status": 200, "reason": "revoked", "revoked": cookie_sid,
            "rows": rows, "response_binding": snap_binding,
            "server_saw_browser_cookie_change": False}


def check_server_protocols() -> dict:
    errors: list[str] = []
    checks: list[str] = []
    for op in H.DOMAIN_MUTATION_OPS:
        p = H.SERVER_PROTOCOLS[op]
        if p.session_lock != "FOR SHARE":
            errors.append(f"{op} must use FOR SHARE")
        if p.isolation != "READ COMMITTED":
            errors.append(f"{op} must use READ COMMITTED")
        if p.auto_retry_after_uncertain_commit is not False:
            errors.append(f"{op} retries uncertain commit")
        if not H.transaction_retry_allowed(op, rollback_confirmed=True,
                                           error_sqlstate="40001"):
            errors.append(f"{op} should retry after confirmed rollback")
        if H.transaction_retry_allowed(op, rollback_confirmed=False,
                                       error_sqlstate="40001"):
            errors.append(f"{op} retry without confirmed rollback")
    lp = H.SERVER_PROTOCOLS["LOGOUT"]
    if lp.session_lock != "FOR UPDATE" or lp.domain_retry_budget != 0 \
            or lp.set_cookie_allowed:
        errors.append("logout protocol must use FOR UPDATE, 0 retry, no Set-Cookie")
    if H.transaction_retry_allowed("LOGOUT", rollback_confirmed=True,
                                   error_sqlstate="40001"):
        errors.append("Q4: general retry must not apply to logout")
    for p in H.SERVER_PROTOCOLS.values():
        if p.set_cookie_allowed:
            errors.append(f"{p.operation} allows Set-Cookie")
    checks.append("FOR SHARE domain mutations vs FOR UPDATE logout; Q4 no auto retry; "
                  "Q13 server-level Set-Cookie ban")

    for read_ok in (False, True):
        for visible in (False, True):
            for fp in (False, True):
                for same in (False, True):
                    for batch in (False, True):
                        out = H.resolve_uncertain_commit(H.ResolutionInput(
                            read_ok, visible, fp, same, batch))
                        if out not in H.RESOLUTION_OUTPUTS:
                            errors.append(f"table D output {out}")
    for inp, exp in [
        (H.ResolutionInput(True, False, True, True, True), "500_internal"),
        (H.ResolutionInput(False, True, True, True, True), "500_internal"),
        (H.ResolutionInput(True, True, False, True, True), "409_key_reused"),
        (H.ResolutionInput(True, True, True, True, True), "201_created"),
        (H.ResolutionInput(True, True, True, False, True), "200_replay"),
        (H.ResolutionInput(True, True, True, True, False), "409_deleted"),
        (H.ResolutionInput(True, True, True, False, False), "409_deleted"),
    ]:
        if H.resolve_uncertain_commit(inp) != exp:
            errors.append(f"table D {inp}")
    checks.append("table D deterministic; absent row is not rollback")

    for vis in (False, True):
        for fp in (False, True):
            for batch in (False, True):
                if H.lookup_status(vis, fp, batch) not in (
                        "not_found", "key_reused", "found", "deleted"):
                    errors.append("lookup status invalid")
    checks.append("lookup classification deterministic")

    # Logout cookie/admission distinctions, independent same-user sessions
    rows = _sessions()
    if rows["S1"]["user"] != rows["S2"]["user"] or \
            rows["S1"]["binding"] == rows["S2"]["binding"]:
        errors.append("same-user independent sessions need distinct bindings")
    r = simulate_logout(_sessions(), "S2", "S1", "B1", "B1")
    if r["status"] != 409 or r["revoked"] is not None \
            or r["rows"]["S1"]["revoked"] or r["rows"]["S2"]["revoked"]:
        errors.append("cookie change before admission must 409 and not revoke")
    r = simulate_logout(_sessions(), "S2", "S2", "B2", "B2")
    if r["status"] != 200 or not r["rows"]["S2"]["revoked"] \
            or r["rows"]["S1"]["revoked"]:
        errors.append("logout must revoke only presented session S2; "
                      "same-user S1 remains active")
    r = simulate_logout(_sessions(), "S1", "S1", "B1", "B1",
                        browser_cookie_after="S2")
    if r["status"] != 200 or r["revoked"] != "S1" \
            or not r["rows"]["S1"]["revoked"] or r["rows"]["S2"]["revoked"]:
        errors.append("post-admission browser cookie switch revokes only S1")
    if r["server_saw_browser_cookie_change"]:
        errors.append("server cannot detect post-admission browser cookie change")
    r = simulate_logout(_sessions(), "S1", "S1", "B1", "B2")
    if r["status"] != 409 or r["revoked"] is not None:
        errors.append("expected binding mismatch must 409 no revoke")
    r = simulate_logout(_sessions(), "S1", "S2", "B2", "B2")
    if r["status"] != 409 or r["revoked"] is not None:
        errors.append("GST of other same-user session must 409 no revoke")
    rows = _sessions()
    rows["S1"]["revoked"] = True
    r = simulate_logout(rows, "S1", "S1", "B1", "B1")
    if r["status"] != 401 or r["revoked"] is not None:
        errors.append("revoked session cannot logout again")
    # Mutation x logout serialization invariants
    order_a = [{"op": "mutation_lock", "order": 2, "result": "waits"},
               {"op": "logout_revoke_commit", "order": 1, "result": "revokes"},
               {"op": "mutation_session_recheck", "order": 3,
                "result": "401_no_write"}]
    revoke_order = next(e["order"] for e in order_a
                        if e["op"] == "logout_revoke_commit")
    if any(e["order"] > revoke_order for e in order_a
           if e["result"] == "commits_write"):
        errors.append("mutation committed after revocation commit")
    order_b = [{"op": "mutation_lock", "order": 1, "result": "granted"},
               {"op": "mutation_commit", "order": 2, "result": "commits_write"},
               {"op": "logout_lock_waits", "order": 3, "result": "waits"},
               {"op": "logout_revoke_commit", "order": 4, "result": "revokes"}]
    if next(e["order"] for e in order_b if e["op"] == "mutation_commit") > \
            next(e["order"] for e in order_b
                 if e["op"] == "logout_revoke_commit"):
        errors.append("mutation-first serialization invariant violated")
    checks.append("AD-02 cookie before/after admission; independent same-user "
                  "sessions; mutation/logout serialization")
    return {"errors": errors, "checks": checks}


# ---------------------------------------------------------------------------
# Oracle run + negative controls on the real model
# ---------------------------------------------------------------------------


def run_oracle() -> dict:
    ORACLE.reset_observed()
    results = []
    for name, fn in ORACLE.ORACLE_CASES:
        try:
            fn()
            results.append({"case": name, "passed": True})
        except ORACLE.OracleFailure as e:
            trace = [_summ_event(ev) for ev, _r in e.history]
            results.append({"case": name, "passed": False,
                            "message": e.message, "trace": trace,
                            "state": str(e.state)})
        except Exception as e:  # pragma: no cover
            results.append({"case": name, "passed": False,
                            "message": f"{type(e).__name__}: {e}"})
    return {
        "total": len(results),
        "passed": sum(1 for x in results if x["passed"]),
        "failed": sum(1 for x in results if not x["passed"]),
        "results": results,
        "observed_rules": sorted(ORACLE.OBSERVED_RULES),
        "observed_effects": sorted(ORACLE.OBSERVED_EFFECTS),
    }


MANDATORY_EVENT_MAP = {
    "S07_INIT_START": "O_INIT_BOOTSTRAP",
    "S04_BOOTSTRAP_ACCEPT": "O_INIT_BOOTSTRAP",
    "T01_SUBMIT_CREATE": "O_CREATE_SUBMIT_SUCCESS",
    "POST_CREATE": "O_CREATE_SUBMIT_SUCCESS",
    "T07_TIMEOUT_UNCERTAIN": "O_CREATE_UNCERTAIN_RETRY_GATE",
    "T10_LOOKUP": "O_CREATE_UNCERTAIN_RETRY_GATE",
    "T17_NOT_FOUND": "O_CREATE_UNCERTAIN_RETRY_GATE",
    "T19_EXPLICIT_RETRY": "O_CREATE_UNCERTAIN_RETRY_GATE",
    "T03_CREATE_SUCCESS": "O_CREATE_SUBMIT_SUCCESS",
    "T05_T06_TERMINAL": "O_TERMINAL_REFUSALS",
    "OLD_LOOKUP_REDELIVERY_IGNORED": "O_LOOKUP_REPLACED_REDELIVERY",
    "DRAFT_FOREIGN_PRESERVED": "O_DRAFT_FOREIGN_PRESERVED",
    "POST_DELETE": "O_BATCH_DELETE_SEND",
    "R07_RECONCILE_GET": "O_RECONCILE_INVALID_VERSION",
    "INVALID_CARD_NOT_READY": "O_RECONCILE_INVALID_VERSION",
    "R13_READY_CARD": "O_RECONCILE_INVALID_VERSION",
    "BFCACHE_READY_CARD_PRESERVED": "O_BFCACHE_READY_CARD",
    "R19_FINISH_DURING_RECONCILE": "O_FINISH_DURING_RECONCILE",
    "DEFER_BATCH_CONTEXT": "O_FINISH_DURING_RECONCILE",
    "R08_SKIP_AFTER_ERROR": "O_SKIP_AFTER_ERROR",
    "M11_DISCARD_DEFERRED": "O_DISCARD_AND_REV_START",
    "R02_REVISION_START": "O_DISCARD_AND_REV_START",
    "R23_YEAR_CHANGE": "O_YEAR_CHANGES",
    "R01_COUNTER_REFRESH": "O_COUNTER_AFTER_REVIEW",
    "R01_POST_REVIEW_ERROR_TRANSITION": "O_R01_ERROR_TRANSITION",
    "R06_REVIEW_SUCCESS": "O_COUNTER_AFTER_REVIEW",
    "GET_COUNTER": "O_COUNTER_AFTER_REVIEW",
    "R24_EXTERNAL_CHANGE": "O_R24_EXTERNAL",
    "R25_RETURN_SKIPPED": "O_R25_RETURN_SKIPPED",
    "R12_RECONCILE_EXPLICIT": "O_R25_RETURN_SKIPPED",
    "S-LOGOUT-START": "O_LOGOUT_QUARANTINE_S11",
    "QUARANTINE_BINDING_CONTEXT": "O_LOGOUT_QUARANTINE_S11",
    "POST_LOGOUT": "O_LOGOUT_QUARANTINE_S11",
    "S11_RESTORE_T19_ANNULLED": "O_LOGOUT_QUARANTINE_S11",
    "S09_CLEAR_ALL": "O_LOGOUT_S09_CLEAR",
    "S10_INVALID_CONFIRMATION": "O_LOGOUT_S09_CLEAR",
    "S08_REVALIDATE_NO_CLEAR": "O_S08_S06_S04",
    "F5_T02_RECOVERY": "O_F5_RECOVERY",
    "LIST_REQ": "O_READS_LIST_SUGGESTIONS",
    "SUGG_REQ": "O_READS_LIST_SUGGESTIONS",
    "OLD_CAPTURE_IGNORED": "O_LOOKUP_REPLACED_REDELIVERY",
    "Q1_SESSION_INVALID_QUERY": "O_Q1_Q15_CATALOGUE",
    "Q15_VALID503_SINGLE": "O_Q1_Q15_CATALOGUE",
    "R3_COUNTER_REPLACE": "O_R3_COUNTER_REPLACE",
    "R3_RECONCILE_BATCH_MISMATCH": "O_R3_RECONCILE_BATCH_MISMATCH",
    "R3_DEFERRED_ACTIVE_PASS": "O_R3_DEFERRED_ACTIVE_PASS",
    "R3_REPEATED_SKIP_SUMMARY": "O_R3_REPEATED_SKIP_SUMMARY",
    "R3_EXTERNAL_YEAR_REFRESH": "O_R3_EXTERNAL_YEAR_REFRESH",
    "R3_VERSION_RANGE": "O_R3_VERSIONS_AND_R16_DELETE",
    "R3_R16_DELETE": "O_R3_VERSIONS_AND_R16_DELETE",
    "R3_E1_E3_CAPTURED_ROUTE": "O_R3_E1_E3_CAPTURED_ROUTE",
    "R3_BOOTSTRAP_ORDER": "O_R3_BOOTSTRAP_ORDER",
    "S11_DEEP_TRACE": "O_S11_DEEP_TRACE",
    "R31_R24_PRESERVE_OPERATION": "O_R31_R24_PRESERVE_PATCH",
    "R31_R25_PRESERVE_OPERATION": "O_R31_R25_PRESERVE_PATCH",
    "R31_DIRECT_RESUME_PRESERVE": "O_R31_DIRECT_RESUME_PRESERVE",
    "R31_YEAR_QUARANTINE_OBLIGATIONS": "O_R31_YEAR_QUARANTINE_OBLIGATIONS",
    "R31_INVALID_CARD_CLASSIFICATION": "O_R31_INVALID_CARD_CLASSIFICATION",
    "R32_NEXT_PASS_CONTEXT_LIFECYCLE": "O_R32_NEXT_PASS_CONTEXT_LIFECYCLE",
    "R32_NEW_DRAFT_NEVER_REBOUND": "O_R32_NEW_DRAFT_NEVER_REBOUND",
    "R32_STRICT_VERSION_TYPES": "O_R32_STRICT_VERSION_TYPES",
    "R33_R07_CAPTURE_OWNERSHIP": "O_R33_R07_CAPTURE_OWNERSHIP",
    "R33_RESPONSE_VERSION_VALIDATION": "O_R33_RESPONSE_VERSION_VALIDATION",
    "R33_RETRY_REPEAT_VS_R16_DELETE": "O_R33_RETRY_REPEAT_VS_R16_DELETE",
    "R34_DELETE_INVARIANT": "O_R34_SC_DEL_01_DELETE",
}

REQUIRED_EFFECTS = {
    "POST_CREATE", "POST_PATCH", "POST_REVIEW", "POST_DELETE",
    "POST_LOGOUT", "GET_LOOKUP", "GET_RECONCILE", "GET_REV_START",
    "GET_COUNTER", "GET_LIST", "GET_SUGGESTIONS",
    "QUARANTINE_BINDING_CONTEXT", "DEFER_BATCH_CONTEXT",
    "RESTORE_QUARANTINE", "CLEAR_BINDING_CONTEXT", "CLEAR_BATCH_CONTEXT",
    "CLEAR_OWN_RECOVERY", "PRESERVE_INTENT", "START_REVALIDATION",
    "SNAPSHOT_UNCHANGED", "NO_NEW_BATCH_INSERTION", "NO_AUTO_START",
    "INVALIDATE_OLD_YEAR_REQUESTS", "EXTERNAL_CHANGE_RECORDED",
    "EXTERNAL_RECONCILE_REQUIRED", "CLEAR_ALL_BINDING_CONTEXT",
    "UPDATE_COUNTER_ONLY", "DELETE_NO_CREDIT", "FINISH_REVISION",
    "KEEP_SERVER_REVIEWS", "CONFIRMED_NON_EXECUTION",
    "COUNTER_REFRESH_PENDING", "LIST_REFRESH_PENDING",
}


def r33_normative_transition_checks() -> dict:
    """R3.3: checker accepts normative repeat AND separate R16 DELETE branch
    while repeat invariants remain strict."""
    def ready_state(tag):
        r = ORACLE.OR(tag)
        r.active()
        r.to_revision_active(("b1", "b2"))
        r.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
        r.trans(ORACLE.transport_event(r.s, "BATCH"))
        r.trans(ORACLE.local_event("RECONCILE_EXPLICIT"))
        r.trans(ORACLE.http_event(r.s, "RECONCILE", status=200, body="batch",
                                  batch_version=5))
        return r.s

    results = []
    # Strict repeat preserves exact immutable OperationContext.
    before = ready_state("R33_CHECK_REPEAT")
    assert before.recon is not None and before.recon.operation is not None
    old_op = before.recon.operation
    ev_repeat = ORACLE.local_event("RETRY_BATCH_AFTER_RECONCILE")
    res_repeat = M.step(before, ev_repeat)
    repeat_ok = (
        res_repeat.disposition == TRANSITION
        and not transition_violations(before, ev_repeat, res_repeat)
        and not invariant_violations(res_repeat.state)
        and res_repeat.state.batch_operation == old_op
        and res_repeat.state.batch_expected == 5
    )
    results.append({"name": "repeat_preserves_context", "passed": repeat_ok})

    # Separately confirmed R16 DELETE creates a NEW OperationContext and uses
    # the current reconciled actual version.
    before2 = ready_state("R33_CHECK_R16")
    old_op2 = before2.recon.operation
    ev_del = ORACLE.local_event("RETRY_BATCH_AFTER_RECONCILE", op="DELETE")
    res_del = M.step(before2, ev_del)
    new_op = res_del.state.batch_operation
    req_b = M.get_req(res_del.state, "BATCH")
    r16_ok = (
        res_del.disposition == TRANSITION
        and "R16-DELETE" in res_del.rules
        and not transition_violations(before2, ev_del, res_del)
        and not invariant_violations(res_del.state)
        and new_op is not None and new_op.op == "DELETE"
        and new_op.op_id > old_op2.op_id
        and new_op.binding == before2.binding
        and new_op.batch_id == before2.recon.batch_id
        and new_op.payload == ""
        and new_op.draft_id == 0 and new_op.draft_rev == 0
        and res_del.state.batch_expected == 5
        and res_del.state.batch_op_id == new_op.op_id
        and req_b is not None and req_b.cap.operation == new_op
        and req_b.cap.draft_id == new_op.draft_id
        and req_b.cap.draft_content_rev == new_op.draft_rev
        and "POST_DELETE" in res_del.effects
    )
    results.append({"name": "r16_delete_new_context_actual_version",
                    "passed": r16_ok})
    return {"passed": all(x["passed"] for x in results),
            "results": results}


def before_actual_stale(actual: int) -> int:
    return actual - 1 if actual > 1 else actual + 1


def negative_controls() -> dict:
    results = []

    def record(name, fault, detected, detail=""):
        results.append({"name": name, "fault": fault,
                        "detected": bool(detected), "detail": detail})

    # 1. competing executable REVISION_START branch in the SAME registry used
    # by the real dispatcher and the checker.
    rr = ORACLE.OR("NEG_COMPETING_RULE")
    rr.active()
    rr.trans(ORACLE.local_event("REFRESH_REVISION_COUNTER"))
    rr.trans(ORACLE.queue_event(rr.s, "REV_COUNTER", items=("b1",)))
    ev = ORACLE.local_event("REVISION_START")
    base_matches = M.applicable_local_rules(rr.s, ev)
    old_rules = M.LOCAL_RULES
    if len(base_matches) == 1:
        real = base_matches[0]
        dup = M.ExecutableRule("R02-COMPETING", real.event_name,
                               real.guard, real.action, real.outcome)
        M.LOCAL_RULES = old_rules + [dup]
        try:
            bad_matches = M.applicable_local_rules(rr.s, ev)
            bad_res = M.step(rr.s, ev)
            bad_viol = transition_violations(rr.s, ev, bad_res)
        finally:
            M.LOCAL_RULES = old_rules
        record("competing_revision_start_rule",
               "duplicate executable REVISION_START rule in LOCAL_RULES",
               len(base_matches) == 1 and len(bad_matches) > 1
               and bad_res.disposition == "AMBIGUOUS_RULE" and bool(bad_viol),
               f"base={[r.id for r in base_matches]}, "
               f"faulty={[r.id for r in bad_matches]}, "
               f"disposition={bad_res.disposition}, violations={bad_viol}")
    else:
        record("competing_revision_start_rule",
               "duplicate executable REVISION_START rule in LOCAL_RULES",
               False, f"unexpected base matches {len(base_matches)}")

    # 1b. R3: actual transition mismatch vs normative executable rule
    if len(base_matches) == 1:
        real = base_matches[0]

        def wrong_action(s, ev, _real=real):
            out = _real.action(s, ev)
            return replace(out, rules=("WRONG-NORMATIVE-RULE",) + tuple(out.rules))

        bad_rule = M.ExecutableRule(real.id, real.event_name, real.guard,
                                    wrong_action, real.outcome)
        M.LOCAL_RULES = [bad_rule if r is real else r for r in old_rules]
        try:
            bad_res = M.step(rr.s, ev)
            bad_viol = transition_violations(rr.s, ev, bad_res)
        finally:
            M.LOCAL_RULES = old_rules
        record("actual_vs_normative_rule_mismatch",
               "REVISION_START action returns a wrong normative rule id",
               bad_res.disposition == "RULE_MISMATCH" and bool(bad_viol),
               f"disposition={bad_res.disposition}, violations={bad_viol}")
    else:
        record("actual_vs_normative_rule_mismatch",
               "REVISION_START action returns a wrong normative rule id",
               False, "no base rule")

    orig_step = M.step

    def faulty_r01(s, ev):
        r = orig_step(s, ev)
        if r.disposition == TRANSITION and "R01-ERROR" in r.rules:
            return M.StepResult(REJECT, s, rules=("R01-REJECT-INJECTED",),
                                reason="injected REJECT")
        return r

    def with_patch(target_obj, attr, fake, fn):
        old = getattr(target_obj, attr)
        setattr(target_obj, attr, fake)
        try:
            fn()
            return False, "fault not detected"
        except ORACLE.OracleFailure as e:
            return True, (f"{e.message}; trace="
                          f"{[_summ_event(ev) for ev, _r in e.history]}")
        finally:
            setattr(target_obj, attr, old)

    def run_fault(case_name, fault_desc, obj, attr, fake):
        fn = dict(ORACLE.ORACLE_CASES)[case_name]
        base_ok = True
        try:
            fn()
        except Exception:
            base_ok = False
        detected, detail = with_patch(obj, attr, fake, fn)
        record(case_name, fault_desc, base_ok and detected, detail)

    run_fault("O_R01_ERROR_TRANSITION",
              "R01-ERROR replaced by REJECT on real model", M, "step",
              faulty_r01)

    # 3. substitute S11 with COALESCE
    def faulty_s11(s, ev):
        r = orig_step(s, ev)
        if r.disposition == TRANSITION and "S11" in r.rules \
                and s.session == "session_logging_out":
            return M.StepResult(COALESCE, s, rules=("S11",),
                                reason="injected COALESCE")
        return r
    run_fault("O_LOGOUT_QUARANTINE_S11",
              "S11 replaced by COALESCE on real model", M, "step", faulty_s11)

    # 4. foreign HTTP error code in DELETE catalogue
    def delete_catalog_ok():
        allowed = set(H.REFUSALS.get(H.ROUTE_DELETE, frozenset()))
        exp = {"invalid_request", "invalid_query", "forbidden_origin",
               "garden_seed_batch_not_found",
               "garden_seed_batch_conflict"}
        v = H.ResponseView(status=409,
                           detail="garden_seed_batch_version_exhausted",
                           body="envelope")
        return (allowed == exp and H.classify_http(H.ROUTE_DELETE, v)
                == H.UNREADABLE_OR_INFRASTRUCTURE)
    base_ok = delete_catalog_ok()
    old_delete = H.REFUSALS[H.ROUTE_DELETE]
    try:
        H.REFUSALS[H.ROUTE_DELETE] = old_delete | {
            "garden_seed_batch_version_exhausted"}
        faulty_ok = delete_catalog_ok()
    finally:
        H.REFUSALS[H.ROUTE_DELETE] = old_delete
    record("delete_foreign_error_code",
           "garden_seed_batch_version_exhausted added to DELETE catalogue",
           base_ok and not faulty_ok,
           f"base_ok={base_ok}, after_fault_ok={faulty_ok}")

    # 5. clearing foreign draft (faulty gate)
    orig_apply = M._apply_draft_effect_once
    def faulty_apply(before, res, ev):
        pending = res.pending_draft
        out = orig_apply(before, res, ev)
        if (pending is not None and before.draft_id != 0
                and before.draft_id != pending.draft_id):
            ns = M.clear_draft(out.state)
            return replace(out, state=ns, draft_effect="result",
                           rules=out.rules + (pending.rule,))
        return out
    run_fault("O_DRAFT_FOREIGN_PRESERVED",
              "single gate clears foreign newer draft", M,
              "_apply_draft_effect_once", faulty_apply)

    # 6. accepting old capture instead of new
    def faulty_capture(req_cap, ev_cap, kind, state):
        if orig_capture(req_cap, ev_cap, kind, state):
            return True
        if ev_cap is None:
            return False
        return (kind == "LOOKUP" and req_cap.op_id != 0
                and req_cap.op_id == ev_cap.op_id
                and req_cap.key == ev_cap.key
                and req_cap.fingerprint == ev_cap.fingerprint
                and req_cap.binding == ev_cap.binding
                and req_cap.generation == ev_cap.generation
                and req_cap.bootstrap_epoch == ev_cap.bootstrap_epoch)
    orig_capture = M.capture_matches
    run_fault("O_LOOKUP_REPLACED_REDELIVERY",
              "old request_id accepted as replacement lookup capture",
              M, "capture_matches", faulty_capture)

    # 7. missing DELETE send effect
    def faulty_delete_effect(s, ev):
        r = orig_step(s, ev)
        if "POST_DELETE" in r.effects:
            return replace(r, effects=tuple(
                e for e in r.effects if e != "POST_DELETE"))
        return r
    run_fault("O_BATCH_DELETE_SEND",
              "POST_DELETE effect removed on real model", M, "step",
              faulty_delete_effect)

    # 8. R3.2: consistent rebinding of an existing OperationContext to a new
    # draft must be caught by transition lifecycle continuity (not only by
    # branch-specific scenario assertions).
    rr = ORACLE.OR("NEG_OP_REBIND")
    rr.active()
    rr.trans(ORACLE.local_event("OPEN_EDIT_FORM", batch_id="b1"))
    rr.trans(ORACLE.local_event("FIELD_CHANGED"))
    rr.trans(ORACLE.local_event("SUBMIT_BATCH", op="PATCH",
                                in_revision=False, batch_id="b1",
                                expected=1, payload="neg-op-payload"))
    op0 = rr.s.batch_operation
    rr.trans(ORACLE.transport_event(rr.s, "BATCH"))
    rr.trans(ORACLE.local_event("DISCARD_BATCH_CONTEXT"))
    rr.trans(ORACLE.local_event("CLOSE_DRAFT"))
    rr.trans(ORACLE.local_event("CONFIRM_CLOSE_DRAFT"))
    rr.trans(ORACLE.local_event("OPEN_EDIT_FORM", batch_id="b1"))
    rr.trans(ORACLE.local_event("FIELD_CHANGED"))
    rr.trans(ORACLE.local_event("RECONCILE_EXPLICIT", batch_id="b1"))
    rr.trans(ORACLE.http_event(rr.s, "RECONCILE", status=200, body="batch",
                               batch_version=4))
    before_neg = rr.s
    ev_retry = ORACLE.local_event("RETRY_BATCH_AFTER_RECONCILE")
    res_retry = M.step(before_neg, ev_retry)
    base_trans_ok = (res_retry.disposition == TRANSITION
                     and not transition_violations(before_neg, ev_retry,
                                                   res_retry)
                     and before_neg.recon is not None
                     and before_neg.recon.operation == op0
                     and before_neg.draft_id != op0.draft_id)
    if base_trans_ok:
        rebound = replace(op0, draft_id=before_neg.draft_id,
                          draft_rev=before_neg.draft_content_rev)
        new_reqs = []
        for rq in res_retry.state.reqs:
            if rq.kind == "BATCH":
                new_cap = replace(
                    rq.cap, operation=rebound, draft_id=rebound.draft_id,
                    draft_content_rev=rebound.draft_rev)
                new_reqs.append(replace(rq, cap=new_cap))
            else:
                new_reqs.append(rq)
        after_consistent = replace(
            res_retry.state, batch_operation=rebound,
            batch_draft_id=rebound.draft_id,
            batch_draft_content_rev=rebound.draft_rev,
            reqs=tuple(new_reqs))
        tres = replace(res_retry, state=after_consistent)
        vio_rebind = transition_violations(before_neg, ev_retry, tres)
        detected_rebind = any(
            ("mutated/rebound" in x)
            or ("did not reuse immutable OperationContext" in x)
            for x in vio_rebind)
        record("operation_rebound_on_retry",
               "OperationContext op_id reused with new draft ownership",
               detected_rebind, f"violations={vio_rebind}")
        # Divergent copy (state vs capture) must fail state invariants too.
        after_divergent = replace(
            res_retry.state, batch_operation=rebound)
        vio_div = invariant_violations(after_divergent)
        record("operation_context_capture_divergence",
               "batch OperationContext mutated while capture keeps original",
               bool(vio_div), f"violations={vio_div[:5]}")
    else:
        record("operation_rebound_on_retry",
               "OperationContext op_id reused with new draft ownership",
               False, "precondition failed")
        record("operation_context_capture_divergence",
               "batch OperationContext mutated while capture keeps original",
               False, "precondition failed")

    # 9. R3.3: R16 DELETE branch must stay separate from repeat invariants.
    def ready_r33(tag):
        rr = ORACLE.OR(tag)
        rr.active()
        rr.to_revision_active(("b1", "b2"))
        rr.submit("REVIEW", in_revision=True, batch_id="b1", expected=1)
        rr.trans(ORACLE.transport_event(rr.s, "BATCH"))
        rr.trans(ORACLE.local_event("RECONCILE_EXPLICIT"))
        rr.trans(ORACLE.http_event(rr.s, "RECONCILE", status=200, body="batch",
                                   batch_version=5))
        return rr.s

    b16 = ready_r33("NEG_R16")
    old16 = b16.recon.operation
    ev16 = ORACLE.local_event("RETRY_BATCH_AFTER_RECONCILE", op="DELETE")
    r16_res = M.step(b16, ev16)
    base16_ok = (
        r16_res.disposition == TRANSITION
        and not transition_violations(b16, ev16, r16_res)
        and r16_res.state.batch_operation is not None
        and r16_res.state.batch_operation.op == "DELETE"
        and r16_res.state.batch_operation.op_id > old16.op_id
        and r16_res.state.batch_operation != old16
    )
    if base16_ok:
        new16 = r16_res.state.batch_operation
        # fault a: reuse prior op context
        tampered_reuse_state = replace(
            r16_res.state, batch_operation=old16,
            batch_op_id=old16.op_id, batch_draft_id=old16.draft_id,
            batch_draft_content_rev=old16.draft_rev)
        v_reuse = transition_violations(
            b16, ev16, replace(r16_res, state=tampered_reuse_state))
        # fault b: new DELETE but reusing old op_id
        same_id_op = replace(new16, op_id=old16.op_id)
        new_reqs = []
        for rq in r16_res.state.reqs:
            if rq.kind == "BATCH":
                new_reqs.append(replace(
                    rq, cap=replace(rq.cap, op_id=same_id_op.op_id,
                                    operation=same_id_op)))
            else:
                new_reqs.append(rq)
        tampered_id_state = replace(
            r16_res.state, batch_operation=same_id_op,
            batch_op_id=same_id_op.op_id, reqs=tuple(new_reqs))
        v_id = transition_violations(
            b16, ev16, replace(r16_res, state=tampered_id_state))
        # fault c: stale expected version (not actual reconciled version)
        tampered_ver_state = replace(
            r16_res.state, batch_expected=before_actual_stale(
                b16.recon.actual_version))
        v_ver = transition_violations(
            b16, ev16, replace(r16_res, state=tampered_ver_state))
        record("r16_delete_reused_context_or_stale_version",
               "R16 DELETE reuses old context/new op_id or stale version",
               bool(v_reuse) and bool(v_id) and bool(v_ver),
               f"reuse={v_reuse[:2]} same_id={v_id[:2]} stale={v_ver[:2]}")
    else:
        record("r16_delete_reused_context_or_stale_version",
               "R16 DELETE reuses old context/new op_id or stale version",
               False, "precondition failed")

    # 10. R3.3: invalid nested LOOKUP found card version must not resolve.
    rr = ORACLE.OR("NEG_LOOKUP_VERSION")
    rr.active()
    rr.trans(ORACLE.local_event("OPEN_CREATE_FORM"))
    rr.trans(ORACLE.local_event("FIELD_CHANGED"))
    rr.trans(ORACLE.local_event("SUBMIT_CREATE"))
    rr.trans(ORACLE.transport_event(rr.s, "CREATE"))
    rr.trans(ORACLE.local_event("LOOKUP_CREATE"))
    before_l = rr.s
    ev_l = ORACLE.http_event(rr.s, "LOOKUP", status=200, body="lookup",
                             lookup_status="found", batch_version=0)
    res_l = M.step(before_l, ev_l)
    base_l_ok = (
        res_l.disposition == TRANSITION
        and res_l.classification == H.UNREADABLE_OR_INFRASTRUCTURE
        and res_l.state.creation == "C_uncertain_unchecked"
        and res_l.state.recovery == before_l.recovery
        and res_l.state.recovery is not None
        and not transition_violations(before_l, ev_l, res_l)
    )
    if base_l_ok:
        tampered_l_state = replace(
            res_l.state, creation="C_resolved_success", recovery=None)
        tampered_l = replace(
            res_l, state=tampered_l_state,
            effects=tuple(res_l.effects) + ("CLEAR_OWN_RECOVERY",
                                             "SHOW_BATCH"),
            classification=H.CONFIRMED_SUCCESS)
        v_l = transition_violations(before_l, ev_l, tampered_l)
        record("invalid_lookup_found_completes_intent",
               "invalid nested LOOKUP found version resolves/clears recovery",
               bool(v_l), f"violations={v_l[:3]}")
    else:
        record("invalid_lookup_found_completes_intent",
               "invalid nested LOOKUP found version resolves/clears recovery",
               False, "precondition failed")

    # 11. R3.3: invalid REV_START queue element version must not create pass.
    rr = ORACLE.OR("NEG_REV_START_VERSION")
    rr.active()
    rr.trans(ORACLE.local_event("REFRESH_REVISION_COUNTER"))
    rr.trans(ORACLE.queue_event(rr.s, "REV_COUNTER", items=("b1", "b2")))
    rr.trans(ORACLE.local_event("REVISION_START"))
    before_s = rr.s
    ev_s = ORACLE.http_event(
        rr.s, "REV_START", status=200, body="revision_queue",
        items=("b1", "b2"), total_count=2,
        versions=(("b1", 1), ("b2", 0)))
    res_s = M.step(before_s, ev_s)
    base_s_ok = (
        res_s.disposition == TRANSITION
        and res_s.classification == H.UNREADABLE_OR_INFRASTRUCTURE
        and res_s.state.revision == "R_ready"
        and res_s.state.pass_id == before_s.pass_id
        and res_s.state.pass_items == ()
        and res_s.state.pass_seq == before_s.pass_seq
        and not transition_violations(before_s, ev_s, res_s)
    )
    if base_s_ok:
        new_seq = before_s.pass_seq + 1
        tampered_s_state = replace(
            res_s.state, revision="R_active", pass_seq=new_seq,
            pass_id=new_seq, pass_items=("b1", "b2"), pass_pos=0,
            pass_year=before_s.local_year, pass_owner=before_s.binding,
            pass_original_versions=(("b1", 1), ("b2", 0)))
        tampered_s = replace(
            res_s, state=tampered_s_state,
            effects=tuple(res_s.effects) + ("FIX_SNAPSHOT",),
            classification=H.CONFIRMED_SUCCESS)
        v_s = transition_violations(before_s, ev_s, tampered_s)
        record("invalid_rev_start_creates_pass",
               "invalid queue element version opens a revision pass",
               bool(v_s), f"violations={v_s[:3]}")
    else:
        record("invalid_rev_start_creates_pass",
               "invalid queue element version opens a revision pass",
               False, "precondition failed")

    # 12. R3.3 R07: independent capture draft field diverging from
    # OperationContext must fail lifecycle invariants.
    rr = ORACLE.OR("NEG_R07_CAPTURE")
    rr.active()
    rr.trans(ORACLE.local_event("OPEN_EDIT_FORM", batch_id="b1"))
    rr.trans(ORACLE.local_event("FIELD_CHANGED"))
    rr.trans(ORACLE.local_event("SUBMIT_BATCH", op="PATCH",
                                in_revision=False, batch_id="b1",
                                expected=1, payload="neg-r07-payload"))
    req_r07 = M.get_req(rr.s, "BATCH")
    tampered_reqs = tuple(
        replace(rq, cap=replace(rq.cap, draft_id=999,
                                draft_content_rev=999))
        if rq.kind == "BATCH" else rq for rq in rr.s.reqs)
    tampered_r07 = replace(rr.s, reqs=tampered_reqs,
                           batch_draft_id=999,
                           batch_draft_content_rev=999)
    v07 = invariant_violations(tampered_r07)
    record("r07_capture_draft_divergence",
           "BATCH capture draft fields mutated independently of operation",
           req_r07 is not None and bool(v07),
           f"violations={v07[:4]}")

    # 13. R3.4 SC-DEL-01: non-empty DELETE payload accepted or previous
    # PATCH payload inherited must be detected.
    rr = ORACLE.OR("NEG_SC_DEL_01")
    rr.active()
    rr.to_revision_active(("b1", "b2"))
    rr.trans(ORACLE.local_event(
        "SUBMIT_BATCH", op="PATCH", in_revision=True, expected=1,
        payload="neg-sc-del-01-patch-payload"))
    rr.trans(ORACLE.transport_event(rr.s, "BATCH"))
    rr.trans(ORACLE.local_event("RECONCILE_EXPLICIT"))
    rr.trans(ORACLE.http_event(rr.s, "RECONCILE", status=200, body="batch",
                               batch_version=5))
    before_del = rr.s
    ev_del_ok = ORACLE.local_event("RETRY_BATCH_AFTER_RECONCILE",
                                   op="DELETE", payload="")
    res_del_ok = M.step(before_del, ev_del_ok)
    base_del_ok = (
        res_del_ok.disposition == TRANSITION
        and not transition_violations(before_del, ev_del_ok, res_del_ok)
        and not invariant_violations(res_del_ok.state)
        and res_del_ok.state.batch_operation is not None
        and res_del_ok.state.batch_operation.op == "DELETE"
        and res_del_ok.state.batch_operation.payload == ""
        and res_del_ok.state.batch_payload == ""
    )
    ev_del_bad = ORACLE.local_event("RETRY_BATCH_AFTER_RECONCILE",
                                    op="DELETE", payload="{}")
    res_del_reject = M.step(before_del, ev_del_bad)
    reject_ok = (
        res_del_reject.disposition == REJECT
        and res_del_reject.state == before_del
        and res_del_reject.effects == ()
        and before_del.recon is not None
        and before_del.recon.phase == "ready"
    )
    if base_del_ok and reject_ok:
        # Fault 1: faulty model accepts non-empty body command as transition.
        v_fault_accept = transition_violations(
            before_del, ev_del_bad, res_del_ok)
        fault_accept = any(
            "SC-DEL-01" in x or "non-empty DELETE" in x
            for x in v_fault_accept)
        # Fault 2: outgoing DELETE inherits previous PATCH payload.
        old_payload = before_del.recon.operation.payload
        new_op = res_del_ok.state.batch_operation
        inherit_op = replace(new_op, payload=old_payload)
        tampered_reqs = []
        for rq in res_del_ok.state.reqs:
            if rq.kind == "BATCH":
                tampered_reqs.append(replace(
                    rq, cap=replace(rq.cap, operation=inherit_op,
                                    payload=old_payload)))
            else:
                tampered_reqs.append(rq)
        inherit_state = replace(
            res_del_ok.state, batch_operation=inherit_op,
            batch_payload=old_payload, reqs=tuple(tampered_reqs))
        v_fault_inherit = transition_violations(
            before_del, ev_del_ok, replace(res_del_ok, state=inherit_state))
        v_inv_inherit = invariant_violations(inherit_state)
        fault_inherit = (
            any("SC-DEL-01" in x or "payload" in x
                for x in v_fault_inherit)
            and any("SC-DEL-01" in x or "payload" in x
                    for x in v_inv_inherit))
        record("delete_sc_del_01_payload_violation",
               "non-empty DELETE body accepted or previous PATCH payload "
               "inherited",
               fault_accept and fault_inherit,
               f"accept={v_fault_accept[:2]} inherit={v_fault_inherit[:2]} "
               f"inv={v_inv_inherit[:2]}")
    else:
        record("delete_sc_del_01_payload_violation",
               "non-empty DELETE body accepted or previous PATCH payload "
               "inherited",
               False,
               f"precondition failed base={base_del_ok} reject={reject_ok}")

    return {"total": len(results),
            "detected": sum(1 for x in results if x["detected"]),
            "passed": all(x["detected"] for x in results),
            "results": results}


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def run_all(max_depth: int = 5) -> dict:
    report: dict = {
        "artifact": "Garden G1.1 RG-1 reference model R3.4",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "reference model/checker/vectors artifact; not production/CI",
        "bounds": {
            "max_composite_event_depth": max_depth,
            "bindings": list(M.BINDINGS),
            "years": list(YEAR_ALPHABET),
            "snapshot_item_alphabet": ["b1", "b2"],
            "request_identities": "distinct monotonic request_id and op_id per request/operation; bootstrap_epoch and generation are separate",
            "history": "old captures derived from reachable trace history, not synthetic stale flag",
            "note": "bounded exploration, NOT a mathematical proof of completeness",
        },
    }

    # scenarios
    SS.reset_scenario_observed()
    sc_results = []
    for fn in S.SCENARIOS:
        try:
            fn()
            sc_results.append({"name": fn.__name__, "passed": True})
        except ScenarioFailure as e:
            lines = [f"SCENARIO FAILED: {fn.__name__}: {e.message}",
                     f"initial: {e.initial}"]
            for i, h in enumerate(e.history, 1):
                lines.append(f"{i:02d}. [{h.label}] {_summ_event(h.event)} -> "
                             f"{h.result.disposition} {h.result.rules}")
            lines.append(f"final: {e.final}")
            sc_results.append({"name": fn.__name__, "passed": False,
                               "failure": "\n".join(lines)})
    report["scenarios"] = {
        "total": len(sc_results),
        "passed": sum(1 for x in sc_results if x["passed"]),
        "failed": sum(1 for x in sc_results if not x["passed"]),
        "results": sc_results,
    }

    # oracle
    oracle = run_oracle()
    report["oracle"] = oracle
    # R3.2: validate lifecycle invariants on every state witnessed by deep
    # scenarios and oracle cases (not just bounded BFS states).
    witness_viol = []
    seen_witness = set()
    for ws in list(SS.OBSERVED_SCENARIO_STATES) + list(ORACLE.OBSERVED_STATES):
        key = repr(ws)
        if key in seen_witness:
            continue
        seen_witness.add(key)
        for msg in invariant_violations(ws):
            witness_viol.append({"msg": msg, "state": str(ws)})
    report["witness_state_invariants"] = {
        "passed": not witness_viol,
        "states_checked": len(seen_witness),
        "issue_count": len(witness_viol),
        "issues_sample": witness_viol[:20],
    }
    passed_cases = {x["case"] for x in oracle["results"] if x["passed"]}
    mandatory_missing = [e for e, case in MANDATORY_EVENT_MAP.items()
                         if case not in passed_cases]
    effects_missing = sorted(REQUIRED_EFFECTS
                             - set(oracle["observed_effects"]))
    declared_vals = {
        "session": M.SESSION_STATES, "draft": M.DRAFT_STATES,
        "creation": M.CREATION_STATES, "batch": M.BATCH_STATES,
        "revision": M.REVISION_STATES,
    }
    witness_missing = {}
    witness_reached = {}
    for field, vals in declared_vals.items():
        got = set(ORACLE.OBSERVED_VALUES[field]) | set(
            SS.OBSERVED_SCENARIO_VALUES[field])
        witness_reached[field] = sorted(set(vals) & got)
        miss = [v for v in vals if v not in got]
        if miss:
            witness_missing[field] = miss
    report["coverage"] = {
        "mandatory_events_total": len(ORACLE.MANDATORY_EVENTS),
        "mandatory_events_mapped": len(MANDATORY_EVENT_MAP),
        "mandatory_events_missing": mandatory_missing,
        "required_effects_total": len(REQUIRED_EFFECTS),
        "required_effects_missing": effects_missing,
        "oracle_cases_passed": oracle["passed"],
        "oracle_cases_total": oracle["total"],
        "state_value_witness_total": sum(len(v) for v in declared_vals.values()),
        "state_value_witness_reached": witness_reached,
        "state_value_witness_missing": witness_missing,
        "note": "coverage is established by mandatory transition/effect oracle and "
                "reachability witnesses; raw state count is not the completeness criterion",
    }

    # http catalog
    http = check_http_catalog()
    report["http_catalog"] = {
        "passed": not http["errors"],
        "checks": http["checks"],
        "errors": http["errors"],
    }

    # server
    srv = check_server_protocols()
    report["server_protocols"] = {
        "passed": not srv["errors"],
        "checks": srv["checks"],
        "errors": srv["errors"],
    }

    # exploration
    exp = explore(max_depth)
    cov = coverage(exp["states"])
    full = full_event_completeness(exp["states"], exp["history"],
                                   exp["parent"])
    dead = deadlock_analysis(exp["states"])
    props = property_checks(exp["states"])
    all_viol = exp["violations"] + full["violations"]
    all_counts = Counter((x["kind"], x["msg"]) for x in all_viol)
    state_violations = [x for x in all_viol if x["kind"] == "state"]
    trans_violations = [x for x in all_viol if x["kind"] != "state"]
    all_rules = Counter(exp["rules_exercised"]) + Counter(
        full["rules_exercised"])
    all_effects = Counter(exp["effects_exercised"]) + Counter(
        full["effects_exercised"])
    report["exploration"] = {
        "passed": (not all_viol),
        "max_depth": max_depth,
        "states_visited": len(exp["states"]),
        "states_by_depth": dict(sorted(Counter(
            exp["state_depth"].values()).items())),
        "graph_edges_checked": exp["edges_checked"],
        "full_events_checked": full["events_checked"],
        "full_event_digest": full["digest"],
        "state_coverage": cov,
        "deadlocks": dead,
        "violation_counts": [
            {"kind": k[0], "msg": k[1], "count": n}
            for k, n in all_counts.most_common()
        ],
        "state_violations": len(state_violations),
        "transition_violations": len(trans_violations),
        "violations_sample": all_viol[:20],
        "rules_exercised_count": len(all_rules),
        "rules_exercised": sorted(all_rules),
        "effects_exercised_count": len(all_effects),
        "effects_exercised": sorted(all_effects),
    }
    report["properties"] = {
        "passed": props["passed"],
        "logout_active_states_checked": props["logout_active_states_checked"],
        "revalidating_bootstrap_states_checked":
            props["revalidating_bootstrap_states_checked"],
        "issue_count": len(props["issues"]),
        "issues_sample": props["issues"][:20],
    }

    # negative controls
    neg = negative_controls()
    report["negative_controls"] = neg
    r33_norm = r33_normative_transition_checks()
    report["r33_normative_transition_checks"] = r33_norm

    checks_ok = (
        report["scenarios"]["failed"] == 0
        and oracle["failed"] == 0
        and not mandatory_missing and not effects_missing
        and not witness_missing
        and report["http_catalog"]["passed"]
        and report["server_protocols"]["passed"]
        and report["exploration"]["passed"]
        and report["properties"]["passed"]
        and report["witness_state_invariants"]["passed"]
        and neg["passed"]
        and r33_norm["passed"]
    )
    report["checker_self_check"] = "PASS" if checks_ok else "FAIL"
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--depth", type=int, default=5)
    ap.add_argument("--out", default=str(Path(__file__).with_name(
        "checker_results.json")))
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)
    rep = run_all(args.depth)
    Path(args.out).write_text(json.dumps(rep, ensure_ascii=False, indent=2)
                              + "\n", encoding="utf-8")
    if not args.quiet:
        print("=== Garden RG-1 R3.4 reference model checker ===")
        print("scenarios:", rep["scenarios"]["passed"], "/",
              rep["scenarios"]["total"],
              "FAIL" if rep["scenarios"]["failed"] else "PASS")
        for x in rep["scenarios"]["results"]:
            if not x["passed"]:
                print(x.get("failure"))
        print("oracle:", rep["oracle"]["passed"], "/",
              rep["oracle"]["total"])
        for x in rep["oracle"]["results"]:
            if not x["passed"]:
                print("  ORACLE FAIL", x["case"], x.get("message"), x.get("trace"))
        cov = rep["coverage"]
        print("coverage: mandatory_events_missing",
              cov["mandatory_events_missing"], "required_effects_missing",
              cov["required_effects_missing"])
        print("http_catalog:", "PASS" if rep["http_catalog"]["passed"]
              else "FAIL", rep["http_catalog"]["errors"])
        print("server_protocols:", "PASS" if rep["server_protocols"]["passed"]
              else "FAIL", rep["server_protocols"]["errors"])
        eq = rep["exploration"]
        print("exploration:", "PASS" if eq["passed"] else "FAIL",
              "depth", eq["max_depth"], "states", eq["states_visited"],
              "full_events", eq["full_events_checked"],
              "state_viol", eq["state_violations"],
              "trans_viol", eq["transition_violations"],
              "sinks", eq["deadlocks"]["sink_count"],
              "rules", eq["rules_exercised_count"],
              "effects", eq["effects_exercised_count"])
        for fld, c in eq["state_coverage"].items():
            if c["missing"]:
                print("  missing", fld, c["missing"])
        for v in eq["violations_sample"][:10]:
            print("  VIOLATION:", v["kind"], v["msg"],
                  v.get("rules", ""), v.get("effects", ""))
            if "trace" in v:
                for i, sd in enumerate(v["trace"], 1):
                    print(f"    {i:02d}. {sd}")
                print("    initial:", v.get("initial"))
                print("    final:  ", v.get("final"))
        pr = rep["properties"]
        print("properties:", "PASS" if pr["passed"] else "FAIL",
              "logout_active", pr["logout_active_states_checked"],
              "revalidating_boot", pr["revalidating_bootstrap_states_checked"],
              "issues", pr["issue_count"])
        wv = rep["witness_state_invariants"]
        print("witness_state_invariants:", "PASS" if wv["passed"] else "FAIL",
              "states", wv["states_checked"], "issues", wv["issue_count"])
        for x in wv["issues_sample"][:5]:
            print("  WITNESS VIOLATION:", x["msg"], x["state"][:300])
        print("negative_controls:", "PASS" if rep["negative_controls"]["passed"]
              else "FAIL",
              [(x["name"], x["detected"])
               for x in rep["negative_controls"]["results"]])
        r33n = rep["r33_normative_transition_checks"]
        print("r33_normative_transition_checks:",
              "PASS" if r33n["passed"] else "FAIL",
              [(x["name"], x["passed"]) for x in r33n["results"]])
        print("digest:", eq["full_event_digest"])
        print("checker_self_check:", rep["checker_self_check"])
    return 0 if rep["checker_self_check"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
