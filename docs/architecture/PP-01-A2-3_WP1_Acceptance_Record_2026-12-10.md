# House Helper — PP-01-A2-3 WP-1 Acceptance and Closure Record

**Record date:** 2026-12-10 (evidence addendum incorporated 2026-12-10)

**Status:** WP-1 SERVER IDENTITY FOUNDATION — **OWNER ACCEPTED / DOCUMENTARY CLOSURE COMPLETE**

**Package:** PP-01-A2-3 Adaptive Workspace — increment WP-1

**Acceptance:** Teya technical acceptance dated **2026-12-10**; explicit Owner acceptance dated **2026-12-10**, indexed as **KHD-75**

| Field | Value |
|---|---|
| Implementation commit | **`2a88c3a27ba6b8f48df7db771ee989f539d00523`** |
| Branch | `main`; committed and pushed |
| GitHub Actions CI | **#112 — SUCCESS**, duration **40m 12s** (workflow-level evidence; see §5.9) |
| Teya technical acceptance | **2026-12-10** |
| Owner acceptance | **2026-12-10**, indexed as **KHD-75** |
| Candidate F | **16 files**; manifest SHA-256 **`a196baa346a7068ca1ff38e3b0007c051bd3db9b793343530ae09a61b87c2b34`**; manifest verified at the authorized exact path (16/16; §2.1) |
| Owner index verification | **9 byte-identical + 7 CRLF-to-LF normalization-only = 16/16**; no substantive differences (§2.2) |
| AC-24 evidence | AC-24 crosswalk and EV-01 G01–G04 direct HTTP evidence; evidence-manifest digest **`0d62a0a8c3595ce7f8ba1fce6e838d765381dd1130dd194aaf4d28075f1fb63b`** (§5.7) |
| Normative freeze | **KHD-74** (Owner, 2026-12-03) and the **OG-01** gate-timing governance label; Scope Lock v1.0 (R5) §5.6 and §9.1.B; Contract §18; Architecture §16 |
| A2-3 package | **NOT COMPLETE / NOT RELEASED** — WP-2 and WP-3 are not authorized; A2-4 is not started |
| WP-2 | **NOT AUTHORIZED TO START**; **IA-F03 remains MAJOR OPEN**; the WP-2 storage portion remains **NOT FROZEN** |
| Production | **Unchanged** — `9c03b75f9815`, PostgreSQL 16.15, schema `0014_user_measure_overrides`; migration 0015 applied to no Production database |
| Release gates | **All seven preserved and open**; the HH-REL-01 exception is **not inherited** |
| Authorization boundary | Documentary closure only: no implementation, test, migration, configuration, CI, deployment, database, provider, Production or Git operation was performed to write this record |

This is the consolidated WP-1 acceptance and closure record authorized on 2026-12-10. It records the accepted implementation, the 24 WP-1 acceptance criteria and their final dispositions, the evidence supplied with the acceptance, the preserved historical limitations and the forward boundaries. It reclassifies no historical technical or operational disposition, reopens no accepted finding and repeats no verification.

---

## 1. Authority and scope of this record

The Owner explicitly ACCEPTED PP-01-A2-3-WP1 on **2026-12-10**, following Teya technical acceptance, independent Candidate F verification and successful GitHub Actions CI #112. The acceptance is of the **WP-1 Server Identity Foundation implementation** on the baseline in the table above.

This record was prepared under a bounded documentary assignment whose authorized repository paths are exactly:

1. [`docs/STATUS.md`](../STATUS.md)
2. [`docs/DECISIONS.md`](../DECISIONS.md)
3. `docs/architecture/PP-01-A2-3_WP1_Acceptance_Record_2026-12-10.md` (this record)

The assignment prohibited modification of frozen normative specifications and prohibited implementation, test, migration, configuration, CI, deployment or other repository modifications. It also prohibited Git operations, test execution, database connections, Docker operations, credential access, network, provider and Production access. Reads were to use exact paths, without repository discovery or persistent-memory access.

**Addendum (2026-12-10).** The Owner subsequently supplied previously accepted evidence references to eliminate unnecessary documentary gaps. Under that addendum, only **this record** may be modified; `docs/STATUS.md`, `docs/DECISIONS.md` and every frozen specification remain untouched. The addendum supplies the Candidate F manifest, the five SQLite-only control identities, the AC-24 evidence references and G01–G04 dispositions, the Teya acceptance date and the Owner's 9/7 index comparison. Those facts are transcribed here; no new candidate verification, test, Git, database, network or Production operation was performed.

Accordingly:

- The frozen **Scope Lock v1.0 (R5)** was read at its exact path; it cites Contract §18 and Architecture §16. No frozen normative document was modified. The Contract and Architecture files themselves were not located under the exact-path reads attempted, so their content is referenced only through the frozen Scope Lock's cross-references and the acceptance authorization.
- The criteria in the register below are **register summaries**. The frozen normative text controls; a summary does not amend it.
- No verification was re-executed. Teya technical acceptance, the Candidate F verification, the Owner index verification, the targeted verification and CI #112 are recorded as the accepted evidence events supplied with the acceptance, not as operations performed by this closure.
- The addendum's manifest, crosswalk and results files are transcribed as supplied evidence. Reading them is **documentary transcription**, not a new candidate verification.
- No commit, push, deployment or release is made or claimed by this record.

