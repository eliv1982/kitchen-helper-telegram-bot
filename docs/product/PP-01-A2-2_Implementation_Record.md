# House Helper — PP-01-A2-2 Recipe Read & Measures
## Implementation Record

| Field | Value |
|---|---|
| Increment | PP-01-A2-2 Recipe Read & Measures (server-side recipe-read contract only; no client implementation) |
| Document | Implementation Record, created by **PP-01-A2-2-DC-01** (documentary closure only); editorial corrections **DC-F01…DC-F04** and Owner decision **KHD-73** registered under **PP-01-A2-2-DC-02** (2026-12-02) |
| Date | 2026-12-02 |
| Baseline | `main` @ Owner-confirmed HEAD `4b09918938d23a6e28d8c1dd5e6a546d26979a7c`. GitHub Actions **CI #109 PASS** covers the accepted Scope Lock freeze commit, **not** the uncommitted A2-2 implementation. Previous accepted A2-1 baseline `fe02edc`, CI #108 PASS. |
| Normative authority | [`PP-01-A2-2_Scope_Lock_v1.0.md`](PP-01-A2-2_Scope_Lock_v1.0.md) — **OWNER ACCEPTED / FROZEN**, 2026-12-01; [`PP-01-A2_Architecture_Lock_v1.1.md`](../architecture/PP-01-A2_Architecture_Lock_v1.1.md) and the surviving provisions of [`v1.0`](../architecture/PP-01-A2_Architecture_Lock_v1.0.md); Owner decisions **KHD-71** (D-1 Graceful Degradation), **KHD-72** (Scope Lock acceptance) and **KHD-73** (implementation acceptance, 2026-12-02). |
| Status | **TECHNICAL ACCEPT / INDEPENDENT AUDIT CLOSED / FINAL OFFLINE REGRESSION PASS / OWNER ACCEPT (KHD-73, 2026-12-02).** The DC-02 documentary corrections are implemented and pending Teya documentary confirmation. **READY FOR OWNER-CONTROLLED COMMIT**, subject to final documentary acceptance and Owner scope verification. **Commit, push, implementation CI and PostgreSQL verification remain pending; NOT RELEASED / NOT DEPLOYED.** |
| Not done | No Git staging/commit/push, no implementation CI run, no PostgreSQL execution for this candidate, no deployment, activation or release. Production unchanged. PP-01-A2-2 is not fully CLOSED until the outstanding Git/CI gates complete. |

This record is self-contained, historically accurate and traceable to the frozen normative sources and the supplied implementation, verification and audit evidence. It was produced under **PP-01-A2-2-DC-01**, which authorized documentary closure only: no implementation change, test execution, Git command, PostgreSQL, provider, Docker, network or Production operation was performed to write it. **PP-01-A2-2-DC-02** (2026-12-02) applied the four authorized editorial corrections **DC-F01…DC-F04** and registered Owner decision **KHD-73**; it likewise performed no implementation, test, Git, database or Production operation. Statements that derive from the supplied assignment evidence rather than a check executed during DC-01 are recorded as historical evidence. The external Owner evidence artifact named in §4 is **not** a repository deliverable and was not copied into the repository.

---

## 1. Executive implementation status

**Objective.** Extend the existing ownership-scoped structured recipe-read endpoint with an explicit, request-scoped opt-in that composes the authenticated user's personal kitchen measures, while preserving the existing default response and every existing consumer (Scope Lock §2–§3).

**Normative authority.** PP-01-A2-2 Scope Lock v1.0 (OWNER ACCEPTED / FROZEN, 2026-12-01), Architecture Lock v1.1 with surviving v1.0 provisions, Owner decisions KHD-71 and KHD-72, and the Owner implementation acceptance **KHD-73** (2026-12-02). A2-1 (durable recipe context) is CLOSED / OWNER ACCEPT / COMMITTED / PUSHED / CI PASS and is not reopened.

**Accepted technical disposition.** Technical accept of the A2-2 server contract. The independent audit is closed; the final candidate passed full offline regression on the same SHA-256-fingerprinted four-file candidate. Teya disposition: CLOSED / TEYA ACCEPT / EXECUTION COMPLIANCE PASS (V-07B-R2) and CLOSED / TECHNICAL ACCEPT / EXECUTION PASS WITH PROCEDURAL NOTE (V-07A-R1). Owner decision **KHD-73** records **OWNER ACCEPT** of the implementation on 2026-12-02; the acceptance is of the implementation and does not close the outstanding Git, CI, PostgreSQL or release gates.

