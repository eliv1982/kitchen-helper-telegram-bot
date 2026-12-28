# House Helper — PP-01-A2-4 Release Record

## Production Cutover, Recipe Reader Activation and Release Closure

**Record date:** 2026-12-28

**Status:** PP-01-A2-4 **RELEASED / DEPLOYED** — all seven release gates **PASS**; production cutover complete; **Recipe Reader ON**; rollback not required; final integrity verification PASS; **post-activation production recipe-bound POST remains unverified**; **Level 2 rollback readiness UNVERIFIED / NOT AUTHORIZED** (audit R1 F1; corrected cleanup is a partial offline investigation only, not an executable or qualified rollback runbook; safe multi-tab transition qualification deferred to a separate work package); Kitchen product completion is not declared.

**Authorization:** Owner/Teya authorized the production cutover (received **2026-12-28T03:25:00Z**) and the subsequent Recipe Reader activation (received **2026-12-28T03:45:00Z**), recorded as **KHD-87**. Teya acceptance is confirmed in the Owner-supplied Kitchen → Garden handoff dated 2026-12-28 (recorded as Owner-provided evidence).

| Field | Value |
|---|---|
| Release | **PP-01-A2-4** — integrated release of PP-01-A2-1 durable recipe context, PP-01-A2-2 recipe read and measures, PP-01-A2-3 WP-1/WP-2/WP-3 exact identity and Reader UI, and HH-BRAND-01-FIX-02 |
| Production SHA | **`0cab22dd397116209f8f4ac7b44b70cf6701c305`** (`main` @ `0cab22d`) |
| Image | **`house-helper:0cab22dd3971`**, image ID `sha256:b622a9264b4afc0b359d35e2f4bfbccb7493c527e48bfc13d70b74c566da34da` |
| CI | **CI #122 PASS** — push-triggered run `52007999768`; `test (3.10)` and `test (3.12)` succeeded (verified in the KHD-86 record) |
| Database | PostgreSQL **16.15**, schema **`0015_recipe_context_binding`** |
| Option A rollback | **`fe02edccb0e9d8a8a0f3fe32013844e1636ce8b5`** — artifact qualified and retained, never started on production; **Level 2 rollback operational readiness UNVERIFIED / NOT AUTHORIZED** (see §7.1; corrected cleanup is a partial offline investigation only, not an executable or qualified runbook; multi-tab transition qualification deferred to a separate work package) |
| Cutover | **2026-12-28 03:30:13–03:33:24 UTC** (3 min 11 s); serving healthy **03:33:24 UTC**; Reader OFF at cutover. **This cutover performed the only schema migration (`0014` → `0015`).** |
| Reader activation | **ON since 2026-12-28T03:48:34Z**; **migration-free** — env flag write and application container recreation only; no schema change, no migration, DB container unchanged; healthy **03:48:42 UTC** |
| Final integrity | **PASS — 2026-12-28T03:56:34Z** |
| Rollback | **Not required**; Level 1 and Level 2 rollback not executed; **Level 2 readiness UNVERIFIED / NOT AUTHORIZED** |
| Evidence | Sanitized evidence preserved outside Git; manifests verified 2026-12-28 (see §8); audit R1 targeted verification in a new separate evidence directory |
| Formal release closure | This record (documentation only); Owner staging/commit/push remains separate and not performed here |

---

## 1. Purpose, scope and authorization

This record closes **PP-01-A2-4** as a production release: it records the Owner-authorized cutover to `0cab22dd397116209f8f4ac7b44b70cf6701c305` on schema `0015_recipe_context_binding`, the separate Owner-authorized activation of the Recipe Reader, the verification results, the preserved limitations and the rollback posture. It is additive and does not rewrite earlier records or results.

The Owner/Teya authorizations are preserved in the evidence directories:

- `2026-12-28-cutover-a24/AUTHORIZATION.txt` — execute the prepared production cutover for release `0cab22d`, Option A rollback `fe02edc`, target schema `0015`, **Reader OFF**; do not activate Reader or modify unrelated services.
- `2026-12-28-reader-on-a24/AUTHORIZATION.txt` — enable `HOUSE_HELPER_RECIPE_READER=1` on `0cab22d`, schema `0015`; restart the application service only; verify and return Reader to OFF under Level 1 if activation fails; no code changes, migrations, commits or pushes.

This record was prepared from the sanitized evidence identified in §8. No production access, product code, test, migration, configuration, manual CI, commit, push, staging, restart or flag change was performed to write it. No credentials, cookies, tokens, continuity-key material, row contents or database dumps are copied into this record or Git.

**Migration and Reader activation are distinct events.** The schema migration (`0014_user_measure_overrides` → `0015_recipe_context_binding`) was executed only during the cutover (`2026-12-28T03:32:49–03:32:56Z`, while the serving web container was stopped). The later Recipe Reader activation (`2026-12-28T03:48:34Z`) was **migration-free**: no migration, no schema change, no code change and no database-container change — only the `HOUSE_HELPER_RECIPE_READER=1` environment write and application-container recreation with the same `0cab22d` image.

