# House Helper — PP-01-A2-2

## Recipe Read & Measures

### Final Scope Lock v1.0

**Date:** 2026-12-01

**Status:** **OWNER ACCEPTED / FROZEN** — Owner acceptance recorded 2026-12-01

**Authority:** Architecture Lock v1.1 and surviving provisions of v1.0, accepted Owner decisions, SA-02 technical assessment, subsequent contract refinements.

This document authorizes no repository modification, implementation, test execution, Git operation, feature activation or release.

## 1. Baseline and assessment disposition

Repository: eliv1982/kitchen-helper-telegram-bot

Branch: main

Owner-confirmed HEAD: fe02edc

GitHub Actions CI #108: PASS.

Python 3.10 and 3.12.

PP-01-A2-1: CLOSED / OWNER ACCEPT / COMMITTED / PUSHED / CI PASS.

Independent Codex audit RA-02: closed and accepted.

PostgreSQL verification and Object Contract regeneration for schema 0015: completed and accepted.

CI #108 includes PostgreSQL preflight, Alembic check, PostgreSQL-marked tests, general regression on PostgreSQL and separate SQLite-specific tests.

Assessment dispositions:

- SA-01: partial technical assessment; historical execution compliance FAIL.
- SA-02: technical assessment accepted; execution compliance PASS.
- SA-02-R1: technical assessment accepted with required contract corrections; execution compliance FAIL.
- SA-02-R2: partial technical acceptance; execution compliance PASS; incomplete documentary reconciliation due to unavailable previous report context.

Historical execution deviations remain recorded. No violation is retroactively authorized.

This consolidated candidate resolves documentary omissions using the existing reports and review decisions. It does not claim new independent repository verification.

Preserve KHD-66, KHD-68, KHD-69 and KHD-70.

Do not reopen A2-1 or its accepted residual limitation A2-05 without new concrete defect evidence.

## 2. Objective

Extend the existing ownership-scoped structured recipe-read endpoint with an opt-in presentation of personal kitchen measures.

The increment must:

- Preserve authorized access to existing valid structured recipes.
- Reuse the existing measure composition mechanism.
- Preserve canonical stored recipe content.
- Bind computed annotations to the full recipe identity.
- Preserve the existing default API and all existing consumers.
- Support graceful degradation when Reader functionality is disabled or measure composition fails recoverably.
- Provide the server-side contract required by A2-3.

No new recipe-generation capability is introduced.

## 3. In-scope deliverables

1. Extend the existing structured recipe-read endpoint.
2. Add explicit opt-in measure composition.
3. Support optional request-scoped source-glass clarification.
4. Compose measures using the authenticated user's effective personal settings.
5. Extract a shared binding-free internal composition mechanism.
6. Preserve the existing Favorites wrapper and introduce a Reader-specific wrapper.
7. Return the closed measure availability status contract.
8. Preserve existing authentication, ownership, retention and validation boundaries.
9. Add focused acceptance tests and execute relevant regression suites during the separately authorized implementation stage.
10. Provide the identity and parameter echoes needed by the future Reader client.

## 4. Existing recipe-read contract

Endpoint:

`GET /api/conversations/{conversation_id}/messages/{message_id}/recipes/{position}`

Implementation location:

`house_helper/web/shopping_api.py`

Preserve:

- HTTP method and endpoint path.
- Existing session authentication.
- Existing path identifier parsing and bounds.
- Recipe positions 0–4.
- Conversation ownership.
- Message association with the specified conversation.
- Assistant-role source eligibility.
- Message retention and expiry checks.
- Stored structured recipe existence and validation.
- Existing error mappings.

The authoritative read uses the existing persistence mechanism, including `get_recipe_in_conversation`.

Ordinary recipe reading is independent of permission to generate new structured recipes and permission to bind a recipe as context for a new conversation turn.

A2-1 consent, context reset and durable context-binding requirements must not be transferred to ordinary recipe reading.

No alternative recipe lookup, rendered-text extraction, reconstruction, silent repair, regeneration or substitution is permitted.

## 5. Request contract

### 5.1. Default read

When the `measures` parameter is absent:

- Preserve the existing default read behavior.
- Ignore other query parameters as before.
- Do not retrieve the profile for measure composition.
- Do not invoke measure composition.
- Do not add measure-related response fields.

### 5.2. Opt-in

Exactly one occurrence of the parameter:

`measures=1`

The accepted value is the exact string `1`.

Any other presence produces HTTP 400 `invalid_query`, including:

- Empty value.
- `0`.
- `true`.
- `01`.
- Repeated values.

The request grammar is independent of feature-flag state.

### 5.3. Optional source-glass clarification

`source_glass_ml` is interpreted only after valid opt-in.

When absent, preserve the existing unknown-source-glass semantics.

When present:

- Exactly one occurrence.
- Match the existing `[0-9]{1,4}` ASCII-digit grammar.
- Integer value from 50 through 1000 mL inclusive.
- Preserve existing leading-zero behavior.

Invalid or repeated values produce HTTP 400 `invalid_measure`.

Without opt-in, this parameter is ignored, including malformed values.

Clarification applies only to the quantities for which the existing mechanism permits source-glass clarification, including applicable undeclared glass quantities.

Clarification is request-scoped and non-persistent.

It must not modify the stored recipe, Favorites or personal profile.

## 6. Response contract

### 6.1. Default response

Preserve exactly the existing fields and their canonical values:

- `message_id`
- `position`
- `title`
- `servings`
- `ingredients`
- `steps`

Preserve existing HTTP statuses, error codes, response conventions and consumer behavior.

No byte-for-byte JSON serialization guarantee is imposed.

### 6.2. Opt-in response

For an authorized, valid stored recipe and a valid opt-in request, the successful read response additionally contains:

- `measures`
- `measures_status`

The status taxonomy is closed:

| Status | Measures | HTTP |
|---|---|---|
| `available` | Valid Reader-bound composition block | 200 |
| `composition_failed` | `null` | 200 |
| `reader_disabled` | `null` | 200 |

Both additional fields are absent from default responses.

`available` means that the composition block was successfully produced. It does not mean every individual ingredient or step was convertible.

Existing per-item unsupported conversion, uncertainty and refusal semantics remain authoritative.

### 6.3. Reader measure block

The Reader variant preserves `schema_version: 2` and contains the existing measure composition payload with a Reader-specific identity binding.

Required identity field:

`recipe_identity`

Its members are:

- `conversation_id`
- `message_id`
- `position`

Identity values must come from the resolved and authorized recipe identity, not unvalidated raw request text.

Preserve the existing composition fields:

- `target`
- `source_glass_ml`
- `source_glass_required`
- `steps_source_glass_required`
- `ingredients`
- `steps`
- `provenance`
- `analysis`
- `mass_conversions`

The Reader block must not contain `favorite_version`.

The Reader variant is explicitly distinguished from the released Favorites variant. The existing Favorites contract is not changed.

## 7. Owner decision D-1 — Graceful Degradation

Disabling Recipe Reader must not revoke previously available authorized canonical recipe reading.

When Reader is disabled:

- A valid opt-in request returns HTTP 200.
- Canonical recipe fields remain available.
- `measures` is `null`.
- `measures_status` is `reader_disabled`.
- No profile lookup for composition occurs.
- No measure calculation occurs.

When Reader is enabled and composition fails recoverably:

- Canonical recipe fields remain available.
- `measures` is `null`.
- `measures_status` is `composition_failed`.
- HTTP status is 200.

Intentional feature deactivation and technical composition failure must remain distinguishable.

Neither outcome activates disabled Reader functionality.

D-1 does not modify the A2-1 bound-chat contract, including HTTP 409 `recipe_reader_disabled`.

Graceful degradation does not override authentication, account existence, ownership, source eligibility, retention, validation, data integrity or infrastructure error contracts.

## 8. Feature-flag independence

For an authenticated user and an authorized, valid existing recipe:

| Structured Recipes | Recipe Reader | Default read | Opt-in |
|---|---|---|---|
| OFF | OFF | 200 canonical | 200 `reader_disabled` |
| ON | OFF | 200 canonical | 200 `reader_disabled` |
| OFF | ON | 200 canonical | Composition enabled |
| ON | ON | 200 canonical | Composition enabled |

Composition success or recoverable failure follows §6.2.

Existing recipe readability is independent of both feature flags.

Measure composition is controlled by Recipe Reader only.

Do not modify existing feature-flag definitions or defaults.

Do not change existing recipe-generation behavior.

## 9. Authorization and error precedence

Preserve the following deterministic processing order.

1. Existing session authentication.
2. Existing path identifier validation.
3. Opt-in parameter validation.
4. Optional source-glass validation, where applicable.
5. Conversation ownership and existence checks.
6. Message existence, association, role and expiry checks.
7. Stored recipe existence and structured validation.
8. Return existing response for a default read.
9. Evaluate the Reader flag for an opt-in read.
10. Retrieve the authenticated user's profile when Reader is enabled.
11. Resolve effective measures and compose annotations.
12. Return the applicable response.

