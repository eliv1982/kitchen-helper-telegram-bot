# House Helper — PP-01-A2-1 Durable Recipe Context
## Scope Lock v1.1

| Field | Value |
|---|---|
| Version | 1.1 |
| Date | 2026-11-30 |
| Package | PP-01-A2-1 — Durable Recipe Context (increment 1 of 4 in PP-01-A2) |
| Authoritative architecture | [`PP-01-A2_Architecture_Lock_v1.1.md`](../architecture/PP-01-A2_Architecture_Lock_v1.1.md) — **FROZEN v1.1 / OWNER ACCEPT** (A2-LOCK-09 amendment) |
| Planning baseline | `4a43fed` on `main`; Production `9c03b75f9815`, PostgreSQL 16.15, schema `0014_user_measure_overrides` |
| Status | **SCOPE LOCK v1.1 — OWNER ACCEPTED 2026-11-30 to the extent of the A2-LOCK-09 amendment**; the v1.0 substantive scope is otherwise unchanged |
| Implementation / release | A2-1 implemented in the working tree (uncommitted); PostgreSQL execution, independent re-audit, Git and CI remain open |

## 0. Relationship to v1.0

This is the consolidated A2-1 Scope Lock. It preserves the Owner-accepted v1.0 scope
(2026-11-29, substantive scope unchanged) and incorporates **only** the Owner-accepted
A2-LOCK-09 amendment of 2026-11-30 (durable context reset boundary). It adds no other
normative scope. Where this document differs from
[`PP-01-A2-1_Scope_Lock_v1.0.md`](PP-01-A2-1_Scope_Lock_v1.0.md), only the reset-boundary
representation, the persistence contract and the directly affected verification differ; the
difference is the amendment. v1.0 is preserved as a historical version.

Final A2-1 acceptance still requires an independent Codex technical audit, resolution or
explicit Owner disposition of material findings, Owner-controlled Git staging/commit/push,
and Owner-confirmed CI PASS (§8). PostgreSQL execution and evidence remain required
(A2-06). This document authorizes no Git operation, migration against a real database,
provider call, Production access, deployment or release.

## 1. Objective and boundaries

Implement the durable server-side recipe-context capability required by the Adaptive
Recipe Reader, preserving ordinary-chat and Telegram behavior. A2-1 is a backend and
persistence increment; the Reader UI, measure presentation and end-to-end integration are
A2-2, A2-3 and A2-4.

Authorized implementation work (unchanged from v1.0 §3 except where the amendment adds the
conversation boundary):

1. Additive migration 0015 and ORM integration, **amended** to add the durable
   `conversations.context_reset_boundary` beside the three `turn_requests` fields (§3.2).
2. Database-enforced integrity, an immutable accepted binding, and a monotonic durable
   boundary advanced only by the supported reset operation.
3. Backward-compatible Web message-submission contract.
4. Server-side recipe reference resolution and authorization against the durable boundary.
5. Explicit pre-reset reintroduction authorization.
6. Reset persistence and invalidation, **non-revivable** across note expiry or purge.
7. Bound idempotency-key reservation.
8. Stored-reference retry and recovery.
9. Refusal of new marked requests with missing references.
10. Deterministic terminal refusal using `CANCELLED`.
11. Claim fencing and pre-provider authorization.
12. Authoritative provider-context assembly.
13. Narrow context-limit error classification.
14. Separate A2 activation flag, default OFF.
15. Compatibility with ordinary Web and Telegram submission.
16. Automated deterministic verification of these contracts.

The illustrative Web request field remains `recipe` (`{"message_id": 42, "position": 0}`;
position zero-based 0–4). Consent transport stays within the per-turn, per-recipe,
reset-boundary semantics.

## 2. Persistence contract (amended by A2-LOCK-09)

### 2.1 Conversation durable boundary

`conversations.context_reset_boundary`: NOT NULL, default 0, non-negative, a message id of
the existing identifier type. Zero = no known reset; monotonic; advanced only by the
supported atomic reset operation; never lowered by note expiry or purge; removed with the
conversation; a plain value with no foreign key and no new index. It is not duplicated
content and introduces no reset history, consent or event table.

### 2.2 TurnRequest binding (unchanged)

Migration 0015 adds exactly three nullable fields to `turn_requests`:

| Field | Conceptual ORM type | Domain |
|---|---|---|
| `recipe_message_id` | Existing `_BIGINT_ID` | 1 through 9007199254740991 |
| `recipe_position` | Integer | 0 through 4 (zero-based) |
| `recipe_reset_boundary` | Existing `_BIGINT_ID` | 0 through 9007199254740991 |

All three are NULL or all three are present; database `CHECK` constraints enforce pairing
and ranges; the accepted binding and boundary are immutable. Zero in
`recipe_reset_boundary` means no applicable reset boundary. The stored
`recipe_reset_boundary` is the durable conversation boundary in force at acceptance.

### 2.3 Migration 0015 amendment and backfill

Migration 0015 is amended in place (no 0016). It keeps the R1 SQLite integer-storage
corrections and adds the conversation column with the same type/default/integrity in the
ORM and the DDL. **Backfill rule:** each existing conversation is initialized to the
greatest id among its still-present `system_note` messages (expired-but-not-purged
included), or 0 when it has none. A reset note already deleted cannot be reconstructed;
such a conversation keeps 0 and carries that historical limitation. Isolated downgrade
removes the new column/check and restores the 0014 schema.

## 3. Reset operation and ordering