**Owner acceptance and documentary status.** Final Owner implementation acceptance **was granted on 2026-12-02** as **KHD-73** (`docs/DECISIONS.md`). The DC-02 documentary corrections are implemented and are pending Teya documentary confirmation. This record does not by itself close the increment.

**Pending Git, CI and PostgreSQL verification.** The implementation is uncommitted; Owner-controlled staging, commit and push, a fresh implementation CI run, and PostgreSQL candidate verification through the established CI pipeline all remain outstanding. PP-01-A2-2 therefore remains **not fully CLOSED**.

**Unchanged Production baseline.** Production is recorded as `https://house.elivcloud.org`, HEAD `9c03b75f9815fd5f071a2134c8f3b7fc8330b9ca`, PostgreSQL 16.15, schema `0014_user_measure_overrides`, two user accounts, application rollback window open; HH-REL-01: RELEASED / PRELIMINARY OWNER ACCEPT. Migration 0015 has not been applied to Production. No Production access occurred during this assignment.

**Exact non-release status.** A2-2 technical and Owner implementation acceptance is **not** authorization for activation, migration, deployment or release. A2-3 and A2-4 remain **NOT IMPLEMENTED / NOT VERIFIED / NOT AUTHORIZED**.

---

## 2. Implemented product contract

The implementation preserves the canonical recipe-read endpoint and adds a closed opt-in surface. The frozen Scope Lock is authoritative; this section restates the implemented contract without expanding it.

- **Endpoint.** `GET /api/conversations/{conversation_id}/messages/{message_id}/recipes/{position}` remains the canonical recipe-read endpoint, implemented in `house_helper/web/shopping_api.py`, using the existing persistence mechanism (including `get_recipe_in_conversation`). No alternative lookup, reconstruction, repair, regeneration or substitution is introduced.
- **Default response.** With the `measures` parameter absent, the existing six-field default response is unchanged in fields and canonical values: `message_id`, `position`, `title`, `servings`, `ingredients`, `steps`. Other query parameters remain ignored, the profile is not retrieved, composition is not invoked, and no measure-related field is added. No byte-for-byte JSON serialization guarantee is imposed.
- **Opt-in.** Measure composition is requested by exactly one occurrence of `measures=1`; the accepted value is the exact string `1`. Any other presence (empty, `0`, `true`, `01`, repeated) produces HTTP 400 `invalid_query`. The request grammar is evaluated independently of feature-flag state.
- **Optional source-glass clarification.** `source_glass_ml` is interpreted only after valid opt-in; when absent the existing unknown-source-glass semantics hold. When present it is exactly one occurrence matching the existing `[0-9]{1,4}` ASCII-digit grammar, integer 50–1000 mL inclusive, with existing leading-zero behavior preserved. Invalid or repeated values produce HTTP 400 `invalid_measure`. Without opt-in the parameter is ignored, including malformed values. Clarification is request-scoped and non-persistent; it modifies neither the stored recipe, Favorites nor the personal profile.
- **Full authorized recipe identity.** Reader annotations bind to the resolved and authorized recipe identity `(conversation_id, message_id, position)`, not to unvalidated raw request text.
- **Schema version 2 Reader annotations.** The Reader measure block preserves `schema_version: 2` and the existing composition fields (`target`, `source_glass_ml`, `source_glass_required`, `steps_source_glass_required`, `ingredients`, `steps`, `provenance`, `analysis`, `mass_conversions`) with a Reader-specific `recipe_identity` binding.
- **No fabricated `favorite_version`.** The Reader block does not contain `favorite_version`; no dummy favorite version is fabricated and no binding field is added then stripped.
- **One shared binding-free composer.** A single binding-free internal composition mechanism is extracted within `measure_targets.py`.
- **Separate Reader and Favorites binding wrappers.** The public Favorites entry point `measure_block_v2` is retained unchanged as a binding wrapper over the shared composer; a Reader-specific wrapper (provisionally `measure_block_for_recipe`) binds the shared composition to the full recipe identity.
- **Existing Favorites contract.** `measure_block_v2` preserves its public signature, input validation, positive favorite-version binding requirement, output schema, field semantics and observable behavior; the Favorites signature, validation order, exception behavior and composition semantics are unchanged.
- **Effective authenticated-user profile defaults and overrides.** Effective target capacities derive exclusively from the authenticated user's effective profile, reusing the existing System defaults (250 mL glass, 5 mL teaspoon, 15 mL tablespoon) and personal overrides; caller-supplied targets are not accepted.
- **Next-request freshness.** A profile update affects the next eligible composition request; no server-side revision, ETag, cache or persistence mechanism is introduced.
- **Account isolation.** Settings belonging to one user do not influence another user's response; cross-account verification uses independently owned recipes with identical canonical content and distinct recipe identities.
- **Closed D-1 status taxonomy.** Exactly three statuses:

  | Status | Measures | HTTP |
  |---|---|---|
  | `available` | valid Reader-bound composition block | 200 |
  | `composition_failed` | `null` | 200 |
  | `reader_disabled` | `null` | 200 |