Existing authentication failures retain HTTP 401 `not_authenticated`.

Existing conversation, message and recipe lookup failures retain their established 404 mappings:

- `conversation_not_found`
- `message_not_found`
- `recipe_not_found`

Invalid stored structured recipes retain the existing reported HTTP 500 `internal_error` mapping.

Malformed opt-in and source-glass parameters retain the established HTTP 400 mappings, including when Reader is disabled.

Inaccessible or invalid recipes must never trigger profile retrieval or measure composition.

No authorization or eligibility failure becomes a degraded HTTP 200 response.

Preserve existing route-level response conventions, including applicable cache-control, correlation-id and referrer-policy headers.

## 10. Personal measure settings and account isolation

Effective target capacities come exclusively from the authenticated user's existing profile.

Reuse the existing profile and measure-volume resolution mechanisms.

Preserve:

- Existing system defaults.
- Existing personal overrides.
- Existing validation.
- Existing effective measure semantics.

The previously reported system defaults are 250 mL for glass, 5 mL for teaspoon and 15 mL for tablespoon. Verify and reuse the existing constants rather than introducing duplicate definitions.

Do not accept caller-supplied target capacities.

An existing user without personal overrides receives the existing system defaults.

A profile update must affect the next eligible composition request.

Settings belonging to one user must not influence another user's response.

Cross-account verification uses independently owned recipes with identical canonical content and distinct recipe identities.

The verification must demonstrate:

- Correct defaults.
- Different effective measures resulting from personal overrides.
- The effect of updating one account's profile.
- No effect on the other account.
- Denial of cross-account recipe access.
- Preservation of both canonical recipes.

No new profile persistence, cache or server-side revision mechanism is introduced.

## 11. Profile and composition failure boundaries

The following cases remain distinct.

### 11.1. User exists; overrides absent

Use existing defaults.

This is not a failure.

### 11.2. User exists; overrides invalid

Where the existing profile and composition mechanisms identify invalid personal measure values as a recoverable composition failure, return:

- HTTP 200.
- Canonical recipe.
- `measures`: `null`.
- `measures_status`: `composition_failed`.

### 11.3. User record does not exist

Preserve the existing authentication mapping:

HTTP 401 `not_authenticated`.

The reports identify `ProfileNotFound` as meaning that no user with the specified identity exists.

Confirm that exact exception semantics before implementation.

Do not treat absence of a user record as a normal personalization failure.

Do not reclassify arbitrary profile exceptions as authentication failures.

### 11.4. Infrastructure failure

Preserve the existing route-level infrastructure error mapping.

Do not convert database or other infrastructure failures into successful degraded responses merely because they occur during personalization.

### 11.5. Recoverable composition failure

Confine the recoverable exception handling to the appropriate pure effective-measure resolution and composition operations.

Do not include authentication, ownership, stored-recipe validation or database operations in an indiscriminate graceful-degradation handler.

Preserve the canonical recipe when measure composition fails recoverably.

## 12. Shared composition and parity

The existing public function `measure_block_v2` remains the Favorites entry point.

Preserve its:

- Public signature.
- Input validation.
- Positive favorite-version binding requirement.
- Output schema and field semantics.
- Existing observable behavior.

Extract one binding-free internal composition mechanism within `measure_targets.py`.

Introduce a Reader-specific wrapper, provisionally named `measure_block_for_recipe`.

The Reader wrapper uses the full recipe identity instead of a favorite version.

Prohibited:

- Fabricated favorite versions.
- Calling the Favorites wrapper with a dummy version.
- Removing a fabricated binding field afterward.
- Duplicating conversion or composition algorithms.
- Introducing new measurement algorithms, catalogs, rounding rules or fallback semantics.

Parity must cover equivalent:

- Ingredient names, amounts and ordering.
- Step text and ordering.
- Effective target capacities.
- Source-glass clarification.
- Relevant reference-registry inputs.
- Other semantic inputs affecting composition.

Compare the complete applicable composition output after excluding only the legitimate surface-specific binding fields.

Correlation identifiers used exclusively for diagnostics are not semantic composition inputs.

Preserve provenance, uncertainty, precision, rounding, fallback, analysis, step scanning and mass-conversion semantics.

Do not redefine existing reference-registry limitations.

