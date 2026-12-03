# House Helper — PP-01-A2 Architecture Lock v1.2

## Adaptive Recipe Reader — Adaptive Workspace Amendment

> **WP-1 NORMATIVE REQUIREMENTS: FROZEN / OWNER ACCEPT (2026-12-03, KHD-74) — WP-2 STORAGE PORTION (IA-F03): NOT FROZEN — IMPLEMENTATION: NOT AUTHORIZED — A2-3 PACKAGE: NOT IMPLEMENTED / NOT RELEASED**

| Field | Value |
|---|---|
| Revision | **R5 bounded residual documentary correction** |
| Version | 1.2 (R5) |
| Date | 2026-12-03 |
| Package | PP-01-A2 — Adaptive Recipe Reader (A2-3) |
| Product | House Helper / Fedya / Kitchen |
| Status | **WP-1 NORMATIVE REQUIREMENTS: FROZEN / OWNER ACCEPT (2026-12-03, KHD-74) — WP-2 STORAGE PORTION (IA-F03): NOT FROZEN — IMPLEMENTATION: NOT AUTHORIZED — A2-3 PACKAGE: NOT IMPLEMENTED / NOT RELEASED** |
| Freeze status | **WP-1 normative boundary FROZEN / OWNER ACCEPT on 2026-12-03 under KHD-74. The WP-2 storage portion (Contract §11.2–§11.5; this document §8.3; Scope AC-08/10/11/12/23) remains NOT FROZEN while IA-F03 is MAJOR OPEN. Implementation, persistence-helper modification, migration, activation, deployment and release are NOT AUTHORIZED. See Scope §9.1.** |
| Amends | Architecture Lock v1.0 (FROZEN 2026-11-28), v1.1 (FROZEN 2026-11-30), only as expressly stated in §2 |
| Authority | `AUTHORIZE PP-01-A2-3-DL-01-R5 THREE BOUNDED DOCUMENTARY CORRECTIONS ONLY`; staged-freeze authorization `AUTHORIZE PP-01-A2-3 WP-1 BOUNDED FREEZE PREPARATION ONLY`; `AUTHORIZE PP-01-A2-3 WP-1 BOUNDED NORMATIVE FREEZE AND DOCUMENTARY CLOSURE ONLY`; Owner decision **KHD-74** (2026-12-03); original 35 decisions; OD-01…OD-07; Owner decision IA-F01-OD-01; Owner governance decision OG-01 |
| Baseline | `main` @ `1f65a4b`; CI #110 PASS (Owner-confirmed); A2-2 CLOSED / OWNER ACCEPT / COMMITTED / PUSHED / CI PASS |
| Production | `9c03b75f9815`, PostgreSQL 16.15, schema `0014_user_measure_overrides`; unchanged |
| Implementation | **A2-3 PACKAGE NOT IMPLEMENTED / NOT RELEASED. IMPLEMENTATION NOT AUTHORIZED; WP-1 implementation requires a subsequent explicit Owner authorization.** |

This R5 revision is a bounded residual documentary correction of the IA-01-R2 independent verification (R5-C01…R5-C03 and the enumerated editorial and historical items). It retains the bounded-amendment structure and rewrites no unaffected text. The original 35 decisions and the 8 IPD + 6 TEYA-IPD + 11 TEYA-DL + 12 IA + 2 IA-R1 findings (39 total) are preserved. IPD-01's string-position and null-sentinel proposals remain rejected. No independent finding is closed by this documentary treatment. The Owner accepted the bounded WP-1 normative freeze on 2026-12-03 (KHD-74); the WP-2 storage portion remains unfrozen under IA-F03, and no implementation is authorized (Scope §9.1).

---

## 1. Authority, baseline and precedence

### 1.1 Baseline

Repository `eliv1982/kitchen-helper-telegram-bot`; `main` @ `1f65a4b`; CI #110 PASS 34m18s (Owner-confirmed); A2-1 and A2-2 closed/committed/pushed/CI-passing; Production `https://house.elivcloud.org` at `9c03b75f9815`, PostgreSQL 16.15, schema `0014_user_measure_overrides`; migration 0015 unapplied to Production; seven release gates open. Individual CI #110 PostgreSQL job results were not supplied. This document does not independently verify Git or CI.

### 1.2 Normative precedence (R3-11)

**Before freeze:** frozen Architecture v1.0/v1.1 and A2-1/A2-2 contracts control. Except for the Owner-accepted WP-1 normative requirements (KHD-74), this R5 package is a draft with no implementation authority. IPD-01 is technical evidence; IA-01 is independent audit input, not a normative authority. Proposed parameters are not binding.

**After explicit Owner acceptance and freeze:** v1.2 supersedes earlier requirements only where expressly identified; the Exact Identity Protocol Contract defines the approved detailed transport within that amendment; the Scope Lock defines the approved bounded implementation/acceptance scope; all unaffected frozen requirements survive.

If documents conflict, stop and reconcile; no implementation agent chooses a convenient source.

### 1.3 What this document does not do

No STATUS/DECISIONS update; no KHD number; no implementation/tests/migration/deployment/activation/release; no reopening A2-1/A2-2; no rewriting historical evidence; no claim of implementation readiness.

### 1.4 Evidence classes

Owner-accepted decision; frozen contract; evidence-supported resolution; proposed parameter; outstanding runtime evidence; required Owner adjudication.

### 1.5 Historical assessment and execution records