- **Canonical preservation.** On Reader deactivation or genuine recoverable composition failure, the canonical recipe fields remain available and both extra fields remain absent from default responses.
- **Preserved boundaries.** Authentication, account-existence, ownership, source-role eligibility, retention, stored-recipe validation, data-integrity and infrastructure error boundaries are preserved; a degraded HTTP 200 is never produced for an authorization or eligibility failure.
- **Safe diagnostics.** Unexpected whole-composition failure uses an applicable existing diagnostic mechanism limited to the existing server-generated correlation identifier and a static sanitized failure category; normal Reader deactivation is not logged as a composition error.
- **Non-mutation.** The read does not modify stored structured recipes, source messages, conversations, favorite recipes, user profiles or shopping lists.
- **Independent feature flags.** Default recipe readability is independent of both `structured_recipes` and `recipe_reader`; composition is controlled by Recipe Reader only.
- **A2-1 bound-chat behavior preserved.** A2-1 activation and HTTP 409 `recipe_reader_disabled` behavior are unchanged; D-1 does not modify the A2-1 bound-chat contract.

---

## 3. Final implementation scope

The final independently audited implementation contains exactly four files:

| Path | Change | Tracked? |
|---|---|---|
| `house_helper/web/measure_targets.py` | Modified | tracked |
| `house_helper/web/shopping_api.py` | Modified | tracked |
| `tests/test_web_measure_targets.py` | Modified | tracked |
| `tests/test_web_recipe_measures.py` | New | untracked at capture |

**Owner capture (historical Git evidence, not a DC-01 check).** Three tracked modifications, **787 insertions and 69 deletions**, one new untracked implementation test module, empty staging at capture, and `git diff --check` exit code 0. The new untracked module is **not** included in the tracked diff statistics.

**No scope expansion.** No additional production endpoint, persistence change, migration, frontend change, configuration change, external dependency, cache or server revision protocol was introduced.

**Evidence boundary.** The scope above is established at the Owner capture point (capture-based Git evidence). It is distinguished from live repository-wide verification. The unrelated pre-existing untracked paths observed in the workspace were outside the audit; their unchanged presence does not establish unchanged contents.

**Current increment after DC-01 (Owner verification, 2026-12-02).** The Owner confirmed five tracked modifications and two new increment files — exactly **seven files** belonging to the current increment: the four implementation files above plus this Implementation Record, `docs/STATUS.md` and `docs/DECISIONS.md` — with empty staging, a tracked diff of **881 insertions and 70 deletions**, `git diff --check` exit code 0, and all four implementation candidate fingerprints **MATCH**. The earlier capture figures (**787 insertions and 69 deletions**) remain the historical implementation-candidate evidence; this later increment-wide figure includes the documentary files.

---

## 4. Candidate fingerprints and evidence chain

The complete SHA-256 values of the audited and tested candidate are:

| File | SHA-256 |
|---|---|
| `house_helper/web/measure_targets.py` | `624E72B111AE6A8C4FC0ED74F7C67FBE8493AFD3EFD3F0918138CBB108C161AB` |
| `house_helper/web/shopping_api.py` | `6B234BA78E910BDD42EC634CF2647848054DF0315BA3695E176ED891F713D2BF` |
| `tests/test_web_measure_targets.py` | `ED079D60A3460C57CEB70E3A478A8683F624A7CBADC56C2989B8C76A68F768BD` |
| `tests/test_web_recipe_measures.py` | `2A9AF549AC3C253A90EF7FEE09A562B5F96A6369BE717FB3BC8975B2A5E49524` |

**Owner evidence artifact (external; not a repository deliverable).**

- Location: `C:\Users\eliv\PP-01-A2-2_V07B-R2_Owner_Evidence.txt`
- Length: **109023 bytes**
- SHA-256: `99D4CE899BC481F013AE5BCDEE985A76FAF9B6BE378B37E9F5E7D2F630C4A3D9`

**Independent Codex verification (historical evidence).** The independent comparison established:

- Artifact fingerprint **MATCH**.
- All four candidate fingerprints **MATCH**.
- All **17** diff hunks reconciled to the captured totals.
- Recovered diff lines matched current source.
- The complete **1510-line** new test module matched current source.
- A reversible CP866 capture-encoding issue was resolved without source modification; no remaining encoding limitation applies to the comparison.