## 13. Canonical non-mutation

The read operation must not modify:

- Stored structured recipes.
- Source messages.
- Conversations.
- Favorite recipes.
- User profiles.
- Shopping lists.

Computed annotations are presentation data only.

Canonical title, servings, ingredients and steps remain authoritative.

Verify preservation through appropriate existing test conventions and persisted-value comparisons.

A specific hashing mechanism is not required.

## 14. Diagnostics and privacy

Distinguish:

1. Normal Reader deactivation.
2. Ordinary unsupported individual conversions.
3. Unexpected failure of the complete composition.

Reader deactivation is a normal operational state and must not be logged as a composition error.

Preserve existing per-item and internal mass-conversion diagnostics without changing their meaning.

For unexpected recoverable whole-composition failures, use an applicable existing diagnostic mechanism where available.

Diagnostic output is limited to:

- The existing server-generated correlation identifier.
- A static sanitized failure category.

Do not add:

- Recipe content.
- Personal kitchen settings.
- Account identifiers.
- Credentials.
- Raw exception messages.
- Tracebacks containing sensitive values.

Do not introduce a new correlation identifier, duplicate the existing identifier in the JSON body or create a new logging subsystem.

Preserve the existing correlation-id response header.

Confirm at implementation time that an applicable diagnostic mechanism is available within the production-code allowlist.

If the required safe diagnostic visibility cannot be achieved within the approved boundaries, stop the affected work and report the precise limitation for Owner review.

Do not silently expand the allowlist or silently omit the diagnostic requirement.

A diagnostic failure must not itself make an otherwise valid canonical recipe unreadable.

## 15. Profile freshness and A2-3 handoff

`profileRevision` is an existing client-local mechanism.

A2-2 provides:

- Canonical recipe fields.
- Full annotation identity binding.
- Effective target capacities.
- Source-glass echo.
- Measure availability status.

A2-2 introduces no server-side revision validation, persistence, ETag or cache.

A2-3 must independently verify:

- Reader active state.
- Full recipe identity.
- Effective target measure equality.
- Source-glass parameter equality.
- Current request sequence.
- Captured `profileRevision` against the current revision.

Parameter equality alone is insufficient to establish freshness.

Favorite version must never substitute for profile revision.

A2-3 must distinguish `available`, `composition_failed` and `reader_disabled`.

Reader deactivation must not keep the disabled Reader entry, workspace or contextual conversation mechanism active.

Authorized canonical recipe access remains available through the existing read functionality.

No client implementation or UX design is authorized in A2-2.

## 16. Production-code allowlist

Proposed exact allowlist:

- `house_helper/web/shopping_api.py`
- `house_helper/web/measure_targets.py`

No new production file is expected.

Do not modify Favorites API, profile API, chat API, diagnostics infrastructure, feature settings, persistence, models, migrations or frontend files.

Any necessary expansion requires separate Owner authorization.

Repository documentation changes require a separate explicit assignment.

## 17. Test allowlists

### 17.1. Create

- `tests/test_web_recipe_measures.py`

Purpose: endpoint contract, graceful degradation, authentication, eligibility, query semantics, flags, account isolation, profile updates, failure boundaries, diagnostics and non-mutation.

### 17.2. Modify

- `tests/test_web_measure_targets.py`

Purpose: shared composition and legitimate identity-binding variants.

Preserve existing test assertions and coverage.

### 17.3. Execute unchanged — targeted regressions

Measure mechanism:

- `tests/test_measures.py`
- `tests/test_step_scan.py`
- `tests/test_provenance.py`
- `tests/test_ingredient_reference.py`
- `tests/test_recipes.py`
- `tests/test_web_measure_annotations.py`
- `tests/test_web_mass_conversions.py`

Favorites:

- `tests/test_web_favorite_measures.py`
- `tests/test_web_favorites.py`
- `tests/test_web_favorites_editing.py`
- `tests/test_persistence_structured_favorites.py`
- `tests/test_persistence_favorites_postgres.py`

Shopping and recipe reads:

- `tests/test_web_shopping_lists.py`
- `tests/test_persistence_shopping_lists.py`
- `tests/test_persistence_shopping_lists_postgres.py`
- `tests/test_persistence_message_recipes.py`
- `tests/test_persistence_rejections.py`

Profile and existing consumers:

- `tests/test_web_profile.py`
- `tests/test_persistence_profile.py`
- `tests/test_web_structured_recipes.py`
- `tests/test_web_settings.py`
- `tests/test_web_chat_api.py`
- `tests/test_web_chat_wiring.py`
- `tests/test_web_history.py`
- `tests/test_web_boundary.py`

