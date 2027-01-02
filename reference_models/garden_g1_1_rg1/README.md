# Garden G1.1 — RG-1 Reference Model R3.4 (Seed Core A)

**Status:** `RG-1 REFERENCE MODEL R3.4 — READY FOR INDEPENDENT VALIDATION`.
`RG-1 OPEN. RG-2 NOT AUTHORIZED.`

Isolated artifact for R3.4 SC-DEL-01 remediation: one outgoing DELETE invariant
(strictly 0-byte body, `expected_version` only in query, never inherits prior
PATCH payload), non-empty payload commands rejected without sending a request
or losing reconciliation context, enforced in the common request-formation
mechanism and checker for every DELETE branch. R3/R3.1/R3.2/R3.3 corrections,
AD-01–AD-05 and Q1–Q17 are not reopened. Not production code, not imported by
`house_helper`, not in CI/pytest, no new dependencies; normative documents,
code, migrations, configuration, Foundation, Kitchen and Production are
untouched. No staging/commit/push/deployment.

## Contents

| Path | Purpose |
|---|---|
| `Q1_Q17_DECISIONS_REGISTRY.md` | Approved decisions → implementation/evidence (with R3.4 note) |
| `garden_rg1_model.py` | R3.4 model: single executable rule table; immutable `OperationContext`; SC-DEL-01 enforced in `_alloc_req` and all DELETE guards/handlers (SUBMIT_BATCH, DELETE_EXHAUSTED, repeat/R16 retry); R07 capture ownership; strict version checks; deferred contexts; single draft-effect gate |
| `garden_rg1_http.py` | Closed route/error catalogue, `classify_http`, `valid_version`, `valid_delete_wire` (SC-DEL-01), `valid_queue_versions`, `bootstrap_precheck`, server protocols |
| `garden_rg1_rules.py` | Thin re-export only — no independent guard table remains |
| `garden_rg1_oracle.py` | Independent mandatory transition/effect oracle (45 cases incl. R3.4 and 10-step S11 trace) |
| `garden_rg1_scenarios.py`, `scenario_support.py` | 46 executable scenarios (incl. 2 R3.4 R16 payload="{}" / empty DELETE scenarios) |
| `check_model.py` | Bounded reachability with trace-history captures; determinism + executable-rule uniqueness; full catalogue; state/transition lifecycle + SC-DEL-01 invariants; witness-state invariants; repeat vs R16 checks; 15 negative controls; coverage |
| `vectors/` | Hardened RG1-41 PostgreSQL 16 catalog, unchanged from R3 |
| `TRACEABILITY_MATRIX.md`, `RESULT_REPORT.md` | Traceability, residual notes, final R3.4 report and Git state |

## Commands

```bash
python reference_models/garden_g1_1_rg1/check_model.py --depth 5
PYTHONHASHSEED=1 python reference_models/garden_g1_1_rg1/check_model.py --depth 5 --out reference_models/garden_g1_1_rg1/h1.json --quiet
PYTHONHASHSEED=2 python reference_models/garden_g1_1_rg1/check_model.py --depth 5 --out reference_models/garden_g1_1_rg1/h2.json --quiet
```

PostgreSQL vectors (unchanged R3 catalog; isolated throwaway database only):

```bash
docker run --rm -d --name garden-rg1-vectors -e POSTGRES_PASSWORD=throwaway -e POSTGRES_DB=garden_vectors_rg1 -p 127.0.0.1::5432 postgres:16-alpine
# wait for pg_isready, then:
PORT=$(docker port garden-rg1-vectors 5432/tcp | sed 's/.*://')
GARDEN_VECTORS_CONFIRM_ISOLATED=1 \
GARDEN_VECTOR_DSN="postgresql://postgres:throwaway@127.0.0.1:${PORT}/garden_vectors_rg1" \
  .venv/Scripts/python.exe reference_models/garden_g1_1_rg1/vectors/run_vectors.py
python reference_models/garden_g1_1_rg1/vectors/make_catalog_md.py
docker stop garden-rg1-vectors
```

## Explicit bounds (R3.4)

Bounded exploration is **not** a proof of absolute completeness:

- composite event depth **5**; reachable states 3,844; graph edges 303,543;
  full-event checks 434,321; 0 violations/sinks;
- bindings `NONE/B1/B2`; years `2026/2027`; snapshot alphabet `b1/b2`;
- distinct monotonic `request_id`/`op_id`; separate `generation` and
  `bootstrap_epoch`; old captures from reachable trace history;
- SC-DEL-01: outgoing DELETE strictly 0-byte body (`payload == ""`),
  `expected_version` via separate strict query field, previous PATCH payload
  never inherited; non-empty payload command rejected with state/recon intact;
- R07 captures derive draft ownership only from `OperationContext`; strict
  version checks cover nested card/list/queue fields before E4;
- shallow BFS misses deep states; reachability of all **38** declared state
  values is witnessed by 45 oracle cases + 46 scenarios; lifecycle invariants
  are checked on 409 unique witness states in addition to BFS;
- transition/effect coverage via mandatory oracle, R3/R3.1/R3.2/R3.3/R3.4
  scenarios and rule/effect inventory — not raw state count.
