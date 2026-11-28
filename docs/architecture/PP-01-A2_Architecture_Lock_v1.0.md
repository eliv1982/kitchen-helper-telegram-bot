# House Helper — PP-01-A2 Architecture Lock v1.0
## Adaptive Recipe Reader — Durable Recipe Context

| Field | Value |
|---|---|
| Version | 1.0 |
| Date | 2026-11-28 |
| Package | PP-01-A2 — Adaptive Recipe Reader (increment A2 of PP-01) |
| Product | House Helper / Fedya / Kitchen |
| Status | **FROZEN v1.0 / OWNER ACCEPT — 2026-11-28** |
| Authority | Owner acceptance of A2-LOCK-01 … A2-LOCK-08 on 2026-11-28 |
| Planning baseline | `394c647` on `main`; CI #105 PASS (Owner-confirmed) |
| Production at acceptance | `9c03b75f9815fd5f071a2134c8f3b7fc8330b9ca`; PostgreSQL 16.15; schema `0014_user_measure_overrides` |
| Implementation / migration | **NOT STARTED.** Migration 0015 does not exist. Nothing in this document has been implemented, exercised or released. |
| Independent auditor (future implementation) | Codex (read-only) |

## 1. Document authority and baseline

This document is the self-contained, normative record of the PP-01-A2 Adaptive Recipe
Reader architecture. It consolidates the Owner-accepted architecture lock. Where an
earlier intermediate proposal conflicts with this document, **this document controls**;
the intermediate proposals are not reproduced here as competing specifications.

Nothing in this document authorizes implementation, a migration, a provider call, a
Production change or a release. The A2-1 scope is separately proposed in
[`PP-01-A2-1_Scope_Lock_v1.0.md`](../product/PP-01-A2-1_Scope_Lock_v1.0.md), which
remains a proposal pending Owner acceptance.

### 1.1 Confirmed baseline

These are supplied baseline facts. They were not independently re-verified in the
documentation assignment that produced this lock.

| Item | Value |
|---|---|
| Repository | `eliv1982/kitchen-helper-telegram-bot` |
| Branch | `main` |
| Repository HEAD | `394c647` |
| CI | GitHub Actions #105 PASS |
| Production URL | `https://house.elivcloud.org` |
| Production HEAD | `9c03b75f9815fd5f071a2134c8f3b7fc8330b9ca` |
| PostgreSQL | 16.15 |
| Schema | `0014_user_measure_overrides` |
| HH-REL-01 | RELEASED / PRELIMINARY OWNER ACCEPT |
| HH-OPS-01-WP-5A | CLOSED / OWNER ACCEPT |
| Application rollback window | OPEN |

### 1.2 Evidence classes used in this document

Every statement below belongs to exactly one of these classes:

1. **Accepted normative decision** — binding on implementation. These are the
   identifiers A2-OD-01, A2-AD-01, P-A2-01 … P-A2-12, A2-AC-01 … A2-AC-04 and
   A2-LOCK-01 … A2-LOCK-08.
2. **Previously observed implementation contract** — an existing behaviour of the
   baseline, cited so that A2 composes with it. It may change only where a decision says so.
3. **Implementation-time evidence requirement** — a fact that must be established
   during the affected implementation step before that step can be accepted.
4. **Deferred release or runtime verification** — a gate that is not discharged by any
   document in this package.

### 1.3 What this document does not claim

- Migration 0015 has not been written, rehearsed or applied to any database.
- No compatible rollback artifact has been built, identified or verified.
- No provider context assembly for bound requests exists.
- No measure composition for the Reader exists.
- No Reader interface exists.
- No behavioral evaluation of the Reader has been performed.
- No release, deployment or activation is authorized or implied.

## 2. Design history and acceptance dispositions

| Stage | Content disposition | Execution compliance |
|---|---|---|
| PD-01/02 Production Discovery | ACCEPT | PASS |
| PD-03 Architecture Discovery | ACCEPT | FAIL |
| AD-02 Architecture Proposal | ACCEPT WITH REQUIRED REFINEMENTS | FAIL |
| AD-02-R1 Architecture Addendum | ACCEPT WITH REQUIRED CORRECTIONS | PASS |
| EP-01 Architecture Evidence Preflight | ACCEPT | PASS |

The PD-03 and AD-02 execution failures resulted from prohibited recursive or
directory-scoped discovery. Their content was nonetheless accepted after review. No
repetition or remediation of those assignments is required, and this document does not
re-run any discovery.