| Assignment | Technical | Execution |
|---|---|---|
| RA-01 | READY WITH REQUIRED CLARIFICATIONS; Teya ACCEPT AS ARCHITECTURAL DECISION INPUT | Phase 0 FAIL; Phase 1 FAIL; overall FAIL |
| IPD-01 | READY WITH REQUIRED OWNER DECISIONS; Teya ACCEPT AS TECHNICAL DESIGN INPUT WITH REQUIRED REFINEMENTS | Phase 0 PASS; Phase 1 PASS; overall PASS |
| DL-01 | DRAFT PACKAGE REQUIRES TARGETED REVISION | EXECUTION FAIL — isolated procedural violation |
| DL-01-R1 initial | BLOCKED at evidence gate | EXECUTION PASS |
| DL-01-R1 resumed | REVISED DRAFT PACKAGE READY WITH REQUIRED ADJUDICATIONS | EXECUTION PASS |
| DL-01-R2 | RECONCILED PACKAGE READY FOR INDEPENDENT DOCUMENTARY AUDIT | EXECUTION PASS (reported) |
| IA-01 initial | Evidence gate BLOCKED; technical NOT ASSESSED | EXECUTION PASS |
| IA-01 resumed | REQUIRES TARGETED DOCUMENTARY REMEDIATION | EXECUTION PASS |
| DL-01-R3 | TARGETED REMEDIATION COMPLETE — READY FOR INDEPENDENT RE-AUDIT; Teya ACCEPT FOR TARGETED INDEPENDENT RE-AUDIT WITH RESIDUAL REVIEW NOTES | EXECUTION FAIL — two directory-scoped filtered Greps over `docs` (`PP-01-A2*.md`); no unauthorized edits reported; not waived |
| IA-01-R1 initial | Evidence gate BLOCKED; technical NOT ASSESSED | EXECUTION PASS |
| IA-01-R1 resumed | TARGETED CORRECTIONS STILL REQUIRED; Teya INDEPENDENT RE-AUDIT ACCEPTED — BOUNDED REMEDIATION REQUIRED | EXECUTION PASS |
| DL-01-R4 | TARGETED CORRECTIONS COMPLETE — READY FOR INDEPENDENT RE-VERIFICATION; Teya COMPLETION REPORT ACCEPTED — PROCEED TO TARGETED INDEPENDENT VERIFICATION | EXECUTION PASS |
| IA-01-R2 initial | Evidence gate INCOMPLETE; technical NOT ASSESSED | EXECUTION FAIL — prohibited directory-scoped hidden discovery plus repository access before the evidence gate; output excluded |
| IA-01-R2 resumed | PASS / TARGETED CORRECTIONS STILL REQUIRED; Teya INDEPENDENT VERIFICATION ACCEPTED — THREE BOUNDED CORRECTIONS REQUIRED | EXECUTION PASS |
| DL-01-R5 | TARGETED CORRECTIONS COMPLETE — READY FOR INDEPENDENT RE-VERIFICATION; Teya accepted the completion report and proceeded to targeted independent verification | EXECUTION PASS |
| IA-01-R3 | Evidence Gate PASS / TARGETED CORRECTIONS STILL REQUIRED; 13 of 14 IA/IA-R1 findings verified, IA-F03 MAJOR OPEN; Teya accepts the independent result and proposes the staged gate allocation (OG-01) | EXECUTION PASS |

The DL-01 directory-scoped Grep remains an execution failure, is not retroactively authorized, and is preserved independently. The initial R1 block was an evidence-gate stop, not an execution violation. Teya's R1 review: `ACCEPT ARCHITECTURAL DIRECTION / REQUIRED DOCUMENTARY REFINEMENTS BEFORE FREEZE`. Teya's IA-01 review: `INDEPENDENT AUDIT ACCEPTED — FINDINGS REMEDIATION REQUIRED`; all twelve findings and severities are accepted.

The R3 author record is **PASS with limitation** at the evidence gate (prior assignment texts unavailable verbatim), separately from Teya's **PARTIAL** evidence-gate disposition. The R3 author reported **TARGETED REMEDIATION COMPLETE — READY FOR INDEPENDENT RE-AUDIT** and disclosed **EXECUTION FAIL** for two directory-scoped filtered Greps over `docs` using glob `PP-01-A2*.md`; no file was modified and no retrospective waiver is granted. Teya's technical disposition was **ACCEPT FOR TARGETED INDEPENDENT RE-AUDIT WITH RESIDUAL REVIEW NOTES**. The IA-01-R1 re-audit was initially **BLOCKED / NOT ASSESSED** with **EXECUTION PASS**, then resumed **PASS / TARGETED CORRECTIONS STILL REQUIRED / EXECUTION PASS**; its current disposition is **INDEPENDENT RE-AUDIT ACCEPTED — BOUNDED REMEDIATION REQUIRED**.

The R4 author reported **TARGETED CORRECTIONS COMPLETE — READY FOR INDEPENDENT RE-VERIFICATION** with **EXECUTION PASS**; Teya recorded **COMPLETION REPORT ACCEPTED — PROCEED TO TARGETED INDEPENDENT VERIFICATION**. The IA-01-R2 verification was initially **INCOMPLETE / NOT ASSESSED / EXECUTION FAIL** for prohibited directory-scoped hidden discovery plus repository access before the evidence gate; that output was excluded from the evidence and the failure is preserved without waiver or reclassification. The controlled resumption was **PASS / TARGETED CORRECTIONS STILL REQUIRED / EXECUTION PASS**; Teya recorded **INDEPENDENT VERIFICATION ACCEPTED — THREE BOUNDED CORRECTIONS REQUIRED**. All prior records, including R3, are preserved.

The R5 author reported **TARGETED CORRECTIONS COMPLETE — READY FOR INDEPENDENT RE-VERIFICATION** with **EXECUTION PASS**; Teya accepted the completion report and proceeded to the targeted independent verification. IA-01-R3 recorded **Evidence Gate PASS / TARGETED CORRECTIONS STILL REQUIRED / EXECUTION PASS**: R5-C01 and R5-C03 were verified, 13 of the 14 IA/IA-R1 findings were verified, and IA-F03 (**MAJOR**) remains OPEN with the three corrections transcribed in Scope §9.1. Teya accepts the independent result and proposes the staged gate allocation recorded as Owner governance decision OG-01. All prior execution failures, including the IA-01-R2 initial failure and the R3 Grep failure, remain recorded without waiver.

### 1.6 Evidence gate

R3 evidence gate **PASS**: the complete IPD-01 §§1–14, the complete IA-01 report (all twelve findings, five review notes, 25 historical dispositions, AC and 66-criteria coverage), and the R3 assignment with the accepted decision boundaries are present. The prior DL-01/R1/R2 assignment texts were not supplied verbatim in this remediation context; their accepted decision boundaries are enumerated in the R3 assignment, and the operative R2 state is the three drafts on disk. No assessment was reconstructed from a summary. IPD-01's limitations (no actual old artifacts, intermediary behavior, CI #110 PostgreSQL detail, live stored values) remain.

**IA-01-R1 evidence gate: PASS.** The complete IA-01-R1 re-audit (IA-F01…IA-F12, IA-R1-F01/F02) and the complete R3 completion report §§9.1–9.11 are present. **R4 evidence gate: PASS.** Appendices A and B of the R4 assignment are complete; the three operative drafts are the R3 state on disk. The R3 author's execution failure for two directory-scoped filtered Greps over `docs` (`PP-01-A2*.md`) remains recorded and is not waived. **R5 evidence gate: PASS.** The complete R5 assignment with Appendix A (the IA-01-R2 resumed independent verification) is present; the three R4 drafts on disk are the operative starting point. The IA-01-R2 initial evidence-gate failure remains recorded and is not waived. **IA-01-R3 evidence gate: PASS.** The complete IA-01-R3 assignment and report are present; the three R5 drafts on disk are the operative starting point. IA-F03 remains open and is not waived.

---

## 2. Amendment register and bounded effect

### 2.1 Nature

Additive except where an accepted decision refines presentation/wording. Preserves A2-LOCK-01…09, A2-I1…I12, A2-AC-01…04, A2-OD-01, A2-AD-01, P-A2-01…12, A2-1 binding/consent/reset/idempotency/terminal/fencing, A2-2 default read/measures/status/parity/profile/diagnostics/non-mutation, KHD-69, independent flags and default legacy API.

### 2.2 Labels

A2-3-AMD-01 PD; AMD-02 state/navigation/restoration; AMD-03 combined read/freshness; AMD-04 exact identity; AMD-05 bounded context/workflows; AMD-06 degradation/recovery/rollback. Trace labels only.

