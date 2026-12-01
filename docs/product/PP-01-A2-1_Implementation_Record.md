# House Helper — PP-01-A2-1 Durable Recipe Context
## Implementation Record

| Field | Value |
|---|---|
| Increment | PP-01-A2-1 Durable Recipe Context (backend and persistence only) |
| Date | 2026-11-29 (implementation record); 2026-12-01 (documentary closure, §18); 2026-12-01 (OC-02 object-contract regeneration, §20) |
| Baseline | `main` @ `4a43fed` (planning baseline); Production `9c03b75f9815`, PostgreSQL 16.15, schema `0014_user_measure_overrides` |
| Normative architecture | [`PP-01-A2_Architecture_Lock_v1.1.md`](../architecture/PP-01-A2_Architecture_Lock_v1.1.md) — FROZEN v1.1 / OWNER ACCEPT (A2-LOCK-09 amendment; v1.0 preserved) |
| Accepted scope | [`PP-01-A2-1_Scope_Lock_v1.1.md`](PP-01-A2-1_Scope_Lock_v1.1.md) — OWNER ACCEPTED 2026-11-30 (A2-LOCK-09 amendment only) |
| Status | **IMPLEMENTATION OWNER ACCEPT — DOCUMENTARY CLOSURE COMPLETE — READY FOR OWNER-CONTROLLED COMMIT** (2026-12-01; §18; working tree only). Final independent dispositions: A2-01, A2-02, A2-03, A2-04, A2-06, A2-07, A2-08 and RA-01-01 VERIFIED / CLOSED; A2-05 VERIFIED WITH OWNER-ACCEPTED RESIDUAL LIMITATION (KHD-69). RA-01 and RA-02 execution compliance: PASS. Not closed in Git: commit, push and CI remain Owner-controlled and pending; FV-01 (§16) and PG-01 (§15) predate R3 and are not evidence for the corrected tree. A bounded test-only CI-FIX-01 correction for CI run 46585502115 is recorded in §19; it changes no production code, migration or CI configuration, and no CI PASS is claimed. *[OC-02, §20 (2026-12-01): the object-contract fixture is regenerated at `0015` and the current-head guard aligned; A2-1 is committed as `c4f0c01` (pushed) and CI-FIX-01 as `640e499` (committed locally, not pushed). Full CI PASS for the corrected tree is still not claimed.]* |
| Not done | No commit, push, CI run, migration against a Production/real application database, provider call, deployment or activation. The PostgreSQL 16.15 test-server evidence is PG-01 (§15) and does not touch Production. Documentary closure and commit preparation only (§18); the final implementation CI has not run. *[OC-02: no Production migration, recovery rehearsal, deployment or activation was performed; Owner commit/push/CI of the OC-02 corrections remain pending.]* |

This record describes what was implemented, how it was verified offline, and what remains
outside A2-1. It claims no Owner implementation acceptance, no independent audit
completion, no CI PASS and no deployment. *[Updated 2026-12-01: the Owner recorded
implementation acceptance and documentary closure on 2026-12-01 (KHD-69, KHD-70; §18). The
"no Owner implementation acceptance" and "no independent audit completion" clauses above
describe the record before that decision; the absence of CI PASS and of any deployment is
unchanged.]*

## 1. Scope actually implemented

The frozen A2-1 contracts of the Scope Lock §3 / Architecture Lock §6:

1. Additive migration 0015 and ORM integration (`turn_requests` three nullable fields).
2. Database-enforced pairing and range integrity; immutable accepted binding.
3. Backward-compatible Web submission contract with an optional `recipe` reference and a
   minimal consent transport.
4. Server-side authoritative recipe resolution (ownership, conversation, role, validation,
   retention).
5. Explicit pre-reset reintroduction authorization against the boundary in force.
6. Reset-boundary persistence and invalidation (no revival; see §3).
7. Reserved bound idempotency-key prefix and the normative identity matrix.
8. Stored-reference retry and recovery; refusal of a new marked request with no reference.
9. Deterministic terminal refusal using `CANCELLED` with CAS fencing.
10. Pre-provider revalidation and claim release.
11. Authoritative provider-context assembly as framed application data.
12. Narrow, structured context-limit classification.
13. Separate `HOUSE_HELPER_RECIPE_READER` activation flag (default OFF).
14. Ordinary Web and Telegram compatibility.
15. Deterministic automated verification.

Not implemented (deferred): Reader UI, measure composition, recipe-read presentation,
frontend consent/pending-record adaptation, favorites-based entry, voice/photo in the
Reader, PP-01-A3/A4/A5, HH-BRAND-01-FIX-02 and the deferred HH-OPS-01 obligations.

## 2. Files changed

Source (all under `house_helper/`):

| Path | Change |
|---|---|
| `persistence/models.py` | Three nullable `TurnRequest` columns; four named CHECKs (pairing + three ranges); ORM insert validation and immutability guard for the three fields. |
| `persistence/migrations/versions/0015_recipe_context_binding.py` | **New.** Additive migration; SQLite per-column `ALTER TABLE ADD COLUMN` with the pairing CHECK on the last column; PostgreSQL `ADD COLUMN` + table CHECKs; downgrade rebuilds SQLite in batch mode. |
| `persistence/conversations.py` | `current_reset_boundary(...)` (factored out of `build_context`); `build_context(..., recipe_block=None)` injects the framed recipe as the first part of the current user message. |
| `persistence/turns.py` | `RecipeBinding`, `RecipeConsent`, `AcceptedRecipe`, `BoundRefusal`; refusals/exceptions; `accept_binding`, `_bound_validity`, `_recipe_context_block`, `refuse_claim`, `revalidate_bound_claim`; recipe-aware `open_turn_request`, `begin_turn`, `_claim`, `Claim`. |
| `core/backend.py` | `BackendContextLimitError`. |
| `core/openai_chat.py` | Narrow classification: only HTTP 400 **and** provider `code == "context_length_exceeded"`. |
| `web/chat_api.py` | Strict `recipe`/`consent` parsing and numeric validation; `_message_text` retained and `_message_document` added; recipe/consent passed to the runner; docstring. |
| `web/turn_runner.py` | `recipe_reader_enabled`; `recipe`/`consent` transport; mapping of the new refusals; pre-provider revalidation; terminal refusal for a confirmed context limit. |
| `web/diagnostics.py` | New error codes and messages; `ApiError.extra_body` merged into the JSON body. |
| `web/settings.py` | `HOUSE_HELPER_RECIPE_READER` (`load_recipe_reader`, default OFF), independent of `structured_recipes`. |
| `web/app.py` | Passes `settings.recipe_reader` to the runner. |
| `web/ui.py` | `data-recipe-reader` shell flag (activation metadata only). |

Tests (all under `tests/`):

| Path | Change |
|---|---|
| `test_recipe_context_pp01_a2_1.py` | **New.** Persistence/migration integrity, immutability, identity matrix, consent/staleness, reset invalidation and non-revival, source unavailability, provider context/framing, context-limit classification, activation and feature-disabled recovery, and the pre-provider check. |
| `revisions.py` | `HEAD_REVISION` = `0015_recipe_context_binding`. |
| `test_persistence_migrations_postgres.py` | Chain extended with `0015_recipe_context_binding` (head assertion). |
| `auth_support.py` | `recipe_reader` passthrough to `WebSettings` for tests. |

## 3. Reset non-revival gate — R1 history; resolved by A2-LOCK-09 in §14

> **Superseded 2026-11-30 by §14 (A2-LOCK-09).** The Owner accepted the durable context
> reset boundary. The analysis below is preserved as the R1 evidence of why the
> note-derived three-field representation could not satisfy P-A2-10. The required outcome is
> now established in the supported application design by a monotonic
> `conversations.context_reset_boundary`, and the counterexample
> `test_a_reset_that_expires_unobserved_does_not_revive_the_authorization` is a normal
> passing regression (no strict xfail). This is developer evidence; independent verification
> is pending and is **not** claimed here.

**R1 disposition (historical): RESET NON-REVIVAL: NOT ESTABLISHED. A2-01 OPEN — OWNER
ADJUDICATION REQUIRED.** This section supersedes the earlier "ESTABLISHED" claim of the
2026-11-29 record; that claim is preserved here only as the proof that was attempted, and it
is insufficient.

The reset boundary is the greatest id among the conversation's **unexpired** `system_note`
messages, or 0 (`conversations.current_reset_boundary`, the same rule `build_context` uses).
A bound request stores the boundary `S` in force at acceptance. A later execution attempt
invalidates only when the current boundary `C` is **strictly greater** than `S`
(`turns._bound_validity`, `turns.revalidate_bound_claim`).

### 3.1 Supported writer/removal inventory

Searches were limited to the four authorized production directories and the symbols
`system_note`, `SYSTEM_NOTE`, `current_reset_boundary` (see §13.6). The result:

- **No production code creates, mutates or deletes a `system_note`.** The only
  `SYSTEM_NOTE` references are the enum definition (`models.MessageRole`), the read in
  `conversations.current_reset_boundary`/`build_context`, and the documented filtering in
  `list_messages`. The only writers found anywhere in the repository are test helpers.
- The removal paths are `admin.retention` (an expired message, hence an expired note) and
  the conversation delete cascade (which removes the requests too).
- The reset lifecycle on which the consent semantics depend therefore has **no supported
  application writer** whose retention and ordering guarantees could be verified against.
  The absence of a writer does not by itself establish a universal invariant.

### 3.2 Why the attempted proof fails

The earlier proof relied on four claims. The first is false in general; the third does
not order commits; and the fourth does not observe an expiry that happens unobserved.

1. **Retention symmetry is not guaranteed.** `Message.expires_at` is caller-settable on
   insert to any value in `(created_at, created_at + 365 days]` and is mutable on the ORM
   path (`_guard_message` only re-checks the retention ceiling). A `SYSTEM_NOTE` is not
   protected by the turn request's `(conversation_id, message_id, role)` foreign keys,
   which cover only the user and assistant messages. A note created after acceptance with
   an explicitly shorter expiry therefore can expire while the request is still
   executable.
2. **Deletion-only-by-expiry is true but not enough**, for the same reason: expiry itself
   removes the note from `C`.
3. **Ids order allocation, not commit.** PostgreSQL assigns the id at INSERT. A note whose
   id is greater than `S` can be inserted (and `created_at` fixed) before acceptance but
   commit after it. Acceptance, which does not see the uncommitted row, stores `S`; when
   the note commits it is `C > S` and invalidates — correct. But its `created_at` may
   precede the request's acceptance instant, so even a default-lifetime note can expire
   marginally before the request, leaving a sub-second revival window. SQLite serializes
   writers and does not reach this interleaving; PostgreSQL does.
4. **The pre-provider check recomputes `C` but cannot see a note that expired.** It closes
   only the window in which a newer note is still alive.

### 3.3 Concrete counterexample (A2-01)

1. A bound request `R` is accepted with boundary `S` (`0` when no note exists).
2. A newer reset note `N` (id > `S`) is written with a shorter `expires_at` than
   `RETENTION`.
3. No retry happens while `N` is alive.
4. `N` expires. `current_reset_boundary` returns `S` again; `C > S` is false; the retry
   executes `R` and reintroduces a pre-reset recipe without fresh authorization.

That is exactly the revival P-A2-10 forbids. The regression
`test_a_reset_that_expires_unobserved_does_not_revive_the_authorization` encodes the
required outcome and is `xfail(strict=True)` on the current implementation: it fails now
(the request executes) and would pass only if the invariant is established. The observed
half — while the newer note is alive, the retry is terminally refused — is GREEN
(`test_a_short_lived_reset_observed_before_a_retry_invalidates_the_request`).

### 3.4 What the three-field design cannot do, and the minimum remedies

With only the stored boundary `S` and the current maximum `C`, a note that was observed
and then disappeared leaves no trace: `C` returns to `S` and equality cannot distinguish
"no reset ever happened" from "a newer reset expired unseen". Closing this requires one
of the following, each of which changes persistence and/or reset semantics and is **not
authorized** in A2-1:

