# House Helper — PP-01-A2 Architecture Lock v1.1
## Adaptive Recipe Reader — Durable Recipe Context

| Field | Value |
|---|---|
| Version | 1.1 |
| Date | 2026-11-30 |
| Package | PP-01-A2 — Adaptive Recipe Reader (increment A2 of PP-01) |
| Product | House Helper / Fedya / Kitchen |
| Status | **FROZEN v1.1 / OWNER ACCEPT — 2026-11-30** (the A2-LOCK-09 amendment only) |
| Supersedes | Only the reset-boundary representation of [`PP-01-A2_Architecture_Lock_v1.0.md`](PP-01-A2_Architecture_Lock_v1.0.md); every other accepted decision there remains binding |
| Authority | A2-LOCK-01 … A2-LOCK-08 OWNER ACCEPT 2026-11-28; **A2-LOCK-09 OWNER ACCEPT 2026-11-30** |
| Planning baseline | `main` @ `4a43fed`; Production `9c03b75f9815`, PostgreSQL 16.15, schema `0014_user_measure_overrides` |
| Implementation / migration | A2-1 implemented in the working tree (uncommitted). Migration 0015 amended in place. Nothing committed, migrated against a real database, deployed or activated. |
| Independent auditor (future) | Codex (read-only) |

## 1. Authority, baseline and evidence classes

This document is the self-contained normative record of the PP-01-A2 architecture as
amended. v1.0 remains the historical record of A2-LOCK-01 … A2-LOCK-08; where this
document differs, **it controls**, and the difference is exactly the amendment in §2.
The PP-01-A2-1 Scope Lock is separately versioned
([`PP-01-A2-1_Scope_Lock_v1.1.md`](../product/PP-01-A2-1_Scope_Lock_v1.1.md)).

Baseline facts (supplied, not re-verified by the documentation work): repository
`eliv1982/kitchen-helper-telegram-bot`, branch `main`, planning HEAD `4a43fed`; Production
`https://house.elivcloud.org` at `9c03b75f9815fd5f071a2134c8f3b7fc8330b9ca`, PostgreSQL
16.15, schema `0014_user_measure_overrides`; HH-REL-01 RELEASED / PRELIMINARY OWNER
ACCEPT. Nothing here authorizes implementation, a migration, a provider call, a
Production change or a release.

Evidence classes are those of v1.0 §1.2: accepted normative decision; previously observed
implementation contract; implementation-time evidence requirement; deferred release or
runtime verification.

## 2. A2-LOCK-09 — the accepted amendment

On **2026-11-30** the Owner accepted **A2-LOCK-09 — Durable Context Reset Boundary**. It
changes only the representation and authorization mechanics of the context-reset boundary.
The product decisions of v1.0 §3 — in particular **P-A2-08** (explicit reintroduction) and
**P-A2-10** (subsequent context reset) — keep their meaning; they are made enforceable.

### 2.1 Durable conversation boundary

`conversations` gains one durable field, `context_reset_boundary`, holding the latest
effective reset cutoff for that conversation as a message id. Its contract:

1. **Zero means no known reset.**
2. The value is **monotonic** for the conversation's lifetime: a later effective reset
   advances it; nothing lowers it.
3. The **expiration or deletion of a reset note does not lower it.**
4. **Ordinary reads do not mutate it**; retry and recovery do not mutate it.
5. Deleting the conversation removes it with the conversation.
6. It is a **plain value, not a foreign key**, so ordinary retention is not blocked.
7. It introduces **no duplicated recipe or conversation content**, and **no separate reset
   history/consent/event table**.

The value is a message id of the **existing message identifier type**. The A2 request
transport and the stored binding remain inside the JavaScript safe-integer domain
(`1..9007199254740991` for the recipe and `0..9007199254740991` for the boundary). If a
durable boundary cannot be represented in that domain, the affected A2 operation is
**refused explicitly**, never rounded, clamped or weakened; no global identifier migration
is introduced.

### 2.2 TurnRequest fields (unchanged)

The three accepted `turn_requests` fields are preserved — `recipe_message_id`,
`recipe_position`, `recipe_reset_boundary` — with their immutability and the
all-NULL-or-all-present integrity contract. The stored `recipe_reset_boundary` is the
**durable conversation boundary in force at acceptance**. No fourth field is added.