---

## 2. Accepted baseline and independent verification

The accepted implementation is commit `2a88c3a27ba6b8f48df7db771ee989f539d00523` on `main`, committed and pushed. The accepted candidate identity is **Candidate F**, verified as follows.

### 2.1 Candidate F manifest

Authorized exact path:

`C:\Users\eliv\AppData\Local\Temp\HH-A2-3-WP1-AC24-EV-01-20261210160739-4dc0eb69\CANDIDATE_F_MANIFEST_POST.sha256`

The file is 1,593 bytes with 16 non-empty entries. Its own SHA-256 is:

`a196baa346a7068ca1ff38e3b0007c051bd3db9b793343530ae09a61b87c2b34`

This matches the expected manifest SHA-256 supplied with the acceptance. The 16 path/hash pairs are transcribed below exactly as supplied.

| # | Path | SHA-256 | Index class |
|---|---|---|---|
| 1 | `house_helper/web/identity_protocol.py` | `532afd58e5f3353204d7b65925b9db54d7985cfdeb0ea50284f698f034bf1e6f` | Byte-identical |
| 2 | `house_helper/web/chat_api.py` | `14b76447cf4e89ca98d8bf2c59e15915cbd3e3d464730a3fdb74285099d69d5d` | Byte-identical |
| 3 | `house_helper/web/diagnostics.py` | `d0c089ac615b8ac9f14ff1bae13a82487b2a153019adc3615ac6c68f355c7e23` | Byte-identical |
| 4 | `house_helper/web/favorites_api.py` | `07be60acdea0b5662e27c67d9aaa0cabdca24b370b408b9dde93307389a45913` | Normalization-only |
| 5 | `house_helper/web/shopping_api.py` | `fa314d99853000123c9ee128cf9550b6f77f51f372aa4f9d936098ad725523b0` | Byte-identical |
| 6 | `house_helper/persistence/shopping_lists.py` | `8b72a81ba752064025e25a24accda1064240ea0ed10efe8888412f9626f53495` | Byte-identical |
| 7 | `house_helper/persistence/turns.py` | `c741e210845ac75b5ca1ad4f5652bbe8f57220c5141e21b15ff29d7cc3352e79` | Byte-identical |
| 8 | `tests/test_web_identity_protocol.py` | `f23eee26a219e3d1697def0fbd3eb4c2f9d1e81e9ee007e5c496e7b3af666535` | Byte-identical |
| 9 | `tests/test_web_turn_status.py` | `b3ab24dae8caa05a214b7214b1d7a2ea08c236b742c77864b6560f58ad383552` | Byte-identical |
| 10 | `tests/test_web_chat_api.py` | `a78bf30f804f37399dffb363ab84b89189a96f08fc43b2396a53b6173bccd8cf` | Normalization-only |
| 11 | `tests/test_web_recipe_measures.py` | `84123133d43cba6476938e1548fb981a11fa72a60b41881ffa334eb27e22c1c4` | Byte-identical |
| 12 | `tests/test_web_shopping_lists.py` | `ee5d530b14cc0f9d7722a34233c353df735d95219917f5002211991883da4288` | Normalization-only |
| 13 | `tests/test_web_favorites.py` | `ee1ee9b9d8191c55f9ea84cdb40e9889b235d1793323553676e121251c6b8a06` | Normalization-only |
| 14 | `tests/test_persistence_turn_lifecycle.py` | `234163e62eb76eafc5583ec7e6befd4ada1ec035664dea848c56794d0f67c409` | Normalization-only |
| 15 | `tests/test_web_ui_logic.py` | `1bd35f2e20cae9bf79a7bf878ef53f86999312fe53bed4984d638bf744d037b1` | Normalization-only |
| 16 | `tests/test_web_app.py` | `b6e924111966aa9774e960bf31e6aa6a7477ab5c5d47be238278b1bf3b4803ee` | Normalization-only |

### 2.2 Owner index verification

The Owner's index verification compared the 16 Candidate F files against the accepted index and found **9 byte-identical files**, **7 CRLF-to-LF normalization-only differences** and **no substantive differences** — **16/16 verified**.

**Byte-identical (9):**

1. `house_helper/web/identity_protocol.py`
2. `house_helper/web/chat_api.py`
3. `house_helper/web/diagnostics.py`
4. `house_helper/web/shopping_api.py`
5. `house_helper/persistence/shopping_lists.py`
6. `house_helper/persistence/turns.py`
7. `tests/test_web_identity_protocol.py`
8. `tests/test_web_turn_status.py`
9. `tests/test_web_recipe_measures.py`

**CRLF-to-LF normalization-only (7):**