The listed paths are restored from the previous assessment proposals and reported discovery results.

Confirm exact path availability during the authorized implementation preflight.

A missing path is an evidence discrepancy, not authorization for unrestricted discovery.

No assumption is made that the PostgreSQL-specific modules are excluded from CI.

### 17.4. Test ownership

New route-specific cases belong in `test_web_recipe_measures.py`.

Shared composer and binding-specific cases belong in `test_web_measure_targets.py`.

Existing shopping-list and Favorites tests remain unchanged and must pass.

The original shopping-list recipe-read exact parsed-response equality assertion remains intact.

Do not duplicate equivalent test cases across modules without a distinct verification purpose.

Do not weaken existing assertions to accommodate regressions.

## 18. Acceptance criteria

| ID | Requirement |
|---|---|
| A2-2-AC-01 | Default response schema, canonical values, statuses, error codes and consumer behavior remain unchanged. Other query parameters remain ignored when opt-in is absent. |
| A2-2-AC-02 | Valid opt-in returns the defined extended response and closed three-value status taxonomy. |
| A2-2-AC-03 | Reader annotations bind to the complete authorized recipe identity: conversation, message and position. |
| A2-2-AC-04 | Authentication, ownership, association, role, retention, recipe existence, validation and existing error mappings are preserved. Ineligible recipes trigger no profile access or composition. |
| A2-2-AC-05 | Reader and Favorites composition have full semantic parity for equivalent inputs, excluding only their legitimate binding fields. No duplicate algorithm or fabricated favorite version exists. |
| A2-2-AC-06 | Targets derive exclusively from the authenticated user's effective profile settings. Defaults and overrides are preserved. Profile updates affect subsequent requests. |
| A2-2-AC-07 | Optional source-glass clarification follows the exact existing validation and application semantics and is never persisted. |
| A2-2-AC-08 | Recoverable composition failures preserve the canonical recipe. Authentication, stored-recipe and infrastructure failures retain their proper error contracts. |
| A2-2-AC-09 | Canonical recipe and other existing persistent data remain unchanged across successful, degraded and rejected reads. |
| A2-2-AC-10 | All four feature-flag combinations preserve default read access. Reader OFF returns `reader_disabled` without profile lookup or composition. A2-1 activation and 409 behavior remain unchanged. |
| A2-2-AC-11 | No unauthorized file changes, migration, persistence model, new endpoint, conversion engine, revision protocol, cache, dependency or UI implementation. |
| A2-2-AC-12 | Existing shopping-list, ordinary chat, recipe generation, history, Telegram and other affected consumer behavior remains unchanged. |
| A2-2-AC-13 | Public Favorites `measure_block_v2` signature, favorite-version validation, binding and observable response contract remain unchanged. |
| A2-2-AC-14 | Missing user records, absent overrides, invalid overrides, recoverable composition exceptions and infrastructure failures are distinguished and verified. |
| A2-2-AC-15 | Two-account isolation, independent overrides, profile updates and denial of cross-account recipe access are verified. |
| A2-2-AC-16 | Safe diagnostic visibility is provided for unexpected whole-composition failure using existing mechanisms; Reader deactivation is not an error. |
| A2-2-AC-17 | Exact opt-in grammar, source-glass validation and error precedence are verified, including malformed requests while Reader is disabled. |

## 19. Acceptance criteria crosswalk

The original SA-02 v0.1 identifiers AC-01 through AC-13 are retained with their original substantive meanings.

Refinements:

- AC-02 includes the closed D-1 availability status taxonomy.
- AC-03 retains full architectural identity, not merely canonical content equality.
- AC-04 explicitly covers invalid stored recipes and absence of personalization side effects.
- AC-05 includes all relevant composition inputs.
- AC-06 explicitly preserves authenticated-user settings and profile updates.
- AC-07 explicitly preserves optional clarification.
- AC-08 distinguishes recoverable failures from authentication and infrastructure failures.
- AC-09 extends non-mutation verification to all relevant persistent data.
- AC-10 incorporates D-1 graceful degradation.
- AC-12 explicitly preserves existing consumers.

Additional criteria:

- AC-14: authentication authority and failure-category distinctions.
- AC-15: personal-measure account isolation.
- AC-16: diagnostic visibility.
- AC-17: deterministic request grammar and error precedence.