**Final regression V-07A-R1 identity chain (historical evidence).** Four preflight fingerprint matches and four postflight fingerprint matches established the identity of the audited and tested four-file candidate.

These fingerprints and comparisons are recorded as **historical evidence**, not checks executed during DC-01. The external Owner artifact is not a repository deliverable and was not copied into the repository.

---

## 5. Implementation and verification history

The distinct stages are preserved without conflation or retroactive modification.

### IM-01 — Initial implementation

- V-01 through V-06 completed.
- Final focused suite: **122 passed**.
- Targeted regressions: **2433 passed, 18 PostgreSQL environment skips**.
- **Execution compliance FAIL:** an unauthorized `-p no:logging` argument was used, and execution continued after the mandatory stop condition.
- Technical evidence retained, subject to subsequent correction and independent review.

### IM-01-R1 — Teya finding remediation

- Eight Teya findings addressed.
- Final focused suite: **167 passed**.
- Targeted regressions: **2433 passed, 18 PostgreSQL environment skips**.
- Preliminary technical acceptance.
- **Execution compliance PASS.**

### V-07A — Historical full offline regression (pre-R2 candidate)

- Backend: SQLite.
- **12471 passed, 555 skipped, 0 failures, 0 errors, exit code 0, 2469.15 seconds, 59 asyncio-marker warnings.**
- Technical result accepted.
- **Execution PASS WITH PROCEDURAL NOTE:** separately reading the authorized process output artifact had not been explicitly enumerated.
- This result applies to the **pre-R2 candidate only**.

### Initial V-07B — Suspended independent audit

- Technical verdict: **INSUFFICIENT EVIDENCE FOR ACCEPTANCE**.
- Independent technical assessment was not performed.
- **Execution compliance FAIL:** the auditor batched assignment-attachment ingestion with prohibited Git and AGENTS.md discovery operations.
- The auditor stopped and disclosed the violation.
- Unauthorized outputs were excluded from subsequent technical evidence.

### V-07B-R1 — Independent audit

- Technical verdict: **REQUIRES TARGETED CORRECTION**.
- Six findings: **two MAJOR, four MINOR**.
- The independent architecture assessment otherwise supported the implementation.
- Teya accepted the audit findings.
- **Execution PASS WITH PROCEDURAL NOTE:** a bounded exact-path read used `-TotalCount`, not separately enumerated in the assignment.
- No independent tests executed.

### IM-01-R2 — Independent audit remediation

- **Genuine RED:** 170 passed, 1 failed, exit code 1; failing test `test_a_stored_identity_at_or_above_the_safe_integer_bound_reads_normally[9007199254740993-True]`, observed `composition_failed`, expected `available`.
- **GREEN:** 180 focused passed, 0 failed, exit code 0.
- **Targeted regressions:** Measure mechanism **1496 passed**; Favorites **284 passed, 7 PostgreSQL environment skips**; Shopping and recipe reads **216 passed, 11 PostgreSQL environment skips**; Profile and existing consumers **437 passed**. **Total: 2433 passed, 18 skipped, 0 failures, 0 errors.**
- Preliminary technical acceptance.
- **Execution compliance PASS.**
- Only the Reader identity wrapper and associated imports changed in production during R2; the other corrections were verification-only.

### V-07B-R2 — Final independent targeted re-audit

- Date: 2026-12-02.
- Independent verdict: **ACCEPT WITH NON-BLOCKING NOTES — READY FOR FINAL-CANDIDATE FULL OFFLINE REGRESSION.**
- **Execution compliance PASS.**
- Teya disposition: **CLOSED / TEYA ACCEPT / EXECUTION COMPLIANCE PASS.**
- All six Codex findings independently closed; all eight Teya findings independently closed.
- AC-01 through AC-17 independently **VERIFIED**.
- TEYA-V07-N01 independently closed for the A2-2 server contract.
- Owner evidence and all candidate fingerprints independently verified.
- No new implementation defect or blocking verification gap established.
- No tests independently executed.

### V-07A-R1 — Final candidate full offline regression