The one supported internal reset operation runs under the conversation write lock, in one
transaction: read the boundary, create the reset note, refuse a non-advancing cutoff, and
advance the durable boundary to it. The identifier is allocated inside the lock, never
outside it. Reset creation, turn acceptance and the authorization checks all take the
conversation row lock first, so their commit order is the logical order. A lower-level
`system_note` written without this operation is inert: it does not move the boundary, cut
the model context, or authorize anything. The guarantee covers supported application paths,
not arbitrary privileged database mutation.

## 4. Context and authorization

Ordinary model context uses the durable boundary; excluded pre-reset history stays excluded
after the note expires or is purged. Reading history and giving it to the model are
distinct. A pre-reset recipe is reintroduced only under explicit per-recipe, per-turn
consent naming the boundary in force; stale consent is refused before acceptance without
consuming the key. Any supplied consent is validated against the exact recipe and current
boundary even when the selected recipe is post-reset. The claim/reclaim and final
pre-provider checks require the stored authorization boundary to match the durable boundary;
a later reset invalidates, and the note's disappearance does not restore, the earlier
authorization. A new explicitly authorized execution after invalidation needs a new request
and a fresh key. Completed-result replay and already-started invocations keep their existing
semantics. No transaction spans a provider call; the final-check-to-invocation window is an
acknowledged limitation.

## 5. Scope exclusions

A2-1 excludes (unchanged): the Reader page/panel/layout; frontend consent/pending-record UX
(A2-3); Reader measure composition and the recipe-read presentation extension (A2-2);
PP-01-A3–A5; voice and new photos; favorites-based entry; recipe editing/substitution/timers;
legacy prose reconstruction; general context-budget management; HH-BRAND-01-FIX-02
implementation; deferred HH-OPS-01 obligations; Production deployment; live behavioral
evaluation; database downgrade as an operational rollback. It also excludes any new Web or
Telegram reset endpoint, command, button or settings screen.

## 6. Implementation evidence gates

The v1.0 gates are preserved: reset lifecycle (now resolved only by the A2-LOCK-09 durable
boundary, not by an assumption about note lifetimes), idempotency, migration CHECK path,
claim lifecycle, provider-error classification, and activation/rollback. The reset-lifecycle
gate is discharged **in the supported application design** by the durable boundary; its
independent verification and its PostgreSQL evidence remain pending.

## 7. Verification requirements

The v1.0 verification matrix applies, with the reset-boundary additions:

- **Durable boundary:** initial zero; atomic advancement; monotonic multiple resets;
  rollback publishes nothing; note expiry and purge do not lower it; conversation deletion
  removes it; reads/retries do not change it; a lower-level note is inert.
- **Regression-first A2-01:** a reset that expires or is purged unobserved does not revive
  the earlier authorization; the former strict-xfail counterexample is a normal pass.
- **Context/consent:** ordinary model context excludes pre-reset history after note
  expiry/purge; a historical recipe stays readable; explicit consent reintroduces only the
  selected recipe; stale consent after a later reset is refused; an invalidated request
  cannot revive; a new authorized request with a fresh key proceeds; a reset after claim
  before the final check prevents the provider call; completed replay is compatible;
  ordinary Web/Telegram behavior is unchanged.
- **Migration (SQLite, isolated):** empty and populated 0014 upgrade; backfill from
  surviving notes (including an expired one); multiple conversations with distinct reset
  histories and no cross-contamination; a conversation without notes; existing-row
  preservation; binding constraints and identifier integrity; ORM/migration parity;
  isolated downgrade and re-upgrade.
- **PostgreSQL:** the prepared populated-migration tests are extended for the conversation
  boundary, and two-connection concurrency scenarios are prepared. They are **not executed**
  in this increment; PostgreSQL execution is a separate authorization and A2-06 stays open.

## 8. Acceptance criteria (unchanged)

A2-1 reaches internal implementation readiness when the frozen contracts (as amended) are
implemented, the evidence gates are resolved, the targeted and regression tests pass,
existing behavior is compatible, no unauthorized scope expansion occurred, and the
implementation record names files, tests, limitations and unresolved obligations. Final
A2-1 acceptance additionally requires the independent Codex audit, resolution or explicit
Owner disposition of material findings, Owner-controlled Git staging/commit/push, and
Owner-confirmed CI PASS. Technical acceptance does not authorize Production deployment.

## 9. Open implementation-time decisions (unchanged)

The exact bound idempotency-key prefix (implemented as `recipe-`), the exact consent
transport/validation wording, the concrete CHECK syntax for PostgreSQL and SQLite, the
concrete provider-error classification table, and the identity of the compatible rollback
candidate remain delegated within the frozen semantics. If any cannot be satisfied within
them, the affected implementation stops for targeted Owner adjudication rather than
altering the contract.

## 10. Preserved release and deferred obligations

KHD-50 remains applicable; technical acceptance, behavioral evaluation and release
authorization are separate. HH-BRAND-01-FIX-02 remains OPEN / PAUSED. The HH-REL-01
exception is not transferable. Model-specific behavioral evaluation, the disposable-copy
migration and rollback rehearsal, compatible rollback artifact verification, and separate
Owner release authorization under KHD-29 remain future gates. Deferred HH-OPS-01
obligations are untouched.

**Status: SCOPE LOCK v1.1 — OWNER ACCEPTED 2026-11-30 (A2-LOCK-09 amendment only; v1.0
substantive scope otherwise unchanged). A2-1 implementation is recorded in
[`PP-01-A2-1_Implementation_Record.md`](PP-01-A2-1_Implementation_Record.md).**
