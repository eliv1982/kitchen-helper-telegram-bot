"""Render PG_VECTORS_CATALOG.md from results.json (RG1-41 R2)."""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def fmt_obj(d) -> str:
    return json.dumps(d, ensure_ascii=False, sort_keys=True)


def main() -> None:
    data = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
    lines = []
    a = lines.append
    a("# Garden G1.1 — RG-1 PostgreSQL 16 Vector Catalog (RG1-41, R2)")
    a("")
    a("**Artifact:** isolated, fully reproducible vector catalog for Contract")
    a("§3.5. Not a migration, not RG-3/Garden tests, not CI; normative documents")
    a("are not modified. Q14 disposition: 52 defined normative IDs are RUN/PASS;")
    a("16 undefined historical IDs are excluded; N01–N03 remain supplementary.")
    a("")
    a("## Recorded run environment")
    a("")
    a(f"- Database (throwaway, isolated): `{data['database']}`")
    a(f"- Server: `{data['server_version']}`")
    a(f"- `bytea_output`: `{data['bytea_output']}`")
    a(f"- psycopg: `{data['psycopg_version']}`; SQLAlchemy: `{data['sqlalchemy_version']}`")
    a("- Container: one-off `postgres:16-alpine` bound to `127.0.0.1` with a")
    a("  Docker-assigned port; removed after the run. Not the project database.")
    a("")
    a("## Reproduction recipe (including preparation and commands)")
    a("")
    a("Run only against a throwaway database whose name starts with")
    a("`garden_vectors`; the runner refuses otherwise.")
    a("")
    a("```bash")
    for cmd in data.get("commands", []):
        a(cmd)
    a("```")
    a("")
    a("For every vector the runner resets the schema from `schema.sql`, loads")
    a("`fixtures.sql`, applies the vector-specific **Setup** SQL below, runs the")
    a("exact vector SQL/parameters/sequence, captures psycopg class/SQLSTATE and")
    a("SQLAlchemy class, and after every expected error executes `ROLLBACK` and")
    a("compares the **complete content of all rows and columns** in")
    a("`garden_seed_batches`, `garden_seed_batch_requests`, `vec_t` (and the")
    a("effective sequence prefix for V51/P17/P01). `skip` is not PASS.")
    a("")
    c = data["counts"]
    a("## Summary")
    a("")
    a(f"- Normative IDs defined by §3.5 and RUN: **{c['normative_defined_run']}**")
    a("  (V01–V49, V51, P01, P17)")
    a(f"- Supplementary new IDs RUN: **{c['supplementary_run']}** (N01–N03)")
    a(f"- PASS: **{c['pass']}**; FAIL: **{c['fail']}**")
    a(f"- Historical defined IDs missing and EXCLUDED from RUN/PASS (Q14): "
      f"**{c['historical_defined_missing_excluded']}** (V50, P02–P16)")
    a("")
    a("## Missing historical IDs — reconciliation (RG1-41 / Q14)")
    a("")
    a("Definitions for these IDs are absent from Contract §3.5. They are not")
    a("reconstructed, not counted as executed/PASS, and not replaced.")
    a("")
    a("| Missing ID | Disposition | Justification |")
    a("|---|---|---|")
    for g in data["gaps"]:
        a(f"| {g['id']} | {g['disposition']} | {g['rationale']} |")
    a("")
    a("N01–N03 are supplementary new observations only. P01/P17 remain the")
    a("defined normative client-side vectors.")
    a("")
    a("## Schema (prepared for every vector)")
    a("")
    a("`schema.sql` mirrors Contract §3.1–§3.2; `users` and `vec_t` are minimal")
    a("test fixtures (`vec_t` only for P01). Full text:")
    a("")
    a("```sql")
    a(data.get("schema_sql", "").rstrip())
    a("```")
    a("")
    a("## Base fixtures")
    a("")
    a("```sql")
    a(data.get("fixtures_sql", "").rstrip())
    a("```")
    a("")
    a("## Vectors (preparation, exact SQL/parameters, expected and actual)")
    a("")
    for r in data["results"]:
        exp = r["expected"]
        act = r["actual"]
        a(f"### {r['id']} — {r['desc']}")
        a("")
        a(f"- Normative ID (in §3.5): {'yes' if r['normative'] else 'no (supplementary N-series)'}")
        a(f"- Operand type: `{r['operand_type']}`")
        a(f"- Mode: `{r.get('mode')}`; params: `{r.get('params')}`")
        a(f"- Expected: `{fmt_obj(exp)}`")
        a(f"- Actual: `{fmt_obj(act)}`")
        a(f"- SQLSTATE / class: `sqlstate={act.get('sqlstate')}`; "
          f"psycopg=`{act.get('psycopg_class') or act.get('client_exception')}`; "
          f"SQLAlchemy=`{act.get('sqlalchemy_class')}`; "
          f"constraint=`{act.get('constraint')}`")
        a(f"- Result: **{'PASS' if r['pass'] else 'FAIL'}**")
        a("")
        if r.get("setup"):
            a("**Setup (after schema + base fixtures):**")
            a("")
            a("```sql")
            for stmt in r["setup"]:
                a(stmt)
            a("```")
            a("")
        a("**Vector SQL / exact expression:**")
        a("")
        a("```sql")
        a(r["sql"])
        a("```")
        a("")
        if r.get("sequence"):
            a("**Complete execution sequence:**")
            a("")
            for i, stmt in enumerate(r["sequence"], 1):
                if isinstance(stmt, dict):
                    a(f"{i}. `{stmt}`")
                else:
                    a(f"{i}. `{stmt}`")
            a("")
    a("## Notes on observed classes and oracle hardening (R2)")
    a("")
    a("- SQLAlchemy mapping by SQLSTATE class: 23xx → `IntegrityError`;")
    a("  22xx → `DataError`; 42xxx → `ProgrammingError`.")
    a("- V36/V38 (`54000`, `chr(0)`): the oracle strictly asserts psycopg")
    a("  `ProgramLimitExceeded` AND SQLSTATE `54000`; SQLAlchemy class must")
    a("  equal the recorded observed class (`OperationalError` under")
    a("  SQLAlchemy 2.0.54); `ENGINE-*` driver failures are NEVER accepted.")
    a("- V44 asserts the stored fingerprint equals 64 lowercase 'a' characters")
    a("  in addition to key and batch id.")
    a("- Every negative-vector ROLLBACK compares ALL significant rows and")
    a("  fields of `users`, `garden_seed_batches`, `garden_seed_batch_requests`")
    a("  and `vec_t` (complete table snapshots), including V51/P17 sequence steps.")
    a("- P01 is a client-side psycopg `DataError` with `sqlstate=None`; no")
    a("  server SQLSTATE is required or reported.")
    a("- V41 with a 63-character fingerprint raises")
    a("  `ck_garden_seed_batch_requests_fingerprint_chars` (23514);")
    a("  V43/V40 overflow `varchar` first with 22001.")
    a("- Not RUN: migration 0015→0016→0015, roles/ACL, backup/restore,")
    a("  two-connection races, browser, RG-5 rehearsal.")
    a("")
    (HERE / "PG_VECTORS_CATALOG.md").write_text("\n".join(lines) + "\n",
                                                encoding="utf-8")
    print("wrote", HERE / "PG_VECTORS_CATALOG.md")


if __name__ == "__main__":
    main()
