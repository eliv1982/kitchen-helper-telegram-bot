# Garden G1.1 — RG-1 Reference Model R3.4: Result Report

**Status:** `RG-1 REFERENCE MODEL R3.4 — READY FOR INDEPENDENT VALIDATION.`
**Gates:** `RG-1 OPEN. RG-2 NOT AUTHORIZED.`
Internal checker PASS is an artifact self-check, not an audit verdict or gate
closure. R3.4 enforces one SC-DEL-01 outgoing DELETE invariant across all
DELETE branches; R3/R3.1/R3.2/R3.3 corrections, AD-01–AD-05 and Q1–Q17 are not
reopened. Normative documents, product code, migrations, SQL vectors,
Foundation, Kitchen, CI and Production were not modified; no
staging/commit/push/deployment.

- Baseline: `main` @ `44d0838b15e278f6ca1347bac775ba89eceec0ca`.
- Scope: only `reference_models/garden_g1_1_rg1/`.

## 1. R3.4 SC-DEL-01 outgoing DELETE invariant

### 1.1 Common request-formation mechanism
- `garden_rg1_http.valid_delete_wire(payload, expected)` encodes SC-DEL-01:
  strictly 0-byte body (`payload == ""`) and `expected_version` only as the
  separate strict query field (`valid_version(expected)`, never in body).
- `_alloc_req` (common allocation for BATCH/RECONCILE) enforces before any
  request exists:
  - BATCH `DELETE`: operation present with `op == "DELETE"`, empty
    `operation.payload`, empty capture payload, valid query `expected`;
    otherwise raises `ValueError` (no request formed).
  - RECONCILE carrying DELETE operation context: payload stays empty.
- All DELETE operation construction uses empty payload explicitly and never
  copies a previous PATCH payload.

### 1.2 Rejection of non-empty payload on every DELETE branch
- Guards and handlers reject before any state change/request/effect when a
  DELETE command has non-empty payload: `SUBMIT_BATCH op DELETE` (revision and
  non-revision), `DELETE_EXHAUSTED`, repeat of prior DELETE, and separately
  confirmed R16 DELETE.
- Resulting disposition is `REJECT`, state is identical to before, no BATCH
  request is created, no `POST_DELETE`/`DELETE_CONFIRMED` is emitted, and
  `ReconContext` remains ready with `actual_version` intact.
- R16 DELETE after a PATCH with non-empty payload starts a new
  `OperationContext(op=DELETE, payload="", draft_id=0, draft_rev=0)`, sends
  `payload == ""` with `expected == recon.actual_version`; the previous PATCH
  context/payload stays untouched. Repeat of prior DELETE preserves original
  empty context.

### 1.3 Checker and counterexample regression
- State invariants: any DELETE `OperationContext` must have empty payload;
  DELETE batch state and BATCH capture must satisfy `valid_delete_wire`;
  captures compare payload/expected with operation/query fields.
- Transition invariants: non-empty DELETE command must be `REJECT` without
  request/state/context change; outgoing DELETE must be 0-byte body with valid
  query `expected_version`; no inheritance of prior PATCH payload; every
  `POST_DELETE` requires an SC-DEL-01-compliant active DELETE request.
- Checker event alphabet includes non-empty `"{}"` payload commands for
  SUBMIT_BATCH (revision/non-revision), DELETE_EXHAUSTED and
  RETRY_BATCH_AFTER_RECONCILE, checked in full-event exploration.
- Evidence:
  - counterexample scenario
    `r34_r16_delete_nonempty_payload_rejected_preserves_recon` (R16
    `payload="{}"` rejected preserving recon, then empty DELETE positive with
    no PATCH payload inheritance);
  - positive/all-branches scenario
    `r34_sc_del_01_all_delete_branches_and_common_mechanism` (direct
    SUBMIT_BATCH, DELETE_EXHAUSTED, repeat DELETE, common allocator rejection);
  - oracle `O_R34_SC_DEL_01_DELETE`;
  - negative control `delete_sc_del_01_payload_violation` (faulty acceptance of
    non-empty body + inherited previous PATCH payload both detected).

## 2. Commands

```bash
python reference_models/garden_g1_1_rg1/check_model.py --depth 5
PYTHONHASHSEED=1 python reference_models/garden_g1_1_rg1/check_model.py --depth 5 --out reference_models/garden_g1_1_rg1/h1.json --quiet
PYTHONHASHSEED=2 python reference_models/garden_g1_1_rg1/check_model.py --depth 5 --out reference_models/garden_g1_1_rg1/h2.json --quiet
```

PostgreSQL vectors unchanged (R3 hardened catalog); recipe in `README.md`.

## 3. Final internal results

- **Scenarios:** 46/46 PASS (incl. 2 new R3.4 scenarios; all previous pass).
- **Oracle:** 45/45 PASS (incl. `O_R34_SC_DEL_01_DELETE`).
- **Mandatory events:** 65/65 covered; **required effects:** 33/33 covered.
- **State-value witnesses:** 38/38.
- **HTTP catalogue/bootstrap order:** PASS; **server protocols:** PASS.
- **Bounded exploration (depth 5):** PASS — 3,844 states; 303,543 graph
  edges; **434,321** full-event/rule checks; 0 state/transition violations,
  0 sinks; 76 rule ids / 71 effect ids exercised.
- **Properties:** 3,282 active logout + 287 revalidating/bootstrap; 0 issues.
- **Witness-state invariants:** 409 unique states, 0 issues.
- **Negative controls:** 15/15 detected.
- **R3.3 normative transition checks:** PASS — repeat preserves context; R16
  DELETE new context + actual version with empty SC-DEL-01 payload.
- **Hash-seed cross-check:** default and `PYTHONHASHSEED=1` identical digest
  `183e774fda4e9abc44303c7d5190415aedd37e4afb1d16e48a9d85bb9c34bea7`,
  identical states/edges/full-event counts.

## 4. SQL vectors and other components

R3 SQL results remain valid and unchanged (PG vectors not modified in R3.4):
52/52 defined normative IDs + N01–N03 supplementary PASS; 16 undefined
historical IDs excluded (Q14); V36/V38 strict class/SQLSTATE + observed
SQLAlchemy (no `ENGINE-*`); V51/P17 full-row rollback incl. `users`.

## 5. Bounds, residual notes, Git

Depth-5 BFS is bounded, not proof of absolute completeness; depth was not
increased. All 38 state values are witnessed by oracle/scenario histories;
their states are checked by lifecycle invariants. Residual notes:
deferred-context UI outside artifact; RG1-42/43/44 doc sync deferred; real PG
races/browser/migration/RG-5 not run.

Git: branch `main`, HEAD `44d0838b15e278f6ca1347bac775ba89eceec0ca`;
tracked `git diff` empty; new files only under untracked
`reference_models/garden_g1_1_rg1/`; no staging/commit/push/deployment/CI.

**RG-1 REFERENCE MODEL R3.4 — READY FOR INDEPENDENT VALIDATION.**

**RG-1 OPEN. RG-2 NOT AUTHORIZED.**
