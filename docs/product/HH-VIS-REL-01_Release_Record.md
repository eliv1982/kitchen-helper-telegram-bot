# House Helper — HH-VIS-REL-01
## Visual Release Record and Owner Decision

| Field | Value |
|---|---|
| Record | HH-VIS-REL-01 — static Fedya visual release record |
| Decision date | 2026-12-19 |
| Owner decision | **HH-VIS-REL-01-OD-01** — release-specific conditional exception to KHD-50 (no new global KHD number assigned) |
| Exclusive executable candidate | `cd32408e8496c4ba05ff378a110c34257ba6ad84` |
| Verified production base | `9c03b75f9815fd5f071a2134c8f3b7fc8330b9ca` |
| Release scope | Independently audited static Fedya visual integration and directly related tests only |
| Current status | **CONDITIONAL RELEASE EXCEPTION RECORDED / EXACT-CANDIDATE CI #114 SUCCESS / PRE-DEPLOYMENT EVIDENCE VERIFIED / IMMEDIATE PRE-CUTOVER RECHECKS AND OWNER DEPLOYMENT AUTHORIZATION PENDING / DEPLOYMENT NOT AUTHORIZED** |
| Deployment | **NOT AUTHORIZED and NOT PERFORMED.** Pre-deployment evidence is verified; immediate pre-cutover rechecks and separate explicit Owner authorization under KHD-29 remain required. |

## 1. Purpose and status

This record documents the Owner-approved **HH-VIS-REL-01-OD-01** conditional release exception
for the static Fedya visual integration and records the implementation and independent audit
chronology. It is an additive documentary record only. It changes no executable code, test,
configuration, artwork, migration, dependency, prompt, authentication or deployment asset.

It preserves all earlier evidence and decisions without rewriting them. The original
**HH-BRAND-01-FIX-01 Behavioral Evaluation remains FAILED — 24 PASS / 6 FAIL**, with cases 1, 2,
21, 22, 24 and 25 unresolved. KHD-50 remains in force for every other release. FIX-02 remains
**OPEN / PAUSED**; AG-03, AG-04 and unfinished PP-01-A2 work remain unauthorized. Existing UX-08
and UX-09 limitations remain unchanged.