**Audit R1 correction (F1):** independent Codex audit R1 found that the preserved cutover runbook §5.3 step 2 instructed `HouseHelperStorage.cleanupAll(localStorage)` while the accepted contract and shipped implementation store private recovery namespaces in per-tab `sessionStorage`. The original runbook, evidence and manifests are preserved unchanged. The correction record [`PP-01-A2-4_Level_2_Rollback_Correction_Record_2026-12-28.md`](../architecture/PP-01-A2-4_Level_2_Rollback_Correction_Record_2026-12-28.md) records a **partial offline investigation only** (single-tab), not an executable or qualified rollback runbook; **Level 2 rollback readiness is UNVERIFIED / NOT AUTHORIZED**; safe multi-tab transition qualification is deferred to a separate work package.

Gates 5 and 6 and the HH-BRAND-01-FIX-02 final acceptance remain recorded in the earlier, preserved record [`docs/architecture/PP-01-A2-4_Gate_6_Final_Acceptance_and_Gate_5_Applicability_Record_2026-12-27.md`](../architecture/PP-01-A2-4_Gate_6_Final_Acceptance_and_Gate_5_Applicability_Record_2026-12-27.md); this record does not duplicate that detail.

---

## 2. Release scope

PP-01-A2-4 is the integrated production release of the accepted Kitchen A2 line and the FIX-02 behavioral remediation:

| Increment | Accepted state before release | Reference |
|---|---|---|
| PP-01-A2-1 Durable Recipe Context | Closed; durable recipe binding, reset/consent, idempotency/recovery/replay; schema 0015 revision `fe02edc` | `docs/product/PP-01-A2-1_Implementation_Record.md` |
| PP-01-A2-2 Recipe Read & Measures | Owner accept, KHD-73; committed `1f65a4b`, CI #110 PASS | `docs/product/PP-01-A2-2_Implementation_Record.md` |
| PP-01-A2-3 WP-1 Server Identity Foundation | Owner accepted; commit `2a88c3a` | `docs/architecture/PP-01-A2-3_WP1_Acceptance_Record_2026-12-10.md` |
| U-17 / IA-F03 storage contract and server foundation | KHD-76, KHD-78 | `docs/architecture/PP-01-A2_Architecture_Lock_v1.2.md` |
| PP-01-A2-3 WP-2 Client Identity Foundation | KHD-79; `e6a1d27`, CI #120 PASS | `docs/architecture/PP-01-A2-3_WP-2_Acceptance_Record_2026-12-25.md` |
| PP-01-A2-3 WP-3 Adaptive Workspace UI (Reader) | KHD-81; `b4a2f0e`, CI #121 PASS; AC-01–AC-25 accepted | `docs/architecture/PP-01-A2-3_WP-3_Acceptance_Record_2026-12-25.md` |
| HH-BRAND-01-FIX-02 | KHD-86 final acceptance; CI #122 PASS; Gate 6 / KHD-50 30/30 PASS; Gate 5 applicability confirmed | `docs/architecture/PP-01-A2-4_Gate_6_Final_Acceptance_and_Gate_5_Applicability_Record_2026-12-27.md` |

The release exposes the accepted Reader experience with canonical quantities primary, additional measure annotations where supported, personal measures, temporary source-glass selection without automatic choice, in-recipe navigation up to 20 views, and the contextual composer with exact binding and explicit consent. Existing Web and Telegram chat, history, favorites, recipe-based shopping lists, profile and operations are preserved. No new feature beyond the accepted increments is claimed.

---

## 3. Seven release gates

All seven PP-01-A2-4 release gates passed before the formal release closure recorded here. Evidence for Gates 1–4 is preserved under `house_helper-a2-4-evidence`; Gates 5–6 are the preserved KHD-86 results and were not repeated.