- Date: 2026-12-02.
- Exact pytest invocation: `& .\.venv\Scripts\python.exe -m pytest -q`
- Backend: SQLite.
- **12484 passed, 555 skipped, 0 failures, 0 errors.** No xfailed or xpassed results reported.
- **Exit code 0.**
- Pytest elapsed: **2166.12 seconds**. Shell-observed elapsed: **2178.69 seconds**.
- **59 warnings.**
- Candidate SHA-256 preflight and postflight: **four out of four MATCH.**
- The increase of **13** passing tests matches the focused-suite increase from **167 to 180**.
- The warnings retain the previously observed asyncio-marker pattern in `tests/test_telegram_cross_owner.py`; their historical origin was not investigated.
- The **555** skipped tests were not individually enumerated by reason; they must **not** all be described as PostgreSQL skips.
- **No PostgreSQL execution occurred.**
- Teya disposition: **CLOSED / TECHNICAL ACCEPT / EXECUTION PASS WITH PROCEDURAL NOTE.** The procedural note concerns the disclosed stopwatch and exit-code shell wrapper around the authorized pytest invocation; its exact full shell text was not supplied. The pytest arguments remained unchanged, and the reported run was a single invocation. The auxiliary wrapper was accepted as result instrumentation, not a basis for reopening technical verification.

**Historical preservation.** All historical execution FAIL dispositions (IM-01, initial V-07B) remain recorded without waiver or retroactive modification.

---

## 6. Finding register

### 6.1 Eight original Teya findings (IM-01)

| ID | Finding | Final disposition |
|---|---|---|
| TEYA-IM-F01 | Complete non-mutation evidence | **VERIFIED / CLOSED** by independent audit |
| TEYA-IM-F02 | Combined cross-account isolation and profile-update evidence | **VERIFIED / CLOSED** by independent audit |
| TEYA-IM-F03 | Query grammar, precedence and negative-call evidence | **VERIFIED / CLOSED** by independent audit |
| TEYA-IM-F04 | Diagnostic privacy evidence | **VERIFIED / CLOSED** by independent audit |
| TEYA-IM-F05 | Default-response test documentation | **VERIFIED / CLOSED** by independent audit |
| TEYA-IM-F06 | Favorites input-validation precedence | **VERIFIED / CLOSED** by independent audit |
| TEYA-IM-F07 | Reader-flag evaluation order | **VERIFIED / CLOSED** by independent audit |
| TEYA-IM-F08 | Reader identity boundaries | **VERIFIED / CLOSED** by independent audit |

### 6.2 Six V-07B-R1 findings

| ID | Severity | Finding | Resolution | Final disposition |
|---|---|---|---|---|
| F01 | MAJOR | Reader identity-domain restriction | Corrected and verified through genuine RED/GREEN HTTP regression | **VERIFIED / CLOSED** in V-07B-R2 |
| F02 | MAJOR | Missing Owner evidence | Resolved through the complete fingerprinted Owner artifact and independent comparison | **VERIFIED / CLOSED** in V-07B-R2 |
| F03 | MINOR | Registry-sensitive parity evidence | Resolved through a distinguishable synthetic registry and complete applicable payload comparisons | **VERIFIED / CLOSED** in V-07B-R2 |
| F04 | MINOR | Diagnostic privacy evidence | Resolved through complete captured application-record assertions | **VERIFIED / CLOSED** in V-07B-R2 |
| F05 | MINOR | Profile non-mutation evidence | Resolved through non-null overrides, timestamp snapshots and an advanced fixture clock | **VERIFIED / CLOSED** in V-07B-R2 |
| F06 | MINOR | Authentication precedence evidence | Resolved through unauthenticated malformed-path coverage | **VERIFIED / CLOSED** in V-07B-R2 |

### 6.3 Defect classification

The findings are distinguished by kind and by their originating review:

- **V07B-R1-F01 (production-code defect):** the Reader composition wrongly restricted the identity domain (see §7). It is the only established production-code defect **among the six V-07B-R1 findings**. It was introduced by IM-01-R1, independently identified and adjudicated by V-07B-R1, corrected in IM-01-R2 with genuine RED/GREEN evidence, and independently closed by V-07B-R2.
- **V07B-R1-F02 (missing Owner evidence):** the Owner evidence artifact was absent at audit time; resolved by supplying the complete fingerprinted artifact and an independent comparison.
- **V07B-R1-F03 through V07B-R1-F06 (verification-only gaps):** the implementation behavior was correct, but the evidence needed to verify it (registry-sensitive parity, diagnostic capture, profile non-mutation, authentication precedence) was incomplete; each was resolved by stronger verification, not by a production change.
- **TEYA-IM-F06 (production-code correction):** the initial implementation changed the released Favorites validation and materialization precedence; IM-01-R1 corrected the production code to restore the original ordering. It was therefore not merely a verification or documentation gap.
- **TEYA-IM-F07 (production-code correction):** the initial implementation evaluated the Reader flag prematurely relative to the authoritative lookup and default-return boundary; IM-01-R1 corrected the production code to restore the frozen processing order. It was therefore not merely a verification or documentation gap.
- **Other Teya findings:** TEYA-IM-F01, TEYA-IM-F02, TEYA-IM-F03, TEYA-IM-F04, TEYA-IM-F05 and TEYA-IM-F08 were missing-evidence / verification gaps in the initial implementation's verification and test documentation; none is recorded as an independent production defect.
- **TEYA-V07-N01** is **not** counted as an additional independent production defect separate from the linked identity finding (see §7); it is the architectural adjudication of the V07B-R1-F01 identity-domain issue.