### 2.3 Precedence of amended clauses

| Draft clause | Amends (precise frozen clause) | Does not amend |
|---|---|---|
| §3 PD-08, §7.2 | v1.0 §3.1 A2-OD-01 (mobile collapsible conversation panel, lines 114–120) and v1.0 §8 A2-AC-04 (lines 428–438) — mobile presentation only | A2-AD-01; A2-I10; desktop collapsible panel; reading position; accessibility |
| §4 AD-03/AD-04, §7.9 | v1.0 §7 A2-AC-03 (annotation conditions, lines 400–426); A2-2 Scope §§5–6 (request/response, lines 110–231) and §15 handoff (lines 502–535) — representation and client freshness only | A2-2 canonical fields, three statuses, parity, diagnostics, default read |
| §6 TD-01/02/03, §9.1 | v1.0 §§4–6; v1.1 §2.1 (durable boundary transport, lines 43–63); A2-1 Scope v1.0 §§3.1–3.2, 7.2–7.4 and v1.1 §2–4 (lines 63–122) — wire representation at identical accepted bounds | Durable reset; consent; non-revival; immutable binding; idempotency; fencing; both ceilings |
| §6 TD-04, §9.3 | v1.0 §10.3 (no client version-handshake subsystem, lines 531–537) — normal capability read (`GET /api/conversations`, TD-01; Contract §4.7) and per-request confirmation, not a handshake subsystem | No permanent flag; no handshake subsystem; Option A |
| §6 TD-05, §8.2–§8.3 | v1.0 §8 A2-AC-04 (lines 428–451); v1.1 §2.4 (context/authorization, lines 95–116) — read-only ordinary recovery, turn-status, pending records | A2-1 durable binding/lifecycle; consent; KHD-69 |
| §6 TD-07/08, §9.4/§9.7 | v1.0 §§10.1–10.2 (activation / Option A, lines 482–529); v1.0 §10.3 (lines 531–537) — tiered rollback privacy, paired assets, mandatory same-tab recovery | Option A; compatible artifact prerequisite; no intermediate deployment |
| Scope §4–§7 (A2-3 WP-1/2/3) | v1.0 §12 (implementation decomposition, lines 558–569) — three independently accepted work packages inside A2-3 | A2-1/A2-2 closure; A2-4 integrated acceptance |
| §10 | preserved decisions | anything not expressly amended |

### 2.4 Material amendment register (IA-F08)

Each row identifies the original document and paragraph, the original normative requirement, the express replacement or addition, the reason, and the surviving guarantees. Broad references to an entire prior Scope Lock are not used where a precise paragraph can be cited.

| Amendment | Original document/clause | Original requirement | Express replacement/addition | Reason | Surviving guarantees |
|---|---|---|---|---|---|
| A2-3-AMD-01 (presentation) | v1.0 §3.1 A2-OD-01, lines 114–120; v1.0 §8 A2-AC-04, lines 431–438 | Mobile: recipe primary, conversation through a **collapsible panel**. Desktop: recipe primary, collapsible side panel. | Mobile presentation becomes **fullscreen** with explicit transitions (PD-08). Desktop collapsible side panel unchanged. | Accepted PD-08; the frozen collapsible mobile panel is replaced, not silently ignored. | One workspace; one conversation/composer; independent scrolling; reading-position preservation; accessibility/focus; text size; drafts/pending; explicit consent; abandonment; no auto switch/gestures. |
| A2-3-AMD-01/02 (navigation/restoration) | v1.0 §8 A2-AC-04, lines 428–451 | Workspace preserved requirements; no Reader-specific navigation or restoration was required. | Adds bounded session-local Back/Forward (PD-03), same-tab restoration (PD-07), composer intent (PD-06), ephemeral source glass (PD-05/AD-10). | Accepted product directions refine the presentation contract. | One controller; opening/closing/rendering creates no messages/favorites/lists/provider calls; unavailable entries never substituted. |
| A2-3-AMD-03 (canonical/annotation DTO) | v1.0 §7 A2-AC-03, lines 400–426; A2-2 Scope §§5–6, lines 110–231, and §15, lines 502–535 | A2-2 defines canonical fields, full annotation identity binding, effective targets, source-glass echo and three statuses; A2-3 verifies freshness. | Exact `string-v1` representation of the identity-bearing fields only; the canonical/annotation DTO **shape and gates are unchanged**. | Transport representation only; no new measure algorithm. | Default read (`measures` and `measures_status` omitted); `measures=1`; `available`/`composition_failed`/`reader_disabled`; canonical readable on composition failure; `profileRevision` freshness; Favorite version never substitutes. |
| A2-3-AMD-04 (bound transport) | v1.1 §2.1, lines 43–63; A2-1 Scope v1.0 §§3.1–3.2, 7.2–7.4; v1.1 §2–§4, lines 63–122 | Bound recipe/boundary transport stays in the JavaScript safe-integer domain; consent is per-recipe, per-turn, boundary-specific; a boundary outside the domain is refused, never rounded/clamped. | Adds canonical-decimal **wire** representation at the **identical** S/B ceilings and a guarded exact path. No schema, ORM, migration, pairing or consent semantic changes. | Exact identity beyond safe integers is needed only for reads; bound writes keep both persisted ceilings. | Durable reset boundary; monotonicity/non-revival; immutable accepted binding; all-NULL-or-all-present; idempotency/`recipe-`; terminal/CAS/attempt; fencing; both ceilings; `recipe_boundary_unrepresentable`. |
| A2-3-AMD-04 (capability read) | v1.0 §10.3, lines 531–537 | "No mandatory SQL trigger and no client version-handshake subsystem are approved." | Uses the existing confirmed `GET /api/conversations` read as capability evidence; a disposable `limit=1` probe is optional. Per-request confirmation and write guards are added. | A normal application read is not a new handshake endpoint or a version-handshake subsystem. | No dedicated handshake endpoint; no permanent identity flag; Option A doctrine; no client-version handshake subsystem. |
| A2-3-AMD-05 (bounded context) | v1.0 §8 A2-AC-04, lines 440–446; A2-2 §15 | One conversation; explicit consent; explicit abandonment of a failed binding; no silent bound-to-ordinary conversion. | Reader identity and contextual binding are scoped to the **current conversation**; cross-conversation/Favorites Reader/Unified Source remain deferred. | Accepted AD-07 boundary. | Existing Favorites/Shopping workflows; exact source identity; canonical quantities; no new binding field. |
| A2-3-AMD-06 (recovery/rollback) | v1.0 §§10.1–10.2, lines 482–529; v1.0 §10.3; v1.1 §3; A2-2 §15 | Option A is the only rollback baseline; a compatible artifact supports schema 0015 and the durable binding; no client handshake; feature flag alone is not rollback. | Adds read-only ordinary ambiguous recovery (IA-F01-OD-01), exact-only turn-status, mandatory same-tab Shopping recovery, session-continuity-gated restoration, paired assets and Level 1/2 privacy qualification. | IA-F01…IA-F04 remediation without changing A2-1 lifecycle or Option A. | Option A only; both tiers understand schema 0015/binding; exact support required for Level 1 continuity; Level 2 may lack exact but must clean private namespaces and is unqualified otherwise; KHD-69; seven release gates; no intermediate deployment. |
| A2-3-AMD-06 (decomposition) | v1.0 §12, lines 558–569 | A2-3 is one increment: Reader mode, collapsible panels, reading position, consent/abandonment UX, frontend pending adaptation. | A2-3 is decomposed into WP-1 Server Identity Foundation, WP-2 Client Identity Foundation and WP-3 Adaptive Workspace UI, each independently accepted; A2-4 remains integrated acceptance. | Bounded, independently verifiable delivery. | A2-1/A2-2 remain closed; A2-4 authority unchanged; no package absorbs another's work. |

