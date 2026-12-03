# House Helper — PP-01-A2-3 Adaptive Workspace

## Scope Lock v1.0

> **WP-1 NORMATIVE REQUIREMENTS: FROZEN / OWNER ACCEPT (2026-12-03, KHD-74) — WP-2 STORAGE PORTION (IA-F03): NOT FROZEN — IMPLEMENTATION: NOT AUTHORIZED — A2-3 PACKAGE: NOT IMPLEMENTED / NOT RELEASED**

| Field | Value |
|---|---|
| Revision | **R5 bounded residual documentary correction** |
| Version | 1.0 (R5) |
| Date | 2026-12-03 |
| Package | PP-01-A2-3 — Adaptive Workspace UI |
| Product | House Helper / Fedya / Kitchen |
| Status | **WP-1 NORMATIVE REQUIREMENTS: FROZEN / OWNER ACCEPT (2026-12-03, KHD-74) — WP-2 STORAGE PORTION (IA-F03): NOT FROZEN — IMPLEMENTATION: NOT AUTHORIZED — A2-3 PACKAGE: NOT IMPLEMENTED / NOT RELEASED** |
| Freeze status | **WP-1 Server Identity Foundation normative boundary FROZEN / OWNER ACCEPT on 2026-12-03 under KHD-74. The WP-2 storage portion (Contract §11.2–§11.5; Architecture §8.3; A3-WP2-AC-08/10/11/12/23) remains NOT FROZEN while IA-F03 is MAJOR OPEN. Implementation, persistence-helper modification, migration, activation, deployment and release are NOT AUTHORIZED. See §9.1.** |
| Authority | `AUTHORIZE PP-01-A2-3-DL-01-R5 THREE BOUNDED DOCUMENTARY CORRECTIONS ONLY`; staged-freeze authorization `AUTHORIZE PP-01-A2-3 WP-1 BOUNDED FREEZE PREPARATION ONLY`; `AUTHORIZE PP-01-A2-3 WP-1 BOUNDED NORMATIVE FREEZE AND DOCUMENTARY CLOSURE ONLY`; Owner decision **KHD-74** (2026-12-03); original 35 decisions; OD-01…OD-07; IA-F01-OD-01; Owner governance decision OG-01 |
| Normative inputs | Architecture v1.0/v1.1 (frozen), v1.2 (R5 draft), Exact Identity Protocol Contract (R5 draft), frozen A2-1/A2-2, IPD-01, IA-01, IA-01-R1, IA-01-R2 and IA-01-R3 evidence |
| Baseline | `main` @ `1f65a4b`; CI #110 PASS (Owner-confirmed) |
| Production | `9c03b75f9815`, PostgreSQL 16.15, schema `0014_user_measure_overrides`; unchanged |
| Implementation | **A2-3 PACKAGE NOT IMPLEMENTED / NOT RELEASED. IMPLEMENTATION NOT AUTHORIZED; WP-1 implementation requires a subsequent explicit Owner authorization.** |

This R5 revision is a bounded residual documentary correction of the IA-01-R2 independent verification (R5-C01…R5-C03 and the enumerated editorial and historical items). It retains the three-package structure and rewrites no unaffected text. The original 35 decisions and all 39 findings are preserved; IA-01-R3 independently verified 13 of the 14 IA/IA-R1 findings (IA-F01, IA-F02, IA-F04–F12, IA-R1-F01/F02), and IA-F03 remains MAJOR and OPEN with the three corrections in §9.1. The Owner accepted the bounded WP-1 normative freeze on 2026-12-03 (KHD-74); the WP-2 storage portion remains unfrozen and no implementation is authorized.

**Evidence gate: PASS.** The complete R5 assignment with Appendix A (the IA-01-R2 resumed independent verification) is present; the three R4 drafts on disk are the operative starting point. The IA-01-R2 initial attempt was INCOMPLETE / NOT ASSESSED / EXECUTION FAIL (prohibited directory-scoped hidden discovery plus repository access before the evidence gate) and its output is excluded; the controlled resumption is the evidence used. The R3 execution failure remains recorded and is not waived (Architecture §1.5–§1.6). **IA-01-R3 evidence gate: PASS.** The complete IA-01-R3 assignment and report are present; the three R5 drafts on disk are the operative starting point; IA-F03 remains open and is not waived.