On **2026-11-28** the Owner explicitly accepted **A2-LOCK-01 through A2-LOCK-08 in
full, including the Compatible Rollback Baseline, Option A.** That acceptance is the
architecture approval recorded in §15. No implementation, migration execution or release
was authorized by it.

### 2.1 Production discovery snapshot

Observation time `2026-11-28T16:14:27Z`. These figures are a historical structural
snapshot, not evidence that every individual recipe payload is valid.

| Measure | Value |
|---|---|
| `HOUSE_HELPER_STRUCTURED_RECIPES` | effectively ENABLED |
| Structured message recipes | 15 |
| Distinct source messages | 12 |
| Distinct source conversations | 10 |
| Source messages containing multiple structured recipes | 2 |
| Retention-eligible structured recipe rows | 15 |
| Favorites | 14 |
| Structured favorites | 14 |
| Legacy text favorites | 0 |

## 3. Product decisions

These decisions are binding product requirements. They are implemented across the four
increments of §12; this document does not attribute every requirement to A2-1.

### 3.1 A2-OD-01 — Adaptive Recipe Reader

**Mobile.** The recipe is the primary screen content. Fedya is available through a
collapsible conversation panel. Closing the panel preserves the recipe reading position.

**Desktop.** The recipe is the primary content area. Conversation is available through a
collapsible side panel. Simultaneous reading and communication are supported.

### 3.2 A2-AD-01 — Shared Workspace

The Reader is a **mode of the existing chat workspace**. There is one conversation
instance, one controller, one composer and one message history. No parallel conversation
subsystem and no broad frontend refactoring are authorized without demonstrated
necessity.

### 3.3 Binding product decisions P-A2-01 … P-A2-12

| ID | Decision |
|---|---|
| **P-A2-01** | **Durable recipe context.** Reader questions carry an explicit reference to the selected recipe. The binding survives retry and recovery. |
| **P-A2-02** | **Favorites.** Reader entry from favorites is deferred. Existing favorites remain independent, editable copies with unchanged behavior. |
| **P-A2-03** | **Measure presentation.** Reuse the existing household-measure annotations with functional parity where applicable. Stored quantities remain authoritative. |
| **P-A2-04** | **Structured recipes only.** The Reader opens only valid structured recipes. No extraction, reconstruction or regeneration from legacy prose. |
| **P-A2-05** | **Channel scope.** The Reader is Web-only. Existing Telegram behavior and cross-channel compatibility are preserved. |
| **P-A2-06** | **Release governance.** KHD-50 remains applicable. Technical acceptance, behavioral evaluation and release authorization are separate. The HH-REL-01 release exception is not transferable. |
| **P-A2-07** | **Voice.** STT/TTS are deferred to a separate stage. |
| **P-A2-08** | **Explicit reintroduction.** A retained, otherwise accessible recipe predating a context-reset boundary may be explicitly reintroduced into model context with informed user authorization. Opening or reading the Reader is **not** consent. Authorization concerns **one selected recipe and one submitted turn**, not restoration of the previous conversation history. |
| **P-A2-09** | **Existing content access.** Disabling generation of new structured recipes does not revoke access to existing valid structured recipes. Reader availability is controlled independently of the generation flag. |
| **P-A2-10** | **Subsequent context reset.** A new context reset invalidates earlier authorization for a provider invocation that has not started or requires another execution attempt. An already-started invocation follows the existing cancellation and completion semantics. Completed-result replay remains governed by the existing result lifecycle. |
| **P-A2-11** | **Images.** New photo attachments directly within the Reader are deferred. Ordinary chat retains its existing multimodal behavior. Historical images eligible under existing conversation-context rules must not be silently excluded solely because a new question is recipe-bound. |
| **P-A2-12** | **Controlled feature activation.** A2 requires independent controlled availability and a compatible rollback strategy before Recipe Context activation. Disabling A2 must not silently unbind, corrupt or destroy previously accepted requests. |

## 4. Architecture invariants

These invariants restate the accepted locks. They are normative; §5–§10 give the
detailed contracts.