1. `house_helper/web/favorites_api.py`
2. `tests/test_web_chat_api.py`
3. `tests/test_web_shopping_lists.py`
4. `tests/test_web_favorites.py`
5. `tests/test_persistence_turn_lifecycle.py`
6. `tests/test_web_ui_logic.py`
7. `tests/test_web_app.py`

A normalization-only difference is not a substantive difference and is not reclassified as one.

### 2.3 Independent verification, acceptance date and CI

The independent static verification and the Owner index verification are accepted as reported. This record transcribes the supplied manifest and index result; it does not repeat the verification.

Teya technical acceptance is dated **2026-12-10**, the same date as the Owner acceptance. Owner acceptance is dated **2026-12-10** and is indexed as **KHD-75**.

GitHub Actions CI #112 is recorded as **SUCCESS** with duration **40m 12s**, established at workflow level by the Owner's screenshot. The screenshot establishes workflow-level success only. Individual job counts, skip dispositions and Python-version-specific results were not separately supplied and are **not** invented, inferred or claimed here.

---

## 3. Normative freeze — KHD-74 and OG-01

The normative basis of WP-1 is the bounded freeze the Owner accepted on **2026-12-03** as **KHD-74**, prepared under the **OG-01** gate-timing governance label.

- **KHD-74** accepts the WP-1 normative boundary identified in Scope Lock §9.1.B and the corresponding Contract §18 and Architecture §16.
- **OG-01** is the preparation-stage governance label for the gate-timing separation. It is not one of the substantive decisions, carries no KHD number and is not enlarged by this record.
- The WP-1 normative requirements are **FROZEN / OWNER ACCEPT**.
- The WP-2 storage portion affected by **IA-F03** remains **NOT FROZEN**.
- **IA-F03 remains MAJOR and OPEN** with its three mandatory corrections: one authoritative recovery schema and the correct ingredient-position domain 0–99 subject to source cardinality; representable six-hour expiry, minimal indicators, retained slots, conflict blocking and evidenced session continuity including interrupted reservations; and no dispatch authority from reserved or unresolved records, with ordinary recovery read-only, eligible bound recovery using the existing marked-key guard, and deliberate Shopping recovery using its existing ledger contract.
- No finding is waived or downgraded. Independent closure of all three IA-F03 corrections and explicit Owner acceptance remain mandatory before WP-2 implementation.

KHD-74 is Owner normative acceptance only. It is not source-implementation authorization, implementation acceptance or Production release authorization. The 2026-12-10 acceptance recorded here is the separate WP-1 implementation acceptance, indexed as **KHD-75**; it does not amend KHD-74 or unfreeze any WP-2 storage provision.

---

## 4. WP-1 acceptance register — all 24 criteria

All 24 WP-1 acceptance criteria (`A3-WP1-AC-01…AC-24`) are **ACCEPTED — PASS** on the accepted WP-1 evidence. The disposition is the Owner's 2026-12-10 acceptance; the references below identify the evidence class relied on. Criterion text is summarized from the frozen Scope Lock §5.6; the frozen text controls.

Evidence-reference keys:

- **E1** — Candidate F (16 files; manifest SHA-256) and Owner index verification (9/7/0; 16/16).
- **E2** — Targeted verification: 66 successful executions across 65 unique nodes.
- **E3** — RV-01 legacy compatibility.
- **E4** — RV-02 PostgreSQL runtime verification, including the numeric version-domain observations preserved under A3-WP1-AC-21; **OD-04 — Bounded RV-02 technical evidence acceptance and deferred current resource-safety verification, satisfied by the independently reviewed RV-03 executable inventory evidence.**
- **E5** — RV-03 final regression (including its original single failure) and RV03-F01 test-only correction.
- **E6** — AC-24: 40 mappings and four independently verified supplemental HTTP scenarios.
- **E7** — AC-16 Owner scope and index verification.
- **E8** — AC-17 final CI #112 (workflow-level; §5.9).
- **E9** — Teya technical acceptance.
- **E10** — Frozen Scope Lock §5.6/§9.1.B, Contract §18, Architecture §16.
- **E11** — This consolidated acceptance and closure record.
- **E12** — Five named SQLite-only storage controls, all passed and independently accepted (§5.6).
- **E13** — AC-24 crosswalk and EV-01 G01–G04 direct HTTP evidence (§5.7).