This record was later updated documentation-only with verified pre-deployment evidence
(CI #114, HH-VIS-09A, HH-VIS-09B, HH-VIS-09D and HH-VIS-01B cleanup confirmation, §13). The
executable release SHA remains `cd32408e8496c4ba05ff378a110c34257ba6ad84`; documentation changes
do not replace it.

## 2. Candidate identity, production baseline and scope

- **Exclusive executable candidate:** `cd32408e8496c4ba05ff378a110c34257ba6ad84`.
- **Verified production base:** `9c03b75f9815fd5f071a2134c8f3b7fc8330b9ca`.
- **Release scope:** the independently audited static Fedya visual integration and directly
  related tests only.
- **Production state:** unchanged, on schema 0014 and the original serving image; no deployment
  has occurred.
- The exception applies exclusively to the candidate above. A separate documentation commit may
  record this decision but does not change the authorized executable SHA.
- The exception does not authorize deployment and does not extend automatically to any later
  release.

## 3. Owner decision — HH-VIS-REL-01-OD-01

On December 19, 2026, the Owner approved **HH-VIS-REL-01-OD-01**, a narrow conditional exception
to KHD-50, with these terms:

1. The exception applies exclusively to executable candidate
   `cd32408e8496c4ba05ff378a110c34257ba6ad84`.
2. The verified production base is `9c03b75f9815fd5f071a2134c8f3b7fc8330b9ca`.
3. The scope is the independently audited static Fedya visual integration and directly related
   tests only.
4. The original FIX-01 Behavioral Evaluation remains **FAILED — 24 PASS / 6 FAIL**; cases 1, 2,
   21, 22, 24 and 25 remain unresolved.
5. The Owner accepts the previously identified residual risks exclusively for this visual
   release.
6. Comparative behavioral equivalence, improvement or deterioration against running production
   is not independently established. This uncertainty is accepted for this candidate only.
7. No additional Behavioral Evaluation or completion of FIX-02 is required for this specific
   release.
8. **KHD-50 remains in force for every other release.** FIX-02 remains **OPEN / PAUSED**; AG-03,
   AG-04 and unfinished PP-01-A2 work remain unauthorized.
9. Existing UX-08 and UX-09 limitations remain unchanged.
10. The exception becomes effective only after exact-candidate full CI, production preflight,
    isolation/provenance verification, confirmation of schema 0014 with no migration required,
    verified backup, isolated restore and rollback readiness.
11. Deployment requires separate explicit Owner authorization under KHD-29.
12. Post-deployment infrastructure, data integrity, desktop Web, iPhone and Telegram verification
    remains mandatory.
13. A separate documentation commit may record this decision but does not change the authorized
    executable SHA.

This decision identifier is release-specific and does not consume or assign a new global KHD
number. It is additive to, and does not rewrite, KHD-50, KHD-56 or the prior HH-REL-01 record.

## 4. Implementation and independent audit chronology

| Stage | Record |
|---|---|
| **HH-VIS-01B** | Historical disclosed operational deviation: a temporary remote hash-file write was performed during HH-VIS-01B. The deviation is preserved as historical fact; cleanup was completed and absence confirmed on **2026-12-19 at 15:11:39Z** (see §10). |
| **HH-VIS-02** | Static Fedya visual integration implemented in the isolated worktree: approved artwork served from the site's static assets; header brand portrait; assistant identity row; empty-welcome full-body illustration; supporting layout/CSS and directly related DOM/UI tests. |
| **HH-VIS-03** | Independent implementation audit found two required findings: **Finding 1 — MAJOR:** initial empty-welcome scroll position depended on a conversation ID change, missing first sign-in with no conversations and saved empty conversations transitioning from loading to ready; **Finding 2 — MINOR:** decorative Fedya image exceptions in DOM assertions were insufficiently constrained to expected wrappers, roles, sources, counts and image-only attributes. |
| **HH-VIS-04** | Remediation of both HH-VIS-03 findings: empty-welcome first display now starts at the top across initial sign-in, loading a saved empty conversation and opening a draft from history, with later renders preserving user-controlled scroll and existing older-message/pending/nonempty behavior; DOM assertions were constrained to decorative wrappers, sources, attributes and independent attachment placement/count/security checks. |
| **HH-VIS-05** | Independent follow-up audit identified a remaining DOM assertion condition: anchor the header portrait and wrapper to the actual application header; anchor the welcome illustration and wrapper to the actual conversation message pane; anchor assistant identity rows to actual assistant messages in the message pane; derive expected welcome presence or absence from explicit scenario state; add targeted negative verification for correctly formed artwork wrappers placed in unrelated interface regions. |
| **HH-VIS-06** | Addressed the remaining HH-VIS-05 condition in `tests/js/dom_scenarios.js` only, with strict application-shell/message-pane anchoring, explicit welcome expectations **true/false** per scenario state, and targeted negative tests rejecting correctly formed artwork wrappers in unrelated interface regions. Attachment-specific placement/count checks and existing meaningful security assertions were preserved. |
| **Final independent implementation verification** | **PASS — both implementation findings CLOSED.** Finding 1 is CLOSED; Finding 2 is CLOSED. |
| **HH-VIS-09A** | Preflight and isolation: **PASS** (see §13). |
| **HH-VIS-09B** | Backup and isolated restore: **PASS**, cleanup confirmed; two successful isolated rehearsals; local root-only plaintext recovery point; no new offsite copy created (see §13). |
| **Exact-candidate CI #114** | **SUCCESS** at `cd32408e8496c4ba05ff378a110c34257ba6ad84`, run `50501639279`; both Python 3.10 and 3.12 matrix jobs passed (see §13). |
| **HH-VIS-09D** | Candidate image `house-helper:cd32408e8496` built and payload-verified (108/108 match); runtime and dependency tree unchanged; exact rollback image retained; production unchanged (see §13). |

## 5. Accepted artwork

The accepted artwork consists of the two same-origin static Fedya assets served by the candidate:

| Asset | Accepted placement and role | Intrinsic display dimensions | SHA-256 | Accessibility / security |
|---|---|---|---|---|
| `house_helper/web/static/fedya-full.webp` | Fedya full-body illustration in the empty welcome only, inside the conversation message pane (`.empty-welcome > .welcome-art`); sits beside the greeting on wide screens and compactly above it on narrow screens | 1024 × 1536 | `3b08f9a6ea2dbea06fac43c77fbbca67affe4baa9481c21cc6715ebd4700a4de` | Decorative: `alt=""`, `aria-hidden="true"`, no focus; not shown outside the expected welcome |
| `house_helper/web/static/fedya-portrait.webp` | Compact Fedya portrait in the application header beside the brand (`.topbar .brand-wrap .brand-portrait`) and in assistant identity rows (`.msg-assistant > .msg-head > .msg-avatar`); the visible name is «Федя» | 160 × 160 | `45dfd9875a747127f8306ee045ff68f66e93af6fb4b6b814f99df62cf26c5dde` | Decorative image: `alt=""`, `aria-hidden="true"`, no focus; identity row is aria-hidden and repeats the existing screen-reader attribution; never added to user or pending messages or unrelated interface regions |

The accepted visual integration assigns no artwork to attachments, profile, shopping, favorites,
Telegram, authentication or other interface regions. Attachment image handling remains on its own
validated `/api/attachments/...` route and existing security bounds.

## 6. Developer-reported testing evidence

These results are **developer-reported** evidence for the final implementation state; they are
not independent-audit findings and are not exact-candidate full CI:

- **DOM scenarios:** **209 passed** in `tests/test_web_ui_dom.py` (final HH-VIS-06 state, including
  the targeted scroll regressions and targeted negative artwork-wrapper checks).
- **Focused offline suites:** **878 passed** across `tests/test_web_ui.py`,
  `tests/test_web_ui_assets.py`, `tests/test_web_ui_dom.py`,
  `tests/test_web_ui_integration.py` and `tests/test_web_ui_logic.py`.

The earlier HH-VIS-04 developer runs and the HH-VIS-05 follow-up condition are preserved in the
chronology above; the 209/878 figures are the final developer-reported totals after HH-VIS-06.

## 7. Independent audit findings and final verdict

- **Findings:** HH-VIS-03 raised Finding 1 (**MAJOR**, initial empty-welcome scroll position) and
  Finding 2 (**MINOR**, weakened DOM assertions). HH-VIS-04 remediated both; HH-VIS-05 identified
  the remaining DOM-anchoring condition, addressed by HH-VIS-06.
- **Final independent implementation verdict: PASS.**
- **Implementation finding dispositions:** Finding 1 — **CLOSED**; Finding 2 — **CLOSED**.
- The independent implementation verdict and findings are separate from the developer-reported
  test counts in §6 and from the exact-candidate full CI gate in §9.

## 8. Owner visual acceptance

The Owner accepted the static Fedya visual integration recorded in §5. Owner visual acceptance is
product/visual acceptance only: it does not replace exact-candidate full CI, does not by itself
authorize deployment and does not rewrite the FAILED 24/6 FIX-01 Behavioral Evaluation or the
KHD-50 release gate for other releases.

## 9. Outstanding release gates

| Gate | Requirement | State |
|---|---|---|
| **Exact-candidate full CI** | Full CI at the exact executable candidate `cd32408e8496c4ba05ff378a110c34257ba6ad84` (verified, not merely developer-reported) | **PASS — CI #114, run `50501639279`, SUCCESS; both Python 3.10 and 3.12 matrix jobs passed (see §13)** |
| **Production preflight** | Production preflight against the verified production base `9c03b75f9815fd5f071a2134c8f3b7fc8330b9ca` | **PASS — HH-VIS-09A; immediate pre-cutover rechecks remain required** |
| **Isolation / provenance verification** | Confirm candidate identity, release ancestry and operational isolation | **PASS — HH-VIS-09A; owner-prepared incremental Git bundle transfer and detached checkout verified at exact candidate SHA and parent; immediate pre-cutover rechecks remain required** |
| **Schema** | Confirm schema 0014 with no migration required | **CONFIRMED — production remains unchanged on schema 0014; no migration required; immediate pre-cutover rechecks remain required** |
| **Backup** | Verified backup | **PASS — HH-VIS-09B; archive SHA-256 `2e23423afa0fda5e7e78948bf7f1523eadfc06ea1642119374b8716fbdc6a6ea`, published 15:43:45Z; local root-only plaintext recovery point; no new offsite copy created; immediate pre-cutover rechecks remain required** |
| **Restore** | Isolated restore verification | **PASS — HH-VIS-09B; two successful isolated rehearsals; cleanup confirmed; immediate pre-cutover rechecks remain required** |
| **Rollback readiness** | Rollback readiness confirmed | **VERIFIED — exact rollback image retained: `house-helper:9c03b75f9815`, `sha256:a450601b22b9cb7e81bb98d4d9a4a6dfb0d62179b505bf52a1948b4f258d0674`; immediate pre-cutover rechecks remain required** |
| **Deployment authorization** | Separate explicit Owner authorization under KHD-29 | **NOT AUTHORIZED** |
| **Deployment and post-deployment acceptance** | Infrastructure, data integrity, PostgreSQL, desktop Web, iPhone and Telegram verification | **NOT AUTHORIZED / NOT PERFORMED / PENDING** |

Verified pre-deployment evidence satisfies the pre-deployment gates recorded from HH-VIS-09A,
HH-VIS-09B and HH-VIS-09D and exact-candidate CI #114 (see §13), but the exception and release
remain subject to **immediate pre-cutover rechecks**. Deployment remains a separate explicit
Owner authorization under KHD-29 and has not been authorized or performed. Production remains
unchanged on schema 0014 and the original serving image. Post-deployment infrastructure, data
integrity, PostgreSQL, desktop Web, iPhone and Telegram verification remains mandatory.

## 10. Historical operational deviation — HH-VIS-01B temporary remote hash-file write

During **HH-VIS-01B**, a temporary remote hash-file write was performed. This is preserved as a
previously disclosed **operational deviation** in the visual release chronology; the historical
deviation is not rewritten or reclassified as approved operational practice. Cleanup was
completed and absence was confirmed on **2026-12-19 at 15:11:39Z**.

## 11. Preserved historical constraints

- **KHD-50 remains in force for every other release.** This exception is limited to the single
  candidate and scope named in §2–§3.
- The original **HH-BRAND-01-FIX-01 Behavioral Evaluation remains FAILED — 24 PASS / 6 FAIL**;
  cases 1, 2, 21, 22, 24 and 25 remain unresolved and are not reclassified.
- **FIX-02 remains OPEN / PAUSED.** Its architecture, Scope Lock, implementation and any
  additional behavioral evaluation are not started or authorized by this record.
- **AG-03, AG-04 and unfinished PP-01-A2 work remain unauthorized.**
- Existing **UX-08** and **UX-09** limitations remain unchanged.
- The prior HH-REL-01 record (`docs/product/HH-REL-01_Release_Record.md`) and KHD-56 remain
  historical decisions; this record does not modify them or assign a new global KHD number.

## 12. What this record does not establish

- It does not establish deployment authorization, deployment or post-deployment acceptance.
- It does not replace the requirement for immediate pre-cutover rechecks or the separate explicit
  Owner authorization under KHD-29.
- It does not establish comparative behavioral equivalence, improvement or deterioration against
  running production; that uncertainty is accepted only for this candidate.
- It does not change, reopen or rewrite the FIX-01 Behavioral Evaluation or its frozen rubric.
- It does not authorize FIX-02 work, AG-03, AG-04 or PP-01-A2.
- It does not erase or reclassify the historical HH-VIS-01B operational deviation; cleanup
  completion is recorded separately.

## 13. Verified pre-deployment evidence (HH-VIS-09A, HH-VIS-09B, HH-VIS-09D and CI #114)

This section records verified pre-deployment evidence supplied after the Owner decision. It is
documentary only and does not alter the approved Owner decision, executable candidate
`cd32408e8496c4ba05ff378a110c34257ba6ad84`, or any runtime, test, configuration or artwork
content. The executable release SHA remains `cd32408e8496c4ba05ff378a110c34257ba6ad84`;
documentation changes do not replace it.

### 13.1 Exact-candidate CI #114

- **Result:** **SUCCESS** at executable candidate `cd32408e8496c4ba05ff378a110c34257ba6ad84`.
- **CI run:** #114, run ID `50501639279`.
- **Matrix:** both Python **3.10** and **3.12** matrix jobs passed, including PostgreSQL preflight,
  Alembic check, the PostgreSQL and SQLite suites.
- **Python 3.10:** **12,794 passed** across the three explicitly executed suites.
- **Python 3.12:** **12,795 passed** across the three explicitly executed suites.
- **Skip reasons:** optional real-rclone, application-image integration tests and
  Python-version-specific SQLite API. **No Node DOM skip was reported.**

### 13.2 HH-VIS-09A — preflight and isolation

- **HH-VIS-09A preflight and isolation: PASS.**
- **Owner-prepared incremental Git bundle transfer and detached checkout:** verified at the exact
  candidate SHA and parent. Bundle SHA-256:
  `ce07a3974d9f22da333732380fd07ddbd07bbadacbe1c5b7a5c9aa8d13414552`.

### 13.3 HH-VIS-09B — backup and isolated restore

- **HH-VIS-09B backup and isolated restore: PASS; cleanup confirmed.**
- **Archive SHA-256:**
  `2e23423afa0fda5e7e78948bf7f1523eadfc06ea1642119374b8716fbdc6a6ea`.
- **Published:** `15:43:45Z`.
- **Rehearsals:** **two successful isolated rehearsals**.
- The recovery point is a **local root-only plaintext recovery point**; **no new offsite copy was
  created**.

### 13.4 HH-VIS-09D — candidate image, payload comparison and rollback

- **Candidate image:** `house-helper:cd32408e8496`.
- **Image ID:** `sha256:c0bc469f2c6572b2ede27d2b8fb937d7a1b6dedd7bf94fd9452d0a48d90ec9eb`.
- **Candidate checkout/image payload:** **108/108 match**.
- **Differences from the serving image:** **five approved visual file differences**; **103
  unchanged**; **zero removed**.
- **Runtime and dependency tree:** **unchanged**.
- **Exact rollback image retained:** `house-helper:9c03b75f9815`,
  `sha256:a450601b22b9cb7e81bb98d4d9a4a6dfb0d62179b505bf52a1948b4f258d0674`.
- **Production remains unchanged:** on schema 0014 and the original serving image. No production
  operation or deployment was performed.

### 13.5 Immediate pre-cutover rechecks and authorization

Verified evidence does not remove the requirement for immediate pre-cutover rechecks. Deployment
still requires separate explicit Owner authorization under KHD-29, and post-deployment
infrastructure, data integrity, desktop Web, iPhone and Telegram verification remains mandatory.

## 14. Documentation files changed

- `docs/DECISIONS.md` — additive release-specific decision section **HH-VIS-REL-01-OD-01** only
  (HH-VIS-08).
- `docs/product/HH-VIS-REL-01_Release_Record.md` — new document (HH-VIS-08); updated
  documentation-only with verified pre-deployment evidence (CI #114, HH-VIS-09A, HH-VIS-09B,
  HH-VIS-09D and HH-VIS-01B cleanup confirmation).

No executable code, test, configuration, artwork, migration, dependency, prompt or deployment
asset was modified. No Git operation, test run, external call or production operation was
performed to write this record or its update.

**Final status: OWNER-APPROVED CONDITIONAL RELEASE EXCEPTION RECORDED — EXACT-CANDIDATE CI #114 SUCCESS — PRE-DEPLOYMENT EVIDENCE VERIFIED — IMMEDIATE PRE-CUTOVER RECHECKS AND KHD-29 DEPLOYMENT AUTHORIZATION PENDING — DEPLOYMENT NOT AUTHORIZED.**
