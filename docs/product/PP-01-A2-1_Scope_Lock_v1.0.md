# House Helper — PP-01-A2-1 Durable Recipe Context
## Scope Lock v1.0

| Field | Value |
|---|---|
| Version | 1.0 |
| Date | 2026-11-28 |
| Package | PP-01-A2-1 — Durable Recipe Context (increment 1 of 4 in PP-01-A2) |
| Product | House Helper / Fedya / Kitchen |
| Authoritative architecture | [`PP-01-A2_Architecture_Lock_v1.0.md`](../architecture/PP-01-A2_Architecture_Lock_v1.0.md) — **FROZEN v1.0 / OWNER ACCEPT** |
| Planning baseline | `394c647` on `main`; Production `9c03b75f9815`, PostgreSQL 16.15, schema `0014_user_measure_overrides` |
| Status | **SCOPE LOCK v1.0 — OWNER ACCEPTED 2026-11-29 (substantive scope unchanged)** |
| Independent auditor (future) | Codex (read-only) |
| Implementation / release | **A2-1 IMPLEMENTATION AUTHORIZED 2026-11-29 (local, offline only).** Nothing here is committed, released or deployed; see [`PP-01-A2-1_Implementation_Record.md`](PP-01-A2-1_Implementation_Record.md). |

## 0. Owner acceptance record

This document was prepared as a proposal. On **2026-11-29** the Owner explicitly accepted
**PP-01-A2-1 Durable Recipe Context Scope Lock v1.0** without changing its substantive
scope, and authorized local, offline A2-1 implementation and testing. The body below is
preserved as accepted; no scope item was added, removed or reinterpreted. The previous
proposal-status label is historical and is not an unresolved approval requirement.

Final A2-1 acceptance additionally requires the independent Codex audit, Owner-controlled
Git staging, commit and push, and Owner-confirmed CI PASS (§8). This acceptance did not
authorize any migration against a real database, provider call, Production access,
deployment or release.

## 1. Authority and boundaries

The binding architecture is
[`PP-01-A2_Architecture_Lock_v1.0.md`](../architecture/PP-01-A2_Architecture_Lock_v1.0.md)
— FROZEN v1.0 / OWNER ACCEPT. This document selects no new architecture and reopens no
accepted decision; it defines the bounded implementation work of the A2-1 increment, the
excluded work, the implementation-time evidence gates, the verification required and the
acceptance criteria.

Acceptance authorized local A2-1 implementation, tests and documentation only. It
authorized no Git operation (the Owner performs all Git operations), no migration against
any real database, no provider call, no Production access, no deployment and no release.

## 2. Objective

Implement the durable server-side recipe-context capability required by the Adaptive
Recipe Reader, while preserving all established ordinary-chat and Telegram behavior.

**A2-1 is a backend and persistence increment. It is not the delivery of the Reader UI.**
The Reader interface, the measure presentation, and end-to-end integration are A2-2,
A2-3 and A2-4 respectively (Architecture Lock §12).

## 3. Authorized future implementation scope

If this proposal is accepted, A2-1 comprises exactly the following future implementation
work:

1. Additive migration 0015 and ORM integration.
2. Database-enforced integrity and immutable accepted binding.
3. Backward-compatible Web message-submission contract.
4. Server-side recipe reference resolution and authorization.
5. Explicit pre-reset reintroduction authorization.
6. Reset-boundary persistence and invalidation.
7. Bound idempotency-key reservation.
8. Stored-reference retry and recovery.
9. Refusal of new marked requests with missing references.
10. Deterministic terminal refusal using `CANCELLED`.
11. Claim fencing and pre-provider authorization.
12. Authoritative provider-context assembly.
13. Narrow context-limit error classification.
14. Separate A2 activation flag, default OFF.
15. Compatibility with existing ordinary Web and Telegram submission.
16. Automated deterministic verification of these contracts.

### 3.1 Illustrative Web request field

The illustrative Web request field remains `recipe`:

```json
{
  "text": "Можно заменить сливки молоком?",
  "recipe": {
    "message_id": 42,
    "position": 0
  }
}
```

`position` is zero-based, 0–4. The exact consent transport and validation details may be
finalized during implementation **within** the frozen per-turn, per-recipe,
reset-boundary authorization semantics (P-A2-08, P-A2-10, A2-LOCK-04). They must be
documented and tested.

### 3.2 Persistence contract (fixed by the Architecture Lock)