| ID | Invariant |
|---|---|
| A2-I1 | A recipe is identified by `(conversation_id, message_id, position)`; positions are **zero-based, 0–4**. |
| A2-I2 | An accepted binding is durable, immutable and all-or-nothing: the three persisted fields are all NULL or all present. |
| A2-I3 | Consent is established against the reset boundary in force at acceptance, and only for one selected recipe and one submitted turn. |
| A2-I4 | Idempotent request identity composes the text fingerprint with the recipe binding; no other combination is accepted. |
| A2-I5 | Reset filtering remains the default for the whole conversation. Reintroduction is narrow and explicit. |
| A2-I6 | A bound execution revalidates at acceptance, at claim/reclaim and immediately before provider invocation. |
| A2-I7 | A deterministic terminal refusal is terminal and is never automatically executable again; ordinary generation `FAILED` stays retryable. |
| A2-I8 | Recipe content is application data, never instruction; the original user question is preserved verbatim. |
| A2-I9 | Measure annotations are computed presentation data; stored quantities remain authoritative. |
| A2-I10 | The Reader is one mode of the one existing chat workspace. |
| A2-I11 | A2 activation and structured-recipe generation are independent controls. |
| A2-I12 | No failure path may silently reclassify, unbind or truncate an accepted bound request. |

## 5. A2-AC-01 — Recipe Identity & Read

### 5.1 Identity

Recipe identity is:

```
(conversation_id, message_id, position)
```

`position` is zero-based in the range **0–4**. A source message may contain more than one
structured recipe; each is a distinct identity. The identity refers to a stored structured
recipe; it is never a display index into a rendered answer and is never inferred from text.

### 5.2 Authoritative read and source resolution

For any bound operation the server resolves the recipe authoritatively. It enforces:

- ownership;
- association with the requesting conversation;
- structural validation of the stored structured recipe;
- retention eligibility.

A source that is malformed, invalid, foreign, expired, deleted or otherwise unavailable
**must not** become an alternative recipe. There is no fallback extraction, no
reconstruction from prose, no substitution of a neighbouring recipe and no regeneration.

### 5.3 Recipe-read endpoint extension

The existing ownership-scoped recipe-read endpoint is extended with an **opt-in measure
composition**. Ordinary shopping-list consumers retain their existing contract unchanged.
The response separates stored recipe fields from computed annotations. The extension is
delivered in A2-2, not in A2-1.

### 5.4 Data versus presentation

One authoritative structured recipe source feeds both the Reader presentation and the
provider serialization. The UI presentation and the provider serialization need not share
an identical textual format; they must share the same source content.

## 6. A2-AC-02 — Recipe Context & Turn Lifecycle

### 6.1 Durable persistence — A2-LOCK-01

`turn_requests` is extended through **additive migration 0015** with three nullable fields:

| Field | Conceptual ORM type | Domain |
|---|---|---|
| `recipe_message_id` | Existing `_BIGINT_ID` | 1 through 9007199254740991 |
| `recipe_position` | Integer | 0 through 4 |
| `recipe_reset_boundary` | Existing `_BIGINT_ID` | 0 through 9007199254740991 |

Requirements:

- All three fields are NULL or all three are present.
- Database `CHECK` constraints enforce pairing and valid ranges.
- The accepted binding and reset-authorization boundary are **immutable**.
- Existing rows remain valid with NULL / NULL / NULL.
- No separate context or consent table.
- No duplicated persistent recipe content.
- No foreign key that interferes with retention.
- No new index without a demonstrated requirement.
- PostgreSQL and supported SQLite behavior are preserved.
- SQLite inconvenience is not authorization to drop an integrity constraint.

The reset boundary is the boundary in force at acceptance. **Zero represents no
applicable reset boundary.**

No separate consent boolean is required if the acceptance contract reliably establishes
consent against the current boundary before persisting the request.

### 6.2 Request identity and recovery — A2-LOCK-03

`request_fingerprint = sha256(text)` is preserved. The recipe binding is an **additional
identity component within the existing idempotency mechanism**. Normative matrix:

| Stored binding | Presented binding | Outcome |
|---|---|---|
| None | None | Ordinary retry/replay |
| A | A | Original bound request |
| A | Absent | Original bound request using the stored reference |
| A | B | Idempotency conflict |
| None | A | Idempotency conflict |

All outcomes remain subject to the existing fingerprint, authorization, retention and
lifecycle checks.

An **A2-specific idempotency-key prefix** is reserved for bound requests. The exact
prefix spelling is delegated to implementation after checking the existing validator. The
prefix conveys bound intent only; it is neither a recipe identifier nor an authorization
token.

Required behavior:

- A new marked key with a valid recipe reference may be accepted after checks.
- A new marked key without a recipe reference is refused.
- An existing accepted marked key without a recipe reference is recovered using the
  stored reference.
- An existing marked key with a conflicting reference is a conflict.
- A new bound request must not be accepted under an ordinary key that cannot preserve its
  bound intent during recovery.
- Ordinary keys and existing requests retain their established behavior.
- A damaged or incomplete client-only pending request must **never** silently become an
  ordinary unbound submission.

### 6.3 Reset-boundary authorization — A2-LOCK-04

The existing reset boundary is the greatest unexpired `system_note` message id, or zero
when absent. Existing context filtering excludes messages at or before that boundary.

For a new bound request:

- Resolve the authoritative recipe on the server (§5.2).
- If the recipe predates the applicable reset boundary, require explicit informed
  authorization.
- Authorization must identify the selected recipe and the current reset boundary.
- Reject stale confirmation **before** accepting the request.
- Persist the accepted binding and applicable boundary atomically with the turn.
- Reintroduce only the selected recipe.
- Preserve ordinary reset filtering for the remainder of the conversation.

Reading or opening a recipe is not consent (P-A2-08). Authorization covers one selected
recipe and one submitted turn; it does not restore the preceding conversation history.

### 6.4 Execution-time revalidation

For every new execution attempt:

1. Validate at acceptance.
2. Revalidate at claim/reclaim.
3. Revalidate immediately before provider invocation.

If the recipe is unavailable or the accepted authorization has been invalidated, refuse
execution. A new reset invalidates an accepted request for a provider invocation that has
not started or that requires another attempt; subsequent user-authorized execution
requires a **new request and a fresh idempotency key**.

No database transaction is held across a provider call. The residual concurrency window
between the final authorization check and the external invocation is acknowledged; it is
not closed by A2. Once an invocation has started, the existing cancellation and completion
contract applies.

Completed-result replay requires no new provider invocation and is governed by the
existing result retention.

### 6.5 Terminal refusal — A2-LOCK-02

Existing `TurnStatus.CANCELLED` is reused for accepted bound requests that can no longer
be executed due to:

- deterministic unavailability;
- invalidated authorization;
- confirmed context-limit refusal (§6.6).

Existing generation `FAILED` remains retryable according to its established contract. The
existing CAS and `attempt_count` fencing mechanisms are used.

Requirements:

- Before acceptance: reject without creating a turn or a user message.
- After acceptance: preserve the user message, the original binding and the terminal
  refusal reason.
- Release the claim transactionally.
- Do not leave a permanently busy turn.
- Do not permit a late or stale claimant to overwrite a terminal result.
- Do not make a deterministic terminal refusal automatically executable again.

The existing ordinary-chat lifecycle is preserved.

### 6.6 Provider context assembly — A2-LOCK-05

The model receives the complete authoritative content of the selected recipe as
**explicitly framed application data**, together with the original user question and the
applicable ordinary conversation context.

Requirements:

- Preserve the original user message verbatim.
- Do not persist the technical recipe block as an artificial user message or system note.
- Do not mirror the technical recipe block to Telegram.
- Treat recipe content as data, not privileged instructions.
- Protect deterministic framing against instruction-like text and forged delimiters.
- Do not truncate meaningful recipe quantities or steps.
- Do not silently drop the binding.
- Preserve applicable historical images.
- Preserve existing ordinary-chat behavior.
- Reuse the existing history and backend mechanisms.

Established limits from EP-01:

| Limit | Value |
|---|---|
| History messages | 40 |
| Historical images | up to 2 |
| User input | 2,000 characters |
| Structured recipe block | 20,000 characters |
| Ingredients | up to 100 |
| Preparation steps | up to 50 |
| Default output | 1,000 tokens |

These limits do not prove that the entire provider request always fits. No general-purpose
Context Budget Manager and no global history optimization are authorized.

A narrowly scoped classification of **confirmed provider context-limit refusal** for bound
execution is introduced. A deterministic context-limit failure must be distinguished from
a transient provider failure; not every HTTP 400 or generic API error is a context-limit
refusal. The actual model-specific context limits, output reservation and reliable
provider-error classification must be established before behavioral evaluation and release
(an A2-1 evidence gate).

### 6.7 Recovery, feature state and cross-channel behavior

- Safe recovery of an already accepted bound request is preserved while A2 is disabled
  (§10.1).