| ID | Criterion (summary) | Final disposition | Traceable evidence |
|---|---|---|---|
| A3-WP1-AC-01 | Legacy requests preserve status, types, UUID, path, query, counts, versions and operations; the default Reader omits measure fields. | ACCEPTED — PASS | E3, E2, E8 |
| A3-WP1-AC-02 | Negotiation accepts only `string-v1`; malformed and unsupported are distinct; exact-only turn-status rejects an absent header. | ACCEPTED — PASS | E2, E8 |
| A3-WP1-AC-03 | Confirmation on every post-selection response, including errors and 204; no-store; merged `Vary`. | ACCEPTED — PASS | E2, E8 |
| A3-WP1-AC-04 | Expected-user is required; invalid is `invalid_request`; a different owner is `session_mismatch`; no disclosure. | ACCEPTED — PASS | E2, E8 |
| A3-WP1-AC-05 | Origin, authentication, authorization, ownership and route precedence are preserved. | ACCEPTED — PASS | E2, E8 |
| A3-WP1-AC-06 | Grammar, length, bounds and domains M/F/R/S/B; numeric P/V; URL versus JSON distinction. | ACCEPTED — PASS | E2, E8 |
| A3-WP1-AC-07 | Field-aware adapters only; no recursive, raw or `Number` conversion. | ACCEPTED — PASS | E2, E8 |
| A3-WP1-AC-08 | The JSON guard rejects missing or mismatched identity before mutation. | ACCEPTED — PASS | E2, E8 |
| A3-WP1-AC-09 | The DELETE guard is verified on the local decoded path per covered resource; the Shopping item retains the item UUID. Deployment proxy/routing preservation is A2-4 evidence, not a WP-1 criterion. | ACCEPTED — PASS | E2, E8 |
| A3-WP1-AC-10 | The actual legacy artifact rejects a guarded write with no side effects. | ACCEPTED — PASS | E3 |
| A3-WP1-AC-11 | Turn-status is exact-only and read-only: owner + conversation + key selection; `user_message_id` join with role `user`; independent turn/user/assistant expiry predicates; status-specific fields; stored normalized text; `completed` always returns a non-null assistant M and an unavailable completed identity yields `404 turn_not_found`; no answer/key/protocol/intent/expiry echo; no lock, claim, write or provider. | ACCEPTED — PASS | E2, E8 |
| A3-WP1-AC-12 | Server history-contract support for read-only retrieval: exact `before` M parser and M-width/M-max behavior with explicit request fixtures; exact conversation/id/role filtering; assistant expiry independent of the turn row; unavailable evidence never substituted. Client successor/`BigInt` and no-cursor logic are WP-2 criteria. | ACCEPTED — PASS | E2, E3 |
| A3-WP1-AC-13 | Missing, expired or purged records yield `404 turn_not_found`, including a completed turn whose assistant message expired or whose assistant association is invalid; not non-acceptance; no automatic resend; a prior GET is not an admission fence. | ACCEPTED — PASS | E2 |
| A3-WP1-AC-14 | The exact protocol is independent of Reader/generation; no third flag. | ACCEPTED — PASS | E2 |
| A3-WP1-AC-15 | Two-account isolation. | ACCEPTED — PASS | E2 |
| A3-WP1-AC-16 | No schema, migration, model, new flag, dependency or default change. | ACCEPTED — PASS | E7, E1 |
| A3-WP1-AC-17 | Existing Web, Telegram, Favorites, Shopping, recipe, A2-1 and A2-2 regressions are green. | ACCEPTED — PASS (workflow-level CI evidence) | E5, E8 |
| A3-WP1-AC-18 | Exact history cursors use M width; the legacy 18-digit/`2^62` behavior is unchanged. | ACCEPTED — PASS | E2, E3 |
| A3-WP1-AC-19 | Positions are numeric; index/version are numeric; the text `-1` is preserved; no string or null sentinel. | ACCEPTED — PASS | E2, E4 |
| A3-WP1-AC-20 | The record names files, routes, tests, fixtures, evidence and limitations. | ACCEPTED — PASS | E9, E1, E11 (see §9 for the implementation-record location gap) |
| A3-WP1-AC-21 | Exact version domains: Shopping Favorite source `1..2147483647`; Favorite edit `1..2147483646`; returned/snapshot `1..2147483647`; no default or string. | ACCEPTED — PASS | E4, E2 |
| A3-WP1-AC-22 | The conditional persistence-helper boundary, if used, is read-only, owner-scoped, role/expiry-correct, makes no schema/model/lifecycle change and is separately authorized. | ACCEPTED — PASS | E2, E10 |
| A3-WP1-AC-23 | Error/body wire shape: conditional `retry_after_seconds` (+`Retry-After`), optional `user_message_id`, consent `reset_boundary`, no boundary on `recipe_boundary_unrepresentable`; exact identity fields are strings and ordinary numerics stay numeric. | ACCEPTED — PASS | E2, E6 |
| A3-WP1-AC-24 | Every identity-bearing DTO/error has a raw HTTP shape assertion using explicit request fixtures, including the Recipe Read `measures` versus `source_glass_ml` refusal distinction, Favorite write-F/read-M identity, and the Shopping summary/detail/`PATCH`/item-create/item-edit envelopes, item `state`, nullable `amount`, body `created`, and the replay-only `Idempotent-Replayed: true` header with its 201/200 pairing; malformed requests are rejected before mutation. The paired exact-decoder and malformed-response state rejection are WP-2 criteria. | ACCEPTED — PASS with the two documentary corrections in §6 and the G01–G04 dispositions in §5.7 | E6, E13, E2, E11 |

**Register result:** 24 of 24 criteria accepted. No criterion was skipped, waived, downgraded or converted to a non-applicable status. No WP-2, WP-3 or A2-4 criterion is claimed as accepted by this register.

---

## 5. Evidence record

### 5.1 Candidate F and the Owner index verification