Migration 0015 adds exactly three nullable fields to `turn_requests`:

| Field | Conceptual ORM type | Domain |
|---|---|---|
| `recipe_message_id` | Existing `_BIGINT_ID` | 1 through 9007199254740991 |
| `recipe_position` | Integer | 0 through 4 (zero-based) |
| `recipe_reset_boundary` | Existing `_BIGINT_ID` | 0 through 9007199254740991 |

All three are NULL or all three are present; database `CHECK` constraints enforce the
pairing and the ranges; the accepted binding and boundary are immutable. Zero in
`recipe_reset_boundary` means no applicable reset boundary. The contract is not open for
redesign in this increment.

## 4. Scope exclusions

A2-1 excludes:

- Reader page, panel or layout implementation.
- Frontend pending-record adaptation and consent UX, assigned to A2-3.
- Measure composition for the Reader, assigned to A2-2.
- Existing recipe-read endpoint presentation extensions, assigned to A2-2.
- PP-01-A3, A4 and A5.
- Voice and new photo attachments.
- Favorites-based Reader entry.
- Recipe editing or automatic substitution.
- Cooking timers and interactive cooking mode.
- Legacy prose reconstruction.
- New culinary calculations.
- General-purpose context-budget management.
- HH-BRAND-01-FIX-02 implementation.
- Deferred HH-OPS-01 obligations.
- Production deployment.
- Live behavioral evaluation.
- Database downgrade as an operational rollback.

## 5. Expected implementation surfaces

These are expected affected modules, identified by their known responsibilities. This is
an **expected implementation inventory, not authorization to modify those files during
the current documentation assignment.** The implementation agent must justify any
additional affected component before expanding scope.

- `house_helper/persistence/models.py`
- `house_helper/persistence/turns.py`
- `house_helper/persistence/conversations.py`
- `house_helper/persistence/message_recipes.py`
- `house_helper/web/chat_api.py`
- `house_helper/web/turn_runner.py`
- `house_helper/web/diagnostics.py`
- `house_helper/web/settings.py`
- `house_helper/web/app.py`
- `house_helper/web/ui.py` — only where required for activation metadata
- `house_helper/core/recipes.py`
- `house_helper/core/backend.py`
- `house_helper/core/openai_chat.py`
- One new migration 0015
- Directly relevant existing automated test modules

## 6. Mandatory implementation evidence checks

These are targeted implementation gates, not new discovery stages. Each must be resolved,
or escalated for targeted Owner adjudication, before the affected step is accepted.

### 6.1 Reset lifecycle

Confirm that reset-note expiry or removal cannot resurrect previously invalidated
authorization. Confirm the ordering assumptions necessary for the accepted authorization
semantics. If the guarantees are insufficient, **stop the affected implementation** for
targeted adjudication; do not alter persistence or reset semantics, and do not silently
weaken authorization (Architecture Lock §6.8).

### 6.2 Idempotency

Confirm the existing key validator and reserve the bound prefix without altering ordinary
key behavior. Verify that a missing reference is handled differently for a
server-accepted turn (recover using the stored reference) and for a new marked request
(refuse).

### 6.3 Migration

Verify exact ORM type compatibility and the supported PostgreSQL/SQLite `CHECK`-constraint
path. Do **not** remove the integrity constraint to simplify migration.

### 6.4 Claim lifecycle

Verify correct CAS fencing, transactional terminal refusal, lease ownership and prevention
of late writes.

### 6.5 Provider errors

Establish the actual backend error information available for reliable context-limit
classification. Unknown provider failures must **not** be misclassified as proven
deterministic overflow.

### 6.6 Activation and rollback

Confirm the startup schema-head contract. Identify the compatible A2-1 rollback candidate
and record the necessary later rehearsal. No Production operation is implied.

## 7. Verification requirements

Verification is proportionate, automated and deterministic. Provider behavior is mocked or
offline; live model evaluation is not part of A2-1.

**Regression-first where applicable.** For changes correcting or protecting an existing
behavior, demonstrate the failing contract before implementation where practical. For new
capabilities, use explicit acceptance tests establishing the new contract.

### 7.1 Persistence and migration

- Existing rows preserved.
- All-NULL versus all-present fields.
- Partial binding rejected.
- Identifier range enforced.
- Recipe position 0–4 enforced.
- Binding immutability.
- PostgreSQL and supported SQLite upgrade compatibility.
- Retention and deletion do not become blocked by recipe references.