- Completed-result replay is preserved while A2 is disabled.
- The disabled state does not silently clear an existing binding; accepted bound turns
  remain subject to normal authorization, retention and terminal-refusal rules.
- Telegram remains unchanged at the user-interface level. Technical recipe context and
  consent metadata never become user-visible mirrored messages.

### 6.8 Mandatory evidence gate — reset lifecycle non-revival

Before persistence and reset semantics are implemented, the implementation must establish
whether **expiration or removal of reset notes could restore a previously observed
boundary** and thereby accidentally revive invalidated authorization.

Boundary equality alone must not be assumed sufficient if a newer boundary can appear and
later disappear. The relevant reset lifecycle and ordering guarantees must be verified.

If the approved three-column model cannot safely meet P-A2-10, the affected implementation
**stops** for targeted Owner adjudication before persistence or reset semantics are
altered. Authorization must not be silently weakened.

## 7. A2-AC-03 — Measure Presentation

The existing measure-composition and calculation mechanisms are reused. The existing
`measure_block_v2` arithmetic remains authoritative.

- Reader-specific binding must identify the **immutable source recipe**, rather than
  misuse `favorite_version`.
- The released favorites contract is preserved.
- Measure annotations remain computed presentation data, distinct from stored recipe
  quantities.
- Existing request sequencing, `profileRevision`, relevant parameter comparisons and
  bounded invalidation are reused.
- There is no global profile-versioning subsystem and no real-time cross-device
  synchronization requirement.

Annotations are published only when:

1. the Reader is still active;
2. the recipe identity matches;
3. personal kitchen-measure settings remain applicable;
4. glass clarification matches;
5. the response belongs to the current valid request sequence.

Editing an independent favorite does not itself invalidate the original message recipe.
Glass clarification remains request-scoped and non-persistent. A measure failure must not
make an otherwise valid recipe unreadable.

This contract is delivered in A2-2.

## 8. A2-AC-04 — Adaptive Workspace

The Reader is a mode of the existing chat workspace (A2-AD-01). Preserved requirements:

- One mounted conversation and one composer.
- Mobile: recipe as primary content, collapsible conversation panel.
- Desktop: recipe as primary content, collapsible side panel.
- Independent recipe and conversation scrolling.
- Reading-position preservation during panel interaction.
- The existing text-size preference.
- Accessible focus restoration and navigation.
- Draft and pending-request continuity.
- Stale-response protection.
- Explicit consent confirmation where required.
- Explicit abandonment of a failed recipe binding.

A bound question must not silently become ordinary chat after a read or submission
failure. An explicit user action may create a new unbound request with a fresh idempotency
key.

Opening, closing and rendering the Reader must not create messages, conversations,
favorites, shopping lists or provider calls.

The workspace contract is delivered in A2-3.

## 9. Migration and compatibility

### 9.1 Migration 0015

Additive only. It adds the three nullable columns of §6.1 to `turn_requests` with their
pairing and range `CHECK` constraints. It does not rewrite or delete existing rows.
Existing rows remain valid at NULL / NULL / NULL. It adds no context or consent table, no
duplicated recipe content, no retention-interfering foreign key and no index without a
demonstrated requirement. PostgreSQL and supported SQLite upgrade behavior must both be
verified; an integrity constraint is not dropped for SQLite convenience.

Retention and deletion of the referenced message must not become blocked by the binding:
the stored reference is durable context, but the existing 365-day message and
turn-request retention keeps working.

### 9.2 Startup schema-head contract

The current Production image expects schema **0014** under the existing startup contract.
It must **not** be described as a safe post-activation rollback target. A schema-compatible
image that ignores recipe context is insufficient (§10.2).

### 9.3 Immutability

The accepted binding and reset-authorization boundary are immutable once written. No
routine code path rewrites them; a binding is created with its turn and does not change.
A retry or recovery reads the stored binding rather than re-deriving or replacing it.

## 10. Controlled activation and rollback

### 10.1 Activation — A2-LOCK-07

A separate A2 activation mechanism is introduced. Working configuration name:

```
HOUSE_HELPER_RECIPE_READER
```

Default **OFF**. The existing `HOUSE_HELPER_STRUCTURED_RECIPES` generation semantics are
preserved unchanged; the two controls are independent.

