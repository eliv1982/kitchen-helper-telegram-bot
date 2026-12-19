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
| Current status | **HH-VIS-REL-01 — RELEASED / ACCEPTED / CLOSED.** |
| Deployment | **DEPLOYED — HH-VIS-10B TECHNICAL VERIFICATION PASSED.** Explicit Owner authorization under KHD-29 received 2026-12-19; production cutover completed approximately 17:30:28 UTC; executable revision `cd32408e8496c4ba05ff378a110c34257ba6ad84`; running image `house-helper:cd32408e8496` (`sha256:c0bc469f2c6572b2ede27d2b8fb937d7a1b6dedd7bf94fd9452d0a48d90ec9eb`). |
| Final acceptance | **ACCEPTED by Owner and Teya on 2026-12-19** (production Owner acceptance evidence in §14.3). |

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
(CI #114, HH-VIS-09A, HH-VIS-09B, HH-VIS-09D and HH-VIS-01B cleanup confirmation, §13), and
then with final deployment, refreshed recovery point and production Owner acceptance evidence
(§14). On 2026-12-19 the Owner and Teya accepted **HH-VIS-REL-01**, and HH-VIS-10B completed the
authorized deployment with technical verification passed. The final status is
**HH-VIS-REL-01 — RELEASED / ACCEPTED / CLOSED.** All historical findings, decision boundaries
and evidence are preserved. The executable release SHA remains
`cd32408e8496c4ba05ff378a110c34257ba6ad84`; documentation changes do not replace it.

## 2. Candidate identity, production baseline and scope

- **Exclusive executable candidate:** `cd32408e8496c4ba05ff378a110c34257ba6ad84`.
- **Verified production base:** `9c03b75f9815fd5f071a2134c8f3b7fc8330b9ca`.
- **Release scope:** the independently audited static Fedya visual integration and directly
  related tests only.
- **Production state:** HH-VIS-10B deployed the authorized candidate
  `cd32408e8496c4ba05ff378a110c34257ba6ad84` in running image
  `house-helper:cd32408e8496`; the original rollback image was retained and rollback was not
  required; PostgreSQL container, database identity, schema 0014, mounts, aggregate counts and
  integrity fingerprints remained unchanged.
- The exception applies exclusively to the candidate above. A separate documentation commit may
  record this decision but does not change the authorized executable SHA.
- The exception does not itself authorize deployment; separate explicit Owner authorization
  under KHD-29 was received on 2026-12-19 (see §14). The exception does not extend automatically
  to any later release.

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
| **HH-VIS-09D** | Candidate image `house-helper:cd32408e8496` built and payload-verified (108/108 match); runtime and dependency tree unchanged; exact rollback image retained; production unchanged at the pre-deployment stage (see §13). |
| **HH-VIS-10B** | **DEPLOYED — TECHNICAL VERIFICATION PASSED.** Explicit Owner deployment authorization under KHD-29 received 2026-12-19; production cutover completed approximately 17:30:28 UTC at `cd32408e8496c4ba05ff378a110c34257ba6ad84`; running image `house-helper:cd32408e8496`; original rollback image retained and rollback not required (see §14). |
| **HH-VIS-11 / Final closure** | Owner and Teya accepted HH-VIS-REL-01 on 2026-12-19; production Owner functional acceptance recorded from Owner-provided screenshots and confirmation; final status **HH-VIS-REL-01 — RELEASED / ACCEPTED / CLOSED** (see §14). |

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
KHD-50 release gate for other releases. Final production Owner functional acceptance is recorded
in §14.3.

## 9. Release gates and final status

| Gate | Requirement | State |
|---|---|---|
| **Exact-candidate full CI** | Full CI at the exact executable candidate `cd32408e8496c4ba05ff378a110c34257ba6ad84` (verified, not merely developer-reported) | **PASS — CI #114, run `50501639279`, SUCCESS; both Python 3.10 and 3.12 matrix jobs passed (see §13)** |
| **Production preflight** | Production preflight against the verified production base `9c03b75f9815fd5f071a2134c8f3b7fc8330b9ca` | **PASS — HH-VIS-09A; immediate pre-cutover rechecks completed in HH-VIS-10B** |
| **Isolation / provenance verification** | Confirm candidate identity, release ancestry and operational isolation | **PASS — HH-VIS-09A; owner-prepared incremental Git bundle transfer and detached checkout verified at exact candidate SHA and parent; pre-cutover rechecks completed in HH-VIS-10B** |
| **Schema** | Confirm schema 0014 with no migration required | **CONFIRMED — schema 0014 remains unchanged; no migration required or performed** |
| **Backup** | Verified backup | **PASS — HH-VIS-09B; archive SHA-256 `2e23423afa0fda5e7e78948bf7f1523eadfc06ea1642119374b8716fbdc6a6ea`, published 15:43:45Z; local root-only plaintext recovery point; no new offsite copy created; refreshed post-cutover recovery point recorded in §14.2** |
| **Restore** | Isolated restore verification | **PASS — HH-VIS-09B; two successful isolated rehearsals; cleanup confirmed; refreshed recovery point isolated restore PASS in §14.2** |
| **Rollback readiness** | Rollback readiness confirmed | **VERIFIED — exact rollback image retained: `house-helper:9c03b75f9815`, `sha256:a450601b22b9cb7e81bb98d4d9a4a6dfb0d62179b505bf52a1948b4f258d0674`; rollback not required in HH-VIS-10B** |
| **Deployment authorization** | Separate explicit Owner authorization under KHD-29 | **RECEIVED — explicit Owner authorization on 2026-12-19** |
| **Deployment and post-deployment acceptance** | Infrastructure, data integrity, PostgreSQL, desktop Web, iPhone and Telegram verification | **DEPLOYED — HH-VIS-10B TECHNICAL VERIFICATION PASSED; Owner functional acceptance received 2026-12-19 (see §14; individual reopening of a pre-existing dialogue not separately evidenced)** |

Verified pre-deployment evidence satisfies the pre-deployment gates recorded from HH-VIS-09A,
HH-VIS-09B and HH-VIS-09D and exact-candidate CI #114 (see §13). **HH-VIS-10B completed the
authorized deployment** after explicit Owner authorization under KHD-29 on 2026-12-19, with
production cutover completed approximately 17:30:28 UTC and technical verification passed.
Production now runs executable revision `cd32408e8496c4ba05ff378a110c34257ba6ad84` in image
`house-helper:cd32408e8496` (`sha256:c0bc469f2c6572b2ede27d2b8fb937d7a1b6dedd7bf94fd9452d0a48d90ec9eb`).
PostgreSQL container, database identity, schema 0014, mounts, aggregate counts and integrity
fingerprints remained unchanged; the original rollback image was retained and rollback was not
required. The refreshed recovery point and Owner-provided production functional acceptance are
recorded in §14. All historical findings, decision boundaries and evidence remain preserved.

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
- **HH-VIS-REL-01-OD-01 remains specific to the authorized executable revision**
  `cd32408e8496c4ba05ff378a110c34257ba6ad84`; final closure does not extend it to another
  revision or release.
- **Animation and Garden development remain separate future work.**
- **No integration into main is authorized by HH-VIS-11.**

## 12. What this record does not establish

- It does not claim independent execution of the Owner-provided user-operated production
  acceptance checks; those are recorded as Owner-provided screenshots and confirmation dated
  2026-12-19.
- It does not establish individual reopening of a pre-existing dialogue, which was not separately
  evidenced.
- It does not establish comparative behavioral equivalence, improvement or deterioration against
  running production; that uncertainty is accepted only for this candidate.
- It does not change, reopen or rewrite the FIX-01 Behavioral Evaluation or its frozen rubric.
- It does not authorize FIX-02 work, AG-03, AG-04 or PP-01-A2.
- It does not erase or reclassify the historical HH-VIS-01B operational deviation; cleanup
  completion is recorded separately.
- It does not authorize integration into main, extend HH-VIS-REL-01-OD-01 to another revision or
  release, or decide Animation or Garden development.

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
- **Production at HH-VIS-09D (pre-deployment):** unchanged, on schema 0014 and the original
  serving image. No production operation or deployment was performed at that stage; final
  deployment is recorded in §14.

### 13.5 Immediate pre-cutover rechecks and authorization

Verified pre-deployment evidence did not remove the requirement for immediate pre-cutover
rechecks. Subsequently, explicit Owner authorization under KHD-29 was received on 2026-12-19,
and HH-VIS-10B completed cutover with technical verification passed (§14). Post-deployment
infrastructure, data integrity, desktop Web, iPhone and Telegram verification remained mandatory
and Owner functional acceptance was received on 2026-12-19 (§14.3).

## 14. Final deployment, refreshed recovery point and production Owner acceptance

### 14.1 HH-VIS-10B deployment and technical verification

- **HH-VIS-10B: DEPLOYED — TECHNICAL VERIFICATION PASSED.**
- **Owner deployment authorization:** explicit Owner authorization under KHD-29 received on
  **2026-12-19**.
- **Production cutover:** completed approximately **17:30:28 UTC**.
- **Executable revision:** `cd32408e8496c4ba05ff378a110c34257ba6ad84`.
- **Running image:** `house-helper:cd32408e8496`.
- **Image ID:** `sha256:c0bc469f2c6572b2ede27d2b8fb937d7a1b6dedd7bf94fd9452d0a48d90ec9eb`.
- **Rollback:** original rollback image retained (`house-helper:9c03b75f9815`,
  `sha256:a450601b22b9cb7e81bb98d4d9a4a6dfb0d62179b505bf52a1948b4f258d0674`); rollback was
  not required.
- **Data and infrastructure integrity:** PostgreSQL container, database identity, schema 0014,
  mounts, aggregate counts and integrity fingerprints remained unchanged.
- **Artwork from production origin:** both Fedya assets were successfully verified from the
  production origin.
- **Operations:** maintenance configuration and scheduled operations remained unchanged.

### 14.2 Refreshed recovery point

- **Archive:** `/var/lib/house-helper/preflight/house-helper-hh-vis-10b-20261219T172513Z.tar`
- **Published:** `2026-12-19T17:25:18Z`
- **SHA-256:** `901ad51f8ce7db73182ce5fa844aa048380f70b81bcfd4a7b8c60372b5a170b2`
- **Archive verification:** **PASS**.
- **Isolated restore run:** `ee7f27c0b14104d0f377e4424da72925`: **PASS**.
- **Isolation and cleanup:** **confirmed**.
- **Recovery point scope:** local root-only plaintext recovery point; **no new encrypted offsite
  copy was created**.

### 14.3 Production Owner functional acceptance

Owner-provided screenshots and confirmation dated **2026-12-19** establish:

- **Desktop Web:** welcome screen, header portrait, assistant identity and live conversation:
  **PASS**.
- **iPhone:** welcome screen, Telegram sign-in, conversation rendering, message submission and
  response: **PASS**.
- **Telegram:** dialogue selection, continuation and response: **PASS**.
- **Shared synchronization:** conversation synchronization across Desktop Web, iPhone and
  Telegram: **PASS**.
- **Existing dialogue history:** remains visible. Individual reopening of a pre-existing
  dialogue was not separately evidenced.
- **Telegram display name:** the Owner manually updated it to `🏡 Федя | House Helper`.
- **Visual identity:** accepted by Teya and the Owner.
- **Final explicit Owner acceptance:** received on **2026-12-19**.

These production checks are recorded from Owner-provided screenshots and confirmation; this
record does not claim independent execution of these user-operated tests.

### 14.4 Preserved HH-VIS-10B observations and limitations

The HH-VIS-10B observations and limitations are preserved:

- existing PostgreSQL healthcheck authentication log pattern;
- handled Telegram startup duplicate-key event;
- GET-only static route;
- corrected rehearsal-status file permissions.

### 14.5 Final status and boundaries

**HH-VIS-REL-01 — RELEASED / ACCEPTED / CLOSED.**

HH-VIS-REL-01-OD-01 remains specific to the authorized executable revision
`cd32408e8496c4ba05ff378a110c34257ba6ad84`. KHD-50, the FIX-01 behavioral findings, FIX-02,
AG-03, AG-04, unfinished PP-01-A2 work and existing UX limitations retain their prior status.
Animation and Garden development remain separate future work. No integration into main is
authorized by HH-VIS-11.

## 15. Documentation files changed

- `docs/DECISIONS.md` — additive release-specific decision section **HH-VIS-REL-01-OD-01** only
  (HH-VIS-08).
- `docs/product/HH-VIS-REL-01_Release_Record.md` — new document (HH-VIS-08); updated
  documentation-only with verified pre-deployment evidence (CI #114, HH-VIS-09A, HH-VIS-09B,
  HH-VIS-09D and HH-VIS-01B cleanup confirmation); updated documentation-only with final
  deployment, refreshed recovery point, production Owner acceptance and final closure
  (HH-VIS-11).

No executable code, test, configuration, artwork, migration, dependency, prompt or deployment
asset was modified. No Git operation, test run, external call, production access, deployment or
configuration change was performed to write this record or its updates.

**Final status: HH-VIS-REL-01 — RELEASED / ACCEPTED / CLOSED.**