| Gate | Result | Evidence summary |
|---|---|---|
| 1 — Compatible rollback artifact | **PASS** | Option A rollback `fe02edccb0e9d8a8a0f3fe32013844e1636ce8b5` selected and qualified (`2026-12-27-gate1-rollback`): durable binding, reset authorization, recovery/retry/replay, Reader-off refusal, 132 SQLite tests and 88 PostgreSQL tests passed; isolated image `house-helper:a24-rollback-fe02edccb0e9` (`sha256:e6d541d41979fe319d54f99a807bdac0808ffa91367f67f8c62b476bc6adcb98`) starts on schema 0015, refuses schema 0014 (`check-schema` exit 4), and matches the 0015 object contract. This is artifact qualification; **Level 2 operational rollback readiness is UNVERIFIED / NOT AUTHORIZED** under audit R1 (§7.1); the corrected cleanup is a partial offline investigation only, not an executable or qualified runbook. |
| 2 — Disposable-copy migration and rollback rehearsal | **PASS** | `2026-12-27-gate2-gate3`: protected schema-0014 copy restored; schema-0014 object contract and counts matched; RC image migrated the copy to schema 0015 with unchanged-table digests preserved; RC Reader OFF; Option A `fe02edc` started on the schema-0015 copy with recovery compatibility and data preservation verified. |
| 3 — Schema 0015 recovery rehearsal | **PASS** | `2026-12-27-gate2-gate3`: format-v2 schema-0015 recovery archive created and verified; official isolated `--network none` rehearse restored and cleaned up; separate restore matched the source object contract and table digests. |
| 4 — Migration, Object Contract and operational-checkout consistency | **PASS** (live consistency; Level 2 cleanup sub-evidence superseded/unverified) | `2026-12-27-gate4-a24` prepared isolated RC/Option A provenance, proxy/HTTPS/cookie behavior, continuity-key plan and an initial Level 2 cleanup check whose wrong-storage instruction is superseded by audit R1 and is **not relied upon** (§7.1). Live consistency was verified at cutover (`2026-12-28-cutover-a24/verification/gate4-live.json`): **serving** uses RC checkout `/home/elvi/apps/house_helper-deploy-0cab22d` @ `0cab22d` and image `house-helper:0cab22dd3971`; **purge** uses RC checkout, image tag `0cab22dd3971` and RC compose; **offsite** resolves its script `deploy/offsite_backup.py`, `maintenance.py` and object-contract fixture from the RC checkout, while its compose-file pin remains the KHD-59 staging checkout `/home/elvi/apps/house_helper-staging-ddca096/deploy/compose.postgres.yaml` because live PostgreSQL bind-mounts its configuration files from there; all share the schema-0015 object-contract digest `85a9c1ad…` and fixture SHA-256 `9c301bd0…`. **No offsite backup run was executed after cutover within the evidence window**; the offsite result here is configuration/checkout provenance only. |
| 5 — Model-specific context limits and provider-error verification | **PASS** | KHD-82 Gate 5 evidence applies to `0cab22d` per KHD-86; production settings and limits unchanged, bound modules unchanged, conservative budget 595,340 < 1,050,000, 71 targeted offline tests passed. No live provider probe repeated. |
| 6 — KHD-50 Behavioral Evaluation | **PASS** | KHD-86: run `owner-approved-2026-12-26-0cab22d-a`, 30/30 answered, 30 PASS / 0 FAIL, zero critical safety violations, failures not waived; 23 provider requests (seven deterministic samples used zero provider calls). Historical FAILED 24/6 baseline and intermediate results preserved unchanged. |
| 7 — KHD-29 separate Owner release authorization | **PASS** | Explicit Owner/Teya authorization received 2026-12-28T03:25:00Z for the cutover (with Reader OFF) and 2026-12-28T03:45:00Z for Reader activation; cutover and activation executed; Teya acceptance confirmed in the Owner-supplied handoff. |

**Execution-note on formal closure:** the historical `2026-12-28-cutover-a24/disposition.json` preserves `gate_4_closed: false`, `gate_7_closed: false` and `product_release_declared: false` as cutover execution-time flags. Those flags belong **solely to the cutover record**. The separate `2026-12-28-reader-on-a24/disposition.json` records `overall: PASS` and does not carry those gate/closure flags; they are not attributed to the Reader activation record. The Owner-supplied handoff records Gates 4 and 7 as PASS and all seven gates passed; this record is the formal documentary closure of the PP-01-A2-4 release, not a declaration that Kitchen as a product is complete. Level 2 rollback readiness remains **UNVERIFIED / NOT AUTHORIZED** under audit R1 (§7.1).

---

## 4. Production cutover — 2026-12-28

### 4.1 Before and after

| Item | Before cutover | After cutover |
|---|---|---|
| Serving revision | `cd32408e8496c4ba05ff378a110c34257ba6ad84` | **`0cab22dd397116209f8f4ac7b44b70cf6701c305`** |
| Serving image | `house-helper:cd32408e8496` | **`house-helper:0cab22dd3971`** |
| Schema | `0014_user_measure_overrides` | **`0015_recipe_context_binding`** |
| PostgreSQL | 16.15 | 16.15 — same container, not recreated |
| Recipe Reader | unset (OFF) | unset (OFF) at cutover; ON from 03:48:34 UTC (§5) |
| Continuity keys | unset | both set; key ID `a24c1`; key material not recorded |
| Public TLS/HTTPS | HTTPS 200 / HTTP 301 | HTTPS 200 / HTTP 301; HSTS `max-age=86400`, `nosniff`, `DENY` |

### 4.2 Timeline (UTC)