### 7.2 Recipe identity and authorization

- Multiple recipes within one source message.
- Older recipes outside the normal history window.
- Foreign user or conversation.
- Missing, expired, deleted or invalid source.
- Safe integer domain boundaries.
- No substitution of another recipe.

### 7.3 Idempotency and recovery

- Every accepted identity-matrix row.
- Existing unbound fingerprints unchanged.
- New marked request without reference refused.
- Existing accepted marked request without reference safely recovered.
- Ambiguous acceptance and duplicate submissions.
- Pending/retry requests preserve the original binding.
- Feature-disabled recovery of previously accepted turns.

### 7.4 Context reset

- Reading pre-reset recipes requires no consent.
- New pre-reset bound question requires explicit consent.
- Stale confirmation refused without consuming the key.
- Consent does not restore other pre-reset messages.
- Retry with unchanged boundary.
- New reset before first invocation.
- New reset before retry.
- Reset expiry/removal non-revival.
- Completed-result replay.
- Ordinary chat retains existing reset filtering.

### 7.5 Lifecycle and provider execution

- Pre-acceptance rejection causes no turn or message write.
- Post-acceptance deterministic refusal is terminal.
- Claim released without provider invocation.
- Source unavailability between claim and invocation.
- Stale claimant cannot write completion.
- Original question remains verbatim.
- Full selected recipe is included as application data.
- Instruction-like recipe fields cannot forge structural framing.
- Historical context images remain governed by existing rules.
- Confirmed context-limit error differs from transient failure.
- No automatic unbinding or recipe truncation.

### 7.6 Compatibility

- Ordinary Web submissions unchanged.
- Telegram submissions unchanged.
- Telegram mirror contains no technical recipe or consent block.
- A2 disabled by default.
- Generation and A2 activation remain independent.

## 8. A2-1 acceptance criteria

A2-1 may reach **internal implementation readiness** when:

- all frozen A2-1 contracts are implemented;
- the mandatory implementation evidence checks are resolved;
- the required targeted and regression tests pass;
- existing behavior remains compatible;
- no unauthorized scope expansion occurs;
- the implementation record accurately identifies files, tests, limitations and unresolved
  release obligations.

**Final A2-1 acceptance additionally requires:**

- an independent Codex technical audit;
- resolution or explicit Owner disposition of material findings;
- Owner-controlled Git staging, commit and push;
- Owner-confirmed CI PASS.

Technical acceptance does not authorize Production deployment. KHD-50 governance,
behavioral evaluation, migration and rollback rehearsal, compatible-rollback-artifact
verification and separate Owner release authorization remain separate gates (Architecture
Lock §13).

## 9. Open implementation-time decisions

These are delegated implementation details inside frozen semantics. They are **not**
reopenings of the architecture and must not silently change a decision:

| Item | Delegated within |
|---|---|
| Exact spelling of the bound idempotency-key prefix | A2-LOCK-03, after checking the existing validator |
| Exact consent transport and validation wording | P-A2-08, P-A2-10, A2-LOCK-04 |
| Concrete `CHECK`-constraint syntax for PostgreSQL and SQLite | A2-LOCK-01 |
| Concrete provider error classification table | Architecture Lock §6.6 and §13.2 item 5 |
| Identity of the compatible rollback candidate | A2-LOCK-07, Option A |

If any of these cannot be satisfied within the frozen semantics, the affected
implementation stops for targeted Owner adjudication rather than altering the contract.

## 10. Release and deferred obligations preserved

- KHD-50 remains applicable; technical acceptance, behavioral evaluation and release
  authorization are separate.
- HH-BRAND-01-FIX-02 remains **OPEN / PAUSED**.
- The HH-REL-01 release exception is **not transferable**.
- A model-specific behavioral evaluation and a disposable-copy migration and rollback
  rehearsal are separate future gates.
- The compatible rollback artifact must be independently identified and verified before
  Recipe Context activation.
- A separate Owner release authorization under KHD-29 is required.
- The existing Production rollback window and backup/restore discipline are preserved.
- Deferred HH-OPS-01 obligations remain deferred and are not reopened or modified.

**Status: SCOPE LOCK v1.0 — OWNER ACCEPTED 2026-11-29 (substantive scope unchanged).
A2-1 implementation is recorded in [`PP-01-A2-1_Implementation_Record.md`](PP-01-A2-1_Implementation_Record.md).**