Where this draft conflicts with a preserved clause, the preserved clause controls until Owner acceptance of this draft. Owner approval of a design direction is not a normative freeze.

---

## 3. Product decisions PD-01…PD-12

| ID | Decision |
|---|---|
| PD-01 | Recipe-first desktop; conversation secondary collapsible; ordinary conversation preserved; no mandatory three-column; split ratio parameter. |
| PD-02 | One active Reader recipe; no simultaneous tabs. |
| PD-03 | Reader-specific bounded session-local Back/Forward; forward truncation; no duplicate consecutive. |
| PD-04 | Canonical quantities primary/visible; annotations supplementary; approximations explicit; Russian informal singular, no `ё`. |
| PD-05 | Optional inline source-glass 50–1000 ml; no default; no recipe/profile mutation. |
| PD-06 | Opening eligible recipe selects it for future questions; visible composer indicator; disengage/re-engage without closing; one conversation. |
| PD-07 | Same-tab restoration of recipe/intent after revalidation; no cached content or reusable consent. |
| PD-08 | Mobile fullscreen; explicit transitions; reading position preserved; no auto switch/gestures. |
| PD-09 | Graceful degradation; canonical preserved; hard errors not disguised. |
| PD-10 | Non-blocking conversation; drafts/pending preserved; indication without forced navigation. |
| PD-11 | Conversation-independent access deferred. |
| PD-12 | Reader, not Cooking Mode; no voice. |

---

## 4. Architecture directions AD-01…AD-10

| ID | Direction |
|---|---|
| AD-01 | Exact string identity; opt-in; integer storage; legacy compatibility. |
| AD-02 | Separate Reader selection, composer intent, immutable accepted binding; future-intent only; no server global recipe. |
| AD-03 | One `measures=1`; independent canonical/annotation gates; full fence set; stale rejection. |
| AD-04 | Server-authoritative measures; client `profileRevision`; invalidate after successful/ambiguous saves; reconcile; no server revision/polling/sync. |
| AD-05 | Versioned same-tab pointer; revalidate; no payload/nav/source-glass/consent; memory nav; unavailable not substituted. |
| AD-06 | One workspace/controller/composer; responsive state/drafts/pending/scroll; accessibility/focus/text-size; no mandatory divider. |
| AD-07 | Bounded current-conversation context; defer cross-conversation/Favorites Reader/Unified Source. |
| AD-08 | Reuse Favorites/Shopping; exact source; canonical quantities; safe removal; no editing. |
| AD-09 | Independent flags; `composition_failed` preserves canonical; `reader_disabled` deactivates Reader/intent; no fallback Reader. |
| AD-10 | Ephemeral source-glass; recalc on return; clear on close/F5/conversation change/auth loss/disable. |

---

## 5. Identity principles D01…D05

D01 explicit negotiation/no downgrade; D02 canonical decimal/controlled harmonization; D03 closed coverage/no general modernization; D04 compatibility/fail-closed/mutation-safe recovery; D05 staged Server/Client/Workspace gates.

---

## 6. Technical decisions TD-01…TD-08 (R3 reconciled)

| ID | Decision |
|---|---|
| TD-01 | Exact headers, expected-user, capability read, no handshake, explicit covered routes/adapters, Origin/auth/ownership preserved, grammar/precedence/confirmation/no-store/merged `Vary`. |
| TD-02 | Canonical grammar; M/F/R/S/B ceilings; P JSON integer 0–4; Favorite index numeric/`-1`; versions numeric; UUID/keys unchanged. **Rejected:** string P, null sentinel. Exact history cursors M width; legacy unchanged. Version domains per OD-04. |
| TD-03 | Preserve both bound ceilings; R above S readable, not contextually submittable; `recipe_boundary_unrepresentable`; no clamp/truncate/replace; no schema. |
| TD-04 | JSON root guard + `s1~` DELETE guard; duplicate-key rejection. **Gate allocation:** WP-1 verifies local decoded path/guard behavior, actual legacy-artifact rejection and isolated DB no-side-effect for each covered mutation class; WP-2 verifies actual mixed versions and backend change after capability; A2-4 qualifies the deployment proxy/routing and selected rollback artifact. Static source is not runtime proof. |
| TD-05 | Turn-status exact-only; no mutation/provider/reclaim/lease/generation/receipt/migration; status fields; **independent turn/user/assistant retention predicates**; read-only completed retrieval primary. **IA-F01-OD-01:** ambiguous ordinary recovery is read-only; a prior GET is not an admission fence; no atomic existing-turn-only mechanism; eligible bound turns keep marked-key recovery with recipe/consent omitted and absent-row refusal. Missing/expired is not non-acceptance; pending v1/v2; A2-1 preserved. |
| TD-06 | Exact protocol independent of Reader/generation; no third permanent flag; auth/profile/Telegram outside unless narrowly approved. |
| TD-07 | Level 1 continuity (exact) / Level 2 emergency safety (may lack exact; controlled cleanup before incompatible use); **UUID is necessary but not sufficient for session continuity; restoration fails closed without evidence; F5 restoration preserved and an auth-contract incompatibility stops WP-2 for Owner adjudication**; both verified/authorized; no intermediate deployment; stale tabs/high IDs separate; legacy compatibility cannot fix old-JS aliasing. |
| TD-08 | Same-tab Shopping creation recovery is **mandatory when storage is available**, preserving the original key/source/version/initial states; closed per-record allowlist; 6 h full → minimal indicator; **8 same-tab slots** with pre-dispatch reservation; resource-specific conflict overlap; no queue/receipt/auto resend; storage unavailable runtime-only; no cross-tab/device/per-account capacity promise. |

**R2 additions:** OD-01 ambiguity lifecycle; OD-02 rollback privacy; OD-03 read-only retrieval; OD-04 version domains; OD-05 paired assets in WP-2; OD-06 20 provisional nav; OD-07 gate allocation.