---

## 1. Objective and boundaries

### 1.1 Objective

Deliver the Adaptive Workspace as a recipe-first Reader mode of the existing chat workspace, with exact identity handling, canonical-first measures, bounded navigation/restoration, explicit contextual engagement, capability-isolated degradation, read-only completed-result recovery, bounded ambiguity privacy and safe Favorites/Shopping reuse.

### 1.2 In scope

WP-1 Server Identity Foundation; WP-2 Client Identity Foundation; WP-3 Adaptive Workspace UI. A2-4 remains integrated acceptance/release evidence.

### 1.3 Out of scope

A2-4 implementation; any implementation/tests/migration/deployment/activation/release in this assignment; schema/persistence changes; new permanent flag; server global active recipe/profile revision; general API modernization/recursive conversion/raw-JSON rewrite; Cooking Mode/timers/wake-lock/multiple tabs/voice; Reader editing/new domain model; cross-conversation/Favorites Reader/Unified Source; auth/profile/Telegram/released-Favorites changes outside exact boundary; Production operations.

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

**Before freeze:** frozen v1.0/v1.1 and A2-1/A2-2 control; except for the Owner-accepted WP-1 normative requirements (KHD-74), R5 is a draft with no implementation authority; IPD-01 is technical evidence; IA-01, IA-01-R1, IA-01-R2 and IA-01-R3 are independent audit input; proposed parameters are not binding. The WP-1 normative boundary was accepted on 2026-12-03 (KHD-74); the WP-2 storage portion remains unfrozen and no implementation is authorized (§9.1).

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

**Freeze status:** WP-1 is **FROZEN / OWNER ACCEPT** (2026-12-03, KHD-74; §9.1). The WP-2 storage portion is **NOT FROZEN**; implementation is not authorized.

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

**Freeze status:** the client-storage portion (§6.1 items 5 and 12; A3-WP2-AC-08, AC-10, AC-11, AC-12, AC-23; Contract §11.2–§11.5) is **NOT FROZEN** pending IA-F03 (§9.1). The remaining WP-2 obligations are unchanged and still require WP-1 acceptance and separate authorization.

### 6.1 Required scope

1. Capability/no downgrade; headers/guards; confirmation/ambiguity.
2. Exact string state; no Number/parseInt/arithmetic.
3. Ordering/equality/pagination: `next_before`, strictly older pages, no subtraction; BigInt only for exact successor/predecessor.
4. Favorites/Shopping exact source, numeric index/version/`-1`, guarded DELETE, ledger tombstone.
5. Pending v1 read-only; v2 exact; full 6h/8 mutation recovery **in the same-tab store**; minimal uncertainty indicator; capacity/admission/resolution; closed per-record allowlist.
6. Retention-aware claims: 6h local; 365-day chat; account-lifetime ledger. Ordinary ambiguous recovery is **read-only**; only eligible bound turns use marked-key recovery; Shopping uses its ledger.
7. Account/logout/rollback privacy; Level 2 controlled cleanup before incompatible legacy use; **session continuity fail-closed**.
8. `sessionStorage` unavailable; duplicate tabs; no auto resend.
9. **Paired HTML shell/controller/JS generation mandatory**; mismatched bootstrap fails before exact mutation.
10. Actual mixed-version/backend-change evidence for **each guarded mutation class**.
11. **IA-F01-OD-01:** an ordinary recovery record never dispatches a mutating POST; a prior successful GET is not admission proof; a purged row while the conversation survives triggers no same-key POST and no provider call. Explicit new question only with a fresh key after explicit resolution/abandonment of the earlier attempt and disclosure that its outcome may have executed. Bound recovery uses the original `recipe-` key and normalized text, recipe/consent omitted, guarded header; absent row refused; no bound-to-ordinary fallback; legacy v1 read-only.
12. **Storage lifecycle and conflicts:** mandatory same-tab Shopping creation record with original key/source/version/initial states; 6h full → minimal indicator in place; 8 same-tab slots; pre-dispatch reservation; no silent eviction; explicit capacity rejection; resource-specific overlap (item vs parent-list deletion, list vs children, ambiguous creation, Favorite identity, conversation dependents).
13. **Session continuity:** UUID necessary not sufficient; no restoration/in-flight survival without evidenced continuity; cleanup of known namespaces; Level 2 artifact unqualified without verified cleanup; no remote-cleanup claim; F5 restoration preserved and an auth-contract incompatibility stops WP-2 for Owner adjudication.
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