| Time | Event |
|---|---|
| 03:25:00 | Owner cutover authorization received |
| 03:26:34–03:27:05 | Fresh production preflight; Mode B verification PASS |
| 03:27:32 | Purge and offsite timers paused for the cutover window |
| 03:29:30 | Host RC and rollback artifacts installed and verified (LF, detached, clean; payload hashes match qualified images) |
| 03:30:05 | Both continuity keys written to the application env file (mode 0600) |
| 03:30:13 | Serving web container stopped (exit 143); writes quiesced; no other DB sessions |
| 03:30:28–03:31:42 | Format-v2 schema-0014 recovery archive published, verified, isolated-rehearsed and re-verified |
| 03:32:02 | First `enroll.py migrate` attempt refused `volume_identity` (exit 3) before any migration; schema remained 0014; journal not mutated |
| 03:32:49–03:32:56 | Authorized migration retry: RC image and RC migration payload, compose file matching the live cluster mounts; exit 0, `upgrade`, 11 authorized steps, revision `0015_recipe_context_binding` |
| 03:33:04 | Post-migration integrity checks PASS (schema 0015 columns present; counts preserved; object contract digest matches) |
| 03:33:17–03:33:24 | RC web service started from RC checkout and image; healthy; serving restarts 0 |
| 03:33:31 | Operational pins switched: serving and purge point at RC `0cab22d` checkout/image `0cab22dd3971`; offsite script/maintenance/object-contract resolve from RC `0cab22d` checkout while the KHD-59 staging compose pin is retained for live PostgreSQL mounts |
| 03:33:37–03:34:19 | Format-v2 schema-0015 post-cutover archive published, verified, isolated-rehearsed and cleaned up |
| 03:34:34 | Purge dry-run (`would delete 1 row(s)`, OIDC state only; nothing changed); public HTTPS verified |
| 03:35:30 | Logout cookie attributes verified (`__Host-hh_session`, `Secure`, `HttpOnly`, `SameSite=Lax`, `Path=/`, no `Domain`) |
| 03:36:28–03:36:33 | Post-cutover Mode B PASS; purge timer re-armed; persistent catch-up purge ran and deleted 1 expired OIDC state row |
| 03:37:24 | Offsite timer re-armed; offsite catch-up did not fire (`offsite_catch_up_fired: false`) |
| 03:38:23 | Final state observed; public HTTPS `/healthz` 200 and HTTP 301 verified |
| 03:42:29–03:42:38 | Authenticated smoke with the Owner-authorized signed-in browser session PASS |

### 4.3 Protective `volume_identity` refusal (first migrate attempt)

The first migration attempt (03:32:02 UTC) was refused by `enroll.py` Mode B with exit 3: `refused [volume_identity]: the container carries an unexpected mount`. The live PostgreSQL container bind-mounts `postgresql.conf` and `pg_hba.conf` from the KHD-59 staging checkout `/home/elvi/apps/house_helper-staging-ddca096/deploy/`, while the RC compose file authorizes the RC checkout paths. The refusal left schema 0014 unchanged and did not mutate the journal. The authorized retry used the same RC image and RC migration payload but passed the staging compose file that records the actual live cluster mounts, matching the retained KHD-59 pin; it exited 0 and migrated to schema 0015. The database container was not recreated and the mounts were not relocated. This was an explained protective stop before migration, not a failed data migration.

### 4.4 Recovery archives

| Archive | Scope | Details |
|---|---|---|
| `house-helper-a24-cutover-20261228T033023Z.tar` | Pre-migration schema 0014 | 133,120 bytes; SHA-256 `25089bab0935ec4013a5a87d251b0cfc748b79480b316ace97d3d515a359624a`; format v2; schema `0014_user_measure_overrides`; 21 tables, 241 rows, sequence `[96, true]`; `verify-archive` PASS; isolated `--network none` restore PASS (run `616a038436cead0b688779dc5cab0f44`), cleanup confirmed; no offsite copy created. |
| `house-helper-a24-postcutover-20261228T033337Z.tar` | Post-cutover schema 0015 | 143,360 bytes; SHA-256 `a0c6f0a2ea8dab6aba81bc3d684d7013a0b4d1c916fd6826238723b5d7262248`; format v2; schema `0015_recipe_context_binding`; 21 tables, 241 rows, sequence `[96, true]`; `verify-archive` PASS; isolated `--network none` restore PASS (run `d79e8a15d8c95fadb192b1b3e7ba3987`), cleanup confirmed; app image `0cab22dd3971`; object-contract SHA-256 `9c301bd0…`; no offsite copy created. |

### 4.5 Integrity, operational pins and post-cutover verification