**R3 corrections (IA-F01…IA-F12):** IA-F01-OD-01 read-only ordinary recovery and no new admission mechanism; turn/user/assistant retention predicates (IA-F02); same-tab mandatory Shopping recovery, allowlist, capacity and conflict overlap (IA-F03); session-continuity fail-closed and preserved F5 escalation (IA-F04); completed wire registry and decoder validation (IA-F05/IA-F06); split local/operational gates (IA-F07); precise amendment boundaries (IA-F08); profile/consent/navigation transitions (IA-F09); captured-target removal (IA-F10); crosswalk and candidate evidence (IA-F11); example corrections (IA-F12).

---

## 7. Workspace and measure amendments

### 7.1 One workspace

A2-AD-01/A2-I10 preserved; no parallel subsystem; open/close/render creates no messages/favorites/lists/provider calls.

### 7.2 Presentation

Recipe-first desktop, secondary collapsible conversation, ordinary conversation preserved, no mandatory three-column; mobile fullscreen/explicit transitions/reading position/no auto switch/gestures; responsive state/drafts/pending/scroll; accessibility/focus/text-size; no mandatory divider. Split ratio/breakpoint/transition/scroll final values WP-3. **20 navigation entries is the Owner-accepted provisional bound (OD-06).**

### 7.3 State separation

Active Reader selection, composer intent, immutable accepted binding; opening/navigation/selection affect future intent only; closing/disengaging does not reset durable state; no server active recipe; consent per recipe/turn; disengaged Reader stays visible.

### 7.4 Navigation

Bounded session-local in-memory; forward truncation; **only consecutive duplicates are suppressed** (a deliberate return to the same recipe after an intervening entry is a valid new entry); revalidate; unavailable never substituted; no persistence; 20 provisional. Final measurable presentation values remain WP-3 parameters.

### 7.5 Restoration

Owner, conversation, exact R/P tuple, intent, asset generation, captured time; revalidate authorization, capability, ownership and source; **restoration is gated on session continuity — a matching account UUID is necessary but not sufficient; without continuity it fails closed and prior private state is not restored**; no content/annotations/nav/source-glass/consent; owner-scoped; clear on account change; unavailable not substituted; pending recovery independent. The accepted same-tab F5 restoration requirement is preserved; if the existing auth contract cannot support both continuity privacy and F5 restoration, WP-2 stops and presents the incompatibility for Owner adjudication (§9.4).

### 7.6 Composer context

Eligible open/nav selects for future; visible indicator; disengage/re-engage; one conversation; drafts/pending survive; indication without forced navigation; exact tuple captured at dispatch; `recipe-` key; ordinary distinct; immutable binding; bound reference/consent recovery; current conversation; R above S not bindable; unrepresentable boundary explicit.

### 7.7 Consent

**Pre-reset rule (frozen A2-1).** A recipe is pre-reset when `recipe.message_id <= reset_boundary`; the equality case is pre-reset. Such a source requires explicit consent for the specific question, selected recipe and boundary in force. A stale or mismatched supplied consent is refused; no automatic or silent refresh.

**Supplied consent for a post-reset recipe.** Any supplied consent is validated against the exact recipe and the current boundary **even when the selected recipe is above the boundary**. It does not become acceptable merely because the recipe is post-reset; a mismatched tuple or boundary is `invalid_request`/stale, not silent substitution.

**Renewal and lifecycle.** Renewed consent is tied to one question, one recipe and one boundary. Only a **definitive pre-acceptance** refusal creates no turn and leaves the key unconsumed; corrected **current** consent for the same question and source may then be submitted with the **same marked key** under frozen A2-1. An **accepted terminal** turn keeps its key and immutable binding and remains terminal; it is never revived. Post-acceptance refusal/terminal state stays terminal; non-revival after a reset-note purge is preserved. No reusable consent is persisted. There is no silent bound-to-ordinary fallback. This same-key pre-acceptance correction is distinct from ambiguous bound recovery (which omits recipe/consent) and from a distinct ordinary submission, which requires explicit resolution/abandonment and a new operation identity.

### 7.8 Bounded context/workflows

Current conversation only; defer cross-conversation/Favorites Reader/Unified Source; preserve Favorites; source vs destination distinct; R above S readable not bindable. Favorites save/status/removal; Shopping list creation; exact source; canonical quantities; no editing and no new Favorites domain model.

**Safe removal (observable contract, IA-F10).** Removal reuses the existing explicit two-step confirmation for **one captured, verified Favorite UUID** and its exact source identity. Confirmation is bound to that UUID, the source (message ID plus `recipe_index`, or the text kind) and the current owner/session/operation. The target is never re-resolved from whatever recipe or Favorite becomes selected after confirmation opens. Account, target or operation change invalidates stale confirmation. If the saved copy at the captured UUID changed (an edit keeps the UUID and increments the version), the old confirmation is invalidated; the user must review and freshly confirm the current saved copy through the existing Favorites surface. If the current copy cannot be verified, Reader deletion is withheld, and the target is never re-resolved to a different Favorite. A client re-read does not guarantee atomic protection from an edit after that read; the existing DELETE has no version predicate. Observable cases include an edited copy, a replacement Favorite, a stale confirmation and navigation to another recipe. An unknown deletion outcome is reconciled only against the captured UUID. The existing Favorites surface keeps editing; canonical quantities remain authoritative in Shopping reuse. No version-conditional DELETE or other mutation contract is introduced; if the existing mechanism cannot provide this protection, the precise limitation stops the work for Owner adjudication.

**Shopping recovery.** Same-tab Shopping creation recovery is mandatory when storage is available, under the original key and immutable source/initial-states payload (§8.3); a ledger miss can mean first creation.

### 7.9 Combined read/freshness/gates

One `measures=1` default; canonical/annotation validity independent; fence by account epoch, Reader lifetime, exact tuple, request sequence, effective targets, source-glass echo, captured/current `profileRevision`. A→B→A sequencing; cancellation is not a substitute for stale rejection. Canonical content stays independently valid throughout.

**Profile save outcomes (IA-F09).** The existing client advances its revision on a validated success and returns an unavailable outcome on an uncertain save; a direct reuse could leave stale hints visible. The contract is:

- **Validated success:** apply the confirmed authoritative profile, advance/invalidate the applicable client revision, reject every annotation request that began earlier, and recalculate only from the confirmed data.
- **Definitive pre-write rejection (4xx):** preserve the previously confirmed profile values and preserve annotations only while their other validity/freshness conditions still hold; no revision advance.
- **Ambiguous save (lost/incompatible/5xx):** fence dependent annotations; do not keep presenting potentially stale hints as confirmed; reconcile through an authoritative profile read; recalculate only after confirmed current data.
- **Resume/background return:** revalidate authorization, profile and Reader capability with the existing bounded refresh; no continuous polling and no server-side profile revision.

No new freshness mechanism is introduced.

**Independent validity gates:**

1. invalid negotiation/incompatible top-level response → discard;
2. invalid/unauthorized canonical identity/content → discard;
3. valid canonical + invalid/stale annotations → retain canonical, discard annotations;
4. explicit `composition_failed` → canonical retained;
5. confirmed applicable `reader_disabled` → Reader/intent deactivated, canonical access remains;
6. hard auth/source/transport/service error → existing error, not degraded success.