Not authorized: server production, persistence, migrations, Reader module/layout, new dependency/build/config.

### 6.5 Conditional boundaries

Controller cannot store strings without parallel subsystem → stop; file outside allowlist → stop; storage not `sessionStorage`-compatible → accepted degradation; server-contract change → stop; no build/bundler.

### 6.6 Acceptance criteria

| ID | Criterion |
|---|---|
| A3-WP2-AC-01 | Capability before exact work; no silent downgrade. |
| A3-WP2-AC-02 | Exact headers/guards on covered requests. |
| A3-WP2-AC-03 | Applied header verified; unconfirmed write = ambiguity marker. |
| A3-WP2-AC-04 | Exact strings in state/storage/keys; no Number/parseInt/sort. |
| A3-WP2-AC-05 | Server order/equality; `next_before` validation; strictly older pages; no subtraction; temporary `BigInt` successor/predecessor immediately converted back; malformed or inconsistent pages/turns (including duplicate recipe slots and mismatched attachment identity) rejected before state application. |
| A3-WP2-AC-06 | Favorites exact source; adjacent source/position selects the intended row; numeric index/version/`-1`; immutable captured version and stale no-overwrite (CAS). |
| A3-WP2-AC-07 | Shopping exact source; adjacent source row selection; immutable captured version; guarded DELETE; item UUID; ledger first-creation/replay/payload-mismatch/tombstone. |
| A3-WP2-AC-08 | v1 read-only as a separate association contract (no fabricated protocol/intent/continuity); v2 exact; **a restored ordinary record never dispatches**; no numeric reconstruction; unknown schema not ordinary. |
| A3-WP2-AC-09 | Retry eligibility 6h/365-day/account-lifetime; ordinary ambiguous recovery read-only (no same-key dispatch); no indefinite claim. |
| A3-WP2-AC-10 | Full 6h/8 mutation recovery **in the same-tab store**; after expiry minimal uncertainty indicator in place, private payload removed; not failure. |
| A3-WP2-AC-11 | Resource-specific identity; local attempt ID distinct from server key; no invented key. |
| A3-WP2-AC-12 | 8-slot capacity **in the same-tab store** (no global per-account claim); pre-dispatch reservation; no silent eviction/overwrite; ninth slot-requiring mutation blocked; unrelated capabilities available; explicit resolution/reconciliation; resource-specific conflict overlap. |
| A3-WP2-AC-13 | Account/logout/Level 2 controlled cleanup; **no restore on UUID-only evidence, including silent same-account replacement without a 401**; prior private state withheld/invalidated while continuity is unproven; accessible previous-session namespaces cleared when continuity cannot be established; no remote-cleanup claim; owner isolation; in-flight results invalidated; artifact unqualified if cleanup cannot be verified; F5 restoration preserved or WP-2 stops for adjudication. |
| A3-WP2-AC-14 | Storage unavailable runtime-only/disclosed; copied ordinary records read-only and never safely resendable; duplicate tabs same key/no auto-fresh key; only bound marked-key recovery and Shopping ledger safeguards apply; no cross-tab capacity or cleanup claim. |
| A3-WP2-AC-15 | Paired shell/controller/JS mandatory; mismatched bootstrap fails before exact mutation. |
| A3-WP2-AC-16 | Actual mixed-version/backend change after capability; no unsafe legacy write. |
| A3-WP2-AC-17 | No universal ledger/new receipt/table/migration/dependency; no auto resend. |
| A3-WP2-AC-18 | Existing regressions green. |
| A3-WP2-AC-19 | Record names files/storage/tests/evidence/limitations **and** the scenario-registration path, runner/dialect, counts/skips, baseline/candidate identity and fingerprints; skipped is not PASS. |
| A3-WP2-AC-20 | Paired asset acceptance evidence: mismatch and backend-change tests; paired actual HTTP server/client exact-decoder conformance for the same cases as WP1-AC-24 (the recipe `measures`/`source_glass_ml` refusals, Favorite write-F/read-M, and the Shopping summary/detail/status/item-create/item-edit/create-replay envelopes with `created` and `Idempotent-Replayed`), with the valid shape accepted and each malformed variant rejected before state application. |
| A3-WP2-AC-21 | Ordinary ambiguous recovery: retained-status/history read-only; **no same-key POST**; GET-then-purge and expired-but-present turn yield no new turn/message/provider call; conversation deleted is the existing rejection; wrong owner/conversation/key/protocol/text not associated; prior GET not treated as admission; a distinct new question uses a fresh key only after explicit resolution/abandonment of the earlier attempt and disclosure that its outcome may have executed. |
| A3-WP2-AC-22 | Bound recovery: original `recipe-` key + normalized text; recipe/consent omitted; exact header/guard; absent row `recipe_reference_required` with no new turn/provider; existing binding/fingerprint/reset/lease/CAS checks preserved; no bound-to-ordinary fallback; no reusable consent; Reader-disabled matrix unchanged. |
| A3-WP2-AC-23 | Storage lifecycle: the single authoritative v2 schema and per-kind presence of Contract §11.3 — closed per-record allowlist with owner and continuity correlation, original protocol, the captured `operation_key`, and `server_key` only when actually sent and never invented (unkeyed operations carry neither); no fabricated v1 fields; mandatory same-tab Shopping creation record with immutable source/`item_states`; 6h full → minimal indicator in place with the private payload removed; 8 same-tab slots; pre-dispatch `reserved` → `unresolved` transition; no silent eviction/overwrite; explicit capacity rejection; resource-specific conflict overlap; ledger first-creation/replay/mismatch/tombstone distinction. |
| A3-WP2-AC-24 | Session-continuity gate: matching UUID alone never restores private state; v1 association requires admissible provenance, continuity and server-normalized text and never fabricates missing protocol/intent/continuity; fail-closed invalidation; known-namespace cleanup; Level 2 cleanup verified before incompatible use; no remote-cleanup claim; F5/copied-tab/history-restoration cases covered. |