- Migration left data counts unchanged: 2 users, 12 conversations, 96 messages, 48 turn requests, 18 favorite recipes, 3 shopping lists, 21 tables, 241 rows; bound turn requests 0; negative reset boundaries 0.
- Operational consistency PASS (Gate 4 live): **serving** uses `/home/elvi/apps/house_helper-deploy-0cab22d` @ `0cab22d` and image `0cab22dd3971`; **purge** uses the same RC checkout, image tag `0cab22dd3971` and RC `deploy/compose.postgres.yaml`; **offsite** resolves its script (`deploy/offsite_backup.py`), `maintenance.py` and object-contract fixture from the RC checkout, but its compose-file pin remains `/home/elvi/apps/house_helper-staging-ddca096/deploy/compose.postgres.yaml` under KHD-59 because the live PostgreSQL container bind-mounts its configuration from that staging checkout. All share the schema-0015 object-contract digest `85a9c1ad…` and fixture SHA-256 `9c301bd0…`. **No offsite backup run was executed after cutover inside the evidence window**: the offsite timer was re-armed at 03:37:24Z, `offsite_catch_up_fired` is false, last offsite was 2026-12-27T04:17:12Z and next was scheduled for 2026-12-28T04:23:04Z (not observed); the Gate 4 offsite finding is configuration/checkout provenance only, not a backup-run verification.
- PostgreSQL container `5b021cccb194d5ca9fab2221ba2cb581ef140c09bdcdc3a6263dec9c1b7f0635` was unchanged (started 2026-11-25T19:01:22.981119831Z; system identifier `7710180270781173795`). No unrelated service or container was modified.
- **Runbook §3 post-cutover verification: 11/11 observed PASS, none not observed**, including serving health/revision, HTTPS 200, HTTP 301, HSTS/`nosniff`/`DENY`, shell `data-recipe-reader="0"` with `reader.js` not loaded, logout cookie attributes, authenticated `/auth/me` continuity marker, continuity-form list applied `string-v1-continuity`, recipe-bound request refused `409 recipe_reader_disabled` with no new row, purge dry-run and schema-0015 archive verify, and matching 0015 provenance across serving, purge and offsite as qualified above (offsite compose pin remains KHD-59 staging; no offsite backup execution observed).
- **Authenticated smoke PASS** using the Owner-authorized signed-in browser session: `/auth/me` 200 with `session_continuity` (marker prefix `c1.a24c1`, 52 characters; full marker not recorded), `Cache-Control: no-store`, `Referrer-Policy: no-referrer`; continuity-form `GET /api/conversations` 200 with `X-HH-Identity-Format-Applied: string-v1-continuity` (6 conversations); recipe-bound POST answered `409 recipe_reader_disabled` (`retryable: false`, applied `string-v1-continuity`); counts before and after unchanged (12 conversations, 96 messages, 48 turn requests, 0 bound); serving healthy and schema 0015 after smoke.
- Timers were re-armed only after persistence of the schema-0015 archive; final observation recorded both timers `enabled/active`; next purge `2026-12-29T03:34:28Z`, next offsite `2026-12-28T04:23:04Z`, last offsite `2026-12-27T04:17:12Z` (the next offsite run falls outside the evidence window; its outcome is not claimed).
- No 0014 image was started on schema 0015; the rollback image `fe02edc` was not started; Level 2 cleanup was not executed; no rollback was required.

---

## 5. Recipe Reader activation — 2026-12-28

Separately authorized at 03:45:00Z after cutover verification. Fresh preflight at 03:48:03Z showed Reader unset, serving healthy on `0cab22dd3971`, schema 0015, Mode B PASS and both continuity keys set.

**Reader activation was migration-free.** No migration, schema change or code change was performed after the cutover migration; `migrations: false`, `code_changes: false`, `application_service_restarted_only: true` and `db_container_unchanged: true` in the activation disposition. Only `HOUSE_HELPER_RECIPE_READER=1` was appended to the env file and the application container was recreated on the same `0cab22d` image and schema 0015.

| Time (UTC) | Event |
|---|---|
| 03:48:34 | `HOUSE_HELPER_RECIPE_READER=1` appended to env file (mode 0600) |
| 03:48:35 | Application service recreated only; new container `4ae9981395e7fde7fb1e94a1fbd459632ca4361f3d8f866efd021f4549d24296`; DB container unchanged |
| 03:48:42 | Serving healthy |
| 03:48:50 | Public shell and paired assets verified (`data-recipe-reader="1"`, `reader.js` loaded, asset generation `c3535305207a9d913ce57d8526efec2e` identical across identity/storage/reader/logic/shell) |
| 03:49:22 | Maintenance and backup configuration verified PASS (Mode B, timers, KHD-59 mounts retained, unrelated containers unchanged) |
| 03:50:14–03:52:56 | Authenticated Web verification (Owner-authorized Edge session) |
| 03:55:00 | Telegram ordinary chat verification (Owner-authorized Telegram Desktop session) |
| 03:56:34 | Final integrity verification PASS |

### 5.1 Verification results

The Reader activation disposition records **overall PASS** within its authorized verification scope:

| Check | Result | Evidence |
|---|---|---|
| Health | **PASS** | `/healthz` 200, serving healthy, schema 0015, restarts 0 |
| Authenticated continuity | **PASS** | `/auth/me` 200 marker prefix `c1.a24c1`; `/api/conversations` 200 applied `string-v1-continuity` (6 conversations) |
| Paired assets | **PASS** | Shell `data-recipe-reader="1"`; all five assets share generation `c3535305…`; `reader.js` loaded; unavailable screen hidden |
| Reader functionality | **PASS (GET and UI path only — see §5.2)** | `GET /api/conversations/{id}/messages/{mid}/recipes/{pos}?measures=1` 200, `measures_status: available`, title present, 9 ingredients; Reader pane opened with title, ingredients and preparation visible |
| Contextual composer | **PASS** | Chip present; ordinary-question and ask-about-recipe toggles work |
| Favorites | **PASS** | `GET /api/favorites` 200 (4 items); UI list and detail opened |
| Shopping | **PASS** | `GET /api/shopping-lists` 200 (1 list); UI list and items opened |
| Ordinary Web chat | **PASS** | Message sent, assistant replied; counts 96 → 98 messages and 48 → 49 turn requests |
| Ordinary Telegram chat | **PASS** | Delivered and assistant replied; counts 98 → 100 messages and 49 → 50 turn requests; bot polling |
| Maintenance and backup | **Configuration verification PASS** | `maintenance.json` / `maintenance-final.json`: Mode B PASS; purge and offsite timers `enabled/active`; KHD-59 mounts retained; DB unchanged; unrelated containers unchanged. No backup or offsite backup job was executed by Reader activation itself; next offsite remained scheduled for `2026-12-28T04:23:04Z`. |

Final observed counts at 03:56:34Z: 2 users, 12 conversations, 100 messages, 50 turn requests, 18 favorite recipes, 3 shopping lists, 19 message recipes, 2 Telegram links, **0 bound turn requests**.

### 5.2 Unverified post-activation write path

**Post-activation production recipe-bound POST remains unverified.** The authenticated Web verification recorded `bound_post_after_activation.sent: false` and `bound_count_unchanged: 0`: Reader functionality was verified through the measure-enabled recipe GET, the rendered Reader pane and the contextual composer, not through the write path after Reader activation. The OFF-state refusal (`409 recipe_reader_disabled`) was verified before activation; the ON-state bound write path was not exercised in production.

This is a bounded post-activation smoke follow-up, **not** a basis to repeat the A2-4 qualification. The recommended confirmation is one ordinary question through an open recipe by the Owner (or a natural primary-user confirmation if the primary user exercises the scenario in normal use), without extracting credentials or private data. The absence of a result must not be recorded as PASS.

---

## 6. Final production state and preserved limitations

### 6.1 Final production state (observed 2026-12-28T03:56:34Z)

| Item | State |
|---|---|
| Host | `elivcloud`; public URL `https://house.elivcloud.org` |
| Serving container | `4ae9981395e7fde7fb1e94a1fbd459632ca4361f3d8f866efd021f4549d24296`; healthy; started 2026-12-28T03:48:35.312670387Z; restarts 0 |
| Image / revision | `house-helper:0cab22dd3971` (`sha256:b622a926…`); revision `0cab22dd397116209f8f4ac7b44b70cf6701c305` |
| Database | PostgreSQL 16.15, schema `0015_recipe_context_binding`; container unchanged; healthy; restarts 0; system identifier `7710180270781173795` |
| Application settings | `HOUSE_HELPER_RECIPE_READER=1`; structured recipes 1; continuity key ID `a24c1`; continuity key set (material not recorded); public URL `https://house.elivcloud.org` |
| Operational pins | `HOUSE_HELPER_CHECKOUT=/home/elvi/apps/house_helper-deploy-0cab22d`; `HOUSE_HELPER_IMAGE_TAG=0cab22dd3971`; `HOUSE_HELPER_PG_ACTIVATE=1`; env file mode 0600; KHD-59 staging compose pin retained for PostgreSQL mounts |
| Public HTTP(S) | HTTPS `/healthz` 200 (`{"status":"ok"}`); HTTP 301 to HTTPS; HSTS `max-age=86400` |
| Shell | `data-recipe-reader="1"`; `reader.js` loaded; asset generation `c3535305207a9d913ce57d8526efec2e` |
| Timers | Purge and offsite `enabled/active`; next offsite `2026-12-28T04:23:04Z`; next purge `2026-12-29T03:34:28Z`; last purge `2026-12-28T03:36:30Z`; last offsite `2026-12-27T04:17:12Z` |
| Telegram | bot polling |
| Counts | 2 users, 12 conversations, 100 messages, 50 turn requests, 18 favorite recipes, 3 shopping lists, 19 message recipes, 2 Telegram links, 0 bound turn requests |
| Other changes | No code changes; the only schema migration (`0014` → `0015`) occurred during the cutover (§4); the later Reader activation was migration-free — no migration/schema change, no DB container change; no commits or pushes; no unrelated service changes; no 0014 image started on 0015; no rollback image started |

### 6.2 Preserved limitations and accepted contracts

None of the following is waived, reclassified or represented as tested where it was not:

- **Post-activation recipe-bound POST** — unverified in production (§5.2).
- **Gate 5 live evidence** — remains the 2026-12-25 KHD-82 evidence; applicability to `0cab22d` was verified without repeated live provider probes. Earlier Gate 5 limitations remain: live probes used SDK retries 0 while production uses 1 (classification is independent of retries); `gpt-6-luna` image-token sizing is bounded by the documented 30,000-patch per-image rejection ceiling; local `.env` settings were not used.
- **Historical KHD-50 and Gate 6 results** — the historical FAILED 24 PASS / 6 FAIL baseline at `77e2bfd`, the KHD-82 Gate 6 BLOCKED result, the KHD-83 Gate 6 FAIL 24/6 at `b4a2f0e`, and the intermediate `92de02e` / `1d9f40a` diagnostics and `1d9f40a` 29/30 FAIL result remain preserved and are not waived. KHD-50 remains in force for every other release.
- **KHD-80 cold-F5 semantics** — within the same document the draft and reading position are preserved; after a cold F5 the Reader restores a recipe only after continuity verification, and the user starts at the top position with an empty draft and contextual intent off. The seven-field restoration pointer must not be extended to hold personal content.
- **Exact identity and storage recovery contracts** — WP-1/WP-2 contracts remain normative: do not downgrade when the marker is absent; do not automatically resend an ordinary question as an ambiguous repeat.
- **Measure recalculation** — only from confirmed data; absence of a coefficient is not a reason to invent one; the canonical recipe remains usable independently of annotations; personal volumes are not imposed on the primary user.
- **Test coverage limits** — native iPhone Safari and a physical screen reader did not undergo full WP-2/WP-3 qualification; live Chromium did not exercise BFCache, while same-document BFCache is covered by scripted Chromium. Historical results, skips and limitations are preserved; skipped tests are not PASS.
- **KHD-59 operational mounts** — production PostgreSQL still bind-mounts `postgresql.conf` and `pg_hba.conf` from the staging checkout; do not relocate those mounts without separate grounds and authorization.
- **Reader without full write-path proof** — UI/read verification after activation does not establish the Reader ON bound POST path in production (§5.2).
- **Offsite after cutover** — no offsite backup run was performed after cutover inside the evidence window; Gate 4 offsite finding is configuration/checkout provenance only (offsite script/maintenance/object-contract resolve from RC `0cab22d`, compose pin remains KHD-59 staging). `offsite_catch_up_fired: false`; last offsite `2026-12-27T04:17:12Z`; next scheduled `2026-12-28T04:23:04Z` is outside the evidence window and its outcome is not claimed here.
- **Level 2 rollback readiness — UNVERIFIED / NOT AUTHORIZED** — independent audit R1 (F1) found the preserved cutover runbook §5.3 step 2 targeted `localStorage` instead of per-tab `sessionStorage`; [`PP-01-A2-4_Level_2_Rollback_Correction_Record_2026-12-28.md`](../architecture/PP-01-A2-4_Level_2_Rollback_Correction_Record_2026-12-28.md) records a **partial offline investigation only** (single-tab browser verification), not an executable or qualified rollback runbook. Safe multi-tab transition qualification is deferred to a separate work package. The previous `level_2` preparation line and its evidence are preserved historically but are not relied upon as PASS. No production rollback was executed.
- **Kitchen product completion** — not declared. A2-4 releases the accepted Kitchen increment; deferred Kitchen initiatives remain in `docs/product/BACKLOG.md` (see §7).

---

## 7. Rollback posture, deferred Kitchen initiatives and governance

### 7.1 Rollback posture after schema 0015

- Rollback was **not required** and none was executed.
- After schema 0015, **never start an old 0014 image** (including `house-helper:cd32408e8496`) against the schema-0015 database; `check-schema` refuses it.
- **Level 1** recovery keeps RC `0cab22d` on schema 0015 with Reader OFF and both continuity keys; it is the qualified option for a reader/feature issue that does not require leaving the RC.
- **Option A / Level 2** rollback is `fe02edccb0e9d8a8a0f3fe32013844e1636ce8b5` on schema 0015 only; **Level 2 rollback readiness is UNVERIFIED / NOT AUTHORIZED and no Level 2 rollback may be executed.** The preserved cutover runbook §5.3 step 2 instruction `HouseHelperStorage.cleanupAll(localStorage)` is **wrong**: accepted contract §11.2/§11.5 and the shipped client (`app.js` opens `window.sessionStorage`) store private recovery namespaces in per-tab `sessionStorage`. [`PP-01-A2-4_Level_2_Rollback_Correction_Record_2026-12-28.md`](../architecture/PP-01-A2-4_Level_2_Rollback_Correction_Record_2026-12-28.md) records a **partial offline investigation finding only** (single-tab browser verification: wrong-storage negative control leaves actual `sessionStorage` residue; correct `sessionStorage` cleanup removes known namespaces and preserves unrelated keys); it is **not an executable or qualified rollback runbook** and authorizes no production action. Safe multi-tab transition qualification is **deferred to a separate work package**; until that work package is separately authorized and qualified, Level 2 rollback readiness is neither established nor authorized. Loss of continuity-scoped pending work remains the accepted Level 2 trade-off. Rollback is not performed prophylactically.
- The pre-migration 0014 recovery archive and post-cutover 0015 archive remain at `/var/lib/house-helper/preflight/` with the recorded SHA-256 values (§4.4); no offsite copy was created for either.