Invalid annotation block never invalidates independently verified canonical content; annotations without identity/freshness are not accepted.

### 7.10 Degradation

Reader/generation independent; no third flag; `reader_disabled` deactivates Reader/intent but not ordinary chat/Favorites/Shopping/canonical; no fallback Reader; Reader-disabled not a composition error; exact protocol independent.

### 7.11 Source-glass

50–1000 ml; no default; no mutation; exact recipe runtime scope; recalc on return; clear on close/F5/conversation change/auth loss/disable; per recipe in navigation; no persistence.

---

## 8. Turn lifecycle, recovery and Reader-disabled behavior

### 8.1 Preserved binding

A2-1 unchanged: binding/pairing; durable reset/non-revival; consent; idempotency matrix/`recipe-`; terminal `CANCELLED`/CAS/attempt; pre-provider revalidation/final-check window; KHD-69. No new binding field/consent table/migration/server active recipe.

### 8.2 Turn-status and read-only retrieval

Contract §10 defines exact-only `GET /api/conversations/{cid}/turn-status`:

- exact-only; authenticated; ownership-scoped; expected-user + one key;
- selects by authenticated owner through conversation ownership, exact conversation and exact key; joins the retained `user_message_id` in that conversation with role `user`; requires `TurnRequest.expires_at > now` **and** `Message.expires_at > now` for the joined user message; exposes the assistant ID only when its own retention permits, and a completed status that cannot supply a valid retained assistant identity is the existing confirmed `404 turn_not_found`, never a `200 completed` with a null or withheld ID;
- statuses pending/processing/committing/completed/failed/cancelled;
- `conversation_id`, `user_message:{id,text}` (server-normalized stored text), `assistant_message_id` (null unless `completed`; a `completed` result always carries a non-null M), optional `error_code` (omitted where not applicable; existing public code mapping);
- no answer/key/expiry/result flag; no protocol/intent/key echo;
- completed retrieval primary = read-only history algorithm: exact successor `m+1` via temporary BigInt, `before=successor&limit=1`, accept only exact `id`/role; no-cursor branch at M maximum; missing/nonmatch = unavailable;
- no mutation/provider/reclaim/lease;
- server same-key replay preserved but not the client recovery POST;
- missing/expired `404 turn_not_found`, not non-acceptance;
- conditional read-only persistence helper per Contract §10.9; actual modification separately authorized.

### 8.3 Pending and ambiguity

**Freeze status (2026-12-03).** The persistence-schema and transition sentences in the v2, closed-allowlist, full-mutation-recovery, after-six-hours, capacity, conflict-overlap and Shopping-creation bullets are **NOT FROZEN** pending IA-F03 (Contract §11.2–§11.5; Scope §9.1). The v1 read-only bullet, the governing-prerequisite bullet, the account/logout and storage-unavailable bullet, and the no-universal-ledger bullet remain mandatory. IA-F03 stays MAJOR and OPEN.

- **v1 read-only:** `{v:1,turns:[…]}`, 6 h/8; numeric baseline is advisory (unsafe/ambiguous baseline discarded while key/text are retained for read-only lookup); legacy records are never resent or dispatched in the new UI. A v1 record carries no protocol, intent or session-continuity correlation: it is a separate read-only association contract, usable only when owner/conversation/key provenance, evidenced continuity and the server-normalized text validate. Those fields are never fabricated; if the evidence cannot be established, nothing is restored or dispatched.
- **v2:** `{v:2,turns:[…]}`, exact `b`, protocol/intent, 6 h/8 in the same-tab store; record before dispatch; uncertain after F5; reconcile read-only before any user-initiated retry. A restored ordinary record never dispatches; a restored bound record uses only marked-key recovery with recipe/consent omitted (IA-F01-OD-01). A distinct ordinary question requires explicit resolution/abandonment, disclosure and a fresh operation identity.
- **Governing prerequisite for a distinct ordinary new question:** after an ambiguous ordinary attempt, submission requires explicit user resolution/abandonment of the earlier attempt, disclosure that its outcome remains unresolved and may have executed, and a fresh operation identity; no old-key ordinary POST.
- **Closed allowlist:** records retain only the minimum private fields per record type — normalized pending question, original operation identity and key (`server_key` only when actually sent, never invented), original protocol/intent, exact source identity, immutable Shopping source/initial states, owner/session-continuity/resource correlation and timestamps. No recipe content, annotations, reusable consent, tokens or credentials. The earlier blanket content ban is withdrawn.
- **Full mutation recovery:** 6 h, resource-specific identity, local attempt ID, conditionally present `server_key` (omit when absent, never invent), allowlisted immutable payload, pre-dispatch reservation.
- **After 6 h:** convert in place to a minimal uncertainty indicator, remove the private payload, retain the slot until confirmed reconciliation or explicit resolution; expiry is not failure.
- **Capacity:** 8 slots **in the same-tab store**; full+minimal occupy; no silent eviction/overwrite; a ninth slot-requiring mutation is explicitly blocked; reads/ordinary/unrelated capabilities proceed. No global per-account/cross-tab capacity claim.
- **Conflict overlap:** resource-relationship based (item vs parent-list deletion, list operation vs affected children, ambiguous creation, Favorite identity, conversation dependents), not bare ID equality; independent resources stay available.
- **Shopping creation:** mandatory same-tab record with original key, exact source (Favorite snapshot version included) and original `item_states`; the account-lifetime ledger and tombstone decide first creation/replay/mismatch/tombstone/expired/unknown; no auto resend or fresh key from F5, conflict, mismatch or expiry.
- Account/logout cleanup; storage unavailable runtime-only; no cross-tab/device/session promise.
- No universal ledger/new receipt/table/migration.

### 8.4 Reader-disabled matrix

| Case | Reader OFF |
|---|---|
| Ordinary new submission | unaffected |
| Ordinary pending v1 read-only | unaffected; no auto resend |
| Ordinary pending v2 recovery | unaffected; **read-only reconciliation only; no mutating POST** |
| Bound status lookup | available (exact-only read) |
| Completed bound retrieval | available via history read |
| Completed bound server replay | preserved; client does not POST for recovery |
| New bound admission | `409 recipe_reader_disabled`; no writes |
| Existing bound pending | not blocked by flag; subject to boundary/source/retention/lease |
| Existing bound processing/committing | existing completion/cancellation |
| Existing bound failed retryable | not blocked by flag; subject to checks |
| Existing bound cancelled | terminal; no execution |
| Retry/reclaim existing bound | no flag check; pre-provider authorization applies |
| Deterministic terminal refusal | terminal |
| Reader-disabled pre-acceptance | 409; no writes |

Source: `turn_runner.py:279-281` (flag only for a new bound request; recovery/replay/ordinary never consult it); `turns.py:954-966` (flag check only in `existing is None`), `993-1027` (existing request path). An accepted but unfinished bound request is not automatically executable; boundary/source/retention/lease/terminal checks still apply. No contradiction with A2-1 "safe recovery preserved." If Owner intended suspension, separate adjudication.