V07B-R1-F01 was **not** the only production-code issue across the whole implementation and remediation history; that statement holds only for the six V-07B-R1 findings. No independently closed finding is reopened by this classification.

---

## 7. Identity-domain architectural adjudication (TEYA-V07-N01)

The existing A2-1 safe-integer bound of `2**53 - 1` governs **bound-chat transport and durable binding**. The recipe-read HTTP domain is different:

- One to eighteen ASCII decimal digits.
- Numeric ceiling `2**62`.
- Effective maximum accepted path identity `999999999999999999`.

IM-01-R1 introduced the inappropriate A2-1 safe-integer restriction into Reader composition. This caused an otherwise valid stored recipe with message ID `9007199254740993` to receive `composition_failed` despite valid measure inputs. V-07B-R1 independently identified and adjudicated the contract deviation; IM-01-R2 corrected the restriction and supplied genuine RED/GREEN evidence; V-07B-R2 independently verified closure.

IM-01-R2 removed that restriction. The Reader wrapper now validates:

- The resolved conversation UUID.
- A positive non-boolean integer message ID.
- A non-boolean integer recipe position within 0–4, reusing `core.recipes.MAX_RECIPES_PER_REPLY`.

The inappropriate persistence-model dependency was removed. The authoritative endpoint retains its existing read eligibility rules. No JSON field names or types, HTTP path grammar, A2-1 transport limits or durable-binding rules were changed.

**Final server disposition:** **VERIFIED / CLOSED** for the A2-2 server contract. The A2-3 JavaScript precision obligation remains open (§10).

---

## 8. Acceptance criteria traceability

All 17 criteria were independently **VERIFIED** in V-07B-R2; the final offline regression subsequently passed on the same fingerprinted candidate. This traceability is **not** PostgreSQL verification; the Owner acceptance is recorded separately as **KHD-73** (2026-12-02).