### 2.3 Atomic reset creation and ordering

One supported internal reset operation establishes a reset **under the conversation's
write lock**, in one transaction, and it: reads the boundary in force; creates the reset
note; refuses a cutoff that does not advance; and advances the durable boundary to the new
cutoff. The caller commits, so a failed reset transaction publishes neither a marker nor a
new boundary. No new Web or Telegram reset endpoint, command, button or settings screen is
authorized; the internal operation exists even though no current public interface creates
resets.

**Ordering contract.** PostgreSQL sequence allocation alone does not establish commit
order. Reset creation, new turn acceptance, recipe-context authorization and the relevant
message writes therefore all take the **conversation row lock first** (the existing
`UPDATE conversations` serialization that `begin_turn`, `complete_turn`, `fail_turn`,
`refuse_claim`, `revalidate_bound_claim` and `delete_conversation` already use). The
effective reset id is allocated **inside** that boundary, never outside it. A supported
application write path cannot create an effective reset without advancing the durable
boundary: the boundary is read from the durable column, so a lower-level `system_note`
inserted without the supported operation is **inert history** — it is never shown and it
moves neither the model-context cutoff nor any authorization. This is a guarantee about
the supported application paths, **not** immunity to arbitrary privileged database
mutation; that remains out of scope.

### 2.4 Context construction and authorization

- **Ordinary conversation context** uses the durable boundary for the `build_context`
  cutoff. Messages at or before it stay excluded even after the corresponding reset note
  expires or is purged; previously excluded history is **not** restored because its note
  is gone. History-window limits, ordering, image handling, ordinary Web/Telegram
  submission, stored contents and user-visible history access are unchanged. Reading
  historical messages and giving them to the model are distinct operations.
- **Recipe-context authorization** uses the durable boundary consistently for new
  bound-request acceptance, explicit pre-reset reintroduction, consent freshness,
  claim/reclaim authorization and the final pre-provider authorization. A pre-reset
  recipe may be reintroduced only under the accepted explicit per-recipe, per-turn consent;
  opening or reading a recipe is not authorization. For each new provider execution the
  stored authorization boundary must **match** the applicable durable boundary; a later
  reset invalidates an earlier authorization, and a reset note's disappearance never
  restores it. Before acceptance a refusal creates no turn and does not consume the key;
  after acceptance the committed terminal `CANCELLED` contract applies. A new explicitly
  authorized execution after invalidation requires a new request and a fresh idempotency
  key. Completed-result replay keeps its existing lifecycle; an already-started provider
  invocation keeps the existing cancellation/completion semantics; no transaction spans a
  provider call, and the final-check-to-invocation concurrency window remains an explicit
  acknowledged limitation.

### 2.5 Migration 0015 (amended in place)

The uncommitted migration `0015_recipe_context_binding` is amended; **no 0016 is
created**. It adds `conversations.context_reset_boundary` (type, default and integrity
constraint consistent between ORM metadata and migration DDL; NOT NULL, default 0,
non-negative), keeps the three `turn_requests` fields and the R1 SQLite integer-storage
corrections, and preserves existing rows and unrelated structures. There is no
retention-blocking foreign key and no unnecessary index. Migration execution is atomic.

**Backfill (exact rule).** Each existing conversation is initialized to the **greatest id
among its `system_note` messages that are still physically present**, expired-but-not-yet-
purged ones included, or to **0** when it has none. This is deliberately conservative: it
uses surviving reset-note evidence so a known reset is not discarded merely because its
note has become retention-ineligible. It **cannot reconstruct** a reset note that was
already deleted; a conversation without surviving evidence stays at 0 and carries the
historical limitation that a reset whose only marker is gone is not represented. (No
schema evidence in the current baseline conflicts with this rule.)

**Downgrade.** Isolated downgrade restores the 0014 schema: it removes the conversation
column, its check, the three request columns and their four checks. This is a test and
compatibility property only; it does not authorize operational downgrade and does not
change the approved Compatible Rollback Baseline strategy.

### 2.6 Non-revival argument (P-A2-10 made enforceable)