| Capability | A2 ON | A2 OFF |
|---|---|---|
| Reader entry and presentation | Enabled | Disabled |
| New bound request acceptance | Enabled | Disabled |
| Safe recovery of accepted bound requests | Preserved | Preserved |
| Completed-result replay | Preserved | Preserved |
| Ordinary chat | Unchanged | Unchanged |
| Structured recipe generation | Independently controlled | Independently controlled |
| Favorites | Unchanged | Unchanged |

The disabled state does not silently clear an existing binding.

P-A2-09 applies: disabling generation of new structured recipes does not revoke access to
existing valid structured recipes; Reader availability is controlled independently of the
generation flag.

### 10.2 Compatible rollback infrastructure — Option A, normative

**Option A — Compatible Rollback Baseline — is the Owner-accepted rollback option and the
only approved one.** No alternative rollback design is approved, including any candidate
referred to as **Option B**, and including any option that relies on the current
Production image, on a schema-compatible image that ignores recipe context, on a feature
flag alone, or on a destructive drain-and-downgrade route.

A compatible rollback artifact must:

- support schema 0015;
- understand the durable recipe binding and reset authorization;
- preserve safe retry, recovery and replay semantics;
- operate with new A2 acceptance and Reader presentation disabled;
- be independently identified and verified before Recipe Context activation.

The compatible artifact may be based on the completed A2-1 backend baseline if that is
demonstrated to satisfy these requirements. Two separate Production deployments are not
automatically required.

A disposable-copy migration and rollback rehearsal is a **mandatory future release gate**.

### 10.3 Preserved rollback doctrine

- Application rollback and database recovery are separate operations.
- Alembic downgrade is not the routine Production rollback mechanism.
- No destructive drain-and-downgrade route is approved.
- No mandatory SQL trigger and no client version-handshake subsystem are approved.
- Disabling the feature flag alone is not proof of application rollback compatibility.

## 11. Verification strategy

Verification is proportionate to risk and is conducted offline and deterministically.
Provider behavior in tests is mocked or offline. Live model evaluation is not part of
A2-1.

| Area | Required verification (per increment, as applicable) |
|---|---|
| Persistence and migration | Existing rows preserved; all-NULL versus all-present; partial binding rejected; identifier range enforced; position 0–4 enforced; binding immutability; PostgreSQL and supported SQLite upgrade; retention and deletion not blocked. |
| Recipe identity and authorization | Multiple recipes in one source message; recipes outside the normal history window; foreign user or conversation; missing, expired, deleted or invalid source; safe-integer boundaries; no substitution of another recipe. |
| Idempotency and recovery | Every row of the §6.2 matrix; existing unbound fingerprints unchanged; new marked request without reference refused; existing accepted marked request without reference recovered; ambiguous acceptance and duplicates; pending/retry preserve the original binding; feature-disabled recovery. |
| Context reset | Pre-reset read requires no consent; pre-reset bound question requires explicit consent; stale confirmation refused without consuming the key; consent does not restore other pre-reset messages; retry with unchanged boundary; new reset before first invocation; new reset before retry; reset expiry/removal non-revival; completed-result replay; ordinary chat keeps its reset filtering. |
| Lifecycle and provider execution | Pre-acceptance rejection writes no turn or message; post-acceptance deterministic refusal is terminal; claim released without invocation; source unavailability between claim and invocation; stale claimant cannot write completion; original question verbatim; full recipe included as application data; instruction-like fields cannot forge framing; historical images governed by existing rules; confirmed context-limit error distinguished from transient failure; no automatic unbinding or recipe truncation. |
| Compatibility | Ordinary Web submissions unchanged; Telegram submissions unchanged; no technical recipe or consent block in a Telegram mirror; A2 disabled by default; generation and A2 activation independent. |

Regression-first practice applies: for a change that corrects or protects existing
behavior, the failing contract is demonstrated before implementation where practical; for
new capabilities, explicit acceptance tests establish the new contract.

## 12. Implementation decomposition

| Increment | Scope |
|---|---|
| **A2-1** | Durable Recipe Context — persistence, submission contract, server-side resolution and authorization, reset-boundary binding, bound idempotency and recovery, terminal refusal, provider-context assembly, narrow context-limit classification, separate activation flag. Backend and persistence only. |
| **A2-2** | Recipe Read & Measures — the opt-in measure composition of the recipe-read endpoint and its presentation contract. |
| **A2-3** | Adaptive Workspace — Reader mode, collapsible panels, reading-position preservation, consent confirmation and abandonment UX, frontend pending-record adaptation. |
| **A2-4** | Integrated Acceptance — end-to-end integration, behavioral evaluation readiness and release evidence. |