**Freeze status:** A3-WP2-AC-08, AC-10, AC-11, AC-12 and AC-23 are **NOT FROZEN for implementation** pending IA-F03 (§9.1). The other WP-2 criteria are unchanged; their implementation remains subject to WP-1 acceptance and separate authorization.

### 6.7 Evidence (OD-07)

Actual frontend/backend compatibility; backend change after capability and before **each** guarded mutation class; GET-then-purge ordinary recovery (no POST/provider); bound absent-row recovery; lost-response recovery; paired assets; account/storage privacy; browser storage/F5/duplicate/copied tabs/account change; silent same-account replacement; Level 2 cleanup; scenario registration through the existing runner; recorded counts/skips and candidate identity. No provider required beyond the mock.

### 6.8 Audit boundary

Independent state/keying/no-number; pending/ambiguity capacity/privacy; paired assets; mixed-version; findings disposition; Owner Git/CI.

### 6.9 Stop conditions

Parallel subsystem needed; server contract change; new dependency/build/durable storage; privacy/account isolation unmet; **session continuity cannot be evidenced within the existing auth contract (stop and present the incompatibility)**; **ordinary recovery would require a mutating POST (out of scope under IA-F01-OD-01)**; file outside allowlist; mixed-version cannot fail safely; paired bootstrap cannot be accepted.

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

### 9.1 WP-1 bounded normative freeze preparation and Owner acceptance (OG-01; KHD-74)

**A. Owner governance decision OG-01 (gate timing only).** On 2026-12-03 the Owner approved the bounded separation of the WP-1 normative freeze from the outstanding WP-2 client-storage specification. This is recorded as **OG-01**. It changes only the timing of the documentary gate for IA-F03. It is not final normative freeze acceptance, source-implementation authorization, a waiver of any independent finding, or release approval. **IA-F03 remains MAJOR and OPEN; its independent closure is mandatory before WP-2 implementation.** OG-01 is recorded separately; it is not one of the 43 accepted substantive decisions, changes none of them, and carries no KHD number. The 43 decisions, 39 findings with original severities, 14 IPD ACs, 73 WP criteria (24/24/25) and the 21 route/method register are unchanged. The Owner subsequently accepted the bounded WP-1 normative freeze on 2026-12-03 as **KHD-74**; OG-01 remains the gate-timing governance label and is not a KHD or one of the 43.