---

## 9. Compatibility, bounds and rollback

### 9.1 Ceilings

M `9223372036854775807`; F `4611686018427387904`; R `999999999999999999`; S/B `9007199254740991`. Both bound ceilings persisted; no schema/ORM/migration change; R above S readable not bindable; `recipe_boundary_unrepresentable`; no clamp/truncate/replace.

### 9.2 Guards

Contract §7. Compatibility, not authorization. **WP-1** requires actual legacy-artifact rejection and local decoded guard/no-side-effect evidence; **WP-2** requires actual backend-change evidence after capability for each mutation class; **A2-4** qualifies the selected rollback artifact and deployment proxy/routing. Static analysis is not runtime proof; U-12 remains outstanding.

### 9.3 Capability independence

Exact protocol independent of Reader/generation; no third permanent flag; auth/profile/Telegram outside unless narrowly approved.

### 9.4 Tiered rollback and privacy

**Continuity is evidenced, not inferred.** `GET /auth/me` returns only `user_id` and `session_expires_at`; neither proves that a silent same-account session replacement did not occur. A matching UUID is necessary but **not sufficient**. Restoration under unproven continuity fails closed, invalidates prior in-flight results and does not surface prior private state. The actual continuity evidence must be established within the existing auth contract; **no auth/session API expansion is authorized here**.

**Level 1 continuity:** exact-capable; compatible recovery only after authorization **and** evidenced session continuity; owner/pending identity scoped to the confirmed session. **Level 2 emergency safety:** may lack exact; **controlled cleanup of new private namespaces before the affected tab uses the incompatible legacy frontend**; no assumption legacy clears; inert ≠ deleted; loss accepted, not failure; an artifact that cannot guarantee cleanup is not qualified.

**F5 and coverage.** Same-account logout/login, silent same-account replacement without an observed 401, F5, duplicate/copied tabs, browser-history restoration, mixed assets, Level 1, Level 2, return to exact-capable and unavailable storage are each covered by the fail-closed rule. The accepted same-tab F5 restoration requirement is preserved; if the existing auth contract cannot establish both privacy safety and F5 restoration, **WP-2 stops and presents the precise incompatibility for Owner adjudication** rather than silently removing restoration. Both tiers verified/authorized; potential Level 1 candidate only; no intermediate deployment. Logout/account switch clear known formats/invalidate state; no same-UUID restore; mixed assets fail before exact mutation; returning exact-capable does not auto-restore without continuity; no remote cleanup of closed tabs; no global session management.

### 9.5 Compatibility matrix

Old/old existing; old/new legacy/no exactness; new/new capability/guards/recovery; new/old no confirmation/no exact mutation; backend change guard fails; lost/downgraded/malformed unknown; rollback while exact UI open exact Option A reads/recovery vs non-exact blocks/suspends; inconsistent backends no merge/clear, capability unavailable until fresh read.

### 9.6 Outcome taxonomy

Prevented; definitive rejection; valid acceptance; unknown. Later refusal ≠ earlier outcome; missing turn-status ≠ non-acceptance; resource state ≠ attribution.

### 9.7 Paired assets

Mandatory WP-2 acceptance: shell/controller/JS one generation; mismatched bootstrap fails before exact mutation; mechanism WP-2; ETags cannot change running tab; WP-3 preserves/regressions; stale legacy high-ID separate release adjudication.

### 9.8 No schema change

No migration/column/table/index/constraint/ORM. 0015 unchanged, unapplied to Production.

---

## 10. Preserved decisions and invariants

A2-OD-01; A2-AD-01; P-A2-01…12; A2-AC-01…04 as refined; A2-I1…I12; durable reset/non-revival; consent; idempotency/`recipe-`; terminal/CAS/attempt; storage/0015; KHD-69; Reader flag OFF; independent generation; D-1 statuses; canonical access independent; Option A only; seven gates; HH-REL-01 not transferable; KHD-50 separate.

---

## 11. Verification obligations (OD-07)

No verification executed. WP-1: server parser/DTO/raw HTTP/guard/DB evidence with explicit request fixtures (including M-width and M-max history behavior), actual legacy parser/artifact rejection, guarded mutation, isolated DB side effects. WP-2: exact client decoder and temporary `BigInt` arithmetic, malformed-response state rejection, paired server/client conformance, actual frontend/backend compatibility, backend change after capability, recovery/paired assets/account-storage privacy. WP-3: rendered Reader, accessibility/focus/reading position, composer lifecycle, freshness/navigation/responsive. A2-4: actual rollback artifact qualification, proxy/routing, integrated/release evidence, seven gates. Static/mock cannot substitute. Production not required for local development. AC-01…AC-14 mapped in Scope §10.4; IPD findings remain open where runtime evidence is required.

---

## 12. Traceability

### 12.1 All 35 decisions

| ID | Location |
|---|---|
| PD-01 | §3, §7.2 |
| PD-02 | §3, §7.2 |
| PD-03 | §3, §7.4 |
| PD-04 | §3, §7.9 |
| PD-05 | §3, §7.11 |
| PD-06 | §3, §7.6 |
| PD-07 | §3, §7.5 |
| PD-08 | §3, §7.2 |
| PD-09 | §3, §7.9, §7.10 |
| PD-10 | §3, §7.6 |
| PD-11 | §3, §7.8 |
| PD-12 | §3, §7, §10 |
| AD-01 | §4; Contract |
| AD-02 | §4, §7.3 |
| AD-03 | §4, §7.9 |
| AD-04 | §4, §7.9 |
| AD-05 | §4, §7.5 |
| AD-06 | §4, §7.2, §7.6 |
| AD-07 | §4, §7.8 |
| AD-08 | §4, §7.8 |
| AD-09 | §4, §7.10, §8.4 |
| AD-10 | §4, §7.11 |
| D01 | §5; Contract §4 |
| D02 | §5; Contract §6 |
| D03 | §5; Contract §3 |
| D04 | §5; Contract §4/§5/§7/§12 |
| D05 | §5; Scope WP |
| TD-01 | §6; Contract §4/§5/§8 |
| TD-02 | §6; Contract §2/§3/§6 |
| TD-03 | §6, §7.8, §9.1 |
| TD-04 | §6; Contract §7/§9.2 |
| TD-05 | §6; Contract §10/§11; §8 |
| TD-06 | §6, §9.3 |
| TD-07 | §6, §9.4 |
| TD-08 | §6; Contract §11; §8.3 |

### 12.2 OD-01…OD-07

OD-01 → §8.3, Contract §11; OD-02 → §9.4, Contract §12.4–§12.5; OD-03 → §8.2, Contract §10.5; OD-04 → §6, Contract §2/§3/§6; OD-05 → §9.7, Scope WP-2; OD-06 → §7.2/§7.4, Scope WP-3; OD-07 → §11, Scope §10. **IA-F01-OD-01** → §8.2–§8.3, Contract §10.11, Scope WP-1/WP-2/WP-3.