**A2-1 requires independent technical audit.** Review scope for later increments is
determined proportionately from their actual risk and changes. No artificial micro-stages
are created.

## 13. Implementation, behavioral and release gates

### 13.1 Governance

- **KHD-50 remains applicable.** Technical acceptance, behavioral evaluation and release
  authorization are separate gates (P-A2-06).
- The **HH-REL-01 release exception is not transferable** to any A2 increment or release.
- A2-4 behavioral evaluation does not automatically satisfy every KHD-50 requirement.
- Technical acceptance of any increment does not authorize Production deployment.

### 13.2 Implementation-time evidence gates

These must be resolved before the affected implementation step is accepted:

1. **Reset lifecycle** — §6.8: expiration or removal of reset notes must not revive
   invalidated authorization; ordering guarantees must be verified or escalated.
2. **Idempotency** — the existing key validator must be confirmed and the bound prefix
   reserved without altering ordinary key behavior; server-accepted turns and new marked
   requests must treat a missing reference differently.
3. **Migration** — exact ORM type compatibility and the supported PostgreSQL/SQLite
   `CHECK`-constraint path must be verified; the integrity constraint is not removed to
   simplify migration.
4. **Claim lifecycle** — CAS fencing, transactional terminal refusal, lease ownership and
   prevention of late writes must be verified.
5. **Provider errors** — the actual backend error information available for reliable
   context-limit classification must be established; unknown provider failures are never
   classified as proven deterministic overflow.
6. **Activation and rollback** — the startup schema-head contract must be confirmed and
   the compatible A2-1 rollback candidate identified, with its later rehearsal recorded.

### 13.3 A2-1 acceptance

A2-1 reaches internal implementation readiness when its frozen contracts are implemented,
its evidence checks are resolved, targeted and regression tests pass, existing behavior is
compatible, no unauthorized scope expansion occurred, and the implementation record names
files, tests, limitations and unresolved release obligations.

Final A2-1 acceptance additionally requires an independent Codex technical audit,
resolution or explicit Owner disposition of material findings, Owner-controlled Git
staging, commit and push, and Owner-confirmed CI PASS.

### 13.4 Release gates

Separately and additionally required before any A2 release:

- actual model-specific context limits, output reservation and reliable provider-error
  classification;
- separate model-specific behavioral evaluation under KHD-50 governance;
- a disposable-copy migration rehearsal;
- compatible rollback artifact identification and verification, plus a rollback
  rehearsal;
- separate Owner release authorization under KHD-29;
- the existing Production rollback window and backup/restore discipline.

## 14. Explicit exclusions and deferred work

Excluded from the A2 architecture as frozen here:

- Reader entry from favorites (P-A2-02) and favorites behavior change.
- Voice STT/TTS (P-A2-07).
- New photo attachments directly within the Reader (P-A2-11).
- Recipe editing, automatic substitution, cooking timers and interactive cooking mode.
- Reconstruction or regeneration of recipes from legacy prose (P-A2-04).
- A general-purpose Context Budget Manager or global history optimization.
- Any parallel conversation subsystem or broad frontend refactor (A2-AD-01).
- HH-BRAND-01-FIX-02 implementation and the paused RP-01 / AG-03 research stream.
- Deferred HH-OPS-01 obligations (recovery-key protection, plaintext retirement,
  healthcheck correction, mount relocation), which remain untouched.
- Production deployment, live behavioral evaluation and database downgrade as an
  operational rollback.

Deferred beyond A2: PP-01-A3, A4 and A5; semantic/original title restoration; any
cross-device real-time synchronization of measure annotations.

## 15. Owner acceptance record

On **2026-11-28**, the Owner explicitly accepted **A2-LOCK-01 through A2-LOCK-08 in
full, including the Compatible Rollback Baseline, Option A.**

**PP-01-A2 Architecture Lock: OWNER ACCEPT.**

**Document status: FROZEN v1.0 — 2026-11-28.**

No implementation, migration execution or release has been authorized by this acceptance.
The A2-1 Scope Lock proposal in
[`PP-01-A2-1_Scope_Lock_v1.0.md`](../product/PP-01-A2-1_Scope_Lock_v1.0.md) is a separate
document awaiting its own Owner acceptance.