### 7.2 Deferred Kitchen initiatives and Garden priority

The Owner/Teya Kitchen → Garden decision of 2026-12-28 is recorded as **KHD-88**: production is synchronized with the accepted Kitchen; the primary user begins real use of the new version; Kitchen receives only necessary fixes while **Garden is the next development priority** for the seasonal sowing/seedling work. Deferred Kitchen initiatives are **not cancelled, not implemented and not authorized**; they are mapped to existing backlog identifiers in [`docs/product/BACKLOG.md`](BACKLOG.md) under "Deferred Kitchen initiatives — Kitchen → Garden handoff (2026-12-28)". Untracked KH-F01-B2 owner-decision and dossier drafts are preserved and are not part of any release.

Kitchen and Garden are modules of House Helper; Fedya is one assistant identity; the interface is Russian; user data stays isolated per user. Culinary context is not carried into Garden, and Garden context is not carried into Kitchen, without an explicit product decision. Automotive remains deferred.

---

## 8. Sanitized evidence inventory

Evidence is preserved outside Git under `C:\Users\eliv\Pet_Projects\house_helper-a2-4-evidence` and `C:\Users\eliv\Pet_Projects\house_helper-fix02-evidence`. The SHA-256 manifests of the cutover, Reader activation and Gate 1–4 directories were verified read-only on 2026-12-28 (all listed files OK; manifests use CRLF line endings):

| Directory | Contents |
|---|---|
| `2026-12-28-cutover-a24` | `AUTHORIZATION.txt`; `disposition.json`; `production-readonly/preflight.json`; `artifacts/` (source bundles, `host-artifacts.json`); `recovery/` (pre-migration 0014, post-cutover 0015); `cutover/` (deploy, migration, pins, timestamps, volume-identity refusal); `verification/` (public HTTPS, timers, Gate 4 live, runbook §3, authenticated smoke); manifest 18/18 OK |
| `2026-12-28-reader-on-a24` | `AUTHORIZATION.txt`; `disposition.json`; `production-readonly/preflight.json`; `activation/enable-and-restart.json`; `verification/` (public and assets, maintenance, maintenance-final, authenticated-web, telegram); manifest 9/9 OK |
| `2026-12-27-gate1-gate4` | Gate 1/Gate 4 preparation evidence; manifest 12/12 OK |
| `2026-12-27-gate1-rollback` | Option A rollback qualification evidence; manifest 19/19 OK |
| `2026-12-27-gate2-gate3` | Disposable-copy migration/rollback and schema-0015 recovery rehearsal evidence; manifest 16/16 OK |
| `2026-12-27-gate4-a24` | Gate 4 preparation, cutover runbook, continuity-key plan and rollback/proxy evidence; manifest 18/18 OK |
| `2026-12-27-precutover-khd29` | Pre-cutover readiness and recovery point |
| `2026-12-25`, `2026-12-25-gate6-requal`, `house_helper-fix02-evidence` | Preserved KHD-82/KHD-83 and FIX-02 evaluation evidence referenced by KHD-86 |
| `2026-12-28-level2-rollback-remediation` | **New audit R1 evidence** — `verify_level2_storage.mjs`, `result.json`, `evidence-manifest-sha256.txt`: **single-tab** targeted offline headless-Chrome verification in real `sessionStorage`/`localStorage` with synthetic keys; wrong-storage negative control, correct-target cleanup, unrelated-key preservation and fail-closed controls; manifest 2/2 OK. Partial offline investigation only; does not qualify multi-tab transition or Level 2 rollback |

Evidence directories record no row contents, session tokens, full continuity markers or continuity-key material. Protected database dumps, keys, cookies and tokens are not copied into Git or into this record. The original Gate 4 runbook, rollback evidence and manifests remain unchanged (re-verified 2026-12-28); the superseding correction is a separate document and record, not an edit to them.

---

## 9. Documentation closure and Owner action

This closure is documentation only. It updates [`docs/STATUS.md`](../STATUS.md), [`docs/DECISIONS.md`](../DECISIONS.md), [`docs/product/BACKLOG.md`](BACKLOG.md) and the existing KHD-86 acceptance record, and adds this release record plus the audit R1 correction record [`docs/architecture/PP-01-A2-4_Level_2_Rollback_Correction_Record_2026-12-28.md`](../architecture/PP-01-A2-4_Level_2_Rollback_Correction_Record_2026-12-28.md). No executable code, test, migration, deployment asset, `.claude/`, monitoring file, historical evidence, original runbook or deferred KH-F01-B2 draft was changed. No staging, commit, push or manual CI was performed; the Owner controls staging, commit and push, and any resulting documentation commit changes `main` HEAD but **not** the production release SHA `0cab22dd397116209f8f4ac7b44b70cf6701c305`.