Candidate F is the accepted 16-file candidate. Its manifest is transcribed in §2.1; the manifest file at the authorized exact path hashes to `a196baa346a7068ca1ff38e3b0007c051bd3db9b793343530ae09a61b87c2b34`, matching the expected value, and contains 16 entries. The Owner's index verification found 9 byte-identical files, 7 CRLF-to-LF normalization-only differences and no substantive differences (§2.2). A normalization-only difference is not a substantive difference and is not reclassified as one.

### 5.2 RV-01 — legacy compatibility

RV-01 established legacy compatibility for the WP-1 surface. It is the evidence relied on for the legacy-preservation criteria, including A3-WP1-AC-01, AC-10, AC-12 and AC-18. The frozen evidence rules require the actual legacy artifact for guard acceptance; RV-01 is the accepted legacy-compatibility evidence, and this record does not restate its method, re-run it or re-inspect the artifact.

### 5.3 RV-02 — PostgreSQL runtime verification and OD-04

RV-02 provided PostgreSQL runtime verification of the WP-1 implementation. Its result is accepted.

**OD-04 — Bounded RV-02 technical evidence acceptance and deferred current resource-safety verification, satisfied by the independently reviewed RV-03 executable inventory evidence.** OD-04 accepted the technical results of RV-02 while preserving the historical inventory-query attribution and evidence-retention limitations, and required complete executable pre/post resource inventory evidence during RV-03. The independent RV-03 review confirmed that the current OD-04 resource-safety condition was satisfied. Historical evidence limitations were not retrospectively erased. The numeric version domains remain governed by A3-WP1-AC-21 and the frozen normative contract; they are not an OD-04 adjudication and are not attributed to OD-04.

### 5.4 RV-03, the original single failure, and RV03-F01

RV-03 was the final regression stage. Its original run recorded **one failure**. That failure is preserved as the original RV-03 result and is not waived, hidden or retroactively reclassified as a pass.

**RV03-F01** was a **test-only correction**. Candidate F carries the correction. The correction changed no production behavior and did not convert a failing production result into a pass; it corrected the test-side disposition. The accepted evidence is RV03-F01 plus Candidate F. This record does not re-run RV-03 and does not claim a fresh regression.

### 5.5 Targeted verification — 66 executions across 65 unique nodes

The targeted verification recorded **66 successful executions across 65 unique nodes**. The difference between execution count and unique-node count is preserved: the counts differ by one execution, and the record does not identify which node repeated or flatten the two figures into a single count. The targeted verification is a principal evidence source for the server-contract, guard, error, cursor, domain and isolation criteria in the register.

### 5.6 Five SQLite-only storage controls

Five SQLite-only storage controls were executed separately under the verified SQLite backend and **all five passed and were independently accepted**. They are storage-dialect evidence, not AC-24 DTO-shape evidence or additional acceptance criteria.

| # | Control |
|---|---|
| 1 | `tests/test_web_identity_protocol.py::test_exact_favorites_refuse_an_out_of_domain_stored_version` |
| 2 | `tests/test_web_identity_protocol.py::test_exact_shopping_refuses_an_out_of_domain_stored_favorite_version` |
| 3 | `tests/test_web_shopping_lists.py::test_exact_replay_with_a_malformed_stored_item_refuses_without_effect` |
| 4 | `tests/test_web_shopping_lists.py::test_sqlite_legacy_and_default_allocators_have_no_exact_ceiling` |
| 5 | `tests/test_web_shopping_lists.py::test_exact_item_reads_and_edits_refuse_out_of_domain_stored_positions` |

### 5.7 A3-WP1-AC-24 — crosswalk, 40 mappings, four supplemental scenarios and EV-01 G01–G04

A3-WP1-AC-24 is supported by:

- **40 mappings** of identity-bearing DTO/error wire shapes, documented in the AC-24 crosswalk;
- **four independently verified supplemental HTTP scenarios**; and
- the **EV-01 G01–G04 direct HTTP evidence** below.

Authorized exact-path references:

- `C:\Users\eliv\AppData\Local\Temp\HH-A2-3-WP1-AC24-EV-01-20261210160739-4dc0eb69\AC-24_CROSSWALK.md` — SHA-256 `a8f4d9fc00a592ef88653027963876e80ce1027b3af36daf644e18b4293b2e08`
- `C:\Users\eliv\AppData\Local\Temp\HH-A2-3-WP1-AC24-EV-01-20261210160739-4dc0eb69\EV01_results.json` — SHA-256 `7d527c6db5aaf3341d916cbf26b0ce7470b28b9ee7091e52e803623ce16a72e9`

The supplied **evidence-manifest** digest is `0d62a0a8c3595ce7f8ba1fce6e838d765381dd1130dd194aaf4d28075f1fb63b`. That digest was not independently matched to either authorized file above; it is recorded as supplied (see §9).

**G01–G04 — independently accepted dispositions.** All four executed through the real HTTP interface of the unchanged application on the verified dedicated PostgreSQL container (PostgreSQL 16.15, `server_version_num=160015`, UTF8, UTC, read committed, Alembic head `0015_recipe_context_binding`, driver `postgresql+psycopg`). Each scenario used its own scratch database and per-run role, as recorded in `EV01_results.json`.

