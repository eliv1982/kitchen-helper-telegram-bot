# House Helper — PP-01-A2-3 Adaptive Workspace

## Scope Lock v1.0

> **WP-1 NORMATIVE REQUIREMENTS: FROZEN / OWNER ACCEPT (2026-12-03, KHD-74) — WP-2 STORAGE PORTION (IA-F03): FROZEN / OWNER ACCEPTED (2026-12-24, KHD-76; IA-F03 CLOSED AT NORMATIVE/DOCUMENTARY LEVEL) — IMPLEMENTATION: NOT AUTHORIZED — A2-3 PACKAGE: NOT IMPLEMENTED / NOT RELEASED**

| Field | Value |
|---|---|
| Revision | **R5 bounded residual documentary correction** |
| Version | 1.0 (R5) |
| Date | 2026-12-03 |
| Package | PP-01-A2-3 — Adaptive Workspace UI |
| Product | House Helper / Fedya / Kitchen |
| Status | **WP-1 NORMATIVE REQUIREMENTS: FROZEN / OWNER ACCEPT (2026-12-03, KHD-74) — WP-2 STORAGE PORTION (IA-F03): FROZEN / OWNER ACCEPTED (2026-12-24, KHD-76; IA-F03 CLOSED AT NORMATIVE/DOCUMENTARY LEVEL) — IMPLEMENTATION: NOT AUTHORIZED — A2-3 PACKAGE: NOT IMPLEMENTED / NOT RELEASED** |
| Freeze status | **WP-1 Server Identity Foundation normative boundary FROZEN / OWNER ACCEPT on 2026-12-03 under KHD-74. Under the bounded KHD-74 amendment accepted by the Owner on 2026-12-24 (KHD-76; R8), the affected WP-2 storage requirements (Contract §11.2–§11.5 and §11.5.1; Architecture §8.3; A3-WP2-AC-08/10/11/12/23) are FROZEN / OWNER ACCEPTED and IA-F03 is CLOSED at the normative/documentary level. WP-2 implementation and server U-17 work are NOT AUTHORIZED; implementation, persistence-helper modification, migration, activation, deployment and release are NOT AUTHORIZED; KHD-75 is unchanged; all seven release gates remain open. See §9.1 and §9.2.** |
| Authority | `AUTHORIZE PP-01-A2-3-DL-01-R5 THREE BOUNDED DOCUMENTARY CORRECTIONS ONLY`; staged-freeze authorization `AUTHORIZE PP-01-A2-3 WP-1 BOUNDED FREEZE PREPARATION ONLY`; `AUTHORIZE PP-01-A2-3 WP-1 BOUNDED NORMATIVE FREEZE AND DOCUMENTARY CLOSURE ONLY`; Owner decision **KHD-74** (2026-12-03); original 35 decisions; OD-01…OD-07; IA-F01-OD-01; Owner governance decision OG-01; Owner acceptance of IA-F03 R8 and bounded KHD-74 amendment **KHD-76** (2026-12-24) |
| Normative inputs | Architecture v1.0/v1.1 (frozen), v1.2 (R5 draft), Exact Identity Protocol Contract (R5 draft), frozen A2-1/A2-2, IPD-01, IA-01, IA-01-R1, IA-01-R2 and IA-01-R3 evidence |
| Baseline | `main` @ `1f65a4b`; CI #110 PASS (Owner-confirmed) |
| Production | `9c03b75f9815`, PostgreSQL 16.15, schema `0014_user_measure_overrides`; unchanged |
| Implementation | **A2-3 PACKAGE NOT IMPLEMENTED / NOT RELEASED. IMPLEMENTATION NOT AUTHORIZED; WP-1 implementation requires a subsequent explicit Owner authorization.** |

This R5 revision is a bounded residual documentary correction of the IA-01-R2 independent verification (R5-C01…R5-C03 and the enumerated editorial and historical items). It retains the three-package structure and rewrites no unaffected text. The original 35 decisions and all 39 findings are preserved; IA-01-R3 independently verified 13 of the 14 IA/IA-R1 findings (IA-F01, IA-F02, IA-F04–F12, IA-R1-F01/F02), and IA-F03 was MAJOR and OPEN at R5 with the three corrections in §9.1. The Owner accepted the bounded WP-1 normative freeze on 2026-12-03 (KHD-74); under the bounded KHD-74 amendment accepted by the Owner on 2026-12-24 (KHD-76), the affected WP-2 storage requirements are FROZEN / OWNER ACCEPTED and IA-F03 is CLOSED at the normative/documentary level. WP-2 implementation and server U-17 work remain NOT AUTHORIZED; KHD-75 is unchanged; all seven release gates remain open.