### 12.3 Findings

- IPD-F01…F08: Contract §16.3.
- TEYA-IPD-F01…F06 with original severities: Contract §16.4.
- TEYA-DL-F01…F11: Contract §16.5.
- IA-F01…IA-F12 with independent severities: Contract §16.6.
- IA-R1-F01…F02 with independent severities: Contract §16.6.1.

All **39** findings retained; none marked closed by documentary treatment. IA-01-R3 independently verified 13 of the 14 IA/IA-R1 findings (IA-F01, IA-F02, IA-F04–F12, IA-R1-F01/F02); IA-F03 (**MAJOR**) remains OPEN. No finding is waived.

### 12.4 AC-01…AC-14

Scope §10.4; original substantive coverage preserved; Owner corrections applied. The corrected crosswalk separates local foundational evidence (WP-1 actual legacy rejection/isolated DB; WP-2 actual mixed versions/pairing/privacy) from operational proxy/rollback-artifact qualification (A2-4), maps independent canonical/annotation validity to WP-3, and restores candidate/remediation/re-audit/final-regression evidence to AC-14.

---

## 13. Governance and release restrictions

Seven gates open: rollback artifact; disposable-copy migration/rollback rehearsal; schema 0015 recovery rehearsal; migration/object-contract/operational-checkout consistency; model-specific context limits/provider error; KHD-50; KHD-29. KHD-50 FIX-01 24 PASS/6 FAIL; HH-REL-01 not inherited; seven Playbook proposals PROPOSED; Owner-only Git; A2-2 registration pending; no STATUS/DECISIONS update; Production unchanged; 0015 unapplied; no new KHD; no freeze/implementation authorization.

---

## 14. Unresolved register

| ID | Status | Detail |
|---|---|---|
| U-01 | EVIDENCE-SUPPORTED RESOLUTION | IPD supplied |
| U-02 | EVIDENCE-SUPPORTED RESOLUTION | 21 routes verified |
| U-03 | EVIDENCE-SUPPORTED RESOLUTION | AC map |
| U-04 | OWNER-ACCEPTED NORMATIVE (OD-01, refined by IA-F03) | same-tab 6 h/8 full + minimal indicator; allowlist |
| U-05 | EVIDENCE-SUPPORTED RESOLUTION | status/read-only retrieval; independent expiry predicates |
| U-06 | EVIDENCE-SUPPORTED RESOLUTION | error envelope |
| U-07 | EVIDENCE-SUPPORTED RESOLUTION | favorites route/UUID |
| U-08 | OWNER-ACCEPTED NORMATIVE (OD-04) | version domains |
| U-09 | OWNER-ACCEPTED NORMATIVE (OD-05) + OPEN IMPLEMENTATION PARAMETER | WP-2 pairing; mechanism |
| U-10 | OWNER-ACCEPTED NORMATIVE (OD-06) + OPEN IMPLEMENTATION PARAMETER | 20 provisional; final WP-3 |
| U-11 | OWNER-ACCEPTED NORMATIVE (OD-02) + OPEN IMPLEMENTATION PARAMETER | Level 2 cleanup; mechanism |
| U-12 | OUTSTANDING RUNTIME EVIDENCE | actual legacy artifact/local HTTP/DB/mixed versions; deployment proxy A2-4 |
| U-13 | EVIDENCE-SUPPORTED RESOLUTION | 365-day/account-lifetime; three independent deadlines |
| U-14 | EVIDENCE-SUPPORTED RESOLUTION | read-only history algorithm; legacy parser width caveat |
| U-15 | EVIDENCE-SUPPORTED RESOLUTION | all 39 findings registered |
| U-16 | OWNER-ACCEPTED NORMATIVE (IA-F01-OD-01) | ambiguous ordinary recovery read-only; atomic existing-turn-only recovery deferred |
| U-17 | OPEN IMPLEMENTATION PARAMETER / OWNER ADJUDICATION IF BLOCKED | session-continuity evidence within existing auth; F5 restoration preserved or WP-2 escalates |
| U-18 | AUTHOR REMEDIATION PENDING INDEPENDENT VERIFICATION | IA-F01…IA-F12 remediated in R3/R4/R5; IA-01-R3 verified 13 of 14 and left IA-F03 OPEN (Scope §9.1); not closed |
| U-19 | OPEN IMPLEMENTATION PARAMETER | scenario registration via `run_scenarios.js`/`logic_scenarios.js` |
| U-20 | RELEASE-ONLY DECISION | stale legacy-tab high-ID policy; rollback artifact qualification |

**REQUIRED OWNER ADJUDICATION(S):** stale legacy high-ID release risk; U-12 authorization; final U-10 values; Level 2 artifact qualification blocker if any; U-17 continuity incompatibility if WP-2 cannot satisfy both privacy and F5 restoration under the existing auth contract.

**Evidence limitations:** no implementation/tests/Git/DB/browser/network/mixed-version/proxy/rollback/Production. Static source is not runtime proof. IPD-01 limitations remain.

---

## 15. Owner acceptance record

**WP-1 BOUNDED NORMATIVE FREEZE — ACCEPTED / OWNER ACCEPT (2026-12-03, KHD-74).** The accepted scope is exactly the WP-1 Server Identity Foundation normative requirements in Scope §9.1.B. The WP-2 storage portion remains **NOT FROZEN** (IA-F03 MAJOR OPEN). Implementation, persistence-helper modification, migration, activation, deployment and release remain **NOT AUTHORIZED**; the A2-3 package remains **NOT IMPLEMENTED / NOT RELEASED**. No finding is waived or downgraded. The freeze attaches only to the accepted WP-1 normative requirements; traceability and historical evidence records are not thereby made immutable implementation requirements. This is Owner normative acceptance only; it is not source-implementation authorization, implementation acceptance or Production release authorization. WP-1 implementation requires a subsequent explicit Owner authorization.

---

## 16. WP-1 normative freeze preparation

Owner governance decision OG-01 separates the WP-1 normative freeze from the WP-2 client-storage portion. The clause-level boundary and exclusions are in Contract §18; the authoritative boundary, the three IA-F03 obligations and the bounded dependency check are in Scope Lock §9.1. The Owner accepted the WP-1 boundary on 2026-12-03 (KHD-74); IA-F03 remains MAJOR and OPEN, the WP-2 storage portion is not frozen, and implementation is not authorized; all prior gates and sequencing are unchanged.

---

*End of PP-01-A2 Architecture Lock v1.2 (R5) — WP-1 NORMATIVE REQUIREMENTS FROZEN / OWNER ACCEPT (2026-12-03, KHD-74) — WP-2 STORAGE PORTION (IA-F03) NOT FROZEN — IMPLEMENTATION NOT AUTHORIZED — A2-3 PACKAGE NOT IMPLEMENTED / NOT RELEASED. R5 is a bounded residual documentary correction of the IA-01-R2 independent verification; this preparation is not an implementation authorization.*