| ID | Surface | Disposition | Recorded result |
|---|---|---|---|
| **G01** | Recipe Read `reader_disabled` | **ACCEPTED — PASS** | 200; applied exact header; `Vary` names the header; `no-store`; exact key set; canonical `message_id` string; `position` int; `measures: null`; `measures_status: "reader_disabled"`; canonical recipe preserved field-for-field. PostgreSQL 16.15, scratch `…_2`. |
| **G02** | Recipe Read `composition_failed` | **ACCEPTED — PASS** | 200; same exact headers and key set; `message_id` string; `position` int; `measures: null`; `measures_status: "composition_failed"`; canonical recipe preserved field-for-field. PostgreSQL 16.15, scratch `…_3`. |
| **G03** | `recipe_authorization_expired` direct HTTP | **ACCEPTED — PASS** | 409; exact body `{detail, message, retryable:false, correlation_id, user_message_id:<M string>}`; `detail == recipe_authorization_expired`; no `retry_after_seconds`; no `Retry-After`; no `reset_boundary`; turn `cancelled` with stored reason recorded by the crosswalk as `authorization_expired`; no assistant/result; no provider call on the retry; bound question remains. PostgreSQL 16.15, scratch `…_4`. |
| **G04** | `recipe_context_limit` direct HTTP | **ACCEPTED — PASS** | 409; exact body with `retryable:false` and `user_message_id:<M string>`; `detail == recipe_context_limit`; no `retry_after_seconds`/`Retry-After`/`reset_boundary`; turn `cancelled` with stored reason `context_limit`; no assistant/result; exactly one provider invocation for the bound request; only the seed answer exists. PostgreSQL 16.15, scratch `…_5`. |

**Row 40 — source-glass placement.** The crosswalk's row 40 records the independently identified `source_glass_ml` placement check as **RV-03 PASS** on PostgreSQL generic 16.15: a valid glass value is an integer inside `measures` only and never a top-level member; `measures.recipe_identity.message_id` is the same canonical string; `position` is int; without the opt-in there is no `measures`/`measures_status` and no `source_glass_ml` member.

**Historical status of the crosswalk artifact.** The crosswalk document's own status line reads `PROPOSED — independent review required. AC-24 closure is NOT claimed`, and its §3 records stage-level limits, including that AC-17 remained unmet at that stage. Those statements are preserved as the artifact's historical self-description. The addendum supplies the **independently accepted G01–G04 dispositions** recorded above; this record transcribes that later acceptance without rewriting the artifact or claiming that the artifact itself performed the review. The final AC-17 disposition rests on CI #112 (§5.9), not on the crosswalk's stage-level note.

**Durable/public reason distinction (G03).** The crosswalk describes the G03 stored reason as `authorization_expired`. The accepted §6 row-38 correction records the durable reason as `authorization_invalidated` and the public code as `recipe_authorization_expired`. Both are transcribed; the accepted correction controls the durable reason, and this addendum neither resolves nor rewrites the crosswalk's description. The discrepancy is noted in §9.

The paired exact-decoder accept/reject check and malformed-response state rejection remain WP-2 criteria and are not accepted here.

### 5.8 A3-WP1-AC-16 — Owner scope and index verification

A3-WP1-AC-16 (no schema, migration, model, new flag, dependency or default change) is accepted on the **Owner scope and index verification**. The scope verification and the 9/7/0 index comparison together establish that the accepted candidate is the accepted scope; no schema, migration, model, flag, dependency or default change is recorded.

### 5.9 A3-WP1-AC-17 — final CI #112 and its evidence-granularity limitation

A3-WP1-AC-17 is accepted on the final **CI #112 SUCCESS** and on **RV-03** with the RV03-F01 test-only correction.

**Evidence-granularity limitation (explicit):** CI #112 is established at **workflow level** by the Owner's screenshot. The evidence does not include individual job counts, skip dispositions, Python-version-specific results or per-job logs. Those details are not supplied, not inferred and not claimed. The workflow-level SUCCESS is sufficient for the disposition recorded here; it is not sufficient to support any finer-grained claim, and none is made.

---

## 6. AC-24 documentary corrections

Two documentary corrections to the AC-24 evidence mapping are recorded. They correct the documentary row content; they do not change the underlying HTTP behavior, the implementation or the acceptance.

| Row | Correction |
|---|---|
| **Row 38** | The durable reason is `authorization_invalidated`; the public code is `recipe_authorization_expired`. The durable and public values are recorded as distinct and are not collapsed into one another. |
| **Row 40** | The row records the **historical RV-03 PostgreSQL provenance**. The provenance is historical; the row does not assert a fresh PostgreSQL execution by this closure. |

No other AC-24 row is amended by this record. The corrections are documentary only and do not reopen or repeat the underlying verification. The G03 evidence in §5.7 uses the public code and the crosswalk's description; the row-38 correction controls the durable reason.