**Evidence gate: PASS.** The complete R5 assignment with Appendix A (the IA-01-R2 resumed independent verification) is present; the three R4 drafts on disk are the operative starting point. The IA-01-R2 initial attempt was INCOMPLETE / NOT ASSESSED / EXECUTION FAIL (prohibited directory-scoped hidden discovery plus repository access before the evidence gate) and its output is excluded; the controlled resumption is the evidence used. The R3 execution failure remains recorded and is not waived (Architecture §1.5–§1.6). **IA-01-R3 evidence gate: PASS.** The complete IA-01-R3 assignment and report are present; the three R5 drafts on disk are the operative starting point; IA-F03 was open at IA-01-R3 and is not waived (subsequently CLOSED at the normative/documentary level by the Owner's R8 acceptance on 2026-12-24, KHD-76).

---

## 1. Objective and boundaries

### 1.1 Objective

Deliver the Adaptive Workspace as a recipe-first Reader mode of the existing chat workspace, with exact identity handling, canonical-first measures, bounded navigation/restoration, explicit contextual engagement, capability-isolated degradation, read-only completed-result recovery, bounded ambiguity privacy and safe Favorites/Shopping reuse.

### 1.2 In scope

WP-1 Server Identity Foundation; WP-2 Client Identity Foundation; WP-3 Adaptive Workspace UI. A2-4 remains integrated acceptance/release evidence.

### 1.3 Out of scope

A2-4 implementation; any implementation/tests/migration/deployment/activation/release in this assignment; schema/persistence changes; new permanent flag; server global active recipe/profile revision; general API modernization/recursive conversion/raw-JSON rewrite; Cooking Mode/timers/wake-lock/multiple tabs/voice; Reader editing/new domain model; cross-conversation/Favorites Reader/Unified Source; auth/profile/Telegram/released-Favorites changes outside exact boundary, except the bounded continuity-aware form and marker design proposed read-only in §9.2 which requires separate Owner amendment and server implementation authorization and is not authorized here; Production operations.

### 1.4 Labels

WP-1/2/3 are planning labels, not KHD decisions.

---

## 2. Baseline and preserved inputs

`main` @ `1f65a4b`; CI #110 PASS 34m18s; tracked tree reported clean; unrelated untracked assets untouched; Production `9c03b75f9815`, PostgreSQL 16.15, schema 0014; migration 0015 unapplied. A2-2 CLOSED / OWNER ACCEPT / COMMITTED / PUSHED / CI PASS; KHD-71/72/73; 17 ACs; V-07A-R1 12484/555/0/0; four fingerprints; DC-01/DC-02. Final A2-2 registration remains for the next documentary closure; no STATUS/DECISIONS update here.

Preserved: A2-1 binding/reset/consent/idempotency/terminal/fencing/provider-context/Reader flag; A2-2 default read/measures/status/parity/profile/diagnostics/non-mutation; A2-LOCK-01…09; A2-I1…I12; KHD-69; Option A.

---

## 3. Evidence and precedence (R3-11)

### 3.1 Evidence classes

Owner-accepted decision; frozen contract; evidence-supported resolution; proposed parameter; outstanding runtime evidence; required Owner adjudication.

### 3.2 Precedence

**Before freeze:** frozen v1.0/v1.1 and A2-1/A2-2 control; except for the Owner-accepted WP-1 normative requirements (KHD-74), R5 is a draft with no implementation authority; IPD-01 is technical evidence; IA-01, IA-01-R1, IA-01-R2 and IA-01-R3 are independent audit input; proposed parameters are not binding. The WP-1 normative boundary was accepted on 2026-12-03 (KHD-74); under the bounded KHD-74 amendment accepted by the Owner on 2026-12-24 (KHD-76), the affected WP-2 storage requirements are FROZEN / OWNER ACCEPTED and IA-F03 is CLOSED at the normative/documentary level; WP-2 implementation and server U-17 work remain NOT AUTHORIZED (§9.1–§9.2).

**After Owner acceptance/freeze:** v1.2 supersedes only where expressly identified; Contract defines transport; Scope defines bounded implementation/acceptance; unaffected frozen requirements survive. Conflicts stop for reconciliation; no convenient-source discretion.

### 3.3 Integrated source facts

- IPD-01 §3 registry; 21 covered routes verified against `app.py:240-244`, `chat_api.py`, `favorites_api.py`, `shopping_api.py`.
- History supports `limit=1`; `before` is exclusive; `limit=1` returns the nearest retained message below the cursor; retention/ownership filters remain; DTO carries id/role/text/status. Source: `chat_api.py:658-697`, `_query_number:250-261`, `_NUMBER:135`, `_message_json:450-471`; `conversations.py:598-660`; test `tests/test_web_chat_api.py:1004-1023`.
- Reader flag is consulted only for new bound admission (`turn_runner.py:279-281`; `turns.py:954-966`); existing-request path `turns.py:993-1027` does not consult it.
- UI assets: `ui.py:49-51` (`app.css`, `chat-logic.js`, `app.js`), inline `_SHELL:120-133`, scripts `:273-274`, ETag/no-cache static serving `:337-369`; `static/app.css` exists. There is no `static/index.html` or `static/style.css` in the shell.
- Turn/message retention 365 days; Shopping ledger account-lifetime; completed history omits key; no direct single-message GET.

### 3.4 Limitations

No actual old/rollback artifact, proxy, live stored values, browser or mixed-version run; CI #110 PostgreSQL job detail unavailable; no implementation/test/DB/network/Git/Production operation.

---

## 4. Work package map

| Package | Output | Gate |
|---|---|---|
| WP-1 Server Identity Foundation | Negotiation, codecs, guards, errors, exact-only turn-status with independent retention predicates, server read-only retrieval support, conditional persistence helper | Independent technical audit |
| WP-2 Client Identity Foundation | Exact transport/state, exact client decoder and temporary `BigInt`, malformed-response rejection, paired server/client conformance, read-only ordinary recovery, bound marked-key recovery, mandatory same-tab Shopping recovery, session-continuity fail-closed, paired assets, Favorites/Shopping | Independent technical audit |
| WP-3 Adaptive Workspace UI | Reader presentation, navigation, restoration, composer/consent/freshness, mobile/desktop | Independent functional/technical audit |
| A2-4 Integrated Acceptance | Rollback artifact/proxy qualification, integrated/behavioral/release evidence | Seven gates |

Sequence WP-1 → WP-2 → WP-3 → A2-4. A later package requires the prior package's approved evidence, material finding dispositions, Owner acceptance and Owner-controlled Git/CI — not merely a stable contract.

---

## 5. WP-1 — Server Identity Foundation

**Freeze status:** WP-1 is **FROZEN / OWNER ACCEPT** (2026-12-03, KHD-74; §9.1). The affected WP-2 storage requirements are **FROZEN / OWNER ACCEPTED** (2026-12-24, KHD-76; §9.1–§9.2) and IA-F03 is CLOSED at the normative/documentary level. WP-2 implementation and server U-17 work are **NOT AUTHORIZED**.

### 5.1 Required scope

1. Covered-route declaration and negotiation (`X-HH-Identity-Format`, applied header, `X-Expected-User`).
2. Capability via `GET /api/conversations` (optional `limit=1`).
3. Exact grammar/domains M/F/R/S/B; numeric P/V; URL vs JSON distinction.
4. Field-aware adapters for history (including `conversation_id`, attachments, recipes positions), turn/replay, Recipe Read and annotation tuple, Favorites root/list, Shopping variants, errors.
5. Guards: root `identity_format`; `s1~` outer UUID for conversation/Favorite/Shopping list deletes; item UUID retained.
6. Error precedence/serialization.
7. Exact-only `GET /api/conversations/{cid}/turn-status`; statuses pending/processing/committing/completed/failed/cancelled; selection by authenticated owner through conversation ownership + exact conversation + exact key; join by retained `user_message_id` in the same conversation with role `user`; **independent strict `TurnRequest.expires_at > now` and `Message.expires_at > now` predicates**; `user_message:{id,text}` with the server-normalized stored text; `assistant_message_id` null unless `completed`, where it is always a non-null M, and a completed turn without a valid retained assistant identity is the existing confirmed `404 turn_not_found`; optional `error_code` omitted where not applicable, using the existing public error mapping. No lock, claim, lease, write or provider call.
8. Read-only completed-result retrieval support (server side): exact `before` M parser and M-width/M-max history behavior verified with explicit request fixtures (legacy 18-digit parser unchanged); exact conversation/ID/role filtering; assistant-answer addressability governed by its own retention, not the turn row. The client successor algorithm (temporary `BigInt`) is a WP-2 responsibility, not WP-1.
9. Full-width exact cursors; legacy grammar unchanged.
10. Legacy behavior absent header; turn-status exact-only.
11. Conditional read-only persistence helper per §5.4: owner/conversation/key selection, join by `user_message_id` with role `user`, separate turn/message expiry predicates, stored normalized text; no schema/model/lifecycle change.
12. No schema/migration/new flag/persistence-model change.

### 5.2 Exclusions

Reader UI/layout/navigation/composer; client pending/ambiguity; measure algorithm changes; A2-2 server response changes beyond exact identity; profile/auth/Telegram/Favorites contract changes; new flags; migration/schema/new tables; provider/deployment/activation/release.

### 5.3 Dependencies

Frozen A2-1/A2-2; IPD-01 §3/§4; IA-01 findings; actual legacy artifact for guard/local rejection verification; isolated DB for side effects; Owner implementation authorization. **Deployment proxy/routing qualification belongs to A2-4 and is not a WP-1 dependency.**

### 5.4 File ownership and allowlist

| Path | Change |
|---|---|
| `house_helper/web/identity_protocol.py` | **New.** Route declaration, negotiation, grammar, adapters, guard validation. |
| `house_helper/web/chat_api.py` | Conversation/history/turn routes; exact-only turn-status; error mapping. |
| `house_helper/web/diagnostics.py` | New public codes/messages; fixed Russian, no `ё`. |
| `house_helper/web/favorites_api.py` | Favorites routes/guards/exact source DTO. |
| `house_helper/web/shopping_api.py` | Shopping routes/guards/exact source DTO. |
| `house_helper/web/app.py` | Route registration only. |
| `house_helper/persistence/turns.py` | **Conditional** new read-only `read_turn_status(...)` only if existing interfaces are insufficient (they are: `_find`/`open_turn_request` are private/admission paths; `list_messages` omits completed keys). Boundary: select status/user_message content/assistant id/error by owner+conversation+key; join `user_message_id` in the same conversation with role `user`; separate strict `TurnRequest.expires_at > now` and `Message.expires_at > now` predicates; expose the assistant ID only under its own retention (a completed turn without a valid retained assistant identity yields `404 turn_not_found`); ownership check; no lock/claim/lease/admission/mutation/provider. **Actual persistence modification requires separate Owner authorization.** |
| `tests/test_web_identity_protocol.py` | **New.** Negotiation/grammar/adapters/guards/precedence. |
| `tests/test_web_turn_status.py` | **New.** Status fields, exact-only, ownership, read-only, missing/expired. |
| `tests/test_web_chat_api.py` | Exact submit/replay/error, legacy, read-only retrieval. |
| `tests/test_web_recipe_measures.py` | Exact recipe-read identity; default unchanged. |
| `tests/test_web_shopping_lists.py` | Guarded DELETE/source/ledger. |
| `tests/test_web_favorites.py` | Source/version/index/`-1`/guarded DELETE. |
| `tests/test_persistence_turn_lifecycle.py` | Conditional helper read-only boundary tests. |

Not authorized: persistence model/schema/migration, new dependencies, frontend, flags, configuration.

### 5.5 Conditional boundaries

Route/field outside registry → Owner authorization; reuse existing errors; preserve actual envelope; turn-status without existing records/helper → stop; change outside allowlist → stop; no migration; no material wire decision deferred to preflight; persistence helper actual change separately authorized.

### 5.6 Acceptance criteria

| ID | Criterion |
|---|---|
| A3-WP1-AC-01 | Legacy requests preserve status/types/UUID/path/query/counts/versions/operations; default Reader omits measure fields. |
| A3-WP1-AC-02 | Negotiation accepts only `string-v1`; malformed/unsupported distinct; exact-only turn-status rejects absent header. |
| A3-WP1-AC-03 | Confirmation on every post-selection response incl. errors/204; no-store; merged `Vary`. |
| A3-WP1-AC-04 | Expected-user required; invalid `invalid_request`; different owner `session_mismatch`; no disclosure. |
| A3-WP1-AC-05 | Origin/auth/authorization/ownership/route precedence preserved. |
| A3-WP1-AC-06 | Grammar/length/bounds/domains M/F/R/S/B; numeric P/V; URL vs JSON. |
| A3-WP1-AC-07 | Field-aware adapters only; no recursive/raw/Number. |
| A3-WP1-AC-08 | JSON guard rejects missing/mismatch before mutation. |
| A3-WP1-AC-09 | DELETE guard verified on the **local decoded path** per covered resource; Shopping item retains the item UUID; deployment proxy/routing preservation is A2-4, not a WP-1 criterion. |
| A3-WP1-AC-10 | Actual legacy artifact rejects guarded write with no side effects. |
| A3-WP1-AC-11 | Turn-status exact-only/read-only: owner+conversation+key selection; `user_message_id` join with role `user`; independent turn/user/assistant expiry predicates; status-specific fields; stored normalized text; `completed` always returns a non-null assistant M and an unavailable completed identity yields `404 turn_not_found`; no answer/key/protocol/intent/expiry echo; no lock/claim/write/provider. |
| A3-WP1-AC-12 | Server history-contract support for read-only retrieval: exact `before` M parser and M-width/M-max history behavior with explicit request fixtures, exact conversation/id/role filtering, assistant expiry independent of the turn row, unavailable evidence never substituted. Client successor/`BigInt` and no-cursor logic are WP-2 criteria. |
| A3-WP1-AC-13 | Missing/expired/purged `404 turn_not_found`, including a completed turn whose assistant message expired or whose assistant association is invalid; not non-acceptance; no automatic resend; a prior GET is not represented as an admission fence. |
| A3-WP1-AC-14 | Exact protocol independent of Reader/generation; no third flag. |
| A3-WP1-AC-15 | Two-account isolation. |
| A3-WP1-AC-16 | No schema/migration/model/new flag/dependency/default change. |
| A3-WP1-AC-17 | Existing Web/Telegram/Favorites/Shopping/recipe/A2-1/A2-2 regressions green. |
| A3-WP1-AC-18 | Exact history cursors M width; legacy 18-digit/2^62 unchanged. |
| A3-WP1-AC-19 | Positions numeric; index/version numeric; text `-1`; no string/null sentinel. |
| A3-WP1-AC-20 | Record names files/routes/tests/fixtures/evidence/limitations. |
| A3-WP1-AC-21 | Exact version domains: Shopping Favorite source `1..2147483647`; Favorite edit `1..2147483646`; returned/snapshot `1..2147483647`; no default/string. |
| A3-WP1-AC-22 | Conditional persistence helper boundary (if used) is read-only, owner-scoped, role/expiry-correct, no schema/model/lifecycle change, separately authorized. |
| A3-WP1-AC-23 | Error/body wire shape: conditional `retry_after_seconds` (+`Retry-After`), optional `user_message_id`, consent `reset_boundary`, no boundary on `recipe_boundary_unrepresentable`; exact identity fields are strings and ordinary numerics stay numeric. |
| A3-WP1-AC-24 | Every identity-bearing DTO/error has a raw HTTP shape assertion using explicit request fixtures, including the Recipe Read `measures` (malformed or repeated → `400 invalid_query`) versus `source_glass_ml` (invalid or repeated under a valid opt-in → `400 invalid_measure`; ignored without opt-in) distinction, Favorite write-F/read-M identity, and the Shopping summary, detail, `PATCH` status (`200` detail), item create (`201`) and item edit (`200`) envelopes — including item `state` and nullable `amount`, body `created`, and the replay-only `Idempotent-Replayed: true` header with its `201`/`200` pairing; the server rejects malformed requests before mutation. The paired exact-decoder accept/reject check and malformed-response state rejection are WP-2 criteria. |

### 5.7 Evidence (OD-07)

Actual legacy parser/artifact rejection; guarded mutation for **each covered mutation class**; isolated DB no-side-effect; actual HTTP every covered route; two accounts; exact history retrieval; turn-status read-only with independent expiry cases including expired assistant with retained turn/user and expired turn with previously validated retained answer; raw HTTP shape assertions for the Recipe Read `measures`/`source_glass_ml` refusal distinction and `source_glass_ml` placement, Favorite write-F/read-M identity, and Shopping summary/detail/`PATCH` status/item-create/item-edit/create-replay including item `state`/nullable `amount`, `created` and `Idempotent-Replayed`; history fixtures with duplicate recipe slots and mismatched attachment identities; no provider. Static/mock evidence is insufficient for guard acceptance. No Production prerequisite and no deployment-proxy prerequisite. If the actual legacy artifact or isolated database is unavailable, record the precise dependency and request separate Owner authorization; do not substitute static reasoning or a mock, and do not defer this **local foundational** evidence to A2-4. Deployment proxy/routing qualification is A2-4 evidence and does not gate WP-1 acceptance.

### 5.8 Audit boundary

Independent route/field vs DTO review; grammar/fixtures; guard/no-side-effect; turn-status/read-only retrieval; helper boundary if used; findings disposition; Owner Git/CI.

### 5.9 Stop conditions

Contradictory route/field; envelope cannot be preserved; turn-status needs unapproved persistence change; legacy artifact unavailable; the **local decoded** path cannot preserve the guarded segment; schema/migration/flag/dependency needed; outside allowlist; read invokes provider.

---

## 6. WP-2 — Client Identity Foundation

**Freeze status:** the client-storage portion (§6.1 items 5 and 12; A3-WP2-AC-08, AC-10, AC-11, AC-12, AC-23; Contract §11.2–§11.5 and §11.5.1) is **FROZEN / OWNER ACCEPTED** (2026-12-24, KHD-76, bounded KHD-74 amendment; IA-F03 CLOSED at the normative/documentary level; §9.1–§9.2). The remaining WP-2 obligations are unchanged. WP-2 implementation and server U-17 work are **NOT AUTHORIZED** and still require separate authorization.

### 6.1 Required scope

1. Capability/no downgrade; headers/guards; confirmation/ambiguity.
2. Exact string state; no Number/parseInt/arithmetic.
3. Ordering/equality/pagination: `next_before`, strictly older pages, no subtraction; BigInt only for exact successor/predecessor.
4. Favorites/Shopping exact source, numeric index/version/`-1`, guarded DELETE, ledger tombstone.
5. Pending v1 read-only; v2 exactly per the single Contract §11.2–§11.6 schema; pending container may hold full `pending_turn` and aged `uncertainty` entries; mutation container may hold full `mutation_recovery` and aged `uncertainty` entries including the `profile_update` mutation-recovery record with no private profile payload (Owner decision R3-OD-01 ACCEPTED for design only); aged pending-turn indicators retain only the minimal non-private `intent` discriminator (`ordinary`/`bound`) preserving distinct conflict predicates; full 6h mutation recovery with 8 slots total across all stores in the current continuity-scoped namespace; minimal indicator per Contract §11.4; capacity/admission/resolution; closed per-record allowlist; no continuity field on indicators.
6. Retention-aware claims: 6h local; 365-day chat; account-lifetime ledger. Ordinary ambiguous recovery is **read-only**; only eligible bound turns use marked-key recovery; Shopping uses its ledger.
7. Account/logout/rollback privacy; Level 2 controlled cleanup under Contract §8.2(6)(d) before incompatible legacy use; **session continuity fail-closed**.
8. `sessionStorage` unavailable; duplicate tabs; no auto resend.
9. **Paired HTML shell/controller/JS generation mandatory**; mismatched bootstrap fails before exact mutation.
10. Actual mixed-version/backend-change evidence for **all 15 closed mutation classes** (conversation create/title/delete; ordinary/bound turn; Favorite save/edit/delete; Shopping-list create/status/delete; Shopping-item add/edit/delete; profile update), corrected refusal precedence and matrix, older profile-route exception (older `GET /api/profile` may return unconfirmed 200; older `PATCH /api/profile` rejects unknown root member with `400 invalid_request` before any profile change), and unconfirmed writes kept ambiguous not proof of refusal.
11. **IA-F01-OD-01:** an ordinary recovery record never dispatches a mutating POST; a prior successful GET is not admission proof; a purged row while the conversation survives triggers no same-key POST and no provider call. Explicit new question only with a fresh key after explicit resolution/abandonment of the earlier attempt and disclosure that its outcome may have executed. Bound recovery uses the original `recipe-` key and normalized text, recipe/consent omitted, guarded header; absent row refused; no bound-to-ordinary fallback; legacy v1 read-only.
12. **Storage lifecycle and conflicts:** mandatory same-tab Shopping creation record with original key/source/version/immutable `item_states` (`0–99` subject to cardinality, never P); 6h full → valid minimal indicator in place for `reserved` and `unresolved`, private payload removed, slot retained; pending container represents `uncertainty`; Shopping-creation indicator states `operation:"shopping_list_create"` and OD-04 blocks only **distinct** new Shopping-list creations within current owner same-tab context for full and aged records, not the original admitted dispatch or permitted deliberate same-key recovery with original key/immutable payload; **normal first-time Shopping creation with no unresolved Shopping creation record is permitted and unaffected**; unrelated operations available; 8 slots total across all stores in current continuity-scoped namespace; expiry processed before restoration/disclosure/dispatch after suspension; pre-dispatch reservation; no silent eviction; explicit capacity rejection; explicit conflict predicates per Contract §11.5.1; profile PATCH ambiguity uses the `profile_update` mutation-recovery record with shared capacity/aging, no private profile payload, no automatic retry, authoritative `GET /api/profile` reconciliation (Owner decision R3-OD-01 ACCEPTED for design only); aged pending-turn indicators retain minimal non-private `intent` discriminator (`ordinary`/`bound`) with paired expiry cases, no payload/key/dispatch authority and no broadened conflict scope; no dispatch authority from reserved/unresolved/expired/indicator; markerless, temporary and superseded outcomes withhold without destructive cleanup. Failed owner, continuity or schema validation alone does not authorize destructive cleanup. Cleanup follows Contract §8.2(6), including §8.2(6)(e) on cold start with no prior in-memory confirmed generation. Cold-F5 restoration of matching namespaces follows Contract §8.2 clause 8.
13. **Session continuity (U-17 Option A, R2 OD-01..OD-04; F03 CLOSED preserved; R3 F01/F02/F04/F05/F06):** UUID/expiry never sufficient; continuity evidenced only by Contract §12.4.1 independent-key non-authenticating marker through distinct `string-v1-continuity` form (Contract §3.12 register with profile handling and attachment exclusion/ownership/stale DOM/browser evidence §3.12.1); `string-v1`/legacy catalogue behavior, credential cookie and five-code UI exemption preserved; `/auth/me` field and `X-HH-Session-Continuity` guard; open verification gate and `confirmedSeq == latest begun verificationSeq` required at dispatch and application; the latest accepted verification begun after private results arrived releases every eligible private result that arrived before it began (batch release); superseded outstanding verifications must not hold the gate; generation, verification, `confirmedSeq` and operation identity bind response application, including stale, superseded and out-of-order handling; temporary failure, superseded outcomes, markerless older-backend responses, `409` alone and `continuity_unavailable` withhold without destructive cleanup; cleanup authorization and scope follow Contract §8.2(6). Warm cleanup under Contract §8.2(6)(a)–(b) is limited to the affected prior confirmed generation. Cold-start cleanup under Contract §8.2(6)(e) has no prior in-memory confirmed generation and preserves matching v2 namespaces, malformed or unknown keys and unrelated keys; cold-F5 restores only matching `hh.v2.<G>.pending`/`.mutations` after valid accepted marker G and expiry; no automatic resend or attribution; continuity-scoped namespaces; Level 2 artifact unqualified without verified cleanup; no remote-cleanup claim; F5 restoration preserved during live unchanged generation/open gate; credential transport remains existing Cookie/Set-Cookie headers, error responses never echo marker/credential copies, authenticated `/auth/me` marker delivery preserved; independent Telegram login without email (ordinary, invitation enrollment, Bot API listener disabled) and optional email magic link fallback; separate bounded KHD-74 amendment and server implementation authorization mandatory; Owner decision R3-OD-01 ACCEPTED for design only (profile mutation recovery retained).
14. **Scenario registration:** proposed scenario modules are registered through the existing `tests/js/run_scenarios.js`/`tests/js/logic_scenarios.js` mechanism (conditional allowlist paths) so the existing wrapper executes them; an unregistered scenario file is not evidence.

### 6.2 Exclusions

Reader UI/navigation/composer (WP-3); server routes/DTOs/guards (WP-1); measure algorithms; new dependencies/build/framework/service worker; cross-tab/device/session recovery; universal ledger/server receipt; editing/cooking/voice/cross-conversation.

### 6.3 Dependencies

WP-1 contract/acceptance; existing controller; browser/storage matrix; Favorites/Shopping flows; paired asset bootstrap; Owner authorization.

### 6.4 File ownership and allowlist

| Path | Change |
|---|---|
| `house_helper/web/static/identity.js` | **New.** Capability/transport/guards/confirmation/string identity. |
| `house_helper/web/static/storage.js` | **New if no existing module owns it.** Pending v2, ambiguity full/minimal, namespaces, cleanup. |
| `house_helper/web/static/chat-logic.js` | Controller integration, exact state, Favorites/Shopping, pending. |
| `house_helper/web/static/app.js` | Wiring/account lifecycle. |
| `house_helper/web/ui.py` | **Mandatory paired asset generation/bootstrap**; no new flag. |
| `tests/js/identity_scenarios.js` | **New.** Capability/negotiation/guards/confirmation/aliasing/ordering/pagination. |
| `tests/js/pending_recovery_scenarios.js` | **New.** v1/v2, full/minimal ambiguity, capacity, retry, storage. |
| `tests/js/paired_asset_scenarios.js` | **New.** Mismatched shell/controller; backend change after bootstrap. |
| `tests/js/run_scenarios.js` | **Conditional (registration only).** `run_scenarios.js` currently loads only `logic_scenarios.js`; if the new modules are not re-exported there, this file must merge them so `test_web_ui_logic.py` discovers and executes them. Creating an unregistered scenario file is not evidence. |
| `tests/js/logic_scenarios.js` | **Conditional (registration only).** Alternative registration path: re-export the new scenario modules from the existing entry point. No behavior change to existing scenarios. |
| `tests/test_web_ui_logic.py` | Logic wrapper/asset registration. |
| `tests/test_web_ui_assets.py` | Asset inventory/pairing. |
| `tests/test_web_ui_integration.py` | Controller integration/regressions. |
| `tests/test_web_shopping_lists.py` | Guarded delete/ledger interaction (shared). |
| `tests/test_web_favorites.py` | Exact source interaction (shared). |

Not authorized: server production, persistence, migrations, Reader module/layout, new dependency/build/config. **U-17 continuity-aware form and marker boundary:** server-side marker derivation, independent continuity key configuration, `/auth/me` marker field, `string-v1-continuity` negotiation, `s2~`/root guard selection and `X-HH-Session-Continuity` guard are outside this WP-2 allowlist and outside WP-1's accepted KHD-74 boundary; they require a separate bounded KHD-74 amendment and separate server implementation authorization before any implementation. The key configuration expansion is design-only here; no schema, migration, model, new flag, dependency or existing default changes; F03 accepted design is CLOSED and preserved; R3 F01/F02/F04/F05/F06 remediation requires separate server authorization; Owner decision R3-OD-01 ACCEPTED for design only: `PATCH /api/profile` remains in the continuity register with the shared mutation-recovery lifecycle; implementation remains not authorized; credential cookie, legacy/string-v1 catalogue behavior and five-code UI exemption preserved unchanged.

### 6.5 Conditional boundaries

Controller cannot store strings without parallel subsystem → stop; file outside allowlist → stop; storage not `sessionStorage`-compatible → accepted degradation; server-contract change → stop; no build/bundler.

### 6.6 Acceptance criteria

| ID | Criterion |
|---|---|
| A3-WP2-AC-01 | Capability before exact work; no silent downgrade. |
| A3-WP2-AC-02 | Exact headers/guards on covered requests; `string-v1-continuity` uses its distinct applied token, root guard value, `s2~` prefix and exactly one `X-HH-Session-Continuity`; old `string-v1` behavior preserved. |
| A3-WP2-AC-03 | Applied header verified as exactly the selected token (`string-v1` or `string-v1-continuity`); absent/other/unconfirmed never accepted; unconfirmed write remains ambiguous (not proof of refusal), retains reserved/unresolved record, no auto retry/fresh key/downgrade, reconciles authoritative reads. Exact wire messages/retryability/retry fields/headers/applied confirmation and refusal precedence pinned per Contract §4.9/§5.2/§5.3: `session_continuity_mismatch` 409 message `Сессия изменилась. Обновите страницу.` retryable false no retry fields, applied `string-v1-continuity`; `continuity_unavailable` 503 message `Проверка сессии сейчас недоступна. Попробуйте еще раз чуть позже.` retryable true no retry fields, applied `string-v1-continuity`; UI handles mismatch with fresh `/auth/me`/no new copy and unavailable with existing generic unavailable surface/no new copy; legacy/string-v1 catalogue/credential cookie/five-code UI exemption preserved. |
| A3-WP2-AC-04 | Exact strings in state/storage/keys; no Number/parseInt/sort. |
| A3-WP2-AC-05 | Server order/equality; `next_before` validation; strictly older pages; no subtraction; temporary `BigInt` successor/predecessor immediately converted back; malformed or inconsistent pages/turns (including duplicate recipe slots and mismatched attachment identity) rejected before state application. |
| A3-WP2-AC-06 | Favorites exact source; adjacent source/position selects the intended row; numeric index/version/`-1`; immutable captured version and stale no-overwrite (CAS). |
| A3-WP2-AC-07 | Shopping exact source; adjacent source row selection; immutable captured version; guarded DELETE; item UUID; ledger first-creation/replay/payload-mismatch/tombstone. |
| A3-WP2-AC-08 | v1 read-only as separate association contract (no fabricated protocol/intent/continuity; fail closed and withheld/inert when continuity cannot be evidenced or bound; markerless, temporary and superseded outcomes only withhold. Cleanup follows Contract §8.2(6), including §8.2(6)(e) on cold start. Verify that known-key removal does not read, restore or rebind the v1 payload and preserves matching v2 namespaces and unrelated keys); v2 exactly single Contract §11.3 schema with complete per-kind records including profile_update (Owner decision R3-OD-01 ACCEPTED for design only), mixed full/aged containers; aged pending-turn indicator retains only minimal non-private intent discriminator (ordinary/bound), no payload/key/dispatch authority; restored ordinary never dispatches; reserved/unresolved no dispatch authority; no numeric reconstruction; unknown schema not ordinary. |
| A3-WP2-AC-09 | Retry eligibility 6h/365-day/account-lifetime; ordinary ambiguous recovery read-only (no same-key dispatch); no indefinite claim. |
| A3-WP2-AC-10 | Full 6h/8 mutation recovery in same-tab continuity-scoped store; expiry (including reserved) converts in place per §11.4 aging table to valid minimal indicator, private payload removed, slot retained; pending container holds `uncertainty`; paired expiry cases: ordinary pending indicator retains `intent:"ordinary"` and bound retains `intent:"bound"` only as minimal non-private discriminator, preserving distinct conflict predicates without broadening, no text/selection/key/consent/payload/dispatch authority; Shopping indicator `shopping_list_create`; profile indicator `profile_update` with no private payload; expiry before restoration/disclosure/dispatch after suspension; not failure/no dispatch authority; markerless/temp/superseded withhold without destructive cleanup. |
| A3-WP2-AC-11 | Resource-specific identity and explicit Contract §11.5.1 conflict predicates for full/aged records; aged pending-turn indicator minimal `intent` discriminator preserves distinct ordinary (`intent:"ordinary"`: ordinary fresh-question prerequisite) and bound (`intent:"bound"`: no ordinary prerequisite, no bound-to-ordinary fallback) predicates with no conflict scope broadening; OD-04 full/aged Shopping hold blocks only **distinct** new Shopping-list creations within current owner same-tab context when an unresolved Shopping record exists, not normal first-time Shopping creation with no unresolved record, original admitted dispatch or permitted deliberate same-key recovery with original key/immutable payload; unrelated operations available; profile_update blocks distinct profile_update, permits authoritative GET; local attempt ID distinct from server key; no invented key; Shopping indicator states blocked creations. |
| A3-WP2-AC-12 | 8 slots total across all stores in current same-tab continuity-scoped namespace; previous or unproven namespaces are withheld and excluded from occupancy. Neither admission nor failed owner, continuity or schema validation alone authorizes destructive cleanup. Cleanup follows Contract §8.2(6), including §8.2(6)(e) on cold start; pre-dispatch reservation; no silent eviction/overwrite; ninth slot-requiring blocked; unrelated capabilities available; explicit resolution/reconciliation; explicit conflict predicates incl profile; expiry processing does not free slots; profile_update uses shared capacity/aging/no private payload/no auto retry/authoritative GET. |
| A3-WP2-AC-13 | Account/logout/Level 2 controlled cleanup; no restore on UUID/expiry-only evidence incl silent same-account replacement without 401; continuity marker valid/matching and open verification gate with `confirmedSeq == latest begun verificationSeq` at dispatch/application; latest accepted verification begun after private results arrived releases every eligible result that arrived before it began (batch release); superseded outstanding verifications never hold the gate; generation, verification, `confirmedSeq` and operation identity bind restoration and response application under Contract §8.2; superseded `/auth/me` responses decide nothing and never advance confirmedSeq/open gate/release held results; old-cookie/new-cookie/replacement-after-verification, stale success/error, out-of-order and temporary-failure cases per Contract §8.2/§12.5; temporary failure, superseded outcomes, markerless older-backend 200, `409` alone and `continuity_unavailable` withhold without destructive cleanup; cleanup follows Contract §8.2(6). Warm replacement or auth loss affects the prior confirmed generation. Cold-start cleanup has no prior in-memory confirmed generation and follows Contract §8.2(6)(e), preserving matching v2 namespaces and unrelated keys; cold-F5 restoration only matching `hh.v2.<G>.pending`/`.mutations` after valid accepted marker G and expiry; prior private state withheld/invalidated; no remote-cleanup claim; owner isolation; in-flight results invalidated; no auto resend/attribution; artifact unqualified if cleanup cannot be verified; F5 same-generation restoration preserved or WP-2 stops; independent Telegram login without email required. |
| A3-WP2-AC-14 | Storage unavailable runtime-only/disclosed; copied ordinary records read-only and never safely resendable; duplicate tabs same key/no auto-fresh key; only bound marked-key recovery and Shopping ledger safeguards apply; no cross-tab capacity or cleanup claim. |
| A3-WP2-AC-15 | Paired shell/controller/JS mandatory; mismatched bootstrap fails before exact mutation. |
| A3-WP2-AC-16 | Actual mixed-version/backend-change evidence for **all 15 closed mutation classes** (Contract §3.12.2 numbered table: conversation create/title/delete; ordinary turn; bound turn; Favorite save/edit/delete; Shopping-list create/status/delete; Shopping-item add/edit/delete; profile update): corrected refusal precedence (§4.9) — older `string-v1` rejects `string-v1-continuity` at negotiation with 400 unsupported_identity_format before route/expected-user/body/path/side effect/no applied confirmation on covered routes; older legacy rejects/no-mutates before side effect with unconfirmed response; **older profile-route exception:** older legacy and older `string-v1` exact ignore identity headers on `GET/PATCH /api/profile`, `GET /api/profile` may return an unconfirmed 200, and `PATCH /api/profile` rejects the unknown `identity_format` root member with `400 invalid_request` before any profile change (unconfirmed); unconfirmed writes remain ambiguous not proof of refusal; old client/new backend unchanged; new client/old backend withholds without destructive cleanup/no downgrade; backend change after capability rejected before side effects; reads reject unconfirmed older responses; attachment exclusion ownership/stale DOM/browser evidence (§3.12.1) and Telegram link/unlink exclusion documented; no unsafe legacy write. |
| A3-WP2-AC-17 | No universal ledger/new receipt/table/migration/dependency; no auto resend. |
| A3-WP2-AC-18 | Existing regressions green. |
| A3-WP2-AC-19 | Record names files/storage/tests/evidence/limitations **and** the scenario-registration path, runner/dialect, counts/skips, baseline/candidate identity and fingerprints; skipped is not PASS. |
| A3-WP2-AC-20 | Paired asset acceptance evidence: mismatch and backend-change tests; paired actual HTTP server/client exact-decoder conformance for the same cases as WP1-AC-24 (the recipe `measures`/`source_glass_ml` refusals, Favorite write-F/read-M, and the Shopping summary/detail/status/item-create/item-edit/create-replay envelopes with `created` and `Idempotent-Replayed`), with the valid shape accepted and each malformed variant rejected before state application. |
| A3-WP2-AC-21 | Ordinary ambiguous recovery: retained-status/history read-only; **no same-key POST**; GET-then-purge and expired-but-present turn yield no new turn/message/provider call; conversation deleted is the existing rejection; wrong owner/conversation/key/protocol/text not associated; prior GET not treated as admission; a distinct new question uses a fresh key only after explicit resolution/abandonment of the earlier attempt and disclosure that its outcome may have executed. |
| A3-WP2-AC-22 | Bound recovery: original `recipe-` key + normalized text; recipe/consent omitted; exact header/guard; absent row `recipe_reference_required` with no new turn/provider; existing binding/fingerprint/reset/lease/CAS checks preserved; no bound-to-ordinary fallback; no reusable consent; Reader-disabled matrix unchanged. |
| A3-WP2-AC-23 | Storage lifecycle: single authoritative Contract §11.3 schema/common envelope/complete per-kind records incl profile_update (Owner decision R3-OD-01 ACCEPTED for design only) with no private profile payload/key/auto retry, shared 8 slots/aging/authoritative GET reconcile; aged pending-turn indicator retains only minimal non-private intent discriminator (ordinary/bound) with paired expiry cases and no payload/key/consent/dispatch authority; closed allowlist owner/continuity full only/protocol/captured operation_key/server_key only if sent/no legacy b/item positions 0–99/position 5; mixed full/aged examples; Shopping record immutable source/item_states; 6h reserved/unresolved → indicator payload removed slot retained; 8 slots across stores; no dispatch authority; no silent eviction; explicit capacity/conflict predicates OD-04 distinct hold; normal first-time Shopping creation with no unresolved record permitted; ledger first-creation-on-miss pinned deliberate recovery; expiry before restore/dispatch after suspension; markerless/temp/superseded no destructive cleanup; cleanup follows Contract §8.2(6), including §8.2(6)(e) on cold start, which preserves matching v2 namespaces and unrelated keys. |
| A3-WP2-AC-24 | Session-continuity gate: marker-only continuity per U17-AC-01..U17-AC-27; open verification gate/confirmedSeq latest begun at dispatch/application; latest accepted verification batch release; superseded outstanding verifications never hold gate; cold-F5 matching namespace restoration and cleanup coverage per U17-AC-24/25; matching UUID/expiry never restores; v1 association requires provenance/continuity/server-normalized text and never fabricates; missing or malformed marker evidence, a guard mismatch alone or `continuity_unavailable` fails closed without destructive cleanup. Cleanup follows Contract §8.2(6), including §8.2(6)(e) on cold start with no prior in-memory confirmed generation; copied-tab/history/F5 cases; Level2 cleanup verified; no remote-cleanup claim; marker non-authenticating/no token/raw id; credential Cookie/Set-Cookie transport preserved/error responses never echo marker/credential copies/authenticated /auth/me delivery preserved; exact wire/UI handling two codes per Contract §4.9/§5.2/§5.3 no new UI copy; legacy/string-v1/five-code exemption preserved. |

**Freeze status:** A3-WP2-AC-08, AC-10, AC-11, AC-12 and AC-23 are **FROZEN / OWNER ACCEPTED** (2026-12-24, KHD-76, bounded KHD-74 amendment; IA-F03 CLOSED at the normative/documentary level; §9.1–§9.2). The other WP-2 criteria are unchanged; WP-2 implementation and server U-17 work remain **NOT AUTHORIZED** and subject to separate authorization.

### 6.7 Evidence (OD-07)

Actual frontend/backend compatibility; backend change after capability and before **each** of all 15 guarded mutation classes (explicit list §3.12.2); every closed mutation class mixed-version evidence per Contract §3.12.2 (old legacy/old exact refusal precedence incl profile exception: older GET profile unconfirmed 200, older PATCH profile 400 invalid_request unknown-root before any profile change; unconfirmed write ambiguous; old client/new backend preserved; new client/old backend withhold/fail-closed; rollback); GET-then-purge ordinary recovery (no POST/provider); bound absent-row recovery with independent stored-turn evidence; normal first-time Shopping creation with no unresolved Shopping record remains permitted; recovery ledger-miss first creation pinned deliberate recovery; replay/mismatch/tombstone/expired/unknown; expiry-before-restore after suspension; eight slots across all stores; mixed full/aged containers incl profile mutation; paired ordinary/bound aged pending-turn indicators with minimal non-private intent discriminator and distinct conflict predicates; OD-04 distinct-creation hold/original admitted dispatch/permitted same-key recovery; profile PATCH ambiguity/authoritative GET/no payload/no retry (Owner decision R3-OD-01 ACCEPTED for design only); open verification gate/confirmedSeq; latest accepted verification batch release of every eligible private result arrived before it began; superseded outstanding verifications not holding gate; cold-F5 restoration of matching namespaces, cold-F5 authorized cleanup of definitively foreign known namespaces, and conclusive cold-F5 removal of known `hh.pending.v1` key when independent continuity evidence absent without reading/restoring/rebinding payload (matching v2/unrelated keys preserved; temp/markerless/superseded only withhold); superseded verification/confirmedSeq/temp/markerless withhold/no destructive cleanup; paired expiry cases; credential Cookie/Set-Cookie preservation/error-only marker non-disclosure/authenticated /auth/me marker delivery; cleanup authorization and scope under Contract §8.2(6); exact wire messages/retryability/retry fields/headers/applied confirmation/refusal precedence; attachment exclusion/ownership/stale DOM/browser evidence (evidence class 5); paired assets; browser storage/F5/copied tabs/account change; silent same-account replacement; marker canonical examples/F03 accepted design/replica/rotation/redaction (server authorization); independent Telegram login without email incl invitation enrollment and Bot API listener disabled; email fallback; legacy/string-v1 catalogue/credential cookie/five-code exemption preserved; scenario registration through existing runner; recorded counts/skips/candidate identity. No provider beyond mock.

### 6.8 Audit boundary

Independent state/keying/no-number; pending/ambiguity capacity/privacy; paired assets; mixed-version; findings disposition; Owner Git/CI.

### 6.9 Stop conditions

Parallel subsystem needed; unapproved server contract change (continuity-aware form/marker requires separate authorization); new dependency/build/durable storage; privacy/account isolation unmet; U-17 continuity marker cannot be implemented/verified with non-authenticating/independent-key/fail-closed/gate/race/cleanup/redaction/F5 properties (stop/present; no fallback to UUID/expiry-only or string-v1 defaults); ordinary recovery would require mutating POST (out of scope IA-F01-OD-01); file outside allowlist; mixed-version cannot fail safely; paired bootstrap cannot be accepted; separate bounded KHD-74 amendment/server implementation authorization absent; profile PATCH mutation-recovery extension relies on Owner decision R3-OD-01 ACCEPTED for design only; implementation authorization still required.

---

## 7. WP-3 — Adaptive Workspace UI

### 7.1 Required scope

Recipe-first desktop, single active, canonical-first measures, source-glass, navigation (20 provisional), restoration, composer/consent/freshness, mobile/desktop, non-blocking conversation, degradation, workflows, single workspace, accessibility, ephemeral source-glass, bounded context.

### 7.2 Exclusions

Cooking Mode/timers/wake-lock/multiple tabs/voice; editing/substitution/new model; cross-conversation/Favorites Reader/Unified Source; new algorithms/catalogs; WP-1/WP-2 contract changes beyond wiring; schema/migration/flag/dependency; deployment/activation/release.

### 7.3 Dependencies

WP-1/WP-2 accepted; frozen A2-2/A2-1; existing controller/composer; Favorites/Shopping; rendered/accessibility environment; paired asset guarantee from WP-2; Owner authorization.

### 7.4 File ownership and allowlist (source-corrected)

| Path | Change |
|---|---|
| `house_helper/web/static/reader.js` | **New.** Reader presentation/navigation/restoration/composer/source-glass. |
| `house_helper/web/static/chat-logic.js` | Workspace state/freshness/pending/workflows. |
| `house_helper/web/static/app.js` | Wiring/responsive/focus/scroll. |
| `house_helper/web/ui.py` | Inline `_SHELL` markup, asset references, shell metadata; preserve WP-2 paired mechanism. |
| `house_helper/web/static/app.css` | Reader layout/responsive/accessibility. |
| `tests/test_web_reader_workspace.py` | **New.** Lifecycle/canonical/navigation/restoration/composer/source-glass. |
| `tests/test_web_reader_ui.py` | **New if separate DOM suite warranted.** Rendered focus/text-size/mobile/desktop. |
| `tests/test_web_ui.py` | Shell/page integration. |
| `tests/test_web_ui_integration.py` | Controller/workflow integration. |
| `tests/test_web_ui_assets.py` | Asset inventory/pairing/cache metadata. |
| `tests/test_web_ui_logic.py` | Logic wrapper. |
| `tests/js/reader_scenarios.js` | **New.** Navigation/restoration/engagement/degradation/mobile/desktop. |
| `tests/js/run_scenarios.js` | **Conditional (registration only).** Same mechanism as WP-2: the runner loads only `logic_scenarios.js`, so new modules must be registered here or re-exported below; an unregistered file is not executed. |
| `tests/js/logic_scenarios.js` | **Conditional (registration only).** Alternative re-export entry point; existing scenarios unchanged. |

**Corrected existing paths.** `ui.py` contains the inline HTML shell and references `/static/app.css`, `/static/chat-logic.js`, `/static/app.js` (`ui.py:49-51,120-133,273-274`). There is no `static/index.html` or `static/style.css`; those prior assumptions are removed. `static/app.css` exists. Static serving uses ETag + `no-cache` (`ui.py:337-369`). New proposed files are distinguished from verified existing files.

### 7.5 Conditional boundaries

Actual template is `ui.py` shell; no bundler; split/breakpoint/transition/scroll final at WP-3; 20 nav provisional; accessibility/reading-position harness addition requires approval; no redesign outside Reader.

### 7.6 Acceptance criteria

| ID | Criterion |
|---|---|
| A3-WP3-AC-01 | Desktop recipe-first/secondary collapsible conversation/preserved ordinary conversation/no mandatory three-column. |
| A3-WP3-AC-02 | One active recipe. |
| A3-WP3-AC-03 | Canonical quantities primary; annotations supplementary; approximations explicit. |
| A3-WP3-AC-04 | Source-glass 50–1000 ml/optional/no default/no mutation. |
| A3-WP3-AC-05 | 20 provisional navigation entries; bounded/session-local/forward-truncating; **only consecutive duplicates suppressed**, a deliberate nonconsecutive return valid; revalidated; unavailable not substituted. |
| A3-WP3-AC-06 | Restoration versioned pointer/revalidation/**session-continuity gate (fail closed)**/no content/annotations/nav/source-glass/consent; no auto restore on UUID-only evidence. |
| A3-WP3-AC-07 | Composer indicator/disengage-re-engage/one conversation. |
| A3-WP3-AC-08 | Mobile fullscreen/explicit transitions/reading position/no auto switch/gestures. |
| A3-WP3-AC-09 | Non-blocking conversation/drafts/pending/indication without forced navigation. |
| A3-WP3-AC-10 | `composition_failed` canonical; `reader_disabled` deactivates Reader/intent; hard errors distinct. |
| A3-WP3-AC-11 | Favorites/Shopping exact source/canonical quantities/safe removal bound to the captured Favorite UUID and source; no re-resolution. |
| A3-WP3-AC-12 | One workspace/controller/composer/responsive state/drafts/pending/scroll. |
| A3-WP3-AC-13 | Accessibility/focus/keyboard/text-size verified. |
| A3-WP3-AC-14 | Source-glass clears on close/F5/conversation change/auth loss/disable; no persistence. |
| A3-WP3-AC-15 | No Cooking Mode/timers/wake-lock/multiple tabs/voice/editing/cross-conversation. |
| A3-WP3-AC-16 | No schema/migration/new flag/new dependency. |
| A3-WP3-AC-17 | Web/Telegram regression protection green. |
| A3-WP3-AC-18 | Split/breakpoint/transition/scroll measurable and accepted; 20 nav preserved. |
| A3-WP3-AC-19 | Record names files/tests/browser evidence/limitations, runner/environment, counts/skips, baseline/candidate identity and scenario registration; skipped is not PASS. |
| A3-WP3-AC-20 | Contextual composer: eligible open/nav selects for future; exact tuple at dispatch; `recipe-` key; ordinary distinct; immutable binding; bound reference/consent recovery; current conversation; R above S readable not bindable; unrepresentable boundary explicit. |
| A3-WP3-AC-21 | Consent: pre-reset is `recipe.message_id <= reset_boundary` (equality included); explicit consent for the specific question/recipe/boundary; a post-reset recipe with supplied consent still validates the exact tuple/boundary; stale/mismatched refused; no auto/silent refresh; only a definitive pre-acceptance refusal leaves the key unconsumed, so corrected current consent for the same question/source may use the same marked key; an accepted terminal turn keeps its key/binding and remains terminal; pre/post acceptance distinct; no silent bound-to-ordinary; distinct ordinary needs explicit resolution/abandonment and a new identity. |
| A3-WP3-AC-22 | Freshness: A→B→A; Reader lifetime/account epoch; exact tuple; targets; source-glass echo; profileRevision; **validated success advances/invalidates revision and rejects stale annotations; definitive pre-write rejection preserves still-valid annotations; ambiguous save fences annotations until authoritative reconciliation**; resume revalidation; bounded refresh; cancellation not substitute. |
| A3-WP3-AC-23 | Independent validity gates: negotiation/top-level; canonical identity/content; canonical valid + annotation invalid/stale; `composition_failed`; applicable `reader_disabled`; hard error. Invalid annotations never invalidate canonical; no annotations without identity/freshness. |
| A3-WP3-AC-24 | Workspace lifecycle: one controller/composer; independent reading/conversation; **no write on open/close/render/restore/Back-Forward**; **rendered draft and reading-position continuity**; restoration only after reauthorization and continuity; scroll/focus; hidden surfaces excluded; no auto mobile/keyboard; no forced nav; generation OFF/Reader ON access; canonical quantities; runtime source-glass per recipe/recalc. |
| A3-WP3-AC-25 | Favorite removal: two-step confirmation bound to the captured, verified Favorite UUID + exact source + verified version/state + owner/session/operation; invalidation on account/target/operation change; a same-UUID edit (version increment) invalidates the old confirmation and requires review and fresh confirmation of the current saved copy, with deletion withheld if the copy cannot be verified; a client re-read does not guarantee atomic protection from a later edit; no re-resolution after navigation; unknown DELETE reconciled only against the captured UUID; neighboring positions, replacement Favorite and edited copy covered; existing Favorites editing preserved; no version-conditional DELETE. |

### 7.7 Evidence (OD-07)

Rendered desktop/mobile widths; reading position/transitions/no auto switch; accessibility/keyboard/focus/text-size; actual HTTP canonical/combined/status/Favorites/Shopping; **captured-target removal cases (adjacent position, replacement Favorite, stale confirmation, ambiguous delete)**; **profile save success/rejection/ambiguous outcomes**; **consent equality and post-reset supplied-consent cases**; storage pointer/clearing; no-write lifecycle; mixed-version Reader-disabled/protocol-unavailable; paired asset regression; retained rendered evidence. No provider required.

### 7.8 Audit boundary

Independent Reader lifecycle/state separation; navigation/restoration/unavailable; canonical/source-glass/degradation; composer/consent/freshness/gates; rendered/accessibility; findings disposition; Owner Git/CI.

### 7.9 Stop conditions

Reader cannot be a workspace mode; measure response cannot support canonical-first; restoration cannot revalidate or session continuity cannot be evidenced; unavailable recipe substituted; disabled state not isolated; accessibility/reading evidence unavailable; schema/migration/flag/dependency/cross-conversation needed; file outside allowlist; paired asset regression fails.

---

## 8. A2-4 — Integrated Acceptance and Release Evidence

A2-4 remains the integrated acceptance/release-evidence increment, not authorized here. It must qualify the actual selected rollback artifacts (Level 1/2), verify actual deployment proxy/routing, integrate behavioral/release evidence, and preserve the seven gates. A2-3 acceptance does not authorize deployment/migration/activation/release.

---

## 9. Sequencing and gates

| Gate | Precondition |
|---|---|
| WP-1 implementation | Separate Owner authorization |
| WP-1 acceptance | Actual server/legacy/DB evidence + independent audit + targeted remediation and independent re-audit, as applicable to findings + final regression + material findings disposition + Owner Git/CI |
| WP-2 implementation | WP-1 acceptance (not merely stable contract) |
| WP-2 acceptance | Actual mixed-version/paired asset/privacy evidence + independent audit + targeted remediation and independent re-audit, as applicable to findings + final regression |
| WP-3 implementation | WP-1/WP-2 acceptance |
| WP-3 acceptance | Rendered/accessibility/composer/freshness evidence + independent audit + targeted remediation and independent re-audit, as applicable to findings + final regression |
| A2-4 | A2-3 acceptance + separate authorization + seven gates + integrated/release evidence |

WP-1 acceptance requires only its own server evidence and does not depend on the WP-2 client implementation; combined server/client conformance is verified in WP-2 without re-opening WP-1 acceptance. No package absorbs another's work; cross-package change requires scope amendment.

### 9.1 WP-1 bounded normative freeze preparation and Owner acceptance (OG-01; KHD-74); bounded KHD-74 amendment: IA-F03 R8 Owner acceptance (2026-12-24, KHD-76)

**A. Owner governance decision OG-01 (gate timing only).** On 2026-12-03 the Owner approved the bounded separation of the WP-1 normative freeze from the outstanding WP-2 client-storage specification. This is recorded as **OG-01**. It changes only the timing of the documentary gate for IA-F03. It is not final normative freeze acceptance, source-implementation authorization, a waiver of any independent finding, or release approval. **At OG-01 IA-F03 remained MAJOR and OPEN; its independent closure and Owner acceptance were mandatory before WP-2 implementation and were subsequently satisfied at the normative/documentary level by the Owner's R8 acceptance on 2026-12-24 (KHD-76).** OG-01 is recorded separately; it is not one of the 43 accepted substantive decisions, changes none of them, and carries no KHD number. The 43 decisions, 39 findings with original severities, 14 IPD ACs, 73 WP criteria (24/24/25) and the 21 route/method register are unchanged. The Owner subsequently accepted the bounded WP-1 normative freeze on 2026-12-03 as **KHD-74**; OG-01 remains the gate-timing governance label and is not a KHD or one of the 43.

**B. WP-1 accepted normative boundary.** The Owner accepted the following WP-1 boundary on 2026-12-03 (KHD-74). The clauses and criteria eligible for the WP-1 freeze are:

- Contract §2; §3 (including §3.5, §3.9 and the §3.11 21-route register); §4; §5; §6; §7; §8.1; §9.1 and the server ordering/equality requirements of §9.2–§9.3; §10.1–§10.11 (with §10.9's conditional helper subject to separate explicit modification authorization); §10.8; §12.2; §15.1–§15.5 (WP-1 portions).
- Architecture §2.3–§2.4; §6 TD-01–TD-04 and the turn-status/read-only-retrieval/server-retention part of TD-05; §8.1–§8.2; §9.1–§9.3, §9.6, §9.8; §10; §11's WP-1 obligations.
- Scope §4; §5.1–§5.9 (items 1–10 and 12; item 11 only as the separately authorized helper); A3-WP1-AC-01…AC-24; §9 (gates); §10.1–§10.5 (WP-1 portions).

The traceability, historical-evidence and unresolved registers (Contract §16–§17; Architecture §12–§13; Scope §12–§13) are not frozen implementation requirements; they remain the documentary record.

This accepted boundary includes the verified wire protocol, the server error and retention contracts, guarded mutation and the exact-only read-only projection. It preserves server admission, immutable binding, consent, both persisted ceilings, retention, the Shopping ledger and all legacy guarantees. It assigns no new client implementation work to WP-1.

**C. WP-2 storage portion excluded from WP-1 at KHD-74 — now FROZEN / OWNER ACCEPTED under the bounded KHD-74 amendment (2026-12-24, KHD-76).** At KHD-74 the following were not frozen for implementation and were not to be relied on by WP-1:

- Contract §11.2; §11.3 (common envelope, per-kind presence, closed allowlist serialization, serialized field shapes, the example and the transitions); §11.4; §11.5; §11.5.1; §11.8 items 3 and 5.
- Architecture §8.3's persistence-schema and transition sentences in the v2, closed-allowlist, full-mutation-recovery, after-six-hours, capacity, conflict-overlap and Shopping-creation bullets.
- Scope §6.1 items 5 and 12; A3-WP2-AC-08, AC-10, AC-11, AC-12 and AC-23.

The legacy v1 read-only rule; the governing prerequisite of Contract §10.11; the independently verified ordinary read-only, guarded bound and Shopping ledger semantics; eight same-tab slots; privacy; no automatic resend; and the immutable-payload constraints remain mandatory. No client storage implementation, workaround or reliance on the unresolved schema is authorized in WP-1. The affected clauses are listed precisely; the entire recovery contract is not exempted. **Status (2026-12-24, KHD-76):** the affected WP-2 storage requirements are FROZEN / OWNER ACCEPTED and IA-F03 is CLOSED at the normative/documentary level; WP-2 implementation and server U-17 work are NOT AUTHORIZED; KHD-75 is unchanged; all seven release gates remain open.

**D. WP-2 pre-implementation documentary gate (IA-F03) — CLOSED at the normative/documentary level (R8 Owner accepted 2026-12-24, KHD-76).** The three IA-F03 corrections drawn from IA-01-R3 were:

1. **One authoritative schema; ingredient positions 0–99.** Architecture §8.3 must point to the Contract §11.3 schema, removing the `{v:2,turns:[…]}`/`b` divergence, and the stored Shopping `item_states` must use the existing ingredient-position domain `0–99` subject to source cardinality, not recipe-position P `0–4`. A valid override at position 5 must neither fail storage validation nor be lost from recovery.
2. **Representable six-hour expiry and preserved overlap/continuity.** Specify how each applicable record — including a reservation left uncertain by an interrupted write — ages into a valid Contract §11.4 marker, keeps its slot, and retains enough scope to enforce the §11.5.1 conflict overlap. The pending container must be able to represent an `uncertainty` entry; the Shopping-creation marker must state which conflicting creations it blocks. Restoration and disclosure remain tied to evidenced continuity of the originating session. Failed continuity validation alone withholds state and does not authorize destructive cleanup. Cleanup follows Contract §8.2(6), including §8.2(6)(e) on cold start; the marker gains no continuity field, reusable key or private payload. Eight same-tab slots remain.
3. **No dispatch authority from reserved/unresolved records.** The §11.3 transition must be scoped to recovery already permitted by the Contract: ordinary ambiguous recovery is read-only; eligible bound recovery uses the existing marked-key guard; only deliberate Shopping recovery with the original key and immutable payload invokes the ledger. A `reserved` or `unresolved` record grants no dispatch authority.

These three were verified and accepted at the normative/documentary level by the Owner's R8 acceptance on 2026-12-24 (KHD-76). No waiver, no severity downgrade and no assumption of runtime proof. WP-2 implementation and server U-17 work remain NOT AUTHORIZED; KHD-75 is unchanged; all seven release gates remain open. U-17's stop/escalation, the eight-slot limit, privacy, no automatic resend and the existing immutable-payload constraints are preserved.

**E. Bounded dependency check.** WP-1's covered routes, DTO adapters, guards, error/precedence catalogue, retention predicates and exact-only read-only projection operate on server state and the wire contract. None reads, validates or depends on the same-tab v2 record schema of Contract §11.2–§11.5; the Shopping ledger is server-side and independent of the local six-hour record; the conditional read-only persistence helper is server-side and separately authorized. No unresolved IA-F03 requirement is needed for WP-1 implementation or acceptance. If implementation finds such a dependency, it is a stop condition, not a blanket independence claim.

**F. Preserved gates and sequencing.** All WP-1 local HTTP, actual legacy-artifact and isolated-DB gates, independent audit, applicable remediation/re-audit, final regression, Owner Git/CI and separate implementation authorization are unchanged. WP-1 acceptance still does not depend on the WP-2 client. WP-1 → WP-2 → WP-3 → A2-4, Owner-only Git, no intermediate deployment, and all seven release gates remain as recorded.


### 9.2 IA-F03 / U-17 R2/R3/R4/R8 remediation and continuity-aware form (Owner adjudications OD-01..OD-04; Owner decision R3-OD-01; R8 Owner accepted 2026-12-24, KHD-76; WP-2 implementation and server U-17 work NOT AUTHORIZED)

**Status.** Owner accepted R8 on 2026-12-24 (KHD-76): **IA-F03 is CLOSED at the normative/documentary level** and the affected WP-2 storage requirements are **FROZEN / OWNER ACCEPTED**. The accepted R8 revision is the R4 targeted corrections against the R3 patch SHA-256 `7fcc584ffec74b2c31a460866a31eae8304facfe064492103ef74c767d656c3b`. **F03 and F05 are CLOSED and are not reopened or redesigned.** R4 corrects only **F01** (older-server profile exception: older legacy and older `string-v1` exact `GET /api/profile` may return unconfirmed 200; `PATCH /api/profile` rejects unknown `identity_format` root member with `400 invalid_request` before any profile change), **F02** (latest accepted verification releases every eligible private result that arrived before it began; superseded outstanding verifications must not hold the gate; cold-F5 restoration of matching namespaces and authorized cleanup of definitively foreign known namespaces; both acceptance cases added), **F04** (minimal non-private `intent` discriminator in aged pending-turn indicators preserving distinct ordinary/bound conflict predicates; paired expiry cases; no private payload/reusable key/dispatch authority, no conflict broadening) and **F06** (credential transport preserved via existing `Cookie`/`Set-Cookie` headers while marker/diagnostic surfaces carry no credential copies; marker non-disclosure scoped to error responses; authenticated `/auth/me` marker delivery preserved). It does not change §9.1, KHD-74 or KHD-75. The bounded KHD-74 amendment was accepted by the Owner on 2026-12-24 (KHD-76); separate server implementation authorization remains mandatory; WP-1 accepted boundary not enlarged; KHD-75 undisturbed. WP-2 implementation and server U-17 work are NOT AUTHORIZED; no implementation, repository modification, test, CI or deployment is authorized; all seven release gates remain unchanged and open. All Owner decisions, Telegram login requirements (primary Telegram; optional email magic link fallback; independent Telegram login without email incl ordinary login, invitation enrollment, Bot API listener disabled), credential cookie and five-code UI exemption are preserved.

**Owner adjudications incorporated (U-17 R2 OD-01..OD-04; distinct from original A2-3 OD-01..OD-07; no original decision rewritten).**

- **OD-01:** distinct negotiated `string-v1-continuity` form preserving `string-v1`; closed 23-entry register (21 + profile GET/PATCH), explicit attachment exclusion, distinct applied confirmation/root guard/`s2~`, older rejection before side effects (corrected precedence Contract §3.12.2/§4.9); older profile-route exception: older legacy/exact GET profile may return unconfirmed 200, PATCH profile rejects unknown root with 400 `invalid_request` before any profile change.
- **OD-02:** old legitimately authenticated requests may complete under old session; cancellation not promised; never auto-resend or attribute; superseded responses, stale successes/errors and out-of-order handling per Contract §8.2/§12.5.
- **OD-03:** independent server key material; accepted F03 design preserved; config expansion design-only.
- **OD-04:** unresolved Shopping creation (full or aged) blocks only **distinct** new Shopping-list creations within current owner same-tab context; it does not block the original admitted dispatch or permitted deliberate same-key recovery with original key/immutable payload; unrelated operations available.

**Owner decision R3-OD-01 — profile PATCH mutation recovery: ACCEPTED for design only (2026-12-24).** The Owner accepted the R3 proposal for design only: retain `PATCH /api/profile` in the continuity register (route 23) and use the shared mutation-recovery lifecycle — `mutation_recovery` resource `{"type":"profile"}`, operation `"profile_update"`, common envelope only, **no private profile payload or key values**, shared 8-slot capacity and 6h aging to an uncertainty indicator, no automatic retry, reconciliation through authoritative `GET /api/profile`, and a conflict predicate blocking a distinct new `profile_update` while unresolved; authoritative profile read remains available. Implementation remains not authorized; legacy/`string-v1` profile behavior remains unchanged.

**R4 remediation mapping (F01/F02/F04/F06; F03/F05 CLOSED unchanged).**

- **F01 (R4 correction):** older-server profile exception reconciled everywhere: older legacy and older `string-v1` exact `GET /api/profile` may return unconfirmed 200; `PATCH /api/profile` rejects unknown `identity_format` root member with `400 invalid_request` before any profile change (unconfirmed); covered-route 14-class negotiation refusal unchanged; Contract §3.12.2/§4.9/§12.1/§12.3/§15; Architecture §9.5/§11; Scope §6.1 item10/AC-16/§6.7/U17-AC-14/22; all matrices/summaries/assertions reconciled.
- **F02 (R4 correction):** Contract §8.2 open gate/confirmedSeq at dispatch/application; latest accepted verification begun after private results arrived releases every eligible private result that arrived before it began (batch release); superseded outstanding verifications must not hold the gate; cold-F5 restoration of matching `hh.v2.<G>.pending`/`.mutations` after valid accepted marker G and expiry; cleanup follows Contract §8.2(6), including §8.2(6)(e) on cold start with no prior in-memory confirmed generation. Matching v2 namespaces and unrelated keys are preserved during cold-start cleanup; both acceptance cases added (Contract §11.8 26/27, U17-AC-24/25/26); §8.4/§11.5/§12.5/§13; Architecture §7.5/§8.3/§9.4/§9.5/§11; Scope §6.1 item13/AC-13/AC-24/U17-AC-10/11/17/18.
- **F04 (R4 correction):** Contract §11.3/§11.4 minimal non-private `intent` discriminator (`ordinary`/`bound`) retained in aged pending-turn indicators only; no question text/selection/baseline/key/consent/continuity/dispatch authority; §11.5.1 distinct ordinary and bound conflict predicates preserved with no conflict scope broadening; paired expiry acceptance cases added (§11.8 29/30; U17-AC-27); profile mutation kind/OD-04 scope unchanged (R3-OD-01 accepted design only); Architecture §8.3; Scope §6.1 item5/12/AC-11/AC-12/AC-23/U17-AC-12/13/23.
- **F05:** Contract §11.3 transition 5/§11.5.1 pending split/§11.6 ledger miss pin/§11.7/§11.8; Architecture §7.8/§8.3; Scope AC-11/AC-21/AC-22/AC-23/U17-AC-13/20/23. Fresh-question prerequisite restricted to ordinary ambiguous turn recovery; normal first submission and definitive pre-acceptance bound correction preserved; normal first-time Shopping creation with no unresolved Shopping record permitted; recovery ledger-miss first creation pinned exclusively to deliberate Shopping recovery.
- **F06 (R4 correction):** credential transport explicitly preserved via existing `Cookie` request header and `Set-Cookie` response header with unchanged cookie attributes; marker/diagnostic surfaces (`/auth/me` marker field, `X-HH-Session-Continuity`, errors, logs, correlation ids) prohibit credential copies/token/digest/raw session id; marker non-disclosure scoped to **error responses**; authenticated `GET /auth/me` 200 marker delivery preserved; Contract §4.6/§4.9/§5.3/§7.6/§12.4.1/§13; Architecture §9.4/§11; Scope AC-03/AC-24/U17-AC-07/08/16; legacy/string-v1 catalogue behavior, credential cookie and five-code UI exemption preserved.

**Closed route register / attachment handling.** Contract §3.12: 23 entries (21 covered + `GET/PATCH /api/profile`). Older-server profile-route exception: older legacy and older `string-v1` exact profile routes ignore identity headers; `GET /api/profile` may return an unconfirmed 200; `PATCH /api/profile` rejects the unknown `identity_format` root member with `400 invalid_request` before any profile change (unconfirmed). `GET /api/attachments/{attachment_id}` is explicitly excluded: cookie-authenticated read-only media, image element cannot send custom headers, no marker/form/applied confirmation/recovery/continuity evidence, ownership preserved from cookie with same 404 for other owner/expired/malformed, stale attachment DOM removed and late load/error events suppressed on generation change/logout/auth loss, `no-store`/`no-referrer`, actual browser evidence (class 5) required at WP-2 and A2-4/rollback (§3.12.1). `GET/POST/DELETE /api/telegram` link/unlink remain outside register and unchanged. All 15 mutation classes are enumerated in §3.12.2; unconfirmed writes remain ambiguous, never proof of refusal; no downgrade/auto retry.

**Server implementation boundary.** Continuity marker derivation/key config/guard/profile/PATCH guard and exact wire catalogue additions are server production changes outside WP-2 allowlist and outside accepted KHD-74 WP-1 boundary; the bounded KHD-74 amendment was accepted by the Owner on 2026-12-24 (KHD-76); separate server implementation authorization remains mandatory before WP-2 relies on them. A3-WP1-AC-16 remains unchanged (no schema/migration/model/new flag/dependency/default change); two key env settings design-only; no existing default changed. F03 accepted design preserved.

**Catalogue, UI, credential transport/cookie, legacy preservation, canonical marker.** Credential transport remains exclusively the existing `Cookie` request header and `Set-Cookie` response header (unchanged cookie attributes; no new cookie); marker and diagnostic surfaces never carry credential copies (cookie value, token, digest or raw sessions.id). New codes are exact/continuity catalogue only: `session_continuity_mismatch` 409 message `Сессия изменилась. Обновите страницу.`, `retryable:false`, no retry fields; `continuity_unavailable` 503 message `Проверка сессии сейчас недоступна. Попробуйте еще раз чуть позже.`, `retryable:true`, no retry fields; both with applied `X-HH-Identity-Format-Applied: string-v1-continuity`, `Vary: X-HH-Identity-Format`, `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Correlation-ID: hh-<16 lowercase hex>`, no marker/key/raw value; no new UI copy, mismatch triggers fresh `/auth/me`, unavailable uses existing generic unavailable surface; five-code UI exemption preserved. Legacy and `string-v1` catalogue messages/status/retry/headers unchanged. Credential cookie unchanged (existing sole session cookie, no new cookie); authenticated `/auth/me` 200 marker delivery preserved; marker non-disclosure applies to error responses (error responses never echo marker/key/credential copies). Canonical marker literal examples corrected to a 43-character canonical base64url MAC.

**U-17 continuity-marker acceptance criteria (separate `U17-AC` set; not added to or renumbering the 73 WP criteria; counted outside 24/24/25).** Five-code UI exemption preserved.

| ID | Criterion |
|---|---|
| U17-AC-01 | `/auth/me` 200 for live session with valid key config returns exact `session_continuity` `c1.<key_id>.<43-character canonical base64url MAC>` alongside unchanged `user_id`/`session_expires_at`, no-store/no-referrer; 401/503/login/static/error/cookies carry none; `string-v1`/legacy clients unaffected. |
| U17-AC-02 | **Independent Telegram login without email (ordinary):** email login unconfigured/disabled and no email identity/link; ordinary Telegram OIDC login no additional login interaction; `/auth/me` valid marker; continuity-form matching guard succeeds; F5 same-generation restoration; second Telegram login gives different marker and affected prior generation records fail closed/cleaned per authorized scope. |
| U17-AC-03 | **Invitation enrollment without email:** `/auth/invite/start` + Telegram callback links/enrolls invited user without email; session/marker/continuity/F5/cleanup identical; invitation regression green. |
| U17-AC-04 | **Ordinary Telegram login with Bot API listener disabled:** Telegram OIDC works when bot listener/token absent/disabled; no bot-listener dependency; marker valid; continuity form/F5 identical; Telegram primary preserved. |
| U17-AC-05 | **Email magic-link optional fallback:** Telegram unavailable/unconfigured email login works independently identical marker; both configured each login new session/new marker; logout/login changes marker; no cross-method continuity shortcut. |
| U17-AC-06 | **No additional login interaction:** no prompt/screen/consent/cookie/endpoint/dependency/user step; no new UI copy; five-code UI exemption preserved. |
| U17-AC-07 | **Non-authenticating/auth guarantees/cookie:** marker alone 401; missing/malformed/mismatch with valid cookie refuses no side effect; correct marker grants nothing beyond cookie; logout/revocation/withdrawal/disablement/expiry/provenance/expected-user/Origin/CSRF/cookie attributes/no-store/no-referrer/error precedence unchanged; credential transport preserved exclusively via existing `Cookie`/`Set-Cookie` headers with unchanged cookie attributes, no new cookie. |
| U17-AC-08 | **No secret exposure:** marker/diagnostic surfaces (`/auth/me` marker field, `X-HH-Session-Continuity`, error responses, logs, correlation ids, URLs, analytics) never contain cookie value/token, `token_hash`, raw sessions.id or continuity key; marker differs; constant-time; duplicate/coalesced/malformed rejected; proxy redaction verified; authenticated `/auth/me` 200 marker delivery preserved; marker non-disclosure scoped to error responses; credential Cookie/Set-Cookie transport unchanged. |
| U17-AC-09 | **F03 accepted design preserved (CLOSED):** independent key derivation/config, canonical session/UUID encoding, key id/key validation, absence/partial/malformed (`503 continuity_unavailable`, `/auth/me` omission), no cookie-verifier reuse; restart stability/replica consistency; rotation changes markers and definite new marker cleanup fail-closed, no dual-key acceptance. |
| U17-AC-10 | **Open gate/confirmedSeq/batch release/fail-closed:** open verification gate and `confirmedSeq == latest begun verificationSeq` at dispatch/application; latest accepted verification begun after private results arrived releases every eligible private result that arrived before it began (batch release); superseded outstanding verifications must not hold gate; `/auth/me` lower seq superseded decides nothing, never advances confirmedSeq/opens gate/releases results/deletes; temporary failure holds/withholds without cleanup; markerless older-backend 200 withholds without destructive cleanup (inert/undeleted), disables continuity form, never fabricates; `409` alone stale evidence; cleanup follows Contract §8.2(6), including §8.2(6)(e) on cold start with no prior in-memory confirmed generation. |
| U17-AC-11 | **Session replacement/races:** old-cookie requests may complete OD-02; new-cookie refused 409 before side effect; replacement after verification; stale success/error discarded; out-of-order never overwrites newer; response application is bound to generation, verification, `confirmedSeq` and operation identity; no auto resend/re-key/attribution; new generation authoritative reads; no old restore; warm cleanup follows Contract §8.2(6)(a)–(b) and cold-start cleanup follows Contract §8.2(6)(e). |
| U17-AC-12 | **F5/storage lifecycle:** same-generation F5 restores permitted states after expiry processing/open gate; expiry before restoration/disclosure/dispatch after suspension; eight slots total across all stores; mixed full/aged containers incl profile_update; namespace cleanup authorized/scope; item position 5 round-trip; OD-04 distinct hold; no dispatch authority from reserved/unresolved/expired/indicator; markerless/temp/superseded withhold no destructive cleanup. |
| U17-AC-13 | **Recovery semantics F05:** ordinary ambiguous recovery read-only; bound recovery independently evidenced stored turn/original key+normalized text/recipe+consent omitted/absent row refused/no bound-to-ordinary fallback; normal first-time Shopping creation with no unresolved Shopping record remains permitted; recovery deliberate same-key original key/immutable payload, ledger miss first creation pinned exclusively deliberate; replay/mismatch/tombstone/expired/unknown; no auto resend/fresh key; fresh-question prerequisite ordinary-only; normal first submission and definitive pre-acceptance bound correction preserved; profile reconcile authoritative GET/no payload/no retry (Owner decision R3-OD-01 ACCEPTED for design only). |
| U17-AC-14 | **Mixed-version/rollback 15 classes/refusal precedence:** all 15 classes in Contract §3.12.2 actual legacy/old-`string-v1` pre-side-effect evidence with corrected precedence (covered routes: older `string-v1` rejects at negotiation 400 unsupported_identity_format before route/expected/body/path/side effect/no applied; legacy strict/UUID before mutation unconfirmed; **older profile-route exception:** older legacy/old-`string-v1` exact `GET /api/profile` may return unconfirmed 200 and `PATCH /api/profile` rejects unknown `identity_format` root member with 400 `invalid_request` before any profile change, unconfirmed); unconfirmed writes ambiguous not proof; old client/new backend unchanged; new client/old backend withholds/fails closed no downgrade; backend-change rejection; reads unconfirmed rejected; excluded attachment ownership/stale DOM/browser evidence; Telegram link/unlink excluded; rollback Level1/2/profile handling verified. |
| U17-AC-15 | **Evidence/governance:** server marker work separately authorized; separate bounded KHD-74 amendment; KHD-75 undisturbed; no schema/migration/model/new flag/dependency/default change; WP counts 24/24/25 = 73 preserved; seven gates unchanged; no implementation; profile record under Owner decision R3-OD-01 ACCEPTED for design only; F03 accepted design preserved. |
| U17-AC-16 | **Catalogue/UI/exact wire/credential transport F06:** exact messages/retryability/retry fields/headers/applied confirmation/error precedence per Contract §4.9/§5.2/§5.3; `session_continuity_mismatch` 409 `Сессия изменилась. Обновите страницу.` retryable false no retry fields; `continuity_unavailable` 503 `Проверка сессии сейчас недоступна. Попробуйте еще раз чуть позже.` retryable true no retry fields; both applied `string-v1-continuity` on post-selection; UI mismatch fresh `/auth/me`/no new copy, unavailable existing generic surface/no new copy; legacy/string-v1 catalogue/five-code exemption preserved; credential transport exclusively existing `Cookie`/`Set-Cookie` headers unchanged; marker/diagnostic surfaces carry no credential copies; error responses never echo marker/key/credential copies; authenticated `/auth/me` 200 marker delivery preserved; canonical marker examples corrected. |
| U17-AC-17 | **Open gate and latest accepted verification batch release (F02):** at dispatch/application gate open and `confirmedSeq == latest begun verificationSeq`; latest accepted verification begun after private results arrived releases every eligible private result that arrived before it began; a verification begun before a result cannot release it; superseded outstanding verifications must not hold gate, delay release, advance confirmedSeq or release results. |
| U17-AC-18 | **Unified cleanup authorization and scope (F02):** Contract §8.2(6) governs cleanup. Verify the affected prior confirmed generation in warm replacement and auth-loss cases under §8.2(6)(a)–(b). Verify both cold-start cases without a prior in-memory confirmed generation under §8.2(6)(e) and U17-AC-25. Failed owner, continuity or schema validation alone does not authorize destructive cleanup. Verify that a markerless older backend, `continuity_unavailable`, temporary failure, superseded verification, `409` alone, an unconfirmed response and cleanup failure leave storage intact. |
| U17-AC-19 | **Profile PATCH mutation recovery (Owner decision R3-OD-01 ACCEPTED for design only):** `PATCH /api/profile` retained in continuity register; `mutation_recovery` resource `{"type":"profile"}`, operation `profile_update`, common envelope only, no private profile payload/keys/values, shared 8 slots, 6h aging to uncertainty with resource profile/operation profile_update, no automatic retry, authoritative `GET /api/profile` reconciliation, distinct profile_update blocked while unresolved; implementation not authorized. |
| U17-AC-20 | **OD-04 hold scope:** full/aged Shopping creation blocks only distinct new Shopping-list creation in current owner same-tab context when an unresolved record exists; normal first-time Shopping creation with no unresolved Shopping record remains permitted; never blocks original admitted dispatch under original key or permitted deliberate same-key recovery with original key/immutable payload; aged indicator has no key/payload so no same-key recovery remains but never retroactively blocks original dispatch; unrelated operations available. |
| U17-AC-21 | **Attachment exclusion/ownership/stale DOM/browser evidence (F01):** excluded attachment media route cookie-authenticated read-only bytes, no custom header/marker/applied confirmation/recovery/continuity evidence, no path/query variant; ownership cookie-only same 404 other owner/expired/malformed; generation/logout/account/auth-loss removes rendered attachment DOM and suppresses late load/error; no-store/no-referrer; actual browser evidence class 5 at WP-2 and A2-4/rollback; old/new/rollback identical. |
| U17-AC-22 | **15 mutation classes/refusal matrix/unconfirmed writes (F01/F06):** all 15 classes individually enumerated/matrixed in Contract §3.12.2 and AC-16; agreed guard order Origin → authentication → negotiation → X-Expected-User → continuity guard → remaining route checks; older exact covered-route negotiation refusal `400 unsupported_identity_format` before route/body/path/no applied; **older profile-route exception:** older legacy/old exact `GET /api/profile` may return unconfirmed 200 and `PATCH /api/profile` rejects unknown root member with `400 invalid_request` before any profile change (unconfirmed); legacy strict/UUID before mutation unconfirmed; unconfirmed write remains ambiguous not proof of refusal, no auto retry/fresh key/downgrade, authoritative-read reconciliation; exact wire corpus tested. |
| U17-AC-23 | **F05 scope preservation (CLOSED, unchanged):** fresh-question prerequisite restricted to ordinary ambiguous turn recovery; normal first submission unaffected when no unresolved ambiguous record; definitive pre-acceptance bound correction same marked key/corrected current consent under A2-1 preserved; normal first-time Shopping creation with no unresolved Shopping record permitted; recovery ledger-miss first creation pinned exclusively to deliberate Shopping recovery with original key/immutable payload; no automatic/automatic-flow creation. |
| U17-AC-24 | **Cold-F5 restoration of matching namespaces (F02):** cold F5/fresh page starts gate closed; first valid accepted `/auth/me` 200 with marker G sets sessionGeneration/confirmedSeq and opens gate; after expiry processing restore only `hh.v2.<G>.pending`/`.mutations` passing owner/provenance/schema (ordinary read-only, eligible bound marked-key recovery with independent stored turn, deliberate Shopping recovery, etc.); no auto dispatch; matching v2 records and unrelated storage keys preserved; cold-start cleanup follows Contract §8.2(6)(e) and is verified by U17-AC-25; other namespaces not restored/disclosed. |
| U17-AC-25 | **Cold-F5 cleanup (F02):** with no prior in-memory confirmed generation, verify both cleanup cases authorized by Contract §8.2(6)(e) after a valid accepted cold-start marker. Among v2 namespaces, removal is limited to definitively foreign known namespaces. When independent continuity evidence is absent, the known `hh.pending.v1` key is removed without reading, restoring or rebinding its payload. Matching v2 namespaces, malformed or unknown keys and unrelated keys are preserved. Temporary, markerless and superseded outcomes only withhold. |
| U17-AC-26 | **Latest accepted verification batch release and superseded gate (F02):** one latest accepted verification begun after several private results arrived releases every eligible private result that arrived before it began; superseded outstanding verifications must not hold the gate/prevent release/advance confirmedSeq/authorize cleanup; pre-arrival verification cannot release a result. |
| U17-AC-27 | **Paired expiry ordinary/bound pending (F04):** aged ordinary pending indicator retains `intent:"ordinary"` only as minimal non-private discriminator preserving ordinary distinct-new-question prerequisite; aged bound pending indicator retains `intent:"bound"` only, imposes no ordinary prerequisite, permits no bound-to-ordinary fallback, no same-key recovery from aged indicator, no conflict scope broadening; both no text/selection/baseline/key/consent/continuity/protocol/payload/dispatch authority. |

**Assertion-to-acceptance-gate mapping (F06).**

| Assertion group | Evidence class | Acceptance gate |
|---|---|---|
| Server marker derivation/key config/guard/refusal precedence/exact wire messages/retryability/retry fields/headers/applied confirmation (F03 design preserved; F06) | static/raw actual HTTP/local (1/3), actual legacy/old-exact artifact (6) | **Separate bounded server implementation authorization/acceptance gate** (prerequisite to WP-2; not WP-1 accepted boundary and not WP-2 implementation) |
| Server mixed-version refusal matrix for all 15 mutation classes incl older profile-route exception (GET unconfirmed 200; PATCH 400 invalid_request before any profile change); old legacy/old exact negotiation vs strict rejection; legacy cookie ownership | actual legacy/old exact artifacts + local HTTP/DB (3/4/6) | **Separate server gate**; rollback/operational proxy evidence in A2-4 (classes 7/8) |
| Client storage schema/capacity/aging/conflicts incl profile_update, aged pending intent discriminator/paired expiry (F04), OD-04 distinct hold, recovery semantics/F05, generation/open-gate/confirmedSeq/batch release/superseded gate/cold-F5 restoration/foreign-known cleanup and conclusive cold-F5 known-v1-key removal/withhold (F02) | JS/HTTP loopback/paired decoder (2/3), actual browser storage/F5/duplicate/history (5) | **WP-2 acceptance gate** (paired actual HTTP server/client conformance; no re-opening WP-1) |
| Attachment exclusion/ownership/stale DOM/late load-error suppression/browser rendering | rendered browser class 5; actual legacy/rollback artifact classes 6/7; proxy 8 | **WP-2 browser evidence** for client exclusion/reset; **WP-3 regression** rendered workspace; **A2-4** integrated/rollback/proxy qualification |
| Independent Telegram login without email (ordinary, invitation enrollment, Bot API listener disabled), email magic-link fallback, auth/cookie regression | actual HTTP/auth flows (3/4) + browser F5/marker flow (5) | **Separate server auth gate** actual HTTP + existing auth regression; **WP-2** client marker/continuity/F5 gate; **A2-4** integrated release |
| Profile PATCH mutation recovery (no payload, shared capacity/aging, authoritative GET reconciliation, no retry) | JS/actual HTTP (3), local storage/browser (5) | **Owner decision R3-OD-01 ACCEPTED for design only**; **WP-2 acceptance** plus **separate server profile guard gate** |
| Rollback/proxy/mixed-version 15-class evidence, old/new artifacts | actual legacy/old exact/rollback artifacts (6/7), operational proxy (8) | **WP-2** actual mixed-version/backend-change local evidence + **A2-4** selected rollback artifact/proxy qualification |


---

## 10. Verification architecture

### 10.1 Evidence classes (OD-07)

1 static; 2 mocked; 3 actual HTTP/local; 4 local DB; 5 rendered browser; 6 actual legacy artifact; 7 actual rollback artifact; 8 operational proxy/routing; 9 Production release rehearsal. Lower classes do not substitute. Local development uses isolated fixtures; Production is not required.

### 10.2 Fixtures

Contract §6.5 corpus; alias pair raw JSON; Favorite versions `0/1/2147483645/2147483646/2147483647/2147483648` and string; Shopping positions `-1/0/99/100` and source-shorter-than-index; reset zero/safe max/adjacent.

### 10.3 Required areas

Legacy; negotiation/confirmation; precedence; exact DTO/errors; grammar/ranges; aliasing; ordering/pagination; Favorite/Shopping identity; bound lifecycle; read-only completed retrieval; ambiguous writes; retention/lookup; pending v1/v2; full/minimal ambiguity; account isolation; storage unavailable; duplicate tabs; paired assets; mixed-version; actual rollback; proxy; flags/Reader disabled; freshness; workspace/accessibility; Web/Telegram regression.

### 10.4 AC-01…AC-14 mapping

| AC | Requirement (Owner-corrected) | WP criteria | Method | Gate |
|---|---|---|---|---|
| AC-01 | Legacy status/body/UUID/path/query/counts/versions/operations; default Reader **omits both measure members**; leading-zero paths/replay/empty 204. | WP1-01, WP2-18 | HTTP+regression | WP-1/2 |
| AC-02 | One confirmation; malformed/unsupported/duplicate/coalesced; `Vary`/no-store; unrelated routes; turn-status exact-only; malformed/repeated/coalesced confirmations. | WP1-02/03, WP2-01/03 | HTTP+JS raw | WP-1/2 |
| AC-03 | Origin/title/auth/expected-user/path/query/body/ownership combinations; codes/no mutation/neutral diagnostics. | WP1-04/05 | HTTP+two users | WP-1 |
| AC-04 | Raw-byte identity DTO/error incl. 201/200/consent; ordinary numerics numeric; **independent canonical/annotation gates mapped to the workspace criterion**, not merely serialization. | WP1-24, WP2-20, WP3-23 | Raw-byte HTTP + paired decoder + workspace | WP-1/2/3 |
| AC-05 | Boundaries; numeric P; `-1`; version domains; both ceilings; R>S/B>B handling; actual DB constraint evidence. | WP1-06/18/19/21 | Unit+HTTP+DB | WP-1 |
| AC-06 | Alias pair distinct through parse/key/DOM/merge/pagination/source; ascending distinct page IDs, strictly decreasing cursors; cursor=oldest; no gaps/dupes; wrong type/tuple rejected; **source consumers, not Reader navigation alone**. | WP1-24, WP2-04/05/20, WP3-05 | Browser+HTTP+paired decoder | WP-1/2/3 |
| AC-07 | Adjacent source/position selects the intended row; numeric index/version/`-1`; source variants; **immutable captured Favorite version; stale no overwrite (CAS)**; ledger first-creation/replay/payload-mismatch/tombstone; these selection/version/CAS/ledger assertions are explicit in WP2-06/07, not only guard tests; favorite/shopping consumers. | WP1-19/21, WP2-06/07 | HTTP+DB | WP-1/2 |
| AC-08 | Ownership/consent (equality included)/stale refusal without key consumption/terminal/superseded/source loss/lease/replay Reader off; binding/status/**provider-call count** through the exact path; **bound UI obligations map to WP3-20/21**. | WP1-11/13/17, WP2-09, WP3-20/21 | A2-1+DB+workspace | WP-1/3 |
| AC-09 | Loss **before acceptance and after acceptance**; no new key/cross-protocol/conflict; read-only completed retrieval; **recording, expiry, capacity, conflict blocking, no unsafe retry**; non-idempotent no auto resend. | WP1-12, WP2-03/10/11/21/23 | Loopback+JS loss+HTTP | WP-1/2 |
| AC-10 | v1/v2 single Contract §11 schema incl profile_update (Owner decision R3-OD-01 ACCEPTED for design only), no v2 b; advisory/unsafe baseline; malformed/unknown quarantine; old assets ignore v2; separate legacy/exact/continuity-form readers; original-protocol fencing; F5/expiry-before-restore; cold-F5 matching restoration/foreign-known cleanup and conclusive cold-F5 known-v1-key removal/withhold; duplicate/copied tab; storage/cleanup failure; logout/account; silent replacement; generation/open-gate/confirmedSeq/batch-release/superseded-gate/stale/out-of-order/temp/markerless-cleanup-scope races; OD-04 distinct hold; aged pending intent discriminator/paired expiry; attachment exclusion/ownership/stale DOM/browser evidence; bound never ordinary; independent Telegram login without email. | WP2-08/13/14/24 + U17-AC-01..27 | Browser+two users+HTTP | WP-2; separate server auth; A2-4 browser/rollback |
| AC-11 | **WP-1:** actual legacy rejection and isolated DB side effects for every mutation class. **WP-2:** actual mixed versions, backend switch after read before **each of all 15 closed mutation classes** enumerated in Contract §3.12.2 (conversation create/title/delete, ordinary turn, bound turn, Favorite save/edit/delete, Shopping-list create/status/delete, Shopping-item add/edit/delete, profile update), corrected refusal precedence incl older profile-route exception (older GET profile unconfirmed 200; older PATCH profile 400 `invalid_request` unknown-root before any profile change), unconfirmed writes ambiguous, old client/new backend, new client/old backend withhold/fail-closed, lost-response recovery, pairing, privacy. **Separate server authorization:** continuity marker/form/exact wire/refusal matrix server evidence. **A2-4:** selected rollback artifact and deployment proxy/routing. | WP1-09/10, WP2-15/16 + U17-AC-14/21/22 | Local HTTP/DB + actual artifact + proxy | WP-1/2 + separate server + A2-4 |
| AC-12 | **All four generation×Reader combinations**; ordinary chat/profile/Favorites/Shopping/default read; continuity-form profile GET/PATCH in register (profile PATCH record under Owner decision R3-OD-01 ACCEPTED for design only) and attachment media route explicitly excluded/cookie-only with ownership/stale DOM/browser evidence; Reader-disabled matrix; source glass/profile revision/stale annotations mapped to WP3-22/23; continuity form/marker independent of Reader flags. | WP1-14, WP3-10/15/22/23 + U17-AC-01..27 | HTTP+JS+workspace+browser | WP-1/3 + separate server + A2-4 integration |
| AC-13 | Current-conversation; single controller; restoration/reauth + continuity; runtime Back/Forward; mobile/desktop; **rendered draft and reading-position continuity**; drafts/pending; runtime source-glass; **no write on open/close/restore/navigation**. | WP3-01…25 | Rendered browser | WP-3 |
| AC-14 | Focused protocol/rollback + affected regression + **independent audit + targeted remediation and independent re-audit, as applicable to findings + final regression on the accepted candidate**, with package-specific audit/remediation/re-audit/final-regression explicit for WP-1/2/3 and no package acceptance evidence deferred to A2-4; A2-4 adds integrated/release evidence; runner/dialect/fixtures/counts/skips/baseline/candidate fingerprints/artifacts; raw/browser vs mocked; skipped ≠ PASS. | WP1-17/20, WP2-18/19, WP3-17/19 | pytest/Node+audit | WP-1/2/3 per package + A2-4 integration |

### 10.5 Gate allocation

WP-1: server parser/DTO/raw HTTP/guard/DB evidence with explicit request fixtures (including M-width/M-max history behavior), local decoded path/guard behavior, actual legacy rejection and isolated DB no-side-effect for every covered mutation class. WP-2: exact client decoder and `BigInt` arithmetic, malformed-response state rejection, paired server/client conformance, actual mixed versions, backend change after capability before each of all 15 closed mutation classes, lost-response/GET-then-purge recovery, paired assets, continuity-form client open-gate/confirmedSeq/batch-release/superseded-gate/cold-F5-restoration-foreign-cleanup-v1-key-removal/cleanup-scope/race gate, storage capacity/expiry/conflict/recovery incl profile_update (Owner decision R3-OD-01 ACCEPTED for design only) and aged pending intent discriminator/paired expiry and account/storage privacy, credential Cookie/Set-Cookie/error-scope/attachment stale DOM browser evidence. Separate server authorization: continuity-aware form negotiation/guard, independent-key marker derivation/config/redaction (F03 closed design preserved), exact wire messages/retry/headers/applied confirmation/refusal precedence incl older profile-route exception, 15-class mixed-version server evidence, credential non-copy/error-scope server evidence, attachment ownership/server behavior. WP-3: rendered workspace/accessibility/focus/reading position/composer/freshness/navigation + attachment DOM stale invalidation regression. A2-4: selected rollback artifact, deployment proxy/routing, integrated and operational release evidence, seven gates, attachment browser/rollback/proxy qualification. Static or mocked evidence cannot substitute for required actual evidence; browser evidence class 5 required for attachment exclusion/stale DOM; Production not local prerequisite. U-12 remains outstanding.

---

## 11. Governance and release restrictions

Seven gates open: rollback artifact; disposable-copy migration/rollback rehearsal; schema 0015 recovery rehearsal; migration/object-contract/operational-checkout consistency; model-specific context/provider error; KHD-50; KHD-29. KHD-50 FIX-01 24/6; HH-REL-01 not inherited; Playbook proposals PROPOSED; Owner-only Git; Production unchanged; 0015 unapplied; WP-2 storage portion FROZEN / OWNER ACCEPTED (2026-12-24, KHD-76, bounded KHD-74 amendment) and IA-F03 CLOSED at the normative/documentary level; WP-2 implementation and server U-17 work NOT AUTHORIZED; no implementation authorization.

---

## 12. Traceability

This section is the decision-to-work-package crosswalk required by IA-F11. It replaces the earlier references to nonexistent subsections. Registration of an identifier here is not proof of substantive preservation; the normative text in the Contract and Architecture Lock controls.

### 12.1 Original 35 decisions → work packages

| Decision | Primary WP | Where expressed |
|---|---|---|
| PD-01 recipe-first desktop / secondary collapsible | WP-3 | Arch §7.2; WP3-01 |
| PD-02 one active Reader recipe | WP-3 | Arch §7.2; WP3-02 |
| PD-03 bounded session navigation / forward truncation | WP-3 | Arch §7.4; WP3-05 |
| PD-04 canonical primary / informal Russian | WP-3 | Arch §7.9; WP3-03 |
| PD-05 source glass 50–1000 ml | WP-3 | Arch §7.11; WP3-04/14 |
| PD-06 composer engagement | WP-3 | Arch §7.6; WP3-07/20 |
| PD-07 same-tab restoration | WP-3 (WP-2 continuity gate) | Arch §7.5; WP3-06/24 |
| PD-08 mobile fullscreen | WP-3 | Arch §7.2, §2.4; WP3-08 |
| PD-09 graceful degradation | WP-3 | Arch §7.9–7.10; WP3-10 |
| PD-10 non-blocking conversation | WP-3 | Arch §7.6; WP3-09 |
| PD-11 conversation-independent access deferred | WP-3 | Arch §7.8; WP3-15 |
| PD-12 Reader not Cooking Mode | WP-3 | Arch §7, §10; WP3-15 |
| AD-01 exact string identity | WP-1/WP-2 | Contract §2–§9 |
| AD-02 separate selection/intent/binding | WP-3 | Arch §7.3 |
| AD-03 independent validity gates | WP-1/WP-3 | Arch §7.9; Contract §8.4 |
| AD-04 client freshness | WP-3 | Arch §7.9; WP3-22 |
| AD-05 versioned pointer/revalidation | WP-3 (WP-2 gate) | Arch §7.5; WP3-06 |
| AD-06 one workspace/controller | WP-3 | Arch §7.1/7.2; WP3-12 |
| AD-07 bounded current-conversation context | WP-3 | Arch §7.8; WP3-20 |
| AD-08 Favorites/Shopping reuse + safe removal | WP-2/WP-3 | Arch §7.8; WP2-06/07; WP3-11/25 |
| AD-09 independent flags/degradation | WP-1/WP-3 | Arch §7.10; WP1-14; WP3-10 |
| AD-10 ephemeral source glass | WP-3 | Arch §7.11; WP3-14 |
| D01 negotiation/no downgrade | WP-1/WP-2 | Contract §4 |
| D02 canonical decimal/controlled harmonization | WP-1 | Contract §2/§6 |
| D03 closed coverage/no general modernization | WP-1/WP-2 | Contract §3 |
| D04 compatibility/fail-closed recovery | WP-1/WP-2/WP-3 | Contract §10–§12 |
| D05 staged gates | All | §4, §9 |
| TD-01 headers/capability/covered routes | WP-1/WP-2 | Contract §4–§5 |
| TD-02 domains/positions/cursors | WP-1/WP-2 | Contract §2/§3/§6 |
| TD-03 both ceilings | WP-1/WP-3 | Contract §2/§9; Arch §9.1 |
| TD-04 guards/gate allocation | WP-1/WP-2; A2-4 qualification | Contract §7; Arch §9.2 |
| TD-05 turn-status/read-only recovery | WP-1/WP-2; bound UX WP-3 | Contract §10–§11; Arch §8 |
| TD-06 no third flag | WP-1/WP-3 | Arch §9.3 |
| TD-07 tiered rollback/continuity | WP-2; A2-4 qualification | Contract §12; Arch §9.4 |
| TD-08 ambiguity/Shopping recovery | WP-2 | Contract §11; Arch §8.3 |

### 12.2 Adjudications and the Owner recovery decision

| ID | Subject | WP |
|---|---|---|
| OD-01 | Ambiguity storage/lifecycle (refined by IA-F03: same-tab capacity, allowlist, mandatory Shopping) | WP-2 |
| OD-02 | Rollback privacy | WP-2; A2-4 qualification |
| OD-03 | Read-only completed-result retrieval | WP-1; client consumption WP-2 |
| OD-04 | Exact numeric version domains | WP-1 |
| OD-05 | Paired assets in WP-2 | WP-2; WP-3 regression |
| OD-06 | Provisional presentation parameters | WP-3 |
| OD-07 | Verification gates and bounded persistence access | All |
| **IA-F01-OD-01** | Read-only ambiguous ordinary recovery; no atomic existing-turn-only mechanism | WP-1 (projection/semantics), WP-2 (client), WP-3 (bound UX) |

### 12.3 All 39 findings → documents and packages

| Family | IDs | Contract section | Primary WP | State |
|---|---|---|---|---|
| IPD | F01–F08 | §16.3 | WP-1/2/3; A2-4 evidence | open where runtime evidence is required |
| TEYA-IPD | F01–F06 | §16.4 | WP-1/2/3 | open where runtime evidence is required |
| TEYA-DL | F01–F11 | §16.5 | WP-1/2/3; A2-4 | open where runtime evidence is required |
| **IA** | **F01–F12** | §16.6 | see §16.6 rows | **IA-F01, F02, F04–F12 verified by IA-01-R3; IA-F03 CLOSED at the normative/documentary level (R8 Owner accepted 2026-12-24, KHD-76) — F03 and F05 CLOSED unchanged; F01/F02/F04/F06 corrected and accepted; R3-OD-01 ACCEPTED for design only; WP-2 implementation and server U-17 work NOT AUTHORIZED** |
| **IA-R1** | **F01–F02** | §16.6.1 | see §16.6.1 rows | **verified by IA-01-R3** |

IA-01-R3 independently verified 13 of the 14; IA-F03 is CLOSED at the normative/documentary level by the Owner's R8 acceptance on 2026-12-24 (KHD-76). No finding is waived or downgraded.

### 12.4 AC-01…AC-14 → criteria

The corrected mapping is §10.4. Every original IPD criterion remains measurable; the mapping now distinguishes:
- local foundational evidence (WP-1/WP-2) from operational proxy/artifact qualification (A2-4);
- independent canonical and annotation validity (WP-3) from serialization (WP-1);
- server history-contract verification (WP-1) from client successor/recovery logic (WP-2) and rendered workspace verification (WP-3).

### 12.5 WP criteria review

All **66** R2 criteria were reviewed (WP-1 22, WP-2 20, WP-3 24). Stable IDs are preserved. Added criteria address substantive gaps only:

- WP-1 +2: AC-23 error/body wire shape; AC-24 raw HTTP shape evidence (the paired exact decoder is a WP-2 criterion) → 24 criteria.
- WP-2 +4: AC-21 ordinary read-only recovery; AC-22 bound recovery; AC-23 storage lifecycle/conflict; AC-24 continuity fail-closed → 24 criteria.
- WP-3 +1: AC-25 captured-target Favorite removal → 25 criteria.

R3 refined without renumbering: WP1-09/11/12/13/22; WP2-13/14/19; WP3-05/06/11/19/21/22/24. R4 refines further without renumbering: WP1-11/12/24; WP2-05/06/07/20; WP3-21/25; and the AC-04/06/07/12/14 crosswalk. R5 refines further without renumbering: WP1-24 and WP2-20 (the wire-registry cases and the `measures`/`source_glass_ml` distinction). R6 (IA-F03/U-17 R2 remediation), R7 (R3 targeted remediation) and R8 (R4 targeted corrections: F03/F05 CLOSED unchanged; F01 profile exception; F02 batch-release/superseded-gate/cold-F5; F04 pending discriminator/paired expiry; F06 credential Cookie/Set-Cookie and error-scoped non-disclosure) refine in place without renumbering: WP2-02/03/08/10/11/12/13/16/23/24; separate U17-AC-01..U17-AC-27 are outside the 73 WP criteria; no WP criterion ID added/removed/renumbered. Total criteria remain **73** (24/24/25); five-code UI exemption preserved unchanged.

### 12.6 Acceptance evidence requirements (IA-F11)

A package acceptance record must state: test runner and execution environment; actual database dialect/backend; fixture identity; passed/failed/errors/skipped counts; baseline and candidate identity; candidate fingerprints; stage-specific evidence; focused and affected suites; independent audit; targeted remediation; independent re-audit; final regression on the accepted candidate; and Owner-controlled Git/CI. A skipped requirement is never PASS. Creating a scenario file is not execution; scenarios must be registered through the existing `tests/js/run_scenarios.js`/`logic_scenarios.js` mechanism (conditional allowlist paths) and discovered by `tests/test_web_ui_logic.py`.

---

## 13. Unresolved register

| ID | Status | Detail |
|---|---|---|
| U-01 | EVIDENCE-SUPPORTED RESOLUTION | IPD supplied |
| U-02 | EVIDENCE-SUPPORTED RESOLUTION | 21 routes verified |
| U-03 | EVIDENCE-SUPPORTED RESOLUTION | AC map |
| U-04 | OWNER-ACCEPTED NORMATIVE (OD-01, refined by IA-F03) | same-tab 6h/8 + minimal indicator; allowlist |
| U-05 | EVIDENCE-SUPPORTED RESOLUTION | turn-status/read-only retrieval; independent expiry predicates |
| U-06 | EVIDENCE-SUPPORTED RESOLUTION | error envelope |
| U-07 | EVIDENCE-SUPPORTED RESOLUTION | favorites route/UUID |
| U-08 | OWNER-ACCEPTED NORMATIVE (OD-04) | version domains |
| U-09 | OWNER-ACCEPTED NORMATIVE (OD-05) + OPEN IMPLEMENTATION PARAMETER | WP-2 pairing/mechanism |
| U-10 | OWNER-ACCEPTED NORMATIVE (OD-06) + OPEN IMPLEMENTATION PARAMETER | 20 provisional/final WP-3 |
| U-11 | OWNER-ACCEPTED NORMATIVE (OD-02) + OPEN IMPLEMENTATION PARAMETER | Level 2 cleanup/mechanism |
| U-12 | OUTSTANDING RUNTIME EVIDENCE | actual legacy artifact/local HTTP/DB/mixed versions; deployment proxy A2-4 |
| U-13 | EVIDENCE-SUPPORTED RESOLUTION | 365-day/account-lifetime; three independent deadlines |
| U-14 | EVIDENCE-SUPPORTED RESOLUTION | read-only history algorithm; legacy parser width caveat |
| U-15 | EVIDENCE-SUPPORTED RESOLUTION | all 39 findings registered |
| U-16 | OWNER-ACCEPTED NORMATIVE (IA-F01-OD-01) | ambiguous ordinary recovery read-only; atomic existing-turn-only recovery deferred |
| U-17 | OWNER-ADJUDICATED TECHNICAL DESIGN (Option A; OD-01..OD-04) — R8 OWNER ACCEPTED 2026-12-24 (KHD-76); IA-F03 CLOSED AT NORMATIVE/DOCUMENTARY LEVEL; F03/F05 CLOSED UNCHANGED, F01/F02/F04/F06 CORRECTED AND ACCEPTED; WP-2 STORAGE FROZEN / OWNER ACCEPTED; WP-2 IMPLEMENTATION AND SERVER U-17 WORK NOT AUTHORIZED | continuity-aware form `string-v1-continuity` and independent-key non-authenticating marker (Contract §12.4.1); F03/F05 closed design preserved; R8 accepts F01/F02/F04/F06 corrections; R3-OD-01 ACCEPTED for design only (profile mutation recovery retained); Telegram primary incl. invitation and Bot API listener disabled, email magic link optional fallback; F5 preserved; bounded KHD-74 amendment accepted (KHD-76); separate server implementation authorization mandatory; KHD-75 unchanged; seven release gates open |
| U-18 | IA-F03 CLOSED AT NORMATIVE/DOCUMENTARY LEVEL (R8 OWNER ACCEPTED 2026-12-24, KHD-76); OTHER IA/IA-R1 FINDINGS VERIFIED BY IA-01-R3 | IA-F01…IA-F12 remediated in R3/R4/R5; IA-01-R3 verified 13 of 14; IA-F03 closed at the normative/documentary level by R8 Owner acceptance (KHD-76); no finding waived or downgraded |
| U-19 | OPEN IMPLEMENTATION PARAMETER | scenario registration via `run_scenarios.js`/`logic_scenarios.js` |
| U-20 | RELEASE-ONLY DECISION | stale legacy-tab high-ID policy; rollback artifact qualification |

**REQUIRED OWNER ADJUDICATION(S):** stale legacy high-ID release risk; U-12 evidence authorization; final U-10 values; Level 2 artifact qualification blocker if any; any U-17 continuity marker implementation or verification blocker; **R3-OD-01 (profile PATCH mutation-recovery extension) is ACCEPTED for design only (2026-12-24): `PATCH /api/profile` remains in the continuity register with the shared mutation-recovery lifecycle; implementation remains not authorized.** R8 is Owner accepted on 2026-12-24 (KHD-76): IA-F03 is CLOSED at the normative/documentary level and the affected WP-2 storage requirements are FROZEN / OWNER ACCEPTED; F03/F05 CLOSED unchanged and F01/F02/F04/F06 corrected and accepted; the bounded KHD-74 amendment is accepted; separate server implementation authorization remains mandatory; WP-2 implementation and server U-17 work NOT AUTHORIZED; KHD-75 undisturbed; all seven release gates open.

---

## 14. Owner acceptance record

**WP-1 BOUNDED NORMATIVE FREEZE — ACCEPTED / OWNER ACCEPT (2026-12-03, KHD-74).** The accepted scope is exactly the WP-1 Server Identity Foundation normative requirements in §9.1.B. At KHD-74 the WP-2 storage portion remained **NOT FROZEN** (IA-F03 MAJOR OPEN); under the bounded KHD-74 amendment accepted by the Owner on 2026-12-24 (KHD-76; IA-F03 R8), the affected WP-2 storage requirements are **FROZEN / OWNER ACCEPTED** and IA-F03 is **CLOSED at the normative/documentary level**. Implementation, persistence-helper modification, migration, activation, deployment and release remain **NOT AUTHORIZED**; WP-2 implementation and server U-17 work remain **NOT AUTHORIZED**; the A2-3 package remains **NOT IMPLEMENTED / NOT RELEASED**; KHD-75 is unchanged; all seven release gates remain open. No finding is waived or downgraded. The freeze attaches only to the accepted WP-1 normative requirements; traceability and historical evidence records are not thereby made immutable implementation requirements. This is Owner normative acceptance only; it is not source-implementation authorization, implementation acceptance or Production release authorization. WP-1 implementation requires a subsequent explicit Owner authorization.

**BOUNDED KHD-74 AMENDMENT — ACCEPTED / OWNER ACCEPT (2026-12-24, KHD-76; IA-F03 R8).** The Owner accepted R8 on 2026-12-24. **IA-F03 is CLOSED at the normative/documentary level**; the affected WP-2 storage requirements are **FROZEN / OWNER ACCEPTED**. All six finding dispositions are recorded: F01 (older-server profile exception), F02 (latest accepted verification batch release; superseded outstanding verifications do not hold the gate; cold-F5 restoration of matching namespaces and authorized cleanup of definitively foreign known namespaces), F04 (minimal non-private aged pending `intent` discriminator; paired expiry; no payload/key/dispatch authority; no conflict broadening) and F06 (Cookie/Set-Cookie credential transport preserved; error-scoped marker non-disclosure; authenticated `/auth/me` marker delivery) corrected and accepted; F03 (independent key material) and F05 (recovery semantics) CLOSED unchanged. Owner adjudications OD-01..OD-04 (U-17 R2) and Owner decision R3-OD-01 (profile PATCH mutation recovery, design only) are preserved and recorded. WP-2 implementation and server U-17 work are **NOT AUTHORIZED**; persistence-helper modification, migration, activation, deployment and release are NOT AUTHORIZED; KHD-75 is unchanged; the 73 WP criteria (24/24/25), five-code UI exemption, Telegram login requirements, legacy/`string-v1` behavior and credential cookie are preserved; all seven release gates remain open; no finding is waived or downgraded.

---

**IA-F03 / U-17 R2 remediation proposal (applied through R8; Owner accepted 2026-12-24, KHD-76).** Owner adjudications OD-01..OD-04 and the six independent-review findings F01..F06 are addressed in §9.2 and the cross-document proposal. This does not alter §9.1, KHD-74, KHD-75, the 73 WP criteria (24/24/25), the five-code UI exemption, any accepted WP-1 requirement or any of the seven release gates. IA-F03 is **CLOSED at the normative/documentary level**; the affected WP-2 storage requirements are **FROZEN / OWNER ACCEPTED** (KHD-76). WP-2 implementation and server U-17 work remain **NOT AUTHORIZED**; separate server implementation authorization remains mandatory. No implementation, file modification, test or CI is authorized.

**IA-F03 / U-17 R4 targeted corrections (applied as R8; Owner accepted 2026-12-24, KHD-76; IA-F03 CLOSED at the normative/documentary level).** Prepared against R3 patch SHA-256 `7fcc584ffec74b2c31a460866a31eae8304facfe064492103ef74c767d656c3b`. F03 and F05 are CLOSED and not reopened/redesigned; R4 corrects only F01 (older profile-route exception: GET unconfirmed 200, PATCH 400 `invalid_request` before any profile change), F02 (latest accepted verification batch release; superseded outstanding verifications do not hold gate; cold-F5 restoration of matching namespaces and authorized cleanup of definitively foreign known namespaces; both acceptance cases added), F04 (minimal non-private intent discriminator in aged pending-turn indicators, paired expiry cases, no payload/key/dispatch authority, no conflict broadening) and F06 (Cookie/Set-Cookie credential transport preserved, marker/diagnostic surfaces carry no credential copies, marker non-disclosure scoped to error responses, authenticated `/auth/me` marker delivery preserved). Owner decision R3-OD-01 ACCEPTED for design only retained; all Owner decisions, Telegram login requirements, KHD-74/KHD-75, credential cookie, legacy/string-v1 catalogue behavior, five-code UI exemption and all seven release gates preserved. IA-F03 is CLOSED at the normative/documentary level; the affected WP-2 storage requirements are FROZEN / OWNER ACCEPTED; WP-2 implementation and server U-17 work remain NOT AUTHORIZED; KHD-75 is unchanged; all seven release gates remain open; no implementation authorized.

*End of PP-01-A2-3 Scope Lock v1.0 (R5) — WP-1 NORMATIVE REQUIREMENTS FROZEN / OWNER ACCEPT (2026-12-03, KHD-74) — WP-2 STORAGE PORTION (IA-F03) FROZEN / OWNER ACCEPTED (2026-12-24, KHD-76; IA-F03 CLOSED AT NORMATIVE/DOCUMENTARY LEVEL) — IMPLEMENTATION NOT AUTHORIZED — A2-3 PACKAGE NOT IMPLEMENTED / NOT RELEASED. R5 is a bounded residual documentary correction of the IA-01-R2 independent verification; this preparation is not an implementation authorization or independent closure.*