No original substantive criterion is intentionally removed.

A2-3 obligations remain normative handoff requirements, not A2-2 implementation claims.

## 20. Verification plan

No tests have been executed under this Scope Lock preparation.

The future implementation assignment must include:

**V-01 — Implementation preflight**

Confirm relevant existing signatures, path bounds, profile exception semantics, source-glass behavior and diagnostic mechanism.

Use only separately authorized bounded inspection.

Stop and report any material conflict with this Scope Lock.

**V-02 — Shared composer verification**

Verify Favorites and Reader binding variants, complete composition parity, invalid binding rejection and preservation of existing composition semantics.

**V-03 — Endpoint verification**

Cover:

- Existing default response.
- Exact opt-in grammar.
- Optional and malformed source-glass parameters.
- Existing authentication and eligibility failures.
- Invalid stored structured recipes.
- Deterministic error precedence.
- All three measure statuses.
- All four feature-flag combinations.
- Absence of profile lookup and composition on Reader-disabled and ineligible requests.

**V-04 — Profile and data integrity**

Cover defaults, personal overrides, independent accounts, profile updates, invalid overrides, missing user records, infrastructure failures, source-glass non-persistence and canonical non-mutation.

**V-05 — Diagnostics**

Verify appropriate static diagnostic classification, existing correlation-id use, privacy restrictions and normal Reader-disabled behavior.

**V-06 — Targeted regressions**

Execute the approved targeted inventory.

Preserve the existing test backend and environment safety controls.

Do not misrepresent environment skips as passed tests.

**V-07 — Full regression and independent review**

Execute the agreed offline regression under a separately authorized implementation or verification assignment.

Require independent read-only Codex audit before final Owner implementation acceptance.

Preserve the existing CI workflow and backend coverage.

Do not repeat closed A2-1 verification campaigns without concrete justification. Relevant compatibility regression is permitted.

## 21. Known limitations and implementation checkpoints

Confirm during authorized V-01:

- Exact `ProfileNotFound` account-existence semantics.
- Existing behavior for absent personal measure overrides.
- Existing unknown-source-glass and clarification behavior.
- Applicable safe whole-composition diagnostic mechanism.
- Availability of the named regression modules.
- Exact existing error and path-validation semantics.

These checks do not authorize architecture changes.

If the existing implementation contradicts a binding requirement or requires a scope expansion, stop the affected work and report the evidence and proposed resolution.

Do not silently weaken the Scope Lock.

Existing reference-registry limitations remain unchanged.

A2-3 client behavior is not implemented or verified.

A2-4 integration and behavioral verification remain pending.

## 22. Explicit non-goals

- A2-3 — Adaptive Workspace UI.
- A2-4 — Integration & Behavioral Verification.
- PP-01-A3 — Compact expandable recipe cards.
- PP-01-A4 — Recipe selection.
- PP-01-A5 — Semantic titles.
- Recipe fidelity FIX-02.
- Favorites Reader.
- Voice extensions.
- New recipe-generation functionality.
- New measurement algorithms or catalogs.
- Unrelated refactoring.
- Production deployment or activation.

## 23. Production baseline and release restrictions

Production remains unchanged:

- HEAD: `9c03b75f9815fd5f071a2134c8f3b7fc8330b9ca`.
- PostgreSQL 16.15.
- Schema `0014_user_measure_overrides`.
- Two user accounts.
- Application rollback window remains open.

Migration 0015 has not been applied to Production.

Separate release gates remain:

1. Compatible rollback artifact.
2. Disposable-copy migration and rollback rehearsal.
3. Recovery rehearsal for schema 0015.
4. Migration, Object Contract and operational checkout consistency.
5. Model-specific context limits and provider-error verification.
6. KHD-50 Behavioral Evaluation.
7. KHD-29 separate Owner release authorization.

Completed A2-1 verification must not be confused with outstanding release gates.

Do not inherit previous HH-REL-01 exceptions.

No release gate is executed or closed by this Scope Lock.

## 24. Acceptance and next authorization

This document is the Owner-accepted, frozen Scope Lock v1.0. Owner acceptance was recorded on 2026-12-01.

It is not authorization to implement it.

Owner acceptance of the contract does not by itself authorize implementation, repository documentation changes, test execution, Git operations or deployment.

A separate bounded assignment is required for the next authorized operation.

All Git operations remain exclusively Owner-controlled.

END OF SCOPE LOCK — OWNER ACCEPTED / FROZEN (2026-12-01)