- **(a) A monotonic per-conversation reset marker** that never decreases, bound to each
  request at acceptance (the audit's proposed alternative). Needs a counter/tombstone and
  a migration; strongest and simplest to reason about.
- **(b) A database-enforced minimum lifetime for `system_note` rows** (e.g. exactly
  `created_at + RETENTION`, immutable), plus an ordering rule that a note cannot be
  created before the acceptance instant it invalidates. This closes 3.2(1) but not the
  commit-order window in 3.2(3) without an additional rule.
- **(c) Retaining reset notes until every request created before their expiry has itself
  expired**, with an immutable expiry. Needs a new retention rule and schema constraint.

None is implemented. The three-field design alone does not satisfy P-A2-10 for an
unobserved expiry or removal.

### 3.5 Prepared PostgreSQL two-connection scenario (NOT RUN)

Where commit ordering is material, the verification scenario is: open two connections to
one isolated scratch database; in connection A insert a `system_note` with a
`created_at` earlier than the acceptance instant and do not commit; in connection B accept
a bound request (it must read `S` without the uncommitted note); commit A; confirm that a
later retry sees `C > S` and is refused; then advance past the note's `expires_at` and
confirm whether the retry revives. This requires an authorized, isolated PostgreSQL 16
test server; it was not executed (see §13.5).

## 4. Persistence and migration 0015

`turn_requests` gains three nullable columns:

| Field | Type (PG / SQLite) | Domain | Constraint |
|---|---|---|---|
| `recipe_message_id` | BIGINT / INTEGER | 1..9007199254740991 | `ck_turn_requests_recipe_message_id_range` |
| `recipe_position` | INTEGER / INTEGER | 0..4 | `ck_turn_requests_recipe_position_range` |
| `recipe_reset_boundary` | BIGINT / INTEGER | 0..9007199254740991 | `ck_turn_requests_recipe_reset_boundary_range` |

Plus `ck_turn_requests_recipe_binding_paired`: all three NULL or all three present.
`recipe_reset_boundary = 0` means "no applicable reset boundary". There is **no foreign
key** and **no new index**: the reference is a plain value, so retention and deletion of
the message are not blocked. The ORM forbids changing the three fields once stored
(`_guard_turn_request_on_update`).

**A2-03 correction (2026-11-30):** SQLite's INTEGER affinity does not guarantee the
INTEGER storage class, so a fractional REAL could satisfy a range CHECK. Each of the
three range rules now also requires `typeof(<column>) = 'integer'` on SQLite (rendered by
`persistence.sqlchecks.IntegerRange`; PostgreSQL cannot store a fraction in INTEGER/BIGINT
and keeps the range as the whole rule). The model metadata and migration 0015 spell the
same text per dialect, and the fingerprint test compares them.

Migration paths:

- **SQLite:** three `ALTER TABLE ... ADD COLUMN ... CONSTRAINT ... CHECK` statements, in
  order, with the pairing CHECK carried on the third column (SQLite accepts a column CHECK
  that reads other columns of the same row; verified). No table rebuild on upgrade.
  Downgrade rebuilds `turn_requests` in Alembic batch mode (DROP COLUMN cannot remove a
  CHECK naming the dropped columns); `turn_requests` has no children, so nothing cascades.
- **PostgreSQL:** `ADD COLUMN`, then table-level `create_check_constraint`; downgrade drops
  the four CHECKs then the columns.

Verification (SQLite, offline, isolated files): upgrade with no rows; all-NULL and
all-present rows accepted; partial, position −1/5, message id 0/2^53, and boundary 2^53
rejected; downgrade removes the columns and checks and preserves rows; re-upgrade clean;
and a **populated** 0014 table upgrades with the existing row at NULL/NULL/NULL.

**PostgreSQL: NOT RUN / PENDING AUTHORIZATION (A2-06).** No explicitly authorized,
isolated PostgreSQL test database was established in this environment; the assignment
forbids connecting without it. The PostgreSQL branch is written with dialect-generic
operations and follows 0014's conventions. Its apply/downgrade is unverified here and
must be covered by the disposable-copy migration rehearsal (and by CI where its
PostgreSQL suite runs). The targeted populated-0014 verification prepared in §13.5 has
not been executed. **A2-06 is not closed until actual PostgreSQL evidence exists.**

## 5. Web request and consent contract

`POST /api/conversations/{id}/messages` keeps `{"text": "..."}` unchanged. It additionally
accepts:

```json
{
  "text": "Можно заменить сливки молоком?",
  "recipe": {"message_id": 42, "position": 0},
  "consent": {"message_id": 42, "position": 0, "reset_boundary": 7}
}
```

- `recipe` and `consent` are optional; `consent` requires `recipe` and must name the same
  `message_id`/`position`.
- Strict validation: unknown fields, non-objects, booleans, floats, strings, negative or
  out-of-range integers are `invalid_request`. `message_id` is 1..9007199254740991,
  `position` 0..4, `reset_boundary` 0..9007199254740991.
- A bound request must use an `Idempotency-Key` beginning with the reserved prefix
  **`recipe-`**. The prefix says "bound intent" only; it conveys no recipe identity or
  authority.
- The server resolves the recipe authoritatively; no client-supplied recipe content is
  trusted or stored.
- Consent is required only when the recipe's message id is **at or before** the current
  reset boundary (it was removed from the model's context by that reset). It must name the
  recipe and the boundary in force; a stale boundary is refused **before** the request is
  accepted and does not consume the key.
- On `recipe_consent_required` / `recipe_consent_stale`, the error body also carries the
  server-made `reset_boundary` so the client can present the correct confirmation.

## 6. Identity matrix, authorization and terminal refusal

`request_fingerprint = sha256(text)` is unchanged. The stored recipe binding is an
additional identity component:

| Stored | Presented | Outcome |
|---|---|---|
| None | None | ordinary retry/replay |
| A | A | original bound request |
| A | absent | recover using the stored reference |
| A | B | `recipe_binding_conflict` |
| None | A | `recipe_binding_conflict` |

New-request rules: a marked key with no reference is `recipe_reference_required`; a new
bound reference under an ordinary key is `recipe_bound_key_required`. A new marked key
with a reference is refused with `recipe_reader_disabled` while A2 is OFF. The
existing-request lookup happens first, so recovery of an accepted bound request is never
blocked by these new-request checks.

Authorization is revalidated:

1. **At acceptance** (new request): resolution and consent, inside the claim transaction;
   a refusal raises and rolls back (no message, no turn, key not consumed).
2. **At claim/reclaim**: `_bound_validity`; a strictly newer boundary or an unavailable
   source writes `CANCELLED` and returns `BoundRefusal`, which the runner reports.
3. **Immediately before the provider call**: `revalidate_bound_claim` in its own
   transaction; the provider is called only if it returns `None`.

Terminal refusal reuses `TurnStatus.CANCELLED`: the user message and binding are kept, the
lease is released, `error_code` holds a stable reason (`authorization_invalidated`,
`recipe_unavailable`, `context_limit`), and the CAS is fenced on `status` and
`attempt_count` so a late or stale attempt cannot overwrite it. A new reset invalidates a
request for an invocation that has not started; an already-started invocation follows the
existing completion contract. A completed result replays from its stored answer with no
new invocation, so it needs no revalidation.

A confirmed context-limit refusal of a bound execution is deterministic and is also
terminal (`CANCELLED`, reason `context_limit`); an ordinary request keeps the existing
retryable `provider_error`.

The residual window between the final check and the external invocation is acknowledged
and not closed by A2 (Architecture Lock §6.4).

## 7. Provider context assembly

At claim time the selected stored recipe is serialized whole (title, servings,
ingredients, steps) as one JSON object between fixed sentinels and placed as the **first
text part of the current user message**, ahead of the question, which stays as its own
verbatim part, and ahead of any picture. Every `<` in the JSON is escaped as `<`, so
a recipe field can never forge the sentinels; JSON escaping additionally bounds quotes and
newlines. The block is application data in a user message (never a system message), is
**not persisted** as a synthetic message or note, and never reaches the Telegram mirror
(the completion hook uses the stored question and reply). The recipe may sit before the
reset boundary and be excluded from the ordinary window; the block carries it regardless,
while ordinary reset filtering is preserved for the rest of the conversation. Meaningful
quantities and steps are not truncated.

**Context-limit classification:** `StandaloneOpenAIBackend` raises
`BackendContextLimitError` only when the provider returns HTTP 400 **and** the
machine-readable `code == "context_length_exceeded"`. Any other 400 or API error remains a
plain `BackendError`. Model-specific limits and output reservation remain a pre-release
behavioral-evaluation gate.

## 8. Activation

`HOUSE_HELPER_RECIPE_READER` (default OFF), independent of
`HOUSE_HELPER_STRUCTURED_RECIPES`. A new bound request is refused while OFF; ordinary chat,
structured generation, completed-result replay and safe recovery/recovery of accepted
bound requests are preserved. Disabling it never clears or rebinds an accepted request.
The shell exposes `data-recipe-reader` as activation metadata only; Reader controls and
presentation are A2-3.

## 9. Compatible rollback baseline (Option A)

A2-1 is the **candidate** backend baseline for the future compatible rollback artifact: it
understands schema 0015, durable bindings and reset authorization, preserves safe retry,
recovery and replay, and operates with new A2 acceptance and Reader presentation disabled.

Limitations recorded, not resolved here: no rollback artifact has been built, identified
as a deployed image, or verified; no disposable-copy migration or rollback rehearsal has
been performed; the current Production image expects schema 0014 and is **not** a safe
post-activation rollback target. These remain mandatory release gates.

## 10. Error contract (new codes)

| Code | Status | Meaning |
|---|---|---|
| `recipe_reference_required` | 400 | a marked key with no recipe reference |
| `recipe_bound_key_required` | 400 | a new bound request under an ordinary key |
| `recipe_binding_conflict` | 409 | the identity matrix's conflict rows |
| `recipe_consent_required` | 409 | pre-reset recipe without consent (body carries `reset_boundary`) |
| `recipe_consent_stale` | 409 | consent names a boundary no longer in force (body carries `reset_boundary`) |
| `recipe_authorization_expired` | 409 | a newer reset invalidated an unstarted bound request (terminal) |
| `recipe_source_unavailable` | 409 | the bound source is gone at execution (terminal) |
| `recipe_context_limit` | 409 | confirmed provider context-limit refusal of a bound request (terminal) |
| `recipe_reader_disabled` | 409 | a new bound request while A2 is OFF |

`recipe_not_found` (404) is reused for a source that cannot be resolved at acceptance.
All messages are fixed Russian text without the letter "ё" (the orthography scan).

## 11. Verification evidence

Commands were run from the repository root with the project virtual environment
(`.venv`) on Python 3.12.10, SQLite. PostgreSQL was not connected.

| Test group | Command | Result |
|---|---|---|
| New A2-1 suite | `python -m pytest tests/test_recipe_context_pp01_a2_1.py -q` | 21 passed |
| Ordinary Web chat | `python -m pytest tests/test_web_chat_api.py -q` | 197 passed |
| UI shell + turns | `python -m pytest tests/test_web_ui.py tests/test_web_chat_turns.py -q` | 119 passed |
| Schema + orthography | `python -m pytest tests/test_persistence_schema.py tests/test_orthography.py::test_no_text_the_product_shows_is_written_with_yo -q` | 24 passed |
| Migration up/down (SQLite) | isolated in-memory/file probe (not a test module) | up, constraints, down, re-up clean; populated upgrade clean |
| Full offline suite | `python -m pytest -q` | **12299 passed, 547 skipped, 0 failed** (PostgreSQL suites skipped without a configured server) |
| PostgreSQL | — | **NOT RUN** (no authorized isolated database) |

RED/GREEN: the new module is acceptance-first (new capability). The reset non-revival and
source-unavailability tests exercise the terminal-refusal path and assert the request is
`CANCELLED` and no provider call is made; the identity-matrix tests exercise every row.

## 12. Deferred obligations and gates

- Independent Codex audit of A2-1 (required before acceptance).
- Owner-controlled Git staging, commit and push; Owner-confirmed CI PASS.
- A2-2 (recipe read & measures), A2-3 (adaptive workspace/consent UX), A2-4 (integrated
  acceptance and behavioral evaluation).
- Actual model-specific context limits, output reservation and provider-error
  classification (pre-release).
- Disposable-copy migration rehearsal and compatible rollback artifact identification,
  verification and rollback rehearsal.
- Separate Owner release authorization (KHD-29/KHD-50); the HH-REL-01 exception is not
  transferable.
- Deferred HH-OPS-01 obligations remain untouched.

No Owner implementation acceptance, independent audit completion, CI PASS, deployment or
activation is claimed.

*[Updated 2026-12-01: superseded by §18 — the independent dispositions are complete (RA-01,
RA-02) and the Owner recorded implementation acceptance with the A2-05 residual limitation
accepted; this gate list is preserved as the historical state. Owner-controlled Git, CI and
all release gates remain open.]*

## 13. PP-01-A2-1-R1 bounded remediation (2026-11-30)

Independent audit disposition: REQUIRES REMEDIATION (A2-01 BLOCKER; A2-02…A2-06 MAJOR;
A2-07/A2-08 MINOR). This section records the bounded remediation. It does not claim that
any finding is independently verified or closed.

### 13.1 Finding disposition matrix

| Finding | Correction | Evidence | RED/GREEN | Status |
|---|---|---|---|---|
| A2-01 reset non-revival | No implementation change (the three-field design cannot close it); §3 corrected; counterexample regression added | `test_a_reset_that_expires_unobserved_does_not_revive_the_authorization`; `test_a_short_lived_reset_observed_before_a_retry_invalidates_the_request` | RED: the unobserved-expiry test fails (xfail strict); GREEN: the observed-window test | **OPEN — OWNER ADJUDICATION REQUIRED** |
| A2-02 expired claim invokes provider | `turns.revalidate_bound_claim` fences the ownership read and the CAS on status, `attempt_count`, `lease_expires_at > now` and `expires_at > now`; `claim_lost` writes nothing | 4 new tests (exact deadline, expired request, superseded attempt, runner zero provider calls) | RED: the pre-existing source-disappearance test failed once the check was added (its advanced clock had also expired the lease); GREEN after the test was corrected to remove the recipe with a live lease | **REMEDIATED — READY FOR INDEPENDENT VERIFICATION** |
| A2-03 SQLite fractional values | `sqlchecks.IntegerRange` renders `typeof(col) = 'integer'` on SQLite and the plain range on PostgreSQL; model and migration 0015 both changed; no new revision | direct SQL insert/update of fractional values in each field; partial update; bounds; unbound rows; schema fingerprint parity | RED: fractional values satisfied the old range; GREEN after the storage-class rule | **REMEDIATED — READY FOR INDEPENDENT VERIFICATION** |
| A2-04 malformed stored recipe | `message_recipes.InvalidStoredRecipe`; container types and ingredient shape validated before any conversion; `_checked` wraps protocol errors; `turns._resolve_recipe` catches only that expected error | 6 parametrized reader cases; malformed at acceptance (no writes/provider); malformed after acceptance (CANCELLED, no provider) | RED: a JSON-string `steps` became one-character steps and a missing `amount` raised `KeyError`; GREEN after validation | **REMEDIATED — READY FOR INDEPENDENT VERIFICATION** |
| A2-05 terminal refusal not durable | `_refuse_claim` distinguishes COMMITTED / LOST / UNAVAILABLE, reads the request back after an uncertain write, retries once under the same fence only when still owned; the terminal answer is raised only when committed | first-write failure then committed; committed-but-acknowledgement-lost read back as committed; lost to a successor; unpersistable (503, never CANCELLED); one provider call; no stale completion | RED: the old code answered `recipe_context_limit` after any attempted write; GREEN after confirmed-state gating | **REMEDIATED — READY FOR INDEPENDENT VERIFICATION** |
| A2-06 PostgreSQL verification | Two tests prepared on a populated 0014 baseline (upgrade/NULLs/types/checks/valid+invalid writes/no FK/downgrade/re-upgrade) | none executed | not run | **OPEN — VERIFICATION REQUIRED** |
| A2-07 terminal history diagnostics | The history maps the internal refusal reason to the public code; the page has the three messages and suppresses same-key retry for them | HTTP reload test; Node scenario | RED: reload produced a generic failure with a retry control; GREEN after the mapping and the terminal set | **REMEDIATED — READY FOR INDEPENDENT VERIFICATION** |
| A2-08 stale explicit consent | `accept_binding` validates any supplied consent against the exact recipe and the current boundary before requiring one | stale consent with a post-reset source: no write, no provider, key unconsumed; corrected consent with the same key succeeds | RED: the old code ignored consent for a post-reset recipe; GREEN after validation | **REMEDIATED — READY FOR INDEPENDENT VERIFICATION** |

### 13.2 Corrections in detail

- **A2-02.** The final authorization decision now uses the same ownership facts as
  completion: `status = processing`, `attempt_count = claim.attempt`,
  `lease_expires_at > now` and `expires_at > now`, with the same strict comparison at
  equality. The CAS repeats them. When they fail, nothing is written (`claim_lost`).
  The residual window between this check and the external call is unchanged and remains
  acknowledged (Architecture Lock §6.4).
- **A2-03.** `IntegerRange` is a dialect-compiled CHECK expression like the existing
  `PrintableAscii`/`WithinRetention`. SQLite adds `typeof(col) = 'integer'`; PostgreSQL
  keeps the range alone because its integer types cannot store a fraction. Migration 0015
  spells both texts by hand and the existing fingerprint test compares the migrated and
  modeled schemas.
- **A2-04.** The reader refuses a stored `ingredients` value that is not a list of
  objects with exactly `name` and `amount` (both text), a stored `steps` value that is not
  a list of text, and a non-text title or servings. The check happens before
  `Ingredient(...)` or `tuple(...)` conversion, so nothing is silently reshaped.
  `_resolve_recipe` maps only `InvalidStoredRecipe` to the unavailable-recipe refusal; an
  unrelated `ValueError` or other exception is no longer swallowed there.
- **A2-05.** `turns.refusal_state` reads `(status, attempt_count, error_code)` back after
  an uncertain write. A CANCELLED row is durably terminal (its reason is reported); a
  PROCESSING row under the same attempt may be written once more under the same fence; a
  different attempt or terminal state is lost and never overwritten. If persistence is
  unavailable, the answer is `service_unavailable` and the request is left non-terminal;
  the residual limitation is recorded below.
- **A2-07.** The stored reason words stay internal. `chat_api` maps
  `authorization_invalidated → recipe_authorization_expired`,
  `recipe_unavailable → recipe_source_unavailable`, `context_limit → recipe_context_limit`
  in the history response. `chat-logic.js` carries the three public messages and treats
  those codes as terminal for the retry control; ordinary failed messages keep their
  same-key retry.
- **A2-08.** Any supplied consent is validated (`_validate_consent`) and its boundary
  compared with the one in force, whether or not the selected recipe needs consent. Only
  a recipe at or before the boundary makes consent mandatory.

### 13.3 Additional targeted verification (audit §10)

- **Bound idempotency concurrency** —
  `test_overlapping_bound_submissions_yield_one_request_and_no_duplicate_call`: a bound
  request is held at the provider; an overlapping duplicate (same key, no reference) is
  `turn_in_progress`; after release the original is 201 and a no-reference replay is 200
  replayed. Asserts one bound `TurnRequest`, one user message, the original binding, and
  exactly two provider invocations (seed + one bound).
- **Actual adapter payload** — `test_the_adapter_payload_carries_the_selected_recipe_and_the_image`
  runs the real `StandaloneOpenAIBackend` over a fake provider client, seeds a two-recipe
  answer, attaches an eligible photo to an earlier question, and selects position 1. The
  captured outbound payload preserves the image as an `image_url` data URL, carries the
  verbatim question as its own part, and frames the complete second recipe (title,
  servings, both ingredients and amounts, both steps) between exactly one pair of
  sentinels.
- **Provider error classification** —
  `test_the_adapter_classifies_only_the_exact_400_code_as_a_context_limit` and
  `test_only_the_confirmed_overflow_enters_the_bound_terminal_path` cover HTTP 400 +
  `context_length_exceeded`, 400 + another code, 400 without a code, and 500 + the exact
  code. Only the first is `BackendContextLimitError` and only its bound request becomes
  `CANCELLED` / `recipe_context_limit`; the others stay `provider_error` / `FAILED`.

### 13.4 Files changed in R1

| Path | Change |
|---|---|
| `house_helper/persistence/sqlchecks.py` | `IntegerRange` CHECK element (SQLite storage class). |
| `house_helper/persistence/models.py` | The three binding range checks use `IntegerRange`. |
| `house_helper/persistence/migrations/versions/0015_recipe_context_binding.py` | SQLite DDL adds `typeof(...) = 'integer'`; docstring corrected. |
| `house_helper/persistence/message_recipes.py` | `InvalidStoredRecipe`; structure validated before conversion. |
| `house_helper/persistence/turns.py` | A2-02 ownership fence; A2-05 `RefusalState`/`refusal_state`; A2-08 consent validation; A2-04 narrow error mapping. |
| `house_helper/web/turn_runner.py` | A2-05 confirmed-state terminal gating with read-back and one safe retry. |
| `house_helper/web/chat_api.py` | A2-07 internal-reason to public-code mapping in history. |
| `house_helper/web/static/chat-logic.js` | A2-07 public codes and terminal retry suppression. |
| `tests/test_recipe_context_pp01_a2_1.py` | A2-01…A2-08 regressions and the §10 scenarios. |
| `tests/test_persistence_migrations.py` | Storage-class assertion on the binding checks. |
| `tests/test_persistence_schema.py` | The three binding range checks are added to the dialect-differing set. |
| `tests/test_persistence_migrations_postgres.py` | A2-06 prepared populated-0014 verification (not run). |
| `tests/js/logic_scenarios.js` | Terminal-refusal history/retry scenario. |
| `docs/product/PP-01-A2-1_Implementation_Record.md` | This section; §3 corrected; typo corrected. |
| `docs/STATUS.md` | Remediation entry and superseding note. |

### 13.5 Test results and PostgreSQL prerequisites

All commands were run from the repository root with `.venv` on Python 3.12.10, SQLite.
No provider was called and no Git command was run.

| Test group | Command | Result |
|---|---|---|
| A2-1 suite (R1) | `python -m pytest tests/test_recipe_context_pp01_a2_1.py -q` | **51 passed, 1 xfailed** |
| Persistence + migration + A2-1 | `python -m pytest tests/test_persistence_schema.py tests/test_persistence_migrations.py tests/test_recipe_context_pp01_a2_1.py tests/test_persistence_conversations.py tests/test_persistence_turn_lifecycle.py -q` | **393 passed, 1 xfailed** |
| Web chat / UI / adapter / orthography | `python -m pytest tests/test_web_chat_api.py tests/test_web_chat_turns.py tests/test_web_ui_logic.py tests/test_web_ui.py tests/test_openai_chat.py tests/test_orthography.py -q` | **935 passed** |
| Recipe reader consumers | `python -m pytest tests/test_persistence_message_recipes.py tests/test_persistence_structured_favorites.py tests/test_persistence_shopping_lists.py tests/test_web_structured_recipes.py tests/test_web_favorites_editing.py tests/test_persistence_rejections.py -q` | **389 passed** |
| Runner shutdown / UI integration / assets / app | `python -m pytest tests/test_web_chat_shutdown.py tests/test_web_ui_integration.py tests/test_web_ui_assets.py tests/test_web_app.py -q` | **188 passed** |
| PostgreSQL collection | `python -m pytest tests/test_persistence_migrations_postgres.py --collect-only -q` | 20 tests collected (2 new); none executed |
| Full offline suite | `python -m pytest -q` | **12330 passed, 549 skipped, 1 xfailed, 0 failed** (34:08; the xfail is the A2-01 counterexample; PostgreSQL suites skipped without a configured server) |

**PostgreSQL (A2-06): NOT RUN / PENDING AUTHORIZATION.** The prepared tests are
`test_0015_applies_to_a_populated_0014_database_and_leaves_it_at_null` and
`test_0015_downgrades_to_the_populated_0014_schema_and_re_upgrades` in
`tests/test_persistence_migrations_postgres.py`. Required preconditions and commands
(see `docs/development/local-postgresql.md`):

```sh
docker compose -f compose.test-postgres.yaml up -d
export HOUSE_HELPER_TEST_POSTGRES_URL="postgresql+psycopg://hh_test:hh_test_only_not_a_secret@127.0.0.1:55432/postgres"
python -m tests.postgres_preflight
python -m pytest tests/test_persistence_migrations_postgres.py -q -ra
docker compose -f compose.test-postgres.yaml down -v
```

Isolation requires a separately authorized disposable PostgreSQL 16 cluster on loopback
(not port 5432), a psycopg 3 URL with no query parameters and no libpq routing variables,
and the identity/ownership checks of `tests/postgres_harness.py`, which create and drop
only databases of the run. A skip is not a pass. **A2-06 stays open until this evidence
exists.**

**Residual A2-05 limitation.** If the database cannot confirm the CANCELLED write, the
request is left PROCESSING and the client receives `service_unavailable`. A later retry
under the same key may then execute the provider call again once the lease allows it;
the terminal refusal is not durable. The read-back makes this a reported storage failure
rather than a false terminal acknowledgement.

### 13.6 Execution record

- Authorized symbol searches, Python files only, within `house_helper/persistence`,
  `house_helper/admin`, `house_helper/web` and `house_helper/core`:
  `system_note|SYSTEM_NOTE`, `current_reset_boundary`, then
  `Message\(|sa\.delete\(Message\)|role=|expires_at` and `refuse_claim|revalidate_bound_claim`
  and `error_code` (tests). No recursive file enumeration, no `rg --files`, no `find`,
  no `ls -R`.
- Inspected: `conversations.py`, `turns.py`, `models.py`, `message_recipes.py`,
  `sqlchecks.py`, `admin/retention.py`, `web/turn_runner.py`, `web/chat_api.py`,
  `web/diagnostics.py`, `web/database.py`, `core/recipes.py`, `core/openai_chat.py`,
  `core/backend.py`, migration 0015, the A2-1 test module, and the migration/schema/
  PostgreSQL test modules.
- Failed attempt (kept as RED evidence): the first run after adding the A2-02 fence
  failed `test_the_pre_provider_check_refuses_a_source_that_disappeared`; its clock
  advance past the source's expiry had also expired the 90-second lease, so the final
  check correctly returned `claim_lost`. The test was corrected to delete the recipe row
  while the lease is live.
- **Disclosed scope deviation (execution compliance).** One follow-up symbol search,
  `current_reset_boundary`, was run with the repository package root (`house_helper/`)
  as its path rather than the four named directories. It is a symbol-based content
  search, and every returned match was in an authorized directory
  (`persistence/conversations.py`, `persistence/turns.py`), but the search path exceeded
  the narrow exception's directory scope. It is recorded here rather than omitted; the
  first search set (`system_note|SYSTEM_NOTE` in each of the four directories) was
  correctly scoped.
- No Git command, no PostgreSQL connection, no provider call, no deployment, no
  migration against a real database, no `.claude/` or unrelated untracked inspection.
  Tests used temporary SQLite files and the fixtures' own cleanup.

### 13.7 Outstanding obligations

- **A2-01**: Owner adjudication of the monotonic-marker / minimum-lifetime choices in
  §3.4. No persistence change is authorized.
- **A2-06**: PostgreSQL execution and evidence under separate authorization.
- Independent re-audit of A2-02…A2-08; Owner-controlled Git staging, commit and CI.
- All previously recorded release gates (disposable-copy rehearsal, compatible rollback
  artifact, model-specific context limits, behavioral evaluation, KHD-29/KHD-50 release
  authorization) remain open and unchanged.

## 14. PP-01-A2-1-R2 — A2-LOCK-09 durable context reset boundary (2026-11-30)

Bounded architecture amendment, implementation and offline testing, under the Owner's
acceptance of **A2-LOCK-09 — Durable Context Reset Boundary**. It reopens no other accepted
decision and repeats no R1 remediation. This section claims no independent verification, no
PostgreSQL execution and no release.

### 14.1 A2-01 architectural resolution

**Durable boundary model.** `conversations.context_reset_boundary` (NOT NULL, default 0,
non-negative; the existing message-id width) holds the latest effective reset cutoff of the
conversation. Zero means no known reset. It is monotonic; a later effective reset advances
it; note expiry or purge never lowers it; ordinary reads, retries and recovery leave it
alone; deleting the conversation removes it. It is a plain value, not a foreign key, so
retention is not blocked; there is no reset-history/consent/event table and no duplicated
content.

**Supported reset operation.** `persistence.conversations.advance_context_reset` (one
internal operation; no new endpoint) takes the conversation write lock, reads the boundary,
writes one `SYSTEM_NOTE` marker, refuses a non-advancing cutoff
(`ResetNotAdvancing`), and advances the durable boundary to the marker id in the same
transaction. It is the only supported path that creates an effective reset.

**Atomicity and serialization.** The conversation row lock (`UPDATE conversations`, the
existing serialization used by `begin_turn`, `complete_turn`, `fail_turn`, `refuse_claim`,
`revalidate_bound_claim` and `delete_conversation`) orders reset creation against turn
acceptance and authorization; the reset id is allocated inside that boundary. A failed or
rolled-back reset publishes neither the marker nor a new boundary. A lower-level
`system_note` written without the supported operation is inert: `current_reset_boundary`
reads the durable column, so the raw note moves neither the cutoff nor any authorization.

**Non-revival argument.** A bound request stores boundary `S`. Because the durable boundary
never falls, a later reset (observed or not) makes the current boundary differ from `S`; a
marker that expires or is purged leaves the advanced value in place. `_bound_validity` and
`revalidate_bound_claim` require equality, so a retry is terminally refused (`CANCELLED`)
and the provider is not called. The R1 fallback-to-`S` counterexample cannot occur.

**Backfill contract.** Migration 0015 initializes each existing conversation to the greatest
id among its still-present `SYSTEM_NOTE` messages (expired-but-not-purged included), or 0
when it has none. An already-deleted note cannot be reconstructed; such a conversation keeps
0 and carries that historical limitation. The backfill is conservative and never invents a
value.

**Identifier domain.** The durable boundary uses the message-id width. The A2 request and
stored binding keep the safe-integer domain; a boundary above
`MAX_RECIPE_MESSAGE_ID` (2^53−1) makes a new bound acceptance refuse explicitly
(`RecipeBoundaryUnrepresentable` → `recipe_boundary_unrepresentable`) rather than round,
clamp or weaken authorization. No global identifier migration is introduced.

**Remaining limitations.** The guarantee covers supported application writes, not arbitrary
privileged database tampering. A reset whose only marker was deleted before the upgrade is
not represented (0). The final-check-to-provider-invocation concurrency window remains the
acknowledged A2 limitation. **PostgreSQL evidence is still required** (§14.6).

### 14.2 Finding disposition matrix (developer remediation vs independent verification)

| Finding | R2 disposition | Evidence | Independent verification |
|---|---|---|---|
| A2-01 reset non-revival | **Resolved in the supported application design** by A2-LOCK-09 (durable monotonic boundary; equality authorization; atomic reset) | former strict-xfail counterexample is a normal pass; durable-boundary unit tests; context/consent tests | PENDING (developer evidence only) |
| A2-02 expired-claim fence | Preserved unchanged | R1 tests remain green | PENDING |
| A2-03 SQLite storage class | Preserved unchanged | schema/migration parity tests green | PENDING |
| A2-04 malformed stored recipe | Preserved unchanged | A2-1 reader cases green | PENDING |
| A2-05 durable terminal acknowledgement | Preserved unchanged; residual limitation unchanged | A2-1 refusal tests green | PENDING |
| A2-06 PostgreSQL verification | **Still OPEN**; prepared tests extended for the conversation boundary plus six prepared concurrency scenarios | collected, **not executed** | REQUIRED |
| A2-07 terminal history diagnostics | Preserved unchanged | web chat/UI tests green | PENDING |
| A2-08 stale explicit consent | Preserved; now also validated against the durable boundary | A2-1 consent tests + new stale-after-reset test | PENDING |

No finding is marked independently VERIFIED on the basis of developer tests.

### 14.3 Migration 0015 (amended in place)

No 0016. Added to `conversations`: `context_reset_boundary` (SQLite `INTEGER NOT NULL
DEFAULT 0` with a column-level non-negative CHECK; PostgreSQL `BIGINT DEFAULT 0 NOT NULL`
with a table CHECK), then the correlated backfill `UPDATE conversations SET
context_reset_boundary = (SELECT COALESCE(MAX(messages.id), 0) … role = 'system_note')`.
The three `turn_requests` fields and the R1 SQLite integer-storage corrections are
unchanged. Downgrade drops the conversation column in place (its check names only that
column) and rebuilds `turn_requests` only as before. ORM and migration DDL stay identical
(parity tests green).

### 14.4 Files changed in R2

| Path | Change |
|---|---|
| `house_helper/persistence/models.py` | `Conversation.context_reset_boundary` (non-negative CHECK, server default 0, deferred, `eager_defaults=False` for older-schema inserts). |
| `house_helper/persistence/conversations.py` | `current_reset_boundary` now reads the durable column; `ResetNotAdvancing`; `advance_context_reset`; `build_context` docstring. |
| `house_helper/persistence/turns.py` | `accept_binding` refuses an unrepresentable boundary; `_bound_validity`/`revalidate_bound_claim` invalidate on boundary mismatch; `RecipeBoundaryUnrepresentable`. |
| `house_helper/persistence/migrations/versions/0015_recipe_context_binding.py` | Conversation column + CHECK + backfill; downgrade; docstring. |
| `house_helper/web/turn_runner.py` | Maps `RecipeBoundaryUnrepresentable` to its public code. |
| `house_helper/web/diagnostics.py` | New error code `recipe_boundary_unrepresentable`. |
| `house_helper/web/static/chat-logic.js` | The page's error-word entry for the new code. |
| `tests/test_recipe_context_pp01_a2_1.py` | Supported-reset fixtures; A2-01 counterexample now an ordinary pass; durable-boundary and context/consent tests. |
| `tests/test_persistence_conversations.py` | Reset-cut test uses `advance_context_reset`. |
| `tests/test_web_chat_turns.py` | Reset-cut test uses `advance_context_reset`. |
| `tests/test_persistence_migrations.py` | Late-column snapshot helper; SQLite 0015 conversation-boundary migration tests. |
| `tests/test_persistence_migrations_postgres.py` | Populated-0014 backfill/downgrade assertions; six prepared two-connection concurrency scenarios. |
| `docs/architecture/PP-01-A2_Architecture_Lock_v1.1.md` | New consolidated normative v1.1 (A2-LOCK-09). |
| `docs/product/PP-01-A2-1_Scope_Lock_v1.1.md` | New consolidated v1.1 (amendment only). |
| `docs/product/PP-01-A2-1_Implementation_Record.md` | This section; header and §3 note. |
| `docs/STATUS.md`, `docs/DECISIONS.md` | R2 status entry; KHD-68. |

### 14.5 Verification evidence

Run from the repository root with the project virtual environment (`.venv`) on Python
3.12.10, SQLite, isolated. PostgreSQL was not connected; no provider was called; no Git
command was run.

| Group | Command | Result |
|---|---|---|
| A2-1 focused | `python -m pytest tests/test_recipe_context_pp01_a2_1.py -q` | **62 passed** (0 failed, 0 skipped, 0 xfailed) |
| Migration/schema/conversations/lifecycle | `python -m pytest tests/test_persistence_migrations.py tests/test_persistence_schema.py tests/test_persistence_conversations.py tests/test_persistence_turn_lifecycle.py -q` | **346 passed** |
| Web chat/UI/adapter/orthography | `python -m pytest tests/test_web_chat_api.py tests/test_web_chat_turns.py tests/test_web_ui_logic.py tests/test_web_ui.py tests/test_openai_chat.py tests/test_orthography.py -q` | **935 passed** |
| Reader consumers + retention | `python -m pytest tests/test_persistence_message_recipes.py tests/test_persistence_structured_favorites.py tests/test_persistence_shopping_lists.py tests/test_web_structured_recipes.py tests/test_web_favorites_editing.py tests/test_persistence_rejections.py tests/test_admin_retention.py -q` | **448 passed** |
| Shutdown/integration/assets/app | `python -m pytest tests/test_web_chat_shutdown.py tests/test_web_ui_integration.py tests/test_web_ui_assets.py tests/test_web_app.py -q` | **188 passed** |
| Telegram chat/binding | `python -m pytest tests/test_telegram_chat.py tests/test_telegram_binding.py tests/test_telegram_unlink_race.py -q` | **94 passed** |
| PostgreSQL collection | `python -m pytest tests/test_persistence_migrations_postgres.py --collect-only -q` | **17 collected; none executed** |

**RED/GREEN for A2-01.** At R1 the counterexample was `xfail(strict=True)` — it failed on
the note-derived boundary and passed only as an expected failure. Under A2-LOCK-09 the same
scenario (`test_a_reset_that_expires_unobserved_does_not_revive_the_authorization`) is a
normal pass: the marker is made short-lived, expires and is purged, the source recipe and
request remain eligible, the retry is refused with `recipe_authorization_expired`, the
provider is never called, and the request is `CANCELLED`. The test was adapted to the
supported reset operation; its assertions were not weakened and the failure scenario was not
removed.

### 14.6 PostgreSQL execution handoff (prepared, NOT run)

6 new prepared scenarios live in `tests/test_persistence_migrations_postgres.py` beside the
two extended populated-0014 migration tests:
`test_a_reset_racing_a_bound_acceptance_cannot_revive_after_it_commits`,
`test_a_reset_before_the_final_authorization_check_prevents_the_call`,
`test_concurrent_resets_serialize_and_the_boundary_is_the_greater`,
`test_a_rolled_back_reset_leaves_no_partial_boundary`,
`test_a_raw_system_note_does_not_move_the_boundary_but_the_supported_reset_does`,
`test_an_unobserved_reset_that_is_purged_does_not_revive`.

Proposed later command (separate authorization required; **not executed here**):

```sh
docker compose -f compose.test-postgres.yaml up -d
export HOUSE_HELPER_TEST_POSTGRES_URL="postgresql+psycopg://hh_test:hh_test_only_not_a_secret@127.0.0.1:55432/postgres"
python -m tests.postgres_preflight
python -m pytest tests/test_persistence_migrations_postgres.py -q -ra
docker compose -f compose.test-postgres.yaml down  # stop; the volume is NOT deleted
```

(After the run, inspect `Run.pending_cleanup()` for any resources the harness kept; cleanup
errors are surfaced, not swallowed.)

Prerequisites and assumptions: the disposable PostgreSQL 16 cluster of
`tests/postgres_harness.py` on loopback, not port 5432, with a psycopg 3 URL and no query
parameters or libpq routing variables; per-run roles and a fresh database per test, created
and dropped only by the run; the app login has DML but no DDL, so the concurrency tests use
`create_session_factory` over `Scratch.app_engine()`. Expected temporary resources: one
scratch database (and the run's roles/grants) per test, removed by the harness cleanup; the
harness records what it created and refuses cleanup it cannot prove it owns. A skip is not a
pass. **A2-06 stays open until this evidence exists.** **No volume deletion (`down -v`) is
proposed or authorized here:** the container is only stopped, and any removal of the
disposable cluster's volume/data must first establish the resource's identity and receive
separate authorization. The `down -v` recipe in the earlier R1 note is not carried forward
as an automatic step.

### 14.7 Execution record

- Inspected (explicit paths): the normative documents and Implementation Record; source
  `models.py`, `conversations.py`, `turns.py`, `sqlchecks.py`, `message_recipes` (by
  reference), migration 0015, `web/turn_runner.py`, `web/diagnostics.py`,
  `web/static/chat-logic.js`; tests `test_recipe_context_pp01_a2_1.py`,
  `test_persistence_conversations.py`, `test_persistence_turn_lifecycle.py`,
  `test_persistence_migrations.py`, `test_persistence_migrations_postgres.py`,
  `test_persistence_schema.py`, `test_web_chat_turns.py`, `test_web_ui_logic.py`,
  `test_orthography.py`, `test_admin_retention.py`; support `persistence_support.py`,
  `auth_support.py`, `chat_support.py`, `postgres_harness.py`, `revisions.py`; docs
  `DECISIONS.md`, `STATUS.md`.
- Searches (explicit files, not directory walks): `Grep` for
  `recipe_context_limit|recipe_reader_disabled|recipe_source_unavailable` in
  `house_helper/web/static/chat-logic.js`; `Grep` for `class Scratch|def app_engine|def
  migrate_engine|…` in `tests/postgres_harness.py`; `Grep` for `PP-01-A2|A2-1|…` in
  `docs/STATUS.md`. None enumerated a directory recursively and none left the authorized
  production directories for a reset-lifecycle symbol search.
- Offline probe (no database file kept): an in-memory SQLite check that DROP COLUMN removes
  a column-level CHECK naming only that column, with a child foreign key present.
- Failed attempts (kept as RED evidence): the first focused migration run failed with
  `sqlite3.OperationalError: no such column: context_reset_boundary` because the ORM INSERT
  fetched the new server default in its RETURNING clause; fixed by
  `Conversation.__mapper_args__ = {"eager_defaults": False}` (mirroring `User`). Two Web
  tests then failed: a raw-note fixture (`test_a_reset_marker_cuts_the_context_there`) was
  moved to the supported reset operation, and the page's error-word table lacked
  `recipe_boundary_unrepresentable`. Both corrected; the affected groups were re-run green.
- Temporary-resource cleanup: none created; the only database used was in-memory or under
  pytest `tmp_path` (removed by pytest).
- Execution-boundary compliance: no Git command, no PostgreSQL connection, no Docker, no
  provider call, no deployment, no `.claude/` or unrelated untracked inspection, no
  directory listing or recursive discovery, no delegation. No violation occurred.

### 14.8 Outstanding obligations

- Independent re-audit of A2-LOCK-09 and of A2-02…A2-08 (developer evidence only here).
- **A2-06:** PostgreSQL execution and evidence under separate authorization.
- Owner-controlled Git staging, commit and push; Owner-confirmed CI PASS.
- All release gates recorded in §12 remain open and unchanged (disposable-copy rehearsal,
  compatible rollback artifact, model-specific context limits and provider-error
  classification, behavioral evaluation under KHD-50, separate Owner release authorization
  under KHD-29).

## 15. PP-01-A2-1-PG-01 — PostgreSQL safety preflight and verification (2026-11-30)

Bounded verification of A2-01 and A2-06 against an actual PostgreSQL 16.15 test server, plus
the Section 2 SQLite integrity check. This section records developer evidence only: no
finding is independently verified, no CI was run, and nothing was committed, deployed or
activated.

### 15.1 Preliminary SQLite boundary integrity (finding and correction)

The R2 schema was inspected in `models.py`, `sqlchecks.py` and migration 0015. An isolated
direct-write probe built the real migrated schema (`upgrade_database` to
`0015_recipe_context_binding`) on a temporary SQLite file and wrote
`conversations.context_reset_boundary` with raw `sqlite3` statements, so no ORM validation
was involved.

Observed on the R2 schema — `CHECK (context_reset_boundary >= 0)`:

| Direct write | R2 result |
|---|---|
| `1.5` | **ACCEPTED and stored as `real`** |
| `0.5` | **ACCEPTED and stored as `real`** |
| `-1` | rejected (the CHECK) |
| `NULL` | rejected (NOT NULL) |
| `0`, `42`, `9007199254740991`, `9223372036854775807` | accepted, stored as `integer` |

SQLite INTEGER affinity does not guarantee the INTEGER storage class, so the non-negative
comparison alone did not exclude a fractional REAL. This is the same class of defect as R1's
A2-03 for the binding ranges, but it affected the durable conversation boundary.

**Correction (minimum, dialect-specific).**

- `persistence/sqlchecks.py`: new `NonNegativeInteger` element. PostgreSQL renders
  `context_reset_boundary >= 0`; SQLite renders
  `typeof(context_reset_boundary) = 'integer' AND context_reset_boundary >= 0`.
- `persistence/models.py`: the conversation CHECK now uses `NonNegativeInteger`.
- `persistence/migrations/versions/0015_recipe_context_binding.py`: the SQLite DDL uses the
  storage-class rule; the PostgreSQL DDL is unchanged; the downgrade is unchanged.
- `tests/test_persistence_schema.py`: the explicit dialect-differing set now names
  `ck_conversations_context_reset_boundary_non_negative`.

Preserved: NOT NULL, default 0, the message-id width, ORM/migration parity, PostgreSQL
semantics and downgrade behavior. No upper bound was added, so the JavaScript safe-integer
limit is not imposed on the durable boundary (the A2 transport check is separate).

After the correction the same direct-write probe rejects `1.5` and `0.5` and still accepts
zero and positive identifiers up to BIGINT maximum. Targeted SQLite regressions:
`python -m pytest tests/test_persistence_migrations.py tests/test_persistence_schema.py -q -ra`
→ **83 passed, 0 failed, 0 skipped**. (The first run of this pair failed only the explicit
dialect-differing set, as expected; the test was updated and the pair rerun green.)

### 15.2 Safety preflight

Targeted Docker inspection of the named container only (no enumeration):

| Fact | Observed |
|---|---|
| Container | `house-helper-test-postgres`, running |
| Compose project / service | `house-helper-test-postgres` / `postgres`; `oneoff=False` |
| Image | `postgres@sha256:721873c3…a6080ea` (the digest pinned in `compose.test-postgres.yaml`) |
| Data | volume `house-helper-test-postgres-data`, local, project/volume labels match |
| Publication | one binding: `5432/tcp → 127.0.0.1:55432` |
| Server | `server_version_num=160015` (PostgreSQL 16.15) |
| Ambient routing | no `PG*` variables, no service-container id, no runner variables |

The test URL was set per process invocation only:
`postgresql+psycopg://hh_test:…@127.0.0.1:55432/postgres`. It carries the psycopg 3 driver,
a literal loopback address, an explicit non-5432 port, a maintenance database and no query
parameters; `tests/postgres_harness.py` refuses anything else, including libpq routing
variables. The harness creates a fresh scratch database per test and per-run roles, runs DDL
as the migration login, runs data writes as the restricted application login (DML only, no
DDL), and drops only resources carrying this run's token and owner; the maintenance database
is used only to create, comment and drop the run's own scratch databases.

`python -m tests.postgres_preflight` →
`postgresql preflight ok: server_version_num=160015 host=127.0.0.1 port=55432 user=hh_test database=postgres`.
**Disposition: PASS.**

### 15.3 PostgreSQL test results

| Test group | Command | Passed | Failed | Skipped | Result |
|---|---|---|---|---|---|
| Migration + concurrency module | `python -m pytest tests/test_persistence_migrations_postgres.py -q -ra` | 17 | 0 | 0 | PASS |
| Required 2 migration + 6 concurrency | the same eight node ids, `-v -ra` | 8 | 0 | 0 | PASS |
| A2-1 suite on PostgreSQL | `python -m pytest tests/test_recipe_context_pp01_a2_1.py -q -ra` | 62 | 0 | 0 | PASS |

Backend evidence: with `HOUSE_HELPER_TEST_POSTGRES_URL` set, `backend_support.backend_name()`
and `check_configuration()` return `postgres`; the fixtures use `backend_support`, and every
engine is checked by `verify_database` (`dialect.name == "postgresql"` and
`current_database()` equals the scratch name). A configured URL never falls back to SQLite.
Exactly one A2-1 test, `test_sqlite_refuses_fractional_binding_values`, explicitly requests
SQLite (`opened_database(..., sqlite=True)`) because it asserts the SQLite storage-class
rule; it is SQLite evidence, not PostgreSQL evidence. All other A2-1 tests ran on PostgreSQL.

### 15.4 Migration verification

Within the 17 passed:

- populated 0014 → 0015 upgrade and existing-row preservation;
- the existing turn request stays NULL/NULL/NULL; no binding backfill;
- durable boundary backfill from the greatest surviving `SYSTEM_NOTE` id, and 0 for a
  conversation with no note (no cross-conversation contamination);
- exact PostgreSQL types and named CHECKs; no foreign key on the binding;
- valid direct writes (0, 2^53−1) and invalid writes (partial pairing, 0 message id,
  position 5, boundary 2^53) rejected; deleting the referenced message is not blocked;
- isolated downgrade to 0014 and re-upgrade, including the second backfill;
- `alembic check` clean and `compare_metadata` with no drift on the live PostgreSQL catalog,
  with `test_the_comparison_sees_a_planted_difference` as the guard.

### 15.5 Concurrency verification

All six scenarios executed and passed, each on two independent PostgreSQL engines/connections
and through the supported operations (`turns.begin_turn`, `cv.advance_context_reset`,
`turns.revalidate_bound_claim`), with barriers rather than sleeps:

| # | Scenario (test) | Result |
|---|---|---|
| 1 | reset racing bound acceptance (`…reset_racing_a_bound_acceptance…`) | PASSED |
| 2 | reset before the final authorization check (`…reset_before_the_final_authorization_check…`) | PASSED |
| 3 | concurrent resets serialize; boundary is the greater (`…concurrent_resets_serialize…`) | PASSED |
| 4 | rolled-back reset leaves no partial boundary (`…rolled_back_reset…`) | PASSED |
| 5 | raw note does not move the boundary; supported reset does (`…raw_system_note…`) | PASSED |
| 6 | unobserved reset, purged, does not revive (`…unobserved_reset_that_is_purged…`) | PASSED |

The reset operation takes the conversation row lock (`UPDATE conversations`) before writing
the note and advancing the boundary; the two-reset test observes two distinct ids and the
greater durable value; the rollback test observes neither note nor boundary; the final-check
tests observe terminal `CANCELLED` and no provider path; the revival test observes
`REFUSAL_AUTHORIZATION` after the marker is deleted while the durable value stays.

### 15.6 A2-1 PostgreSQL-backed verification

`tests/test_recipe_context_pp01_a2_1.py` ran through its established backend selection.
Covered on PostgreSQL: database-enforced binding and range integrity with raw writes;
immutable binding on the ORM path; the full identity matrix; overlapping bound submissions
(one request, one message, no duplicate provider call); consent required/stale/naming
another; reset invalidation and non-revival; source unavailability; framed provider context
and the real adapter payload; context-limit classification; lease/attempt fencing and the
pre-provider check; terminal refusal durability; feature-disabled recovery; and the durable
boundary unit/context tests. The one SQLite-scoped test is identified above.

### 15.7 Finding dispositions (developer verification vs independent closure)

| Finding | Disposition on this evidence | Independent closure |
|---|---|---|
| A2-01 | The six PostgreSQL scenarios and the A2-1 non-revival tests pass on the durable boundary; the former counterexample remains a normal pass. **Developer-verified.** | PENDING (Codex / Owner) |
| A2-06 | Actual PostgreSQL 16.15 migration, live-catalog, downgrade and concurrency evidence exists; no required test failed, skipped or went unexecuted. **Developer-verified.** | PENDING (not claimed closed here) |

A2-02…A2-05 and A2-07…A2-08 were exercised again by the same PostgreSQL A2-1 run and stayed
green; they remain developer-verified only.

### 15.8 Execution record and cleanup

- Inspected: both locks, this record, `models.py`, `sqlchecks.py`, migration 0015,
  `compose.test-postgres.yaml`, `postgres_preflight.py`, `postgres_harness.py`,
  `postgres_identity.py`, `backend_support.py`, `web_support.py`, `chat_support.py`,
  `auth_support.py`, `conftest.py`, the PostgreSQL migration module and the A2-1 module.
- Commands: the direct-write probe; the targeted SQLite pair; targeted Docker inspect of the
  named container and volume; the preflight; the 17-test module; the eight-test verbose run;
  the 62-test A2-1 run; the cleanup query; a backend-selection check.
- Modifications: §15.1's four files and this record; `docs/STATUS.md`. No other source, test,
  dependency or configuration change.
- Failed attempt kept as RED/GREEN: the first targeted schema pair failed only the explicit
  dialect-differing set because the corrected check was not yet listed; after adding it the
  pair passed 83/83.
- Cleanup: scratch databases `[]`, per-run roles `[]`, other test connections `[]` after
  every run. The container was running before the verification and is left running. No
  volume, network, container or preexisting database/role was removed.
- Temporary probe scripts and files were removed. The test URL was set per process only;
  nothing was persisted in an environment file or global setting.
- No Git command, VPS/SSH/remote access, provider call, Production migration, deployment,
  destructive Docker operation, directory-scoped search/listing or agent delegation occurred.

### 15.9 Status

**POSTGRESQL VERIFICATION PASS — READY FOR FINAL OFFLINE REGRESSION.**

**EXECUTION COMPLIANCE: PASS.**

This is developer evidence. Independent Codex audit, Owner-controlled Git/CI, the
disposable-copy rehearsal, the compatible rollback artifact and all §12 release gates remain
open and unchanged.

## 16. PP-01-A2-1-FV-01 — Final offline regression verification (2026-11-30)

Bounded final offline verification on the uncommitted working tree at committed HEAD
`4a43fed`. One permanent test-only regression was added (§16.2). No production code was
changed, no Git command was run, and no PostgreSQL, Docker, provider, Production or remote
access occurred. This section records developer verification only: it claims no independent
closure, no Owner implementation acceptance and no release readiness.

### 16.1 Full offline regression

Configuration was confirmed without reading or displaying any credential: the project virtual
environment `.venv` on Python 3.12.10, SQLite; `HOUSE_HELPER_TEST_POSTGRES_URL` was **unset**
and no `PG*`/`POSTGRES*` environment variable was present, so the PostgreSQL test URL was not
active. The suite was run once from the repository root:

```powershell
& .\.venv\Scripts\python.exe -m pytest -q
```

| Fact | Result |
|---|---|
| pytest exit code | **0** (read from pytest's own final line and from `$LASTEXITCODE`; no wrapper was used) |
| Passed | **12346** |
| Failed | **0** |
| Skipped | **555** |
| xfailed | **0** |
| xpassed | **0** |
| Duration | 2227.44 s (37:07) |
| Warnings | 59 (warnings level only; e.g. pre-existing `pytest.mark.asyncio`-on-sync-function `PytestWarning`s); none is a failure |

No live provider call, PostgreSQL connection, Production access or environment-file change
was made.

**Skipped tests.** The 555 skips are environment-gated, not unexecuted mandatory A2-1
verification. The opt-in PostgreSQL migration/concurrency module accounts for **17** of them;
a targeted `-q -rs` run of that module records the single reason
`opt-in: set HOUSE_HELPER_TEST_POSTGRES_URL to a local throwaway PostgreSQL`. The remaining
skips are the established environment-gated suites (live/network Telegram, OS/container/
deployment-gated tests); they were not individually enumerated under `-q`, and the skip count
is consistent with prior offline runs plus the six R2-prepared PostgreSQL concurrency
scenarios. The A2-1 module's 62 tests execute offline on SQLite and are not skipped; the
PostgreSQL-only evidence for A2-06 remains the separate PG-01 run (§15), and these skips do
not weaken it.

**Former A2-01 counterexample.** `test_a_reset_that_expires_unobserved_does_not_revive_the_authorization`
is defined in `tests/test_recipe_context_pp01_a2_1.py` as an ordinary async test; the module
contains no `xfail` marker. With 0 failed and 0 xfailed in the full run, it **passes normally**
under A2-LOCK-09. No assertion was weakened and no failure was converted to a skip or xfail.

### 16.2 Permanent conversation-boundary integrity coverage

PG-01's §15.1 direct-write probe was temporary, and the permanent tests covered only the
negative value (`test_the_durable_boundary_cannot_be_negative`) plus schema-text parity. Direct
database-write coverage of the corrected rule for `conversations.context_reset_boundary` was
therefore absent, so one minimum permanent regression was added —
`test_the_durable_boundary_rejects_fractions_and_null_and_keeps_the_full_width` in
`tests/test_persistence_migrations.py`, beside the preserved negative test and without
duplicating it. It applies raw driver `UPDATE`s (no ORM path) to the migrated schema and
asserts:

- fractional `1.5` and `0.5` are rejected by the CHECK (the SQLite `typeof(...) = 'integer'`
  rule);
- `NULL` is rejected (NOT NULL);
- negative `-1` remains covered by the existing test;
- `0`, `42`, `2^53−1` (`9007199254740991`) and BIGINT maximum (`9223372036854775807`) are
  accepted, stored as integers and read back unchanged (full supported message-id width).

Targeted validation before the full run:
`python -m pytest tests/test_persistence_migrations.py::test_the_durable_boundary_rejects_fractions_and_null_and_keeps_the_full_width tests/test_persistence_migrations.py::test_the_durable_boundary_cannot_be_negative -q`
→ **2 passed**, exit 0.

### 16.3 Files inspected and modified

- Inspected: this record; `docs/STATUS.md`; `tests/test_persistence_schema.py`,
  `tests/test_persistence_migrations.py`, `tests/test_recipe_context_pp01_a2_1.py`.
- Modified: `tests/test_persistence_migrations.py` (one new test only);
  `docs/product/PP-01-A2-1_Implementation_Record.md` (header status and this section);
  `docs/STATUS.md` (FV-01 entry).
- Not modified: any production source, Architecture Lock, Scope Lock or `DECISIONS.md`.

### 16.4 Execution record

- Commands: environment-presence checks (names only, no values); the targeted two-test run;
  the single full `pytest -q` run; one targeted `-q -rs` diagnostic of the skipped PostgreSQL
  module. No other test execution was performed.
- Failed attempts: none.
- Temporary resources: none; tests used pytest `tmp_path`/in-memory SQLite and removed their
  own databases. No PostgreSQL connection, Docker operation, provider call, deployment, Git
  command, directory listing, recursive discovery, secret read or agent delegation occurred.
- Execution boundaries: no violation.

### 16.5 Status

**FINAL OFFLINE REGRESSION PASS — READY FOR INDEPENDENT CODEX RE-AUDIT.**

**EXECUTION COMPLIANCE: PASS.**

Outstanding and unchanged: independent Codex re-audit of A2-01…A2-08 (developer evidence only
here), Owner-controlled Git staging/commit/push and Owner-confirmed CI, the disposable-copy
migration and rollback rehearsal, the compatible rollback artifact, model-specific context
limits and provider-error classification, the KHD-50 behavioral evaluation, and separate Owner
release authorization under KHD-29. Production remains `9c03b75f9815`, PostgreSQL 16.15,
schema `0014_user_measure_overrides`; migration 0015 was then working-tree-only *[now committed as `c4f0c01`; §20]*.

## 17. PP-01-A2-1-R3 — bounded correction RA-01-01 (2026-12-01)

> **Superseded by §18 (2026-12-01) as to the dispositions only.** RA-01-01 and A2-04 are
> independently VERIFIED / CLOSED there, and the Owner recorded implementation acceptance.
> The correction, its RED/GREEN evidence and the limitation statements below are preserved
> as the historical record.

Bounded remediation of **RA-01-01 (MAJOR)**: SQLite accepted syntactically invalid JSON in the
stored recipe JSON columns, so a damaged row failed during SQLAlchemy row decoding before the
established structural validator could raise `InvalidStoredRecipe`. This section corrects that
defect only. It reopens no closed finding, changes no schema or architecture and claims no
independent closure.

Baseline: committed HEAD `4a43fed`, all work in the working tree. The Architecture Lock v1.1
and Scope Lock v1.1 are OWNER ACCEPT; A2-LOCK-09 / KHD-68 is implemented and independently
verified; PG-01 passed (PostgreSQL 16.15); FV-01 recorded 12346 passed / 555 skipped / 0 failed.
The independent audit disposition preserved here is: A2-01, A2-02, A2-03, A2-06, A2-07 and A2-08
VERIFIED / CLOSED; A2-05 VERIFIED WITH RESIDUAL LIMITATION (Owner risk acceptance pending);
A2-04 PARTIALLY VERIFIED due solely to RA-01-01.

### 17.1 Root cause

`message_recipes.ingredients` and `message_recipes.steps` use `sa.JSON` (SQLite text; JSONB on
PostgreSQL). SQLite stores JSON as text and does not require it to parse, so a raw write of `[`
is accepted. SQLAlchemy applies the column's JSON result processor while it **constructs the
result Row**, not when an attribute is read afterwards. Therefore
`session.execute(select(...)).first()` / `.all()` raised `json.decoder.JSONDecodeError` (a
`ValueError` subclass) before `_stored` → `_stored_ingredients` / `_stored_steps` could run.
The exception type and the fetch-time location were established with an isolated probe and
reproduced as RED.

Consequences reproduced on the pre-correction tree: acceptance and retry surfaced a generic
HTTP 500; the pre-provider check also surfaced 500 and left the request `PROCESSING` instead of
committing a terminal `CANCELLED`.

### 17.2 Correction

`house_helper/persistence/message_recipes.py` adds two row-fetch boundaries:

- `_recipe_rows(session, statement)` — every row of one recipe read;
- `_recipe_row(session, statement)` — the first row of one recipe read.

Both translate **only** `json.JSONDecodeError` into the existing `InvalidStoredRecipe`, with the
decoding failure preserved as `__cause__`. The translation is applied at:

- `recipe_at` (used by `get_recipe_for_user` and `get_recipe_in_conversation`);
- `stored_recipes_for_message` (completion replay);
- `recipes_for_message` (the validated request-facing reader).

`summaries_for_messages` selects no JSON column and is unchanged; the writers do not read JSON.
No `ValueError`, `SQLAlchemyError` or `Exception` is caught broadly: the regression suite drops
`message_recipes` and asserts that the resulting `OperationalError` still propagates. No stored
content is repaired, rewritten or exposed. The existing unavailable-source mapping
(`turns._resolve_recipe` → `RecipeUnavailable`), the established terminal-refusal persistence
(`CANCELLED`, `REFUSAL_SOURCE`, lease release) and every public error code are reused unchanged.

Affected reader paths and their consumers: `get_recipe_in_conversation` (shopping-list source),
`get_recipe_for_user`, `recipe_at` (structured favourites), `recipes_for_message` (Web recipe
reads) and `stored_recipes_for_message` (replay). Valid recipe reads and all decoded-shape
validation are unchanged.

### 17.3 RED/GREEN evidence

RED was captured before the production change with the new regressions, using raw driver writes
that bypass ORM JSON serialization (the value reaches SQLite as the literal text):

```powershell
& .\.venv\Scripts\python.exe -m pytest tests/test_recipe_context_pp01_a2_1.py -q -k "syntactically_invalid or unrelated_database_failure" -p no:cacheprovider --tb=line
```

**Result: 7 failed, 1 passed, exit code 1.** The failures were:

| Regression (ingredients and steps) | Observed on the pre-correction tree |
|---|---|
| reader: `get_recipe_in_conversation`, `get_recipe_for_user`, `recipes_for_message`, `stored_recipes_for_message` | `json.decoder.JSONDecodeError` escaped |
| after-claim pre-provider: `turns.revalidate_bound_claim` | `json.decoder.JSONDecodeError` escaped (request left PROCESSING) |
| acceptance through the Web route (both columns) | HTTP **500**, not the expected 404 `recipe_not_found` |
| after-acceptance retry through the Web route | HTTP **500**, not the expected 409 `recipe_source_unavailable` |
| unrelated database failure (`DROP TABLE`) | passed before and after: not misclassified |

GREEN after the correction: the same command ran **8 passed, exit code 0**. One additional
runner-level pre-provider regression
(`test_the_runner_refuses_invalid_json_before_the_provider_call`) was then added and passes; it
asserts the public 409 `recipe_source_unavailable`, committed `CANCELLED` / `REFUSAL_SOURCE`
with the lease released, and **zero provider invocations**. Its failure path is the same one
already captured as RED by the after-claim unit regression (it was added after the correction,
so it has GREEN evidence only).

### 17.4 Verification commands and results

Run from the repository root with the project virtual environment on Python 3.12.10, SQLite,
isolated temporary databases. No provider was called and no PostgreSQL server was contacted.

| Group | Command | Result | Exit |
|---|---|---|---|
| New RA-01-01 focused regressions | `python -m pytest tests/test_recipe_context_pp01_a2_1.py -q -k "syntactically_invalid or unrelated_database_failure or refuses_invalid_json_before" -p no:cacheprovider` | **9 passed, 0 failed** | 0 |
| Complete A2-1 module (SQLite) | `python -m pytest tests/test_recipe_context_pp01_a2_1.py -q -p no:cacheprovider` | **71 passed, 0 failed, 0 skipped** | 0 |
| Affected recipe-reader / favourites / shopping / Web consumers | `python -m pytest tests/test_persistence_message_recipes.py tests/test_persistence_structured_favorites.py tests/test_persistence_shopping_lists.py tests/test_web_structured_recipes.py tests/test_web_favorites_editing.py tests/test_persistence_rejections.py -q -p no:cacheprovider` | **389 passed, 0 failed, 0 skipped** | 0 |

The SQLite-scoped regressions force SQLite (`opened_database(..., sqlite=True)` and the
SQLite backend fixture) because PostgreSQL JSONB refuses invalid JSON text at the write, so no
corrupted row can exist there; the decoded-shape A2-04 coverage still runs on the configured
backend. The full offline suite and PostgreSQL verification were **not** rerun in this bounded
correction. **FV-01 (§16) tested the pre-R3 tree and is not evidence for this correction.**

### 17.5 Files modified

| Path | Change |
|---|---|
| `house_helper/persistence/message_recipes.py` | `_recipe_rows` / `_recipe_row`; only `json.JSONDecodeError` translated to `InvalidStoredRecipe` (chained) at the three JSON row-read sites; `InvalidStoredRecipe` docstring. |
| `tests/test_recipe_context_pp01_a2_1.py` | Nine RA-01-01 regressions: reader contract (both columns), after-claim pre-provider terminal refusal (both columns), acceptance refusal with no writes/key consumption (both columns), after-acceptance public refusal, runner pre-provider zero-call refusal, and the unrelated-error non-misclassification guard. |
| `docs/product/PP-01-A2-1_Implementation_Record.md` | Header status and this section. |
| `docs/STATUS.md` | R3 entry. |

No migration, schema, Architecture Lock, Scope Lock or `DECISIONS.md` change.

### 17.6 Execution record

- Inspected: this record; `message_recipes.py`, `turns.py`, `models.py`,
  `web/turn_runner.py`, `persistence/favorites.py` (reader call), `persistence/shopping_lists.py`
  (reader call), `web/chat_api.py`; the A2-1 and message-recipe test modules; `tests/web_support.py`,
  `tests/chat_support.py`, `tests/auth_support.py`, `tests/backend_support.py`; both normative
  lock documents; `docs/STATUS.md`.
- One isolated SQLite probe established the exact exception
  (`json.decoder.JSONDecodeError`) and that it is raised by `first()` / `all()`, not by
  attribute access. The probe script was removed afterwards; its throwaway database was
  created under a fresh system temporary directory, outside the repository.
- Failed attempts: the intended RED run (7 failed, exit 1); no other failed attempt.
- No Git command, directory listing, recursive or directory-scoped search, PostgreSQL/Docker
  connection, provider call, network access, credential read, schema/migration change,
  deployment or delegation. Temporary databases were pytest `tmp_path` files removed by pytest.
- **Execution-boundary compliance: no violation occurred.**

### 17.7 Remaining limitations

- RA-01-01 and A2-04 are **not independently closed**; targeted independent verification is
  required. A2-05 keeps its recorded residual limitation and pending Owner risk acceptance.
- The raw invalid-JSON regressions are SQLite-specific by necessity; on PostgreSQL the JSONB
  column cannot store such a value, and the reader's decoded-shape contract is unchanged.
- A full offline suite, PostgreSQL run, CI, commit, push, release, deployment or activation is
  not claimed by this section. All §12 and §14.8 gates remain open and unchanged. Production
  remains `9c03b75f9815`, PostgreSQL 16.15, schema `0014_user_measure_overrides`; migration 0015
  was then working-tree-only *[now committed as `c4f0c01`; §20]*.

### 17.8 Status

**R3 COMPLETE — READY FOR TARGETED INDEPENDENT VERIFICATION.**

**EXECUTION COMPLIANCE: PASS.**

## 18. PP-01-A2-1-DC-01 — documentary closure and Owner implementation acceptance (2026-12-01)

Documentation-only closure. No source, test, migration or configuration change; no Git, CI,
PostgreSQL, Docker, provider, Production or remote access. This section records the final
independent dispositions, the Owner's decisions, the consolidated verification evidence and
the outstanding gates. It creates no deployment, migration or feature activation.

### 18.1 Owner decisions (2026-12-01)

On 2026-12-01 the Owner explicitly approved:

> A2-05 — ACCEPTABLE RESIDUAL LIMITATION / OWNER ACCEPT. PP-01-A2-1 — IMPLEMENTATION OWNER
> ACCEPT. Documentary closure and commit preparation authorized. Production release not
> authorized.

Recorded as **KHD-69** (A2-05 residual-risk acceptance) and **KHD-70** (PP-01-A2-1
implementation acceptance and documentary closure) in `docs/DECISIONS.md`. The accepted
architecture (Architecture Lock v1.1, A2-LOCK-09, KHD-68) and the accepted implementation
scope (Scope Lock v1.1) are unchanged; this acceptance creates no new architectural or
implementation scope and does not authorize a Production release.

### 18.2 Final independent finding dispositions

| Finding | Final disposition |
|---|---|
| A2-01 — Reset non-revival | VERIFIED / CLOSED |
| A2-02 — Expired claim execution | VERIFIED / CLOSED |
| A2-03 — SQLite integer integrity | VERIFIED / CLOSED |
| A2-04 — Malformed stored recipe | VERIFIED / CLOSED |
| A2-05 — Durable terminal acknowledgement | VERIFIED WITH OWNER-ACCEPTED RESIDUAL LIMITATION |
| A2-06 — PostgreSQL verification | VERIFIED / CLOSED |
| A2-07 — Terminal history diagnostics | VERIFIED / CLOSED |
| A2-08 — Stale consent | VERIFIED / CLOSED |
| RA-01-01 — SQLite JSON decoding | VERIFIED / CLOSED |

**RA-01:** the original architectural blocker A2-01 is independently closed; the
PostgreSQL implementation verification is accepted; the A2-05 residual limitation was
recommended as acceptable; RA-01-01 was identified; execution compliance: PASS. **RA-02:**
final verdict **ACCEPT**; A2-04 and RA-01-01 VERIFIED / CLOSED; no new findings; execution
compliance: PASS.

All historical findings, remediation records (§13, §14, §17) and earlier execution-compliance
failures are preserved unchanged. No finding is reopened by this closure.

### 18.3 Accepted A2-05 residual limitation

If a confirmed context-limit refusal cannot be durably persisted or reconciled because
storage is unavailable:

- the system must not falsely acknowledge terminal cancellation;
- the client receives the existing storage/lifecycle failure response;
- a later same-key retry may execute again after lease expiry, subject to normal
  authorization and claim fencing;
- additional provider cost and latency remain possible.

The Owner explicitly accepts this documented residual limitation without further
architectural complexity (KHD-69). The acceptance does not reinterpret or weaken the
existing durability, CAS/`attempt_count` fencing, terminal-refusal, non-revival or
authorization requirements recorded in §6 and §13.2; it covers only the named failure mode.

### 18.4 Consolidated final verification evidence

| Verification | Result |
|---|---|
| PG-01 safety preflight | PASS |
| PostgreSQL migration/concurrency module | 17 passed |
| PostgreSQL-backed A2-1 tests | 61 passed |
| Explicitly SQLite-only test in the PG-configured run | 1 passed |
| FV-01 full offline suite (pre-R3 tree) | 12346 passed, 555 skipped, 0 failed, 0 xfailed, 0 xpassed |
| FV-01 actual pytest exit code | 0 |
| R3 targeted regressions | 9 passed |
| R3 complete A2-1 module | 71 passed |
| R3 affected-consumer regressions | 389 passed |
| RA-02 independent audit | ACCEPT |

The groups overlap in places and are **not** summed. **FV-01 and PG-01 were executed before
R3 and are not evidence for the post-R3 tree**; the R3 groups are the evidence for the
RA-01-01 correction. The final implementation CI has **not** run.

### 18.5 Outstanding gates

- **Owner-controlled staging, commit and push** — not performed by this record and not
  authorized by it.
- **Implementation CI confirmation** — pending. A2-1 must not be described as fully closed
  in Git until the Owner confirms commit, push and CI PASS.
- **A2-2 Recipe Read & Measures** — the next planned increment; not started and **not
  authorized for implementation**. A2-3 Adaptive Workspace and A2-4 Integrated Acceptance
  remain not started.
- **Compatible rollback artifact verification** (Option A) and the **disposable-copy
  migration and rollback rehearsal**.
- **Model-specific context limits, output reservation and provider-error verification**
  (pre-release).
- **KHD-50 behavioral evaluation**; the HH-REL-01 exception is **not** transferable.
- **Separate Owner release authorization under KHD-29.** No Production release or feature
  activation is authorized.

Production remains unchanged: HEAD `9c03b75f9815fd5f071a2134c8f3b7fc8330b9ca`, PostgreSQL
16.15, schema `0014_user_measure_overrides`; migration 0015 is committed as `c4f0c01` (§20)
and is applied nowhere.

### 18.6 Documentary scope and execution record

- Read: `docs/architecture/PP-01-A2_Architecture_Lock_v1.1.md`,
  `docs/product/PP-01-A2-1_Scope_Lock_v1.1.md`, this record, `docs/STATUS.md` and
  `docs/DECISIONS.md`.
- Modified: this record (§18 and the header/§12/§17 pointers), `docs/STATUS.md` and
  `docs/DECISIONS.md` only. No Architecture Lock, Scope Lock, source, test, migration or
  configuration change; no standalone closure document was created.
- Inspection was by explicit file path. One content search for the section headings was run
  inside the explicitly named `docs/STATUS.md` (a single-file pattern match, not a directory
  walk); no directory listing, directory-scoped search, recursive discovery, AGENTS.md
  discovery or `rg --files` was performed.
- No Git command, test execution, PostgreSQL/Docker, provider, network, credential,
  Production, VPS or remote access, and no delegation occurred. Temporary or external
  resources: none.
- **Execution-boundary compliance: no violation occurred.**

### 18.7 Status

**IMPLEMENTATION OWNER ACCEPT — DOCUMENTARY CLOSURE COMPLETE — READY FOR OWNER-CONTROLLED COMMIT.**

**EXECUTION COMPLIANCE: PASS.**

## 19. PP-01-A2-1-CI-FIX-01 — PostgreSQL test compatibility correction (2026-12-01)

Bounded **test-only** correction of the failed implementation CI run **`46585502115`**.
No production code, ORM model, schema, migration or CI configuration was changed; no Git
command was run. It reopens no finding and does not revise any §18 disposition.

### 19.1 CI failure observed

Run `46585502115`, step "PostgreSQL suites — roles, ACLs, chain, application" (CI-16,
CI-17), Python 3.12: **5 failed, 366 passed, 12536 deselected, 1 warning, exit 1**. Two
failure categories were established from the CI log and reproduced locally (§19.3):

**Category A — obsolete current-head expectations (4 tests).**

| Test | Assertion |
|---|---|
| `test_admin_enrollment_postgres.py::test_the_migrations_end_at_the_head_and_the_table_and_its_partial_index_are_what_the_models_say` | `version_num == "0014_user_measure_overrides"` |
| `test_admin_enrollment_postgres.py::test_the_invitation_revision_downgrades_and_upgrades_again` | the same, after re-upgrade |
| `test_invite_login_postgres.py::test_the_migrations_end_at_0006_and_the_column_key_and_index_are_what_the_models_say` | module `HEAD = "0014_…"` |
| `test_invite_login_postgres.py::test_the_revision_downgrades_deleting_bound_logins_and_upgrades_again` | the same `HEAD`, after re-upgrade |

The actual revision is `0015_recipe_context_binding`; the tests still pinned the previous
head.

**Category B — current ORM against the historical 0010 schema (1 test).**
`test_telegram_active_conversations_postgres.py::test_a_populated_0010_database_upgrades_downgrades_and_upgrades_again`
seeded a populated `0010_structured_recipe_favorites` database with `new_turn_request(db, …)`.
The current ORM `INSERT` names the three nullable recipe-context columns that migration 0015
adds, so PostgreSQL correctly reported
`UndefinedColumn: column "recipe_message_id" of relation "turn_requests" does not exist`
at the seed. The test is intentionally operating at revision 0010.

**Obscured Category A inside Category B.** The same module also held a module-level
`HEAD = "0014_user_measure_overrides"` compared after `migrate(HEAD_REVISION)` (lines 161 and
186). It was not reachable in CI because the seed failed first; left uncorrected it would
have failed once the Category B seed was fixed.

### 19.2 Corrections (test-only)

| Path | Correction |
|---|---|
| `tests/test_admin_enrollment_postgres.py` | The two head assertions now compare with the shared `HEAD_REVISION` (imported already). |
| `tests/test_invite_login_postgres.py` | `HEAD = HEAD_REVISION` instead of the literal `0014`. |
| `tests/test_telegram_active_conversations_postgres.py` | `HEAD = HEAD_REVISION` (the obscured Category A); the populated-0010 seed replaced with the existing historical SQL convention `raw_insert(db, "turn_requests", **turn_row(conversation, message.id, idempotency_key="w-1"))`, which names only columns present at 0010. |

All intentional historical targets are preserved: the downgrades to `0004_email_identity_case`
and `0005_identity_invitations`, `PREVIOUS = "0010_structured_recipe_favorites"`,
`MEASURES = "0014_user_measure_overrides"`, and the other revision constants. No global
`0014→0015` replacement was made. No test was weakened, skipped or xfailed; the populated
historical database, its rows/relationships, and the upgrade/downgrade/re-upgrade coverage are
unchanged.

**Related revision-compatibility check (Python test files).** Other `0014` occurrences were
inspected and left unchanged because none is a current-head expectation: `MEASURES` in
`test_persistence_migrations.py` (historical target; `HEAD=0015`), the full chain and
`HEAD == HEAD_REVISION` guard in `test_persistence_migrations_postgres.py`, the dump/manifest
fixtures in `test_deploy_postgres_restore_*.py` and `test_pg_backup*.py`, and the canned
`_FakeExecutor` record in `test_pg_credentials_oneshot.py`. `tests/fixtures/pg_object_contract.json`
(not a Python test file, outside the authorized search surface) also pins `0014`; it is
observed only, not modified, and was not among the CI failures.

### 19.3 RED/GREEN evidence (PostgreSQL 16.15, isolated)

The pre-fix expectations were temporarily restored to reproduce RED, then the corrections
re-applied. The test URL was set per process only.

| Step | Command | Result |
|---|---|---|
| Safety preflight | `python -m tests.postgres_preflight` | `server_version_num=160015 host=127.0.0.1 port=55432`; **PASS**, exit 0 |
| RED (5 nodes) | the five node ids, `-q --tb=line` | **5 failed**, exit 1 — the four `assert '0015_recipe_context_binding' == '0014_user_measure_overrides'` at the lines above, and `psycopg.errors.UndefinedColumn: column "recipe_message_id" of relation "turn_requests" does not exist` |
| GREEN (3 modules) | the three affected modules, `-q -ra` | **47 passed**, exit 0 |
| GREEN (complete PG suite) | `python -m pytest -q -ra -m postgres` | **371 passed, 12539 deselected, 1 warning, exit 0** (543.64 s) |

The complete PostgreSQL-marked suite was executed because the earlier PG-01 run did not
cover it. The generic full offline suite was not rerun locally (as instructed).

### 19.4 Environment, safety and cleanup

The established isolated cluster was re-confirmed: container `house-helper-test-postgres`,
Compose project/service `house-helper-test-postgres`/`postgres`, running/healthy, digest-pinned
`postgres@sha256:721873c3…`, dedicated local volume `house-helper-test-postgres-data`, exactly
`127.0.0.1:55432->5432/tcp`; no ambient libpq routing variables. The preflight passed. After
the run: scratch databases `none`, per-run roles `none` (only the pre-existing `hh_test`
bootstrap login remains), connections to scratch databases `0`; the container was running
before and is left running; no volume was deleted and no container, role or pre-existing
database was created or destroyed.

### 19.5 Files modified

| Path | Change |
|---|---|
| `tests/test_admin_enrollment_postgres.py` | Two head assertions use `HEAD_REVISION`. |
| `tests/test_invite_login_postgres.py` | `HEAD = HEAD_REVISION`. |
| `tests/test_telegram_active_conversations_postgres.py` | `HEAD = HEAD_REVISION`; historical-0010 turn-request seed via `raw_insert`/`turn_row`; imports extended. |
| `docs/product/PP-01-A2-1_Implementation_Record.md` | Header pointer and this section. |
| `docs/STATUS.md` | CI-FIX-01 entry. |

No production source, ORM model, schema, migration, CI workflow, deployment asset or
configuration was modified.

### 19.6 Status

**CI-FIX-01 COMPLETE — READY FOR OWNER-CONTROLLED COMMIT.**

**EXECUTION COMPLIANCE: PASS.**

CI is **not** declared PASS: CI-FIX-01 is committed locally as `640e499` and is not pushed,
and a new Owner-controlled CI run is required to confirm the corrected tree. Production
remains `9c03b75f9815`, PostgreSQL 16.15, schema `0014_user_measure_overrides`; migration
0015 is committed as `c4f0c01` (§20) and is applied nowhere. All §18.5 release gates remain
open and unchanged.

## 20. PP-01-A2-1-OC-02 — object-contract regeneration and verification (2026-12-01)

Bounded generated-artifact and test correction. No production source, ORM model, schema,
migration or generator change; no Git, CI, production PostgreSQL, provider, VPS, remote or
credential access. The existing generator was used unchanged against its own disposable
container. Production release and feature activation remain unauthorized.

### 20.1 OC-01 finding and disposition

OC-01 found that the checked-in object contract was still at `0014_user_measure_overrides`
while the repository migration head is `0015_recipe_context_binding`. Backup, offsite
publication, restore and rehearsal require an archive manifest's `alembic_revision` to
equal the selected object contract **exactly**, so a revision-0015 recovery point would be
refused by archive verification and every downstream path while the fixture remained at
0014. This is a closure-artifact defect, not a defect in the accepted A2-1 functional
architecture. The existing generator
(`deploy/postgres/maintenance.py::migration_chain_object_contract`,
`write-object-contract-fixture`) is sufficient. The revision-bound compatibility model is
preserved: one current checked-in default contract, historical contracts available in
their matching historical checkouts, explicit contract-path overrides unchanged, and no
new registry or automatic cross-revision selection.

**OC-01 technical assessment: ACCEPT.**

**OC-01 execution compliance: FAIL** — a directory-scoped search was performed. The
technical assessment and the execution-compliance outcome are distinct and both are
preserved here.

### 20.2 Generation preflight and image provenance

- Docker server 29.9.3 available.
- Client image: the Compose-pinned
  `postgres@sha256:721873c34ceb9f8d8fc265984940dc982404c105f19ad51be9fdc5970a6080ea`
  (present; digest verified).
- The generator starts its own disposable `--network none` PostgreSQL container with a
  tmpfs `PGDATA`, applies `db/roles.sql`, creates a fresh `template0` database owned by
  `hh_owner`, and runs the image's real Alembic chain to head. No existing cluster, test
  harness database, production credential or named volume is used.
- Application image: built locally from this checkout with the unique, previously absent
  tag `house-helper:oc02-20261201-a1` (`VCS_REF=oc02-image`); image ID
  `sha256:fc9ffd41de00bfce95714709be6d895b9009fb78d3b4eab1ed5ae5ffba03e7f1`. Verified
  inside the image: `0015_recipe_context_binding.py` present (9,791 bytes) and
  `alembic heads` = `0015_recipe_context_binding (head)`. The default
  `house-helper:local` tag was not used.

### 20.3 Generation command and artifact digest

```sh
python deploy/postgres/maintenance.py write-object-contract-fixture \
  --output tests/fixtures/pg_object_contract.json \
  --app-image house-helper:oc02-20261201-a1
```

Tool output: `ok [fixture]: tests\fixtures\pg_object_contract.json; revision
0015_recipe_context_binding; sha256:85a9c1ad4af161ec...` (the tool's canonical
object-contract digest, truncated by the tool). The checked-in file: 79,081 bytes,
file SHA-256 `cd9bec25dfec6190adee22e0ca752c24e21e191e87f6282477a8019592d64975`. The prior
file was 77,361 bytes, SHA-256
`f81c1c4a3ffa968bc2fd218d5f3c5e32b2e4c54d41ac71dc9b6916d902731bdc`.

### 20.4 Semantic delta

The only semantic differences are the revision and the 0015 additive objects:

- `revision`: `0014_user_measure_overrides` → `0015_recipe_context_binding`.
- Columns added (4):
  - `conversations.context_reset_boundary` — `bigint`, NOT NULL, default `0`;
  - `turn_requests.recipe_message_id` — `bigint`, nullable;
  - `turn_requests.recipe_position` — `integer`, nullable;
  - `turn_requests.recipe_reset_boundary` — `bigint`, nullable.
- CHECK constraints added (5):
  - `conversations.ck_conversations_context_reset_boundary_non_negative`
    `CHECK((context_reset_boundary>=0))`;
  - `turn_requests.ck_turn_requests_recipe_binding_paired`
    `CHECK((((recipe_message_id IS NULL)AND(recipe_position IS NULL)AND(recipe_reset_boundary IS NULL))OR((recipe_message_id IS NOT NULL)AND(recipe_position IS NOT NULL)AND(recipe_reset_boundary IS NOT NULL))))`;
  - `turn_requests.ck_turn_requests_recipe_message_id_range`
    `CHECK(((recipe_message_id IS NULL)OR((recipe_message_id>=1)AND(recipe_message_id<='9007199254740991'::bigint))))`;
  - `turn_requests.ck_turn_requests_recipe_position_range`
    `CHECK(((recipe_position IS NULL)OR((recipe_position>=0)AND(recipe_position<=4))))`;
  - `turn_requests.ck_turn_requests_recipe_reset_boundary_range`
    `CHECK(((recipe_reset_boundary IS NULL)OR((recipe_reset_boundary>=0)AND(recipe_reset_boundary<='9007199254740991'::bigint))))`.

No object was removed or altered outside these additions: columns 165 → 169, constraints
170 → 175, indexes 68 → 68, relations 90 → 90, sequence 1 → 1, and `format` unchanged
(`house-helper-pg-object-contract/1`).

### 20.5 Deterministic regeneration

A second generation into a task-owned temporary path with the same verified image produced
a byte-identical file: SHA-256 `cd9bec25…` both times. The temporary artifact was removed.

### 20.6 Test correction and evidence

- `tests/test_pg_backup.py`: the current-head guard
  `test_the_checked_in_object_contract_is_the_image_revision` now asserts
  `fixture["revision"] == HEAD_REVISION` (`tests/revisions.py`, explicit
  `0015_recipe_context_binding`), replacing the stale hard-coded `0014`. The generic
  synthetic manifest default and the intentionally historical parser inputs remain at
  `0014`; they are not the checked-in contract.
- `tests/test_pg_backup_tool.py`: the matching-restored-catalog manifest is explicitly
  aligned with the current fixture using `HEAD_REVISION`, and the evidence revision is
  asserted against `HEAD_REVISION`.
- `tests/test_pg_backup_remediation.py`: `_valid_manifest()` is aligned with
  `HEAD_REVISION` so the archive used by the standalone-rehearse dispatch matches the
  checked-in 0015 contract. The synthetic backup-facts input remains `0014`; it is a
  backup-path fixture, not a comparison against the checked-in contract.
- `tests/test_deploy_postgres_restore_rehearsal.py` was deliberately **not** modified. Its
  synthetic fixture and fake smoke revision are self-consistent at `0014` and are not the
  checked-in contract; it consumes the shared helper only as a generic synthetic manifest.

RED against the preserved original 0014 fixture (the corrected guard's assertion,
evaluated directly): `AssertionError: stale 0014 contract rejected: expected
0015_recipe_context_binding, got 0014_user_measure_overrides`, exit 1. GREEN with the
regenerated fixture: the targeted run

```sh
.venv/Scripts/python.exe -m pytest -q -ra \
  tests/test_pg_backup.py tests/test_pg_backup_tool.py \
  tests/test_pg_backup_remediation.py \
  tests/test_deploy_postgres_restore_rehearsal.py \
  tests/test_deploy_postgres_rehearsal_cleanup.py \
  tests/test_deploy_wp2e_r3.py tests/test_deploy_wp2e_r4.py
```

gave **328 passed, 1 skipped, 0 failed, exit 0**. The one skip is
`tests/test_deploy_wp2e_r3.py:265` ("POSIX file locks and file modes", Windows host), the
pre-existing environment skip. Revision-mismatch refusals, archive integrity, table-data
selection and restore-safety assertions were not weakened; no test was skipped or xfailed
by this correction.

### 20.7 Files modified

| Path | Change |
|---|---|
| `tests/fixtures/pg_object_contract.json` | Generator output only; revision 0015, four columns, five CHECKs. No hand edit. |
| `deploy/postgres/backup_restore.md` | Current revision 0015, matching-image generation requirement, revision-bound compatibility. |
| `tests/test_pg_backup.py` | Current-head guard uses `HEAD_REVISION`. |
| `tests/test_pg_backup_tool.py` | Current-fixture manifest/evidence aligned to `HEAD_REVISION`. |
| `tests/test_pg_backup_remediation.py` | Shared current-fixture manifest aligned to `HEAD_REVISION`. |
| `docs/product/PP-01-A2-1_Implementation_Record.md` | This section and stale working-tree statements. |
| `docs/STATUS.md` | OC-02 entry and stale working-tree statements. |

No production source, ORM model, schema, migration, generator, CI workflow, Compose,
Dockerfile, dependency or ACL artifact was modified.

### 20.8 Temporary-resource cleanup

The generator removed its own disposable fixture container; no `house-helper-fixture-*`
container remained. The task-owned temporary directory (original snapshot and second
generation) was removed. The task-specific image `house-helper:oc02-20261201-a1` was
untagged and deleted after generation and verification; it is confirmed absent. No
pre-existing image, container, database, role or volume was modified or removed, and no
broad cleanup command was used.

### 20.9 Historical compatibility and migration-completion checklist

Historical compatibility remains revision-bound: the checked-in default contract is the
current revision; a historical recovery point is handled from the matching historical
checkout with a compatible application image; an explicit contract path is still honored;
there is no cross-revision registry or automatic selection.

Future migration completion (recorded as a checklist, not performed here):

1. Update the explicit test head revision (`tests/revisions.py`).
2. Review stale schema-head expectations.
3. Review historical-schema seed fixtures.
4. Regenerate the PostgreSQL object contract from the matching application image.
5. Verify the generated semantic delta.
6. Run the complete PostgreSQL-marked suite.
7. Run final CI.
8. Complete the separately authorized operational migration and recovery rehearsals before
   release.

### 20.10 Remaining gates and status

Outstanding, Owner-controlled: commit, push and CI for the OC-02 corrections. The
production migration to 0015, the operational restore/recovery rehearsals, deployment and
feature activation remain separately authorized and **not performed**. No recovery
rehearsal is claimed. Production remains `9c03b75f9815`, PostgreSQL 16.15, schema
`0014_user_measure_overrides`.

**OC-02 COMPLETE — READY FOR OWNER-CONTROLLED COMMIT.**

**EXECUTION COMPLIANCE: FAIL** — one directory-scoped content search over `docs/` was used
to locate the stale working-tree statements (the authorized operations are explicit-path
reads and searches within authorized files). The correction itself stayed within the
authorized modification set.