**B. WP-1 accepted normative boundary.** The Owner accepted the following WP-1 boundary on 2026-12-03 (KHD-74). The clauses and criteria eligible for the WP-1 freeze are:

- Contract §2; §3 (including §3.5, §3.9 and the §3.11 21-route register); §4; §5; §6; §7; §8.1; §9.1 and the server ordering/equality requirements of §9.2–§9.3; §10.1–§10.11 (with §10.9's conditional helper subject to separate explicit modification authorization); §10.8; §12.2; §15.1–§15.5 (WP-1 portions).
- Architecture §2.3–§2.4; §6 TD-01–TD-04 and the turn-status/read-only-retrieval/server-retention part of TD-05; §8.1–§8.2; §9.1–§9.3, §9.6, §9.8; §10; §11's WP-1 obligations.
- Scope §4; §5.1–§5.9 (items 1–10 and 12; item 11 only as the separately authorized helper); A3-WP1-AC-01…AC-24; §9 (gates); §10.1–§10.5 (WP-1 portions).

The traceability, historical-evidence and unresolved registers (Contract §16–§17; Architecture §12–§13; Scope §12–§13) are not frozen implementation requirements; they remain the documentary record.

This accepted boundary includes the verified wire protocol, the server error and retention contracts, guarded mutation and the exact-only read-only projection. It preserves server admission, immutable binding, consent, both persisted ceilings, retention, the Shopping ledger and all legacy guarantees. It assigns no new client implementation work to WP-1.

**C. Excluded WP-2 storage portion (NOT FROZEN).** The following are not frozen for implementation and must not be relied on by WP-1:

- Contract §11.2; §11.3 (common envelope, per-kind presence, closed allowlist serialization, serialized field shapes, the example and the transitions); §11.4; §11.5; §11.5.1; §11.8 items 3 and 5.
- Architecture §8.3's persistence-schema and transition sentences in the v2, closed-allowlist, full-mutation-recovery, after-six-hours, capacity, conflict-overlap and Shopping-creation bullets.
- Scope §6.1 items 5 and 12; A3-WP2-AC-08, AC-10, AC-11, AC-12 and AC-23.

The legacy v1 read-only rule; the governing prerequisite of Contract §10.11; the independently verified ordinary read-only, guarded bound and Shopping ledger semantics; eight same-tab slots; privacy; no automatic resend; and the immutable-payload constraints remain mandatory. No client storage implementation, workaround or reliance on the unresolved schema is authorized in WP-1. The affected clauses are listed precisely; the entire recovery contract is not exempted.

**D. Mandatory WP-2 pre-implementation documentary gate (IA-F03).** The three outstanding IA-F03 corrections transcribed from IA-01-R3 are:

1. **One authoritative schema; ingredient positions 0–99.** Architecture §8.3 must point to the Contract §11.3 schema, removing the `{v:2,turns:[…]}`/`b` divergence, and the stored Shopping `item_states` must use the existing ingredient-position domain `0–99` subject to source cardinality, not recipe-position P `0–4`. A valid override at position 5 must neither fail storage validation nor be lost from recovery.
2. **Representable six-hour expiry and preserved overlap/continuity.** Specify how each applicable record — including a reservation left uncertain by an interrupted write — ages into a valid Contract §11.4 marker, keeps its slot, and retains enough scope to enforce the §11.5.1 conflict overlap. The pending container must be able to represent an `uncertainty` entry; the Shopping-creation marker must state which conflicting creations it blocks. Restoration and disclosure remain tied to evidenced continuity of the originating session, with cleanup on failure; the marker gains no continuity field, reusable key or private payload. Eight same-tab slots remain.
3. **No dispatch authority from reserved/unresolved records.** The §11.3 transition must be scoped to recovery already permitted by the Contract: ordinary ambiguous recovery is read-only; eligible bound recovery uses the existing marked-key guard; only deliberate Shopping recovery with the original key and immutable payload invokes the ledger. A `reserved` or `unresolved` record grants no dispatch authority.

These three require independent re-verification and explicit Owner acceptance before WP-2 implementation. No waiver, no severity downgrade and no assumption of runtime proof. U-17's stop/escalation, the eight-slot limit, privacy, no automatic resend and the existing immutable-payload constraints are preserved.

**E. Bounded dependency check.** WP-1's covered routes, DTO adapters, guards, error/precedence catalogue, retention predicates and exact-only read-only projection operate on server state and the wire contract. None reads, validates or depends on the same-tab v2 record schema of Contract §11.2–§11.5; the Shopping ledger is server-side and independent of the local six-hour record; the conditional read-only persistence helper is server-side and separately authorized. No unresolved IA-F03 requirement is needed for WP-1 implementation or acceptance. If implementation finds such a dependency, it is a stop condition, not a blanket independence claim.

**F. Preserved gates and sequencing.** All WP-1 local HTTP, actual legacy-artifact and isolated-DB gates, independent audit, applicable remediation/re-audit, final regression, Owner Git/CI and separate implementation authorization are unchanged. WP-1 acceptance still does not depend on the WP-2 client. WP-1 → WP-2 → WP-3 → A2-4, Owner-only Git, no intermediate deployment, and all seven release gates remain as recorded.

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
| AC-10 | v1/v2; advisory/unsafe baseline; malformed/unknown quarantine; old assets ignore v2; **separate legacy and exact readers; original-protocol fencing**; F5; duplicate/copied tab; storage failure; logout/account; **silent same-account replacement**; cleanup evidence; bound never ordinary. | WP2-08/13/14/24 | Browser+two users | WP-2 |
| AC-11 | **WP-1:** actual legacy rejection and isolated DB side effects for every mutation class. **WP-2:** actual mixed versions, backend switch after read before **each** guarded mutation class, lost-response recovery, pairing, privacy. **A2-4:** selected rollback artifact and deployment proxy/routing. No foundational local evidence deferred to A2-4. | WP1-09/10, WP2-15/16 | Local HTTP/DB + actual artifact + proxy | WP-1/2 + A2-4 |
| AC-12 | **All four generation×Reader combinations**; ordinary chat/profile/Favorites/Shopping/default read; Reader-disabled matrix; source glass/profile revision/stale annotations mapped to WP3-22/23, with foundational server flag evidence in WP-1 and integrated evidence later. | WP1-14, WP3-10/15/22/23 | HTTP+JS+workspace | WP-1/3 + A2-4 integration |
| AC-13 | Current-conversation; single controller; restoration/reauth + continuity; runtime Back/Forward; mobile/desktop; **rendered draft and reading-position continuity**; drafts/pending; runtime source-glass; **no write on open/close/restore/navigation**. | WP3-01…25 | Rendered browser | WP-3 |
| AC-14 | Focused protocol/rollback + affected regression + **independent audit + targeted remediation and independent re-audit, as applicable to findings + final regression on the accepted candidate**, with package-specific audit/remediation/re-audit/final-regression explicit for WP-1/2/3 and no package acceptance evidence deferred to A2-4; A2-4 adds integrated/release evidence; runner/dialect/fixtures/counts/skips/baseline/candidate fingerprints/artifacts; raw/browser vs mocked; skipped ≠ PASS. | WP1-17/20, WP2-18/19, WP3-17/19 | pytest/Node+audit | WP-1/2/3 per package + A2-4 integration |

### 10.5 Gate allocation

WP-1: server parser/DTO/raw HTTP/guard/DB evidence with explicit request fixtures (including M-width/M-max history behavior), local decoded path/guard behavior, actual legacy rejection and isolated DB no-side-effect for every covered mutation class. WP-2: exact client decoder and `BigInt` arithmetic, malformed-response state rejection, paired server/client conformance, actual mixed versions, backend change after capability before each mutation class, lost-response/GET-then-purge recovery, paired assets, session continuity and account/storage privacy. WP-3: rendered workspace/accessibility/focus/reading position/composer/freshness/navigation. A2-4: selected rollback artifact, deployment proxy/routing, integrated and operational release evidence, seven gates. Static or mocked evidence cannot substitute for required actual evidence; Production is not a local-development or local-acceptance prerequisite. U-12 remains outstanding.

---

## 11. Governance and release restrictions

Seven gates open: rollback artifact; disposable-copy migration/rollback rehearsal; schema 0015 recovery rehearsal; migration/object-contract/operational-checkout consistency; model-specific context/provider error; KHD-50; KHD-29. KHD-50 FIX-01 24/6; HH-REL-01 not inherited; Playbook proposals PROPOSED; Owner-only Git; A2-2 registration pending; no STATUS/DECISIONS update; Production unchanged; 0015 unapplied; no new KHD; no freeze/implementation authorization.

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
| **IA** | **F01–F12** | §16.6 | see §16.6 rows | **IA-F01, F02, F04–F12 verified by IA-01-R3; IA-F03 OPEN (MAJOR)** |
| **IA-R1** | **F01–F02** | §16.6.1 | see §16.6.1 rows | **verified by IA-01-R3** |

IA-01-R3 independently verified 13 of the 14; IA-F03 remains OPEN. No finding is closed or waived by this preparation.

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

R3 refined without renumbering: WP1-09/11/12/13/22; WP2-13/14/19; WP3-05/06/11/19/21/22/24. R4 refines further without renumbering: WP1-11/12/24; WP2-05/06/07/20; WP3-21/25; and the AC-04/06/07/12/14 crosswalk. R5 refines further without renumbering: WP1-24 and WP2-20 (the wire-registry cases and the `measures`/`source_glass_ml` distinction). Total criteria remain **73**; no criterion ID was added, removed or renumbered in R4 or R5.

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
| U-17 | OPEN IMPLEMENTATION PARAMETER / OWNER ADJUDICATION IF BLOCKED | session-continuity evidence within existing auth; F5 restoration preserved or WP-2 escalates |
| U-18 | AUTHOR REMEDIATION PENDING INDEPENDENT VERIFICATION | IA-F01…IA-F12 remediated in R3/R4/R5; IA-01-R3 verified 13 of 14 and left IA-F03 OPEN (§9.1); not closed |
| U-19 | OPEN IMPLEMENTATION PARAMETER | scenario registration via `run_scenarios.js`/`logic_scenarios.js` |
| U-20 | RELEASE-ONLY DECISION | stale legacy-tab high-ID policy; rollback artifact qualification |

**REQUIRED OWNER ADJUDICATION(S):** stale legacy high-ID release risk; U-12 evidence authorization; final U-10 values; Level 2 artifact qualification blocker if any; U-17 continuity incompatibility if WP-2 cannot satisfy both privacy and F5 restoration under the existing auth contract.

---

## 14. Owner acceptance record

**WP-1 BOUNDED NORMATIVE FREEZE — ACCEPTED / OWNER ACCEPT (2026-12-03, KHD-74).** The accepted scope is exactly the WP-1 Server Identity Foundation normative requirements in §9.1.B. The WP-2 storage portion remains **NOT FROZEN** (IA-F03 MAJOR OPEN). Implementation, persistence-helper modification, migration, activation, deployment and release remain **NOT AUTHORIZED**; the A2-3 package remains **NOT IMPLEMENTED / NOT RELEASED**. No finding is waived or downgraded. The freeze attaches only to the accepted WP-1 normative requirements; traceability and historical evidence records are not thereby made immutable implementation requirements. This is Owner normative acceptance only; it is not source-implementation authorization, implementation acceptance or Production release authorization. WP-1 implementation requires a subsequent explicit Owner authorization.

---

*End of PP-01-A2-3 Scope Lock v1.0 (R5) — WP-1 NORMATIVE REQUIREMENTS FROZEN / OWNER ACCEPT (2026-12-03, KHD-74) — WP-2 STORAGE PORTION (IA-F03) NOT FROZEN — IMPLEMENTATION NOT AUTHORIZED — A2-3 PACKAGE NOT IMPLEMENTED / NOT RELEASED. R5 is a bounded residual documentary correction of the IA-01-R2 independent verification; this preparation is not an implementation authorization or independent closure.*