---

## 7. Historical integrity

Historical technical and operational dispositions are preserved without retrospective reclassification. In particular, the following remain recorded exactly as historical limitations or deficiencies, and none is converted into a technical pass, a waiver or a new finding by this record:

1. **Unresolved historical Favorite 69/68 attribution** — the attribution remains unresolved. This record does not assign it.
2. **Missing pre-edit Shopping fingerprint** — the fingerprint remains missing. This record does not reconstruct it.
3. **Startup operational violations** — they remain recorded as operational deficiencies.
4. **Inventory evidence limitations** — they remain limitations on the inventory evidence.
5. **Overwritten S1 logs** — the logs remain recorded as overwritten; no reconstruction is claimed.
6. **Command-level retry** — it remains recorded as a historical operational fact.
7. **AC24-EV-01 cleanup lifecycle nonconformance** — it remains recorded as an operational nonconformance.

**Technical results versus operational deficiencies:** the accepted technical results (the WP-1 criteria, RV-01, RV-02, RV-03 with RV03-F01, the targeted verification, Candidate F and CI #112) are distinct from the operational deficiencies above. The acceptance of the technical results does not erase the operational record, and the operational record does not reopen the accepted technical results. No previously accepted finding is reopened, re-verified or repeated by this closure.

---

## 8. Preserved gates and forward boundaries

### 8.1 WP-1 boundary

- **WP-1 is OWNER ACCEPTED.** Documentary closure is the only current authorized activity.
- **WP-2 is NOT AUTHORIZED to start.** WP-1 acceptance alone does not authorize it.
- **IA-F03 remains MAJOR OPEN** with its three mandatory corrections; no waiver and no severity downgrade.
- **The WP-2 storage portion remains NOT FROZEN.**
- The A2-3 package remains **NOT COMPLETE / NOT RELEASED**; WP-3 and A2-4 are not started or authorized.

### 8.2 Preserved parameters and gates

- **U-17** remains preserved as recorded (session-continuity evidence within the existing authentication contract; F5 restoration preserved or WP-2 escalates for Owner adjudication if the incompatibility cannot be resolved).
- **The five-code UI exemption** is preserved as recorded. This record does not restate, reinterpret or enlarge it.
- **All seven release gates remain open and preserved:**
  1. compatible rollback artifact (Option A);
  2. disposable-copy migration and rollback rehearsal;
  3. schema 0015 recovery rehearsal;
  4. migration/Object Contract/operational-checkout consistency;
  5. model-specific context limits and provider-error verification;
  6. the KHD-50 Behavioral Evaluation (the HH-REL-01 exception is not transferable);
  7. separate Owner release authorization under KHD-29.

### 8.3 Production and release boundaries

- **Production remains unchanged:** `9c03b75f9815`, PostgreSQL 16.15, schema `0014_user_measure_overrides`; migration 0015 is applied to no Production database.
- **The HH-REL-01 exception is not inherited** by WP-1, A2-3 or any later increment.
- **No deployment, release, activation, migration against a real database or provider call is authorized** by this acceptance or this record.
- The **Engineering Retrospective** and the **Release Strategy Review** remain separate upcoming activities. This record makes no decision on either and does not pre-empt their scope, findings or sequencing.

---

## 9. Documentary evidence gaps

The following gaps are stated so that the record is not read as claiming evidence it does not have. Gaps resolved by the Owner's 2026-12-10 addendum — the Candidate F file list, the five control identities, the AC-24 references and G01–G04 dispositions, the Teya date and the per-file index comparison — are removed rather than retained.

1. **Implementation-record location.** No WP-1 implementation record was located at the exact paths attempted under the bounded read authorization (`docs/product/PP-01-A2-3_Implementation_Record.md`, `docs/product/PP-01-A2-3_WP1_Implementation_Record.md`, `docs/product/PP-01-A2-3_WP1_Implementation_Record_2026-12-09.md`, `docs/product/PP-01-A2-3_WP-1_Implementation_Record.md`, `docs/product/PP-01-A2-3-WP1_Implementation_Record.md`, and `docs/architecture/PP-01-A2-3_WP1_Implementation_Record.md`). The per-criterion references therefore point to the accepted evidence classes named in the closure authorization and to the frozen scope, not to a repository implementation record. This is a documentary traceability gap, not a re-opening of any criterion.
2. **CI granularity.** CI #112 is workflow-level only. No job counts, skip dispositions, Python-version-specific results or per-job logs are supplied or claimed (§5.9).
3. **Teya full report.** The Teya acceptance date is now recorded as 2026-12-10; the full Teya report was not supplied and is not reproduced.
4. **Evidence-manifest digest.** The supplied digest `0d62a0a8…` was not independently matched to either authorized file (`AC-24_CROSSWALK.md` or `EV01_results.json`), whose own SHA-256 values are recorded in §5.7. The digest is transcribed as supplied, not verified.
5. **Crosswalk historical status.** The crosswalk artifact internally records `PROPOSED — independent review required` and `AC-24 closure is NOT claimed`. That historical status is preserved; the later independently accepted G01–G04 dispositions are supplied by the addendum and recorded in §5.7 without rewriting the artifact.
6. **G03 stored-reason description.** The crosswalk describes the G03 stored reason as `authorization_expired`; the accepted §6 row-38 correction records the durable reason as `authorization_invalidated`. Both are transcribed and the discrepancy is not resolved by this addendum; the accepted correction controls the durable reason.
7. **No independent re-verification.** This closure performed no Git, test, database, Docker, credential, network, provider or Production operation. It claims no independent verification of the accepted evidence.

None of these gaps changes a disposition in §4. Each is a limit on the granularity of this record, stated rather than filled by inference.

---

## 10. Documentary control and line-count clarification

### 10.1 Fingerprints retained from the initial closure (2026-12-10)

| Round | Path | Pre-edit | Post-edit |
|---|---|---|---|
| 1 | `docs/STATUS.md` | 315,145 B; 600 lines; CRLF; `C0E4F206676072FC51E0ECE47FCC41485EA84B753C0D9FBD5AF6CAE3056BB503` | 318,494 B; 602 lines; CRLF; `C77464A390C0C07B4B67F2747818056ED82E571A2C6EBEBF0D26A5BCE102F173` |
| 1 | `docs/DECISIONS.md` | 156,455 B; 799 lines; LF; `4B518F9BA52D242EF0ECBBD8A2E8E8EBC9C6590F26B43170660882768AD36A01` | 161,983 B; 826 lines; LF; `93FB177E360A34A4DD67337F8ED10BA10E9D726EEA9F57CCA3CBCA618B1C5EE8` |
| 1 | This record | created | 26,025 B; 271 lines; LF; `E03FEF305675662B05459C70C1F2CF23A0D63F160779750315EFF0F443B550DE` (pre-addendum) |

The exact Round-1 documentary diff is retained outside the repository at `C:\Users\eliv\AppData\Local\Temp\pp01a23-wp1-closure\closure.diff` (13,334 B; SHA-256 `c7da751e6bc5005c1a21bc7665eacf742543c677cf26d0f11d8acd27d447fe82`). Byte-identical pre-edit copies are retained in the same directory under `pre\`.

### 10.2 Addendum delta (2026-12-10)

This addendum modified **only** this record. Its pre-edit fingerprint is `E03FEF305675662B05459C70C1F2CF23A0D63F160779750315EFF0F443B550DE`; its post-addendum fingerprint and exact diff are retained in the addendum completion report and in the external `addendum.diff`. `docs/STATUS.md` and `docs/DECISIONS.md` were not modified by the addendum; their post-Round-1 fingerprints at that point were `C77464A390C0C07B4B67F2747818056ED82E571A2C6EBEBF0D26A5BCE102F173` and `93FB177E360A34A4DD67337F8ED10BA10E9D726EEA9F57CCA3CBCA618B1C5EE8`. The later 2026-12-10 OD-04 accuracy correction is a separate round; its fingerprints and exact delta are reported in the correction report.

### 10.3 DECISIONS.md line-count clarification

The initial closure changed `docs/DECISIONS.md` from **799 physical lines** to **826 physical lines**, an increase of **27 physical lines**. The unified diff hunk header `@@ -794,6 +794,33 @@` has a new-side span of **33 lines**, composed of **6 context lines and 27 added lines**. The earlier completion summary's phrase "33-line section" described that hunk span, not a 33-line increment. The line-count change is +27, not +33. `docs/DECISIONS.md` was not modified by this addendum and remains at 826 lines.

---

## 11. Closure declaration

- The 24 WP-1 acceptance criteria are accepted, with their dispositions and evidence references recorded in §4.
- The Owner acceptance is dated **2026-12-10** and indexed as **KHD-75**; the implementation baseline is `2a88c3a27ba6b8f48df7db771ee989f539d00523`; Teya technical acceptance is dated **2026-12-10**.
- Candidate F is identified by its 16-file count, its verified manifest SHA-256 and the transcribed 16 path/hash pairs; the Owner index verification is recorded as 9 byte-identical + 7 normalization-only = 16/16, with no substantive differences.
- The five SQLite-only storage controls are named in §5.6; all five passed and were independently accepted.
- AC-24 evidence references and the independently accepted G01–G04 dispositions are recorded in §5.7; the two documentary corrections remain in §6.
- Historical limitations are preserved in §7 without retrospective reclassification; the genuine evidence gaps that remain are stated in §9, including workflow-level CI granularity.
- WP-2 is not authorized; IA-F03 remains MAJOR OPEN; the WP-2 storage portion remains NOT FROZEN; U-17, the five-code UI exemption and all seven release gates are preserved.
- Production is unchanged, and the HH-REL-01 exception is not inherited.
- This addendum performed no tests, Git, database, Docker, credential, network or Production operation and no new implementation or independent verification. No commit, push, deployment or release is made by this record. This closure stops after the report.

*End of PP-01-A2-3 WP-1 Acceptance and Closure Record — 2026-12-10 (evidence addendum incorporated).*