A bound request stores boundary `S` at acceptance. Because `context_reset_boundary` is
monotonic and never falls, any later effective reset makes the current boundary differ from
`S`; a reset that was never observed while its note was alive still leaves the advanced
durable value after the note expires and is purged. The claim/reclaim and final
pre-provider checks therefore invalidate (terminal `CANCELLED`) rather than revive the
earlier authorization. This removes the v1.0/R1 counterexample in which a note-derived
boundary fell back to `S` after an unobserved expiry.

## 3. Unchanged accepted decisions

The following remain binding exactly as v1.0 records them; this section restates their
identifiers and does not change their text.

- **A2-OD-01** Adaptive Recipe Reader (mobile/desktop presentation).
- **A2-AD-01** Shared Workspace: the Reader is a mode of the one existing chat workspace.
- **P-A2-01 … P-A2-12**, with P-A2-08 and P-A2-10 now enforced by §2.4.
- **Architecture invariants A2-I1 … A2-I12.**
- **A2-AC-01** Recipe Identity & Read; **A2-AC-02** Recipe Context & Turn Lifecycle (with
  §2.1–§2.5 replacing the reset-boundary representation); **A2-AC-03** Measure
  Presentation; **A2-AC-04** Adaptive Workspace.
- **A2-LOCK-02** terminal refusal (`CANCELLED`, CAS/`attempt_count` fencing).
- **A2-LOCK-03** request identity and recovery (the matrix; the `recipe-` reserved prefix).
- **A2-LOCK-05** provider context assembly and the narrow confirmed context-limit
  classification.
- **A2-LOCK-07** controlled activation (`HOUSE_HELPER_RECIPE_READER`, default OFF) and the
  **Compatible Rollback Baseline, Option A** (the only approved rollback option).
- **A2-LOCK-08** the four increments: A2-1 Durable Recipe Context, A2-2 Recipe Read &
  Measures, A2-3 Adaptive Workspace, A2-4 Integrated Acceptance.

The compatible rollback artifact must understand the durable boundary as well as the
binding; an artifact that ignores recipe context is still insufficient.

## 4. Verification and open gates

**Verified offline (developer evidence, SQLite, isolated):** the A2-01 counterexample is a
normal passing regression (no strict xfail); the durable boundary's initial zero, atomic
advancement, monotonic multiple resets, rollback, note-expiry and purge non-reduction,
conversation-deletion removal, read/retry immutability and the inertness of a lower-level
note; context/consent behaviour against the durable boundary; and the SQLite migration
(empty and populated 0014 upgrade, backfill from surviving notes including an expired one,
no cross-conversation contamination, negative-boundary refusal, downgrade/re-upgrade, and
ORM/migration schema parity).

**Prepared, NOT executed:** the PostgreSQL populated-migration tests were extended for the
conversation boundary, and six two-connection concurrency scenarios were prepared (reset
vs concurrent acceptance; reset vs final authorization; concurrent resets; rollback;
sequence-vs-logical ordering; non-revival after purge of an unobserved note). They were
collected and not run; **PostgreSQL execution is authorized separately and A2-06 stays
open until it supplies evidence.**

**Independent technical re-audit** of the amendment is pending. This document claims no
independent verification, no closure of A2-01 on developer tests alone, and no PostgreSQL
pass.

**Unchanged future gates:** independent Codex audit; Owner-controlled Git and CI; a
disposable-copy migration and rollback rehearsal; compatible rollback artifact
identification and verification; actual model-specific context limits, output reservation
and reliable provider-error classification; a separate model-specific behavioral
evaluation under **KHD-50** (the HH-REL-01 exception is **not** transferable); and separate
Owner release authorization under KHD-29.

## 5. Owner acceptance record

On **2026-11-28** the Owner accepted **A2-LOCK-01 … A2-LOCK-08 in full, including the
Compatible Rollback Baseline, Option A.** On **2026-11-30** the Owner accepted
**A2-LOCK-09 — Durable Context Reset Boundary**.

**PP-01-A2 Architecture Lock: OWNER ACCEPT (v1.1, A2-LOCK-09 amendment).**

**Document status: FROZEN v1.1 — 2026-11-30.**

No implementation, migration execution or release is authorized by this acceptance. v1.0
is preserved as the historical record of the earlier locks.