| ID | Frozen requirement (abridged) | Implementation mechanism | Relevant evidence | Final status |
|---|---|---|---|---|
| AC-01 | Default schema, canonical values, statuses, error codes and consumer behavior unchanged; other query parameters ignored without opt-in. | Default path preserved in `shopping_api.py`; measure fields added only under valid opt-in. | V-02/V-03 focused tests; TEYA-IM-F05. | VERIFIED |
| AC-02 | Valid opt-in returns the defined extended response and the closed three-value status taxonomy. | Exact single `measures=1`; `measures` + `measures_status`; `available`/`composition_failed`/`reader_disabled`. | V-03; D-1 tests; TEYA-IM-F03/F07; V07B-R1-F01 (corrected identity-domain behavior verified through the genuine RED/GREEN HTTP regression). | VERIFIED |
| AC-03 | Reader annotations bind to the complete authorized identity (conversation, message, position). | Reader wrapper `recipe_identity` from resolved identity. | V-02; TEYA-IM-F08; V07B-R1-F01; TEYA-V07-N01. | VERIFIED |
| AC-04 | Authentication, ownership, association, role, retention, existence, validation and error mappings preserved; ineligible recipes trigger no profile access or composition. | Existing eligibility retained; Reader flag evaluated only after recipe validation. | V-03; TEYA-IM-F03; TEYA-IM-F07; V07B-R1-F06 (authoritative lookup, eligibility, rejection, negative-call and authentication-precedence evidence). | VERIFIED |
| AC-05 | Full semantic parity with Favorites for equivalent inputs, excluding legitimate binding fields; no duplicate algorithm or fabricated favorite version. | One binding-free composer; unchanged `measure_block_v2`; Reader wrapper. | V-02; V07B-R1-F03; parity tests. | VERIFIED |
| AC-06 | Targets exclusively from the authenticated user's effective profile; defaults and overrides preserved; updates affect subsequent requests. | Effective-profile resolution; next-request freshness. | V-04; TEYA-IM-F02; V07B-R1-F05. | VERIFIED |
| AC-07 | Optional source-glass clarification follows exact existing validation/application semantics and is never persisted. | `source_glass_ml` only after opt-in; `[0-9]{1,4}`; 50–1000 mL; request-scoped. | V-03/V-04; TEYA-IM-F03. | VERIFIED |
| AC-08 | Recoverable composition failures preserve the canonical recipe; auth, stored-recipe and infrastructure failures keep proper error contracts. | Closed recoverable handling confined to the pure effective-measure resolution and composition operations. For valid authorized recipe reads, canonical fields remain available on a genuine recoverable composition failure or Reader-disabled opt-in only; authentication, ownership, retention, validation and infrastructure failures retain their established error responses. | V-03/V-04; TEYA-IM-F04. | VERIFIED |
| AC-09 | Canonical recipe and other persistent data unchanged across successful, degraded and rejected reads. | Presentation-only annotations; non-mutation. | V-04; TEYA-IM-F01; V07B-R1-F05. | VERIFIED |
| AC-10 | All four feature-flag combinations preserve default read; Reader OFF returns `reader_disabled` without profile lookup or composition; A2-1 activation and 409 unchanged. | Independent flags; Reader-disabled short-circuit before profile. | V-03; TEYA-IM-F07; V07B-R1-F01 / IM-01-R2. | VERIFIED |
| AC-11 | No unauthorized file changes, migration, persistence model, new endpoint, conversion engine, revision protocol, cache, dependency or UI. | Scope limited to the four allowed files (§3): no database schema change, no new endpoint, no configuration change; the existing recipe-read API has only the frozen, explicitly authorized opt-in extension, and the default recipe-read contract remains unchanged. | Owner capture (§3); independent audit. | VERIFIED |
| AC-12 | Existing shopping-list, chat, generation, history, Telegram and other consumer behavior unchanged. | Default path preserved; targeted regressions green. | Targeted regressions 2433; full 12484. | VERIFIED |
| AC-13 | Public `measure_block_v2` signature, favorite-version validation, binding and observable contract unchanged. | `measure_block_v2` retained; shared composer extracted internally. | V-02; TEYA-IM-F06; parity tests. | VERIFIED |
| AC-14 | Missing user records, absent overrides, invalid overrides, recoverable composition exceptions and infrastructure failures distinguished and verified. | `ProfileNotFound` → 401; invalid overrides → `composition_failed`; infrastructure → existing mapping. | V-04; TEYA-IM-F04; V07B-R1-F04/F05. | VERIFIED |
| AC-15 | Two-account isolation, independent overrides, profile updates and denial of cross-account recipe access verified. | Authenticated-user profile only; independently owned recipes. | V-04; TEYA-IM-F02; combined two-account verification. | VERIFIED |
| AC-16 | Safe diagnostic visibility for unexpected whole-composition failure using existing mechanisms; Reader deactivation not an error. | Existing correlation id + static sanitized category; `reader_disabled` not logged as error. | V-05; TEYA-IM-F04; V07B-R1-F04. | VERIFIED |
| AC-17 | Exact opt-in grammar, source-glass validation and error precedence verified, including malformed requests while Reader is disabled. | Grammar independent of flag; deterministic processing order. | V-03; TEYA-IM-F03/F06/F07; V07B-R1-F06. | VERIFIED |

**Outstanding execution limitation.** These criteria are verified offline (SQLite). PostgreSQL candidate verification through the established CI pipeline remains outstanding. This crosswalk does not constitute PostgreSQL verification or final Owner acceptance.

---

## 9. Accepted evidence limitations

The following limitations were accepted as non-blocking for the current technical disposition and require no new remediation work:

- The large-identity test fixture uses **direct ORM insertion** rather than ordinary turn-writer execution; actual database constraints and read-side validation remained active.
- Diagnostic verification is bounded by **captured pytest records**, not every possible runtime logging sink.
- Git scope is established at the **Owner capture point**.
- Fingerprints cover **four specific files**, not the entire repository.
- The network guard is an **in-process accident-prevention mechanism**, not a complete OS sandbox.
- The **full skip breakdown was not enumerated**.
- Existing **Telegram asyncio warnings** remain outside A2-2 scope.
- **PostgreSQL execution remains outstanding.**

---

## 10. Mandatory A2-3 architectural handoff

Before A2-3 frontend implementation, **explicit architectural adjudication of JavaScript numeric precision for recipe identities is required**.

A2-2 preserves exact server-side integer identities throughout the existing read domain. Standard JavaScript `Number` parsing cannot represent every integer above `2**53 - 1` exactly. The future client must prevent:

- Silent precision loss.
- Numeric aliasing between distinct stored messages.
- Incorrect annotation binding.
- Incorrect recipe selection.
- Acceptance of a stale or mismatched response because two identities round to the same value.

A2-3 must establish and verify a precise identity policy. This record does **not** preselect a new wire representation, string identifier protocol or server-side ceiling. Any required change to the frozen contract needs explicit Owner authorization.

The existing A2-3 freshness handoff also remains mandatory:

- Reader active state.
- Full recipe identity.
- Effective target measures.
- Source-glass clarification echo.
- Current request sequence.
- Captured versus current `profileRevision`.

**Favorites version must not substitute for Reader identity and freshness.** A server profile revision must not be introduced merely to resolve client-side freshness.

**A2-3 remains NOT AUTHORIZED.** A2-4 remains NOT IMPLEMENTED / NOT VERIFIED / NOT AUTHORIZED.

---

## 11. Engineering Playbook lessons — proposals only

The following are **proposed** process improvements derived from this implementation cycle. They are **not** adopted normative Playbook rules and have **not** been approved by the Owner. The Engineering Playbook was not modified.

1. **Two-phase agent initialization.** Send a short Execution Gate directly in the agent message and require a text-only acknowledgment without tool calls; deliver the substantive assignment separately. When it arrives as an attachment, ingest that exact attachment in a standalone operation before repository inspection. This approach was successfully exercised in V-07B-R1 and V-07B-R2.
2. **Self-contained assignment evidence.** Every assignment must contain its required normative source or explicitly authorize an exact-path read of that source; do not assume continuity of an agent's conversation memory.
3. **Exact candidate fingerprinting.** Connect Owner diff capture, independent audit and final regression through SHA-256 fingerprints of the relevant implementation files; distinguish candidate content identity from repository-wide scope.
4. **Owner evidence accessibility and encoding.** Verify the exact external artifact location, existence, completeness and encoding before independent review; avoid reliance on assumed temporary paths.
5. **Verification sequencing.** Complete targeted remediation and independent re-audit before repeating an expensive full regression of the corrected candidate.
6. **Explicit auxiliary verification operations.** Future assignments should explicitly authorize the exact bounded-read arguments, retrieval of the authorized process output artifact, and any timing or exit-code instrumentation needed for reporting; keep substantive command authorization distinguishable from reporting instrumentation.
7. **Independent execution and technical dispositions.** Preserve valid technical evidence while separately recording execution violations and procedural notes; do not retrospectively erase historical FAIL dispositions.

---

## 12. Production and release gates

Production remains recorded as:

- URL: `https://house.elivcloud.org`
- HEAD: `9c03b75f9815fd5f071a2134c8f3b7fc8330b9ca`
- PostgreSQL **16.15**
- Schema `0014_user_measure_overrides`
- Two user accounts
- Application rollback window remains open
- HH-REL-01: RELEASED / PRELIMINARY OWNER ACCEPT

Migration 0015 has not been applied to Production. No production verification or access occurred during this assignment.

All **seven** separate release gates remain open:

1. Compatible rollback artifact.
2. Disposable-copy migration and rollback rehearsal.
3. Schema 0015 recovery rehearsal.
4. Migration / Object Contract / operational checkout consistency.
5. Model-specific context limits and provider-error verification.
6. KHD-50 Behavioral Evaluation.
7. Separate KHD-29 Owner release authorization.

No HH-REL-01 exception is inherited. Technical acceptance of A2-2 is **not** authorization for activation, migration, deployment or release.

---

## 13. Remaining closure checklist

Completed in this documentary cycle:

- Owner implementation acceptance — **GRANTED 2026-12-02 as KHD-73**.
- DC-02 documentary corrections DC-F01…DC-F04 — **IMPLEMENTED**, pending Teya documentary confirmation.

Pending:

- Teya documentary confirmation of the DC-02 corrections.
- Owner final scope and candidate identity verification.
- Owner staging, commit and push.
- GitHub Actions CI for the implementation candidate.
- PostgreSQL candidate verification through the established CI pipeline.
- Recording actual commit and CI evidence during the appropriate subsequent documentary cycle.

PP-01-A2-2 is **not fully CLOSED** until the Git, implementation-CI and PostgreSQL verification gates complete. No future commit hash or CI run number is invented here, and no pending gate is marked completed.

---

*End of PP-01-A2-2 Implementation Record (DC-01 with DC-02 corrections). Documentary corrections and Owner decision registration only; commit, push, implementation CI and PostgreSQL verification remain pending. NOT RELEASED / NOT DEPLOYED.*
