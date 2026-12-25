# House Helper — PP-01-A2-3 WP-3 Acceptance and Closure Record

**Record date:** 2026-12-25

**Status:** WP-3 ADAPTIVE WORKSPACE UI — **OWNER / TEYA ACCEPTED / DOCUMENTARY CLOSURE COMPLETE**

**Package:** PP-01-A2-3 Adaptive Workspace — increment WP-3

**Acceptance:** Teya technical acceptance dated **2026-12-25**; explicit Owner acceptance dated **2026-12-25**, indexed as **KHD-81**

| Field | Value |
|---|---|
| Accepted candidate | Uncommitted working tree on `main` @ **`e6a1d27d61601f9a687d2fc314921930644dd6dc`** |
| Paired `ASSET_GENERATION` | **`c3535305207a9d913ce57d8526efec2e`** |
| Candidate identity | **12 files**; UTF-8 manifest with LF endings and a final LF; manifest SHA-256 **`323425f0b08e9bad06b0c76500fbec58515cf65bf8bb2ed90ced936d2c49a15c`** |
| Fingerprint verification | **12/12** before current-fingerprint requalification (`2026-12-25T18:19` local) and after (`2026-12-25T18:29` local); also matched 12/12 before and after the remediation regression |
| Acceptance criteria | **AC-01…AC-25 PASS** (current-fingerprint requalification, with retained prior-fingerprint evidence only for behavior unaffected by remediation; see §5–§6) |
| Findings | **F1–F6 CLOSED** |
| Allowlist exceptions | **Two approved bounded generation-only exceptions**: `house_helper/web/static/identity.js`, `house_helper/web/static/storage.js` |
| Normative decision applied | **KHD-80** — same-document continuity and cold-F5 restoration |
| Current-fingerprint requalification | **PASS** on 2026-12-25, automated headless Chromium `151.0.7922.34` via Playwright Core `1.62.1`, disposable SQLite |
| Prior runtime qualification | **FAIL** on prior fingerprint `7b1927…` (AC-05, AC-07, AC-13, AC-24 FAIL); preserved as retained evidence only for unaffected behavior |
| Git / CI of this candidate | **Not committed, not pushed, no WP-3 CI run** |
| A2-3 package | **NOT COMPLETE / NOT RELEASED** — A2-4 is not started and not authorized |
| Production | **Unchanged** — deployed SHA `cd32408e8496c4ba05ff378a110c34257ba6ad84`; PostgreSQL schema `0014`; migration 0015 applied to no Production database |
| Release gates | **All seven preserved and OPEN** |
| Authorization boundary | Documentary closure only: no implementation, test, migration, configuration, CI, deployment, database, provider, Production or Git operation was performed to write this record |

This is the consolidated WP-3 acceptance and closure record authorized on 2026-12-25. It records the accepted 12-file candidate, F1–F6 closure, AC-01–AC-25 PASS, KHD-80 application, the two approved bounded generation-only exceptions, the distinction between retained prior-fingerprint runtime evidence and current-fingerprint requalification evidence, remaining limitations and skipped tests, the seven open release gates and unchanged Production. It reclassifies no historical technical disposition, reopens no accepted finding and repeats no verification.

---

## 1. Authority and scope of this record

The Owner explicitly **ACCEPTED** PP-01-A2-3 WP-3 Adaptive Workspace UI on **2026-12-25**, with Teya technical acceptance on the same date. The acceptance is of the **12-file working-tree candidate** identified by the fingerprint above.

This record was prepared under a bounded documentary assignment whose authorized repository paths are exactly:

1. [`docs/STATUS.md`](../STATUS.md)
2. [`docs/DECISIONS.md`](../DECISIONS.md)
3. `docs/architecture/PP-01-A2-3_WP-3_Acceptance_Record_2026-12-25.md` (this record)

The assignment prohibited modification of the 12 accepted candidate files and of the frozen normative specifications. It also prohibited commit, push, manual CI and Production changes. Runtime evidence is preserved in a durable location outside Git. Raw HARs, credentials and session tokens are not placed in Git.

Accordingly:

- The frozen **Scope Lock v1.0**, **Architecture Lock v1.2** and **Exact Identity Protocol Contract v1.0** remain unmodified. Their historical freeze-status labels are normative history; this record does not rewrite them.
- No verification was re-executed by this documentary closure. Independent audit, R1/R2 remediation and verification, prior runtime qualification, current-fingerprint remediation and current-fingerprint automated Chromium requalification are recorded as the accepted evidence events supplied with the acceptance.
- Sanitized evidence from the ephemeral evidence directories was copied byte-for-byte to the durable location named in §5.6, with excluded secret-bearing and disposable files listed there.
- No commit, push, deployment or release is made or claimed by this record.

**Prior authorization, previously unregistered.** WP-3 implementation proceeded on baseline `e6a1d27` after WP-2 acceptance (KHD-79); no separate WP-3 implementation-authorization decision was previously indexed as a KHD. This acceptance record does not invent a separate authorization KHD; it records the later Owner and Teya acceptance as **KHD-81**.

---

## 2. Accepted baseline and candidate fingerprint

The accepted implementation is the uncommitted working tree on `main` at `e6a1d27d61601f9a687d2fc314921930644dd6dc`. HEAD was unchanged throughout implementation, audit, remediation, requalification and closure.

### 2.1 Twelve accepted candidate files

The SHA-256 of the UTF-8 manifest below, with LF endings and a final LF, is `323425f0b08e9bad06b0c76500fbec58515cf65bf8bb2ed90ced936d2c49a15c`. The manifest rows are sorted by path and use `sha256␠␠relative/path` over each working-tree file's bytes. This documentary closure re-read the 12 files and confirmed that every hash and the manifest digest still match. Subsequent registration changes only `docs/STATUS.md`, `docs/DECISIONS.md` and this new record; all 12 candidate files remain byte-identical.

| # | Path | Accepted SHA-256 |
|---|---|---|
| 1 | `house_helper/web/static/app.css` | `b05116da7ce77653949339fadfb42d69139bf30fb7c74a467b5dbe5101e2c794` |
| 2 | `house_helper/web/static/app.js` | `23c64e202c21d197bbfad3d88375db099f3e1820c197d8a79b590bb22c9d8767` |
| 3 | `house_helper/web/static/chat-logic.js` | `299c5444d119b79e21958221ce216b26418e57e15ced5c89eadf5fc849f45b77` |
| 4 | `house_helper/web/static/identity.js` | `417a533e5bda66e13733db35fa3acaf47da3a4d0513974a6fbf996658360c077` |
| 5 | `house_helper/web/static/reader.js` | `5197e3c5781d77b8b54dafa15b70c3c30915ead8b2d68a1f1e69a1bba675537f` |
| 6 | `house_helper/web/static/storage.js` | `7a6641603f8c057bd7d1a5ad69fcdf4ef39cd4217b4f5f00406936afcebba252` |
| 7 | `house_helper/web/ui.py` | `aa1ae0bc893c7dac09bb32e4ca5831dfb8abe120f81fd1de85e8bc09d1c79e2c` |
| 8 | `tests/js/reader_scenarios.js` | `72e4f1b9a4c52d2aedb56c4833b9f7c20d13f35901b0599b94eb581d3708bf95` |
| 9 | `tests/js/run_scenarios.js` | `e01a743338b861de2ff8eff4a3febaf8a7e74ad3d78779707a774cf945afcf4f` |
| 10 | `tests/test_web_reader_ui.py` | `0ed8baf00784ab81260667f7d72a5a6602d8f83b219e12104a0aac272a1b5d96` |
| 11 | `tests/test_web_reader_workspace.py` | `0f1eede485b3af3db9bdfae17bb68ad18308ecb458415f3b36dd672584d4192e` |
| 12 | `tests/test_web_ui_assets.py` | `608d7171eb176cb82f8442acc609f83e6667bb7bd7b84a7e8f0bc69addc55de0` |

The candidate contains six static assets, `ui.py`, and five test or runner files. `house_helper/web/static/identity.js` and `house_helper/web/static/storage.js` are the two approved generation-only exceptions described in §3. All other candidate paths are within the WP-3 allowlist printed in frozen Scope Lock §7.4.

### 2.2 Historical candidate identities

These earlier manifests are preserved as historical identities. They are not the accepted candidate.

| Stage | Files | Manifest SHA-256 | Paired `ASSET_GENERATION` |
|---|---|---|---|
| Original independent audit candidate | 12 | `266896ca16e0901b6de1b82610f502b9ca83f23e29592e15b1be134852e81213` | `770cd5e81f2137d18b7fb15657667313` |
| R2 remediation / independent verification candidate | 12 | `7b19276950811d62fe4c429ab897bd675c1541a86cdba82445fe747a73be953e` | `e5cb8439e7e018157d3bb8ff25ac2b38` |
| **Accepted WP-3 candidate** | **12** | **`323425f0b08e9bad06b0c76500fbec58515cf65bf8bb2ed90ced936d2c49a15c`** | **`c3535305207a9d913ce57d8526efec2e`** |

The prior runtime qualification of §5.1 was run on the R2 candidate `7b1927…` with generation `e5cb8439…`. The accepted candidate `323425f0…` was produced by the subsequent remediation that addressed the AC-05, AC-07, AC-13 and AC-24 observations and refreshed the paired generation to `c3535305…`.

---

## 3. Two approved bounded generation-only exceptions

Frozen Scope Lock §7.4 names the WP-3 implementation allowlist. The following two paths lie outside that allowlist. Each exception is bounded, was identified during independent audit, and is **approved** with this acceptance. Neither exception amends the frozen Scope Lock.

| # | Path | Bounded exception |
|---|---|---|
| 1 | `house_helper/web/static/identity.js` | Only the `ASSET_GENERATION` literal differs from baseline `e6a1d27` (`437cc3806a16c5cf52ceac1b161d1a7f` → `c3535305207a9d913ce57d8526efec2e`). Decoder logic is byte-identical to baseline. |
| 2 | `house_helper/web/static/storage.js` | Only the `ASSET_GENERATION` literal differs from baseline `e6a1d27` (`437cc3806a16c5cf52ceac1b161d1a7f` → `c3535305207a9d913ce57d8526efec2e`). Storage logic is byte-identical to baseline. |

The original independent audit found no recorded approval for those exceptions. This acceptance records Owner approval of both bounded generation-only exceptions.

---

## 4. Findings F1–F6 — CLOSED

The original independent audit on 2026-12-25 **rejected** the first 12-file candidate and recorded runtime qualification **NO-GO**. Original severities and the closure path are preserved below. No finding is waived or downgraded.

| ID | Original severity | Original defect (summary) | Closure |
|---|---|---|---|
| F1 | **Blocker** | A stale Favorite confirmation could delete an edited Favorite: the second click compared the captured version with cached list or detail state and then sent DELETE without re-reading the captured UUID; the probe recorded zero verification GETs and one DELETE. Affected AC-11 and AC-25. | **CLOSED** at R2 independent verification. Final candidate withholds DELETE for a stale preflight, requires Favorites review and fresh confirmation of the current saved copy, invalidates confirmation on a same-UUID edit, reconciles an ambiguous DELETE only against the captured UUID, and keeps Reader removal blocked for an unverified copy. Retained coverage stayed green in the current-fingerprint remediation and requalification. |
| F2 | **Major** | A late consent refusal took over the live composer: a bound question sent before Reader closed could return `recipe_consent_required` afterward, blocking an ordinary send as `consent_pending`, and the prompt omitted the captured recipe title. Affected AC-07, AC-09, AC-20 and AC-21. | **CLOSED** at R2 independent verification. A stale or superseded bound POST after recipe navigation settles to `uncertain`; the composer unlocks, there is no consent takeover, the captured key/text/selection is preserved, one read-only turn-status GET is made and there is no replay. Retained coverage stayed green in the final candidate. |
| F3 | **Major** | F5 silently re-engaged a disengaged composer: the pointer omitted composer intent and restoration used the path that engages a newly selected recipe. Affected AC-06, AC-07, AC-20 and AC-24. | **CLOSED** at R1 and independently probed at R2 (restoration keeps a disengaged composer ordinary). **KHD-80** now fixes the cold-F5 contract explicitly: cold F5 restores the verified recipe with the composer disengaged and requires explicit re-engagement. Confirmed live on the current fingerprint under AC-07 and AC-24. |
| F4 | **Major** | Annotation validity and freshness diverged from the Lock: a numeric ID inside the annotation block discarded an otherwise valid canonical recipe, a block echoing a 333 ml target was accepted against a confirmed 250 ml profile, and a new source-glass read republished annotations while an ambiguous profile save still awaited authoritative reconciliation. Affected AC-03, AC-04, AC-10, AC-22 and AC-23. | **CLOSED** at R2 independent verification. The fallback requires top-level `measures_status === "available"`; invalid, missing or degraded statuses with a non-null block are discarded; valid canonical plus malformed annotation and degraded null blocks are still preserved; source-glass recursion and ambiguous profile-save fencing are retained. Retained coverage stayed green in the final candidate. |
| F5 | **Major** | Resume left a confirmed missing recipe active: after an open, a resumed Recipe Read returning application `404 recipe_not_found` left the Reader `ready`, the old recipe visible and contextual intent engaged. Affected AC-05, AC-10, AC-22 and AC-24. | **CLOSED** at R1 and independently probed at R2 (authoritative missing source is gone on resume and refresh; pointer cleared; non-definitive failure preserves the recipe and pointer). Retained coverage stayed green in the final candidate. |
| F6 | **Major** | The mobile conversation view hid its own return control, and session re-verification cleared the Reader body and scroll tracking so same-document reading position was lost. Affected AC-01, AC-08, AC-12, AC-13, AC-18 and AC-24. | **CLOSED** at R2 independent verification, including real Chromium checks at 390 and 1300 px: `drawScreens` captures Reader `scrollTop` before hiding; the 390 return control is visible and round-trips; 180 px reading position is preserved across verification and same-document transitions. Confirmed live on the current fingerprint at 390 and 1280 under AC-13 and AC-24. |

**Closure chronology.**

1. Original independent audit, 2026-12-25: **REJECT / runtime NO-GO**. F1 Blocker; F2–F6 Major. Local suites passed (229 focused pytest; 1,031 affected regression; 544 scenarios including 24 WP-3 plus six mini-DOM and three route tests), but targeted probes reproduced F1–F6 and required rendered browser evidence was outstanding.
2. R1 remediation and independent verification: F3 and F5 **CLOSED**; F1, F2, F4 and F6 remained **OPEN**.
3. R2 remediation and independent verification, manifest `7b1927…`, generation `e5cb8439…`: F1, F2, F4 and F6 **CLOSED**; F3 and F5 remained closed on independent probes; full JS 556/556, focused 233 passed, affected identity/continuity/protocol/assets/DOM 713 passed / 3 PostgreSQL-only skips, Web API batch 726 passed / 1 PostgreSQL-only skip, targeted 179 passed and paired bootstrap probe passed.
4. Prior runtime qualification on `7b1927…`, 2026-12-25T16:09:29+03:00: **FAIL** on AC-05, AC-07, AC-13 and AC-24; the other 21 criteria passed. Evidence preserved in the prior-fingerprint evidence set.
5. **KHD-80** approved by the Owner and Teya on 2026-12-25: same-document draft/reading-position continuity; cold F5 restores the verified recipe with a disengaged composer, empty draft and top reading position; seven-field pointer retained.
6. Cursor remediation on the current fingerprint, manifest refreshed from `7b1927…` to `323425f0…`, generation `c3535305…`: AC-05, AC-07, AC-13 and AC-24 corrected; six previously closed findings retained green; 10/10 scripted Chromium cases, 231 focused pytest, full Web+Telegram pytest 4,111 passed / 16 PostgreSQL-only skipped / 107 warnings, Node 556 scenarios including 36 WP-3; manifest 12/12 matched before and after.
7. Automated Chromium requalification on `323425f0…`, 2026-12-25T18:19–18:30 local: **AC-01–AC-25 PASS**, including live requalification of AC-05, AC-07, AC-13 and AC-24; manifest 12/12 matched before and after; paired assets and scripted Chromium 10/10 passed.

This documentary closure does not repeat those audits, remediations or the runtime runs.

---

## 5. Runtime qualification and requalification — evidence classes

Two distinct classes of runtime evidence are preserved. They are not merged:

- **Retained prior-fingerprint runtime evidence** was collected on the earlier `7b1927…` candidate and recorded overall FAIL. It is used only for criteria unaffected by remediation.
- **Current-fingerprint requalification evidence** was collected on the accepted `323425f0…` candidate. It records AC-01–AC-25 PASS, including live requalification of the remediated criteria AC-05, AC-07, AC-13 and AC-24.

### 5.1 Retained prior-fingerprint runtime qualification — FAIL

- Fingerprint: `7b19276950811d62fe4c429ab897bd675c1541a86cdba82445fe747a73be953e`, 12 files, baseline `main` @ `e6a1d27d61601f9a687d2fc314921930644dd6dc`; paired `ASSET_GENERATION` `e5cb8439e7e018157d3bb8ff25ac2b38`.
- When and how: started 2026-12-25T16:09:29+03:00; Cursor IDE Chromium against `http://127.0.0.1:8780`; disposable SQLite; synthetic accounts A/B and replacement sessions A2/B2; Python 3.12.10, Node v24.14.0.
- Overall: **FAIL** — PASS on AC-01, AC-02, AC-03, AC-04, AC-06, AC-08, AC-09, AC-10, AC-11, AC-12, AC-14, AC-15, AC-16, AC-17, AC-18, AC-19, AC-20, AC-21, AC-22, AC-23 and AC-25; FAIL on AC-05, AC-07, AC-13 and AC-24.
- Local suites recorded in that pass: Node JS 556 PASS / 0 FAIL including 36 WP-3 scenarios; pytest 1530 passed, 3 skipped. The three skips were two Chromium probes without `HOUSE_HELPER_READER_CHROMIUM` and one PostgreSQL-scoped shopping skip; skipped is not PASS.
- Preserved artifacts include `qualification-record.md`, before/after fingerprints, 39 screenshots (including early blank captures noted as discarded in the record and retained later captures), request log (1,099 entries), database snapshot, JS scenario results and observation files.
- Retention scope: this pass's PASS entries are retained only as evidence for behavior unaffected by remediation. The remediated areas (AC-05, AC-07, AC-13, AC-24 and touched continuity/accessibility paths) are qualified by the current-fingerprint requalification in §5.4. This retained evidence is **not** a current-fingerprint qualification.

### 5.2 Current-fingerprint remediation evidence

- Fingerprint: `323425f0b08e9bad06b0c76500fbec58515cf65bf8bb2ed90ced936d2c49a15c`, 12 files; incoming manifest `7b1927…`; refreshed to the accepted manifest; paired `ASSET_GENERATION` `c3535305207a9d913ce57d8526efec2e`; all five JS assets and the shell resolve to the paired generation.
- Scripted Chromium: 10/10 cases passed at 390 and 1280 viewports (navigation, accessibility, reload, verification, history), including BFCache `history` draft + 180 px preservation; 9 deselected in the browser-only selection.
- Focused pytest: 231 passed, 10 deselected (shell, assets, Reader logic, mini-DOM and in-process ASGI routes with disposable SQLite).
- Full Web and Telegram pytest selection: **4,111 passed, 16 skipped, 107 warnings** in 570.25s. All 16 skips are PostgreSQL-only (3 `tests/test_web_identity_protocol.py` storage-boundary; 1 `tests/test_web_shopping_lists.py` storage/concurrency boundary; 12 opt-in `HOUSE_HELPER_TEST_POSTGRES_URL` tests in `tests/test_telegram_active_conversations_postgres.py` and `tests/test_telegram_cross_owner.py`). A skip is not PASS.
- Node runner: 556 scenarios passed, including 36 WP-3 scenarios (36 `wp3_*`, 52 `wp2_*`, 29 `u17_*` among the total).
- Manifest matched 12/12 before and after the full local regression; `git diff --check` exited successfully.
- This is local remediation and regression evidence, not an interactive runtime qualification. Its sanitized artifacts are preserved in `cursor-remediation-current-fingerprint/`.

### 5.3 Cursor partial live requalification on the current fingerprint

- Collected on the current fingerprint `323425f0…` on 2026-12-25 starting at 17:36 local.
- Artifacts: four screenshots (`wp3-desktop-reader-open.png`, `wp3-desktop-after-close-draft.png`, `wp3-desktop-large-text-reader.png`, `wp3-desktop-reader-open-requal.png`), request log (272 entries recorded at the time; preserved file has 275 lines), database snapshot, fixture and public-session identity files.
- Partial evidence only; it is not the final qualification. Its fixture server on port 8780 (PID 7832) was left untouched. Preserved in `cursor-partial-live-requalification/`.

### 5.4 Current-fingerprint automated Chromium requalification — PASS

- Fingerprint: `323425f0b08e9bad06b0c76500fbec58515cf65bf8bb2ed90ced936d2c49a15c`, 12 files, baseline `main` @ `e6a1d27d61601f9a687d2fc314921930644dd6dc`; paired `ASSET_GENERATION` `c3535305207a9d913ce57d8526efec2e` verified live over HTTP (shell attribute and all five JS assets).
- When and how: 2026-12-25T18:19 local to 2026-12-25T18:29 local; automated headless Chromium `151.0.7922.34` via `playwright-core` 1.62.1 (no interactive browser tab); viewports 1280×800 and 390×844; fresh disposable SQLite fixture on `http://127.0.0.1:8781`; synthetic accounts A/B and replacement sessions A2/B2; scripted backend with no real provider (`provider-calls.txt` records 36 scripted-backend invocations: 30 fixture seeds + 6 explicit UI sends); Python 3.12.10, Node v24.14.0.
- Manifest matched **12/12** before and after; the candidate was not modified.
- Scripted runner `requal.js` outputs `result-*.json`, `screenshots/` and server-side `request-log.jsonl` (1,455 entries: only two unrelated `/favicon.ico` 404s; no API errors).

| Scenario | Result | Key evidence |
|---|---|---|
| `paired_assets` | PASS | Shell 200, generation `c3535305…`; `/static/identity.js`, `storage.js`, `reader.js`, `chat-logic.js`, `app.js` all served 200 with matching `?v=` and literal generation |
| `ac05` | PASS | Fresh desktop 2 columns `336px 944px`, chat hidden; explicit show → 3 columns `336px 377.594px 566.406px`, overflow 0. History-item keyboard activation revalidates exact recipe GET, moves current marker, keeps forward; Back/Forward revalidate; consecutive duplicate suppressed; A→B→A adds new entry; 21 recipes bound to 20 entries (`Рецепт 2`…`Рецепт 21`, status «Рецепт 20 из 20»); return to Рецепт 1 yields `Рецепт 3`…`Рецепт 1`; zero non-GET requests |
| `ac24-1280` | PASS | Focus on `reader-title` at open; source-glass 200 ml recalculation GET; same-document verification with held `/auth/me` hides app/body/input and issues 0 `/api/` requests, then restores draft and 180 px scroll; close keeps draft, returns focus to `chat-title`, clears pointer; reopen keeps draft; Back/Forward and cold F5 withheld during verification, restored after; cold F5: navigation `reload`, scrollTop 0, focus BODY, pointer 7 fields unchanged, recipe read `measures=1` only, source glass unchecked, label real canonical title, toggle «Спросить по рецепту» (disengaged); ordinary send `web-` key without recipe/consent; explicit re-engage then bound send `recipe-` key `{message_id:"10",position:0}`; markerless `/auth/me` → `#screen-unavailable`, body/input empty, pointer kept, no `/api/` reads; recovery restores; A→A2 replacement does not restore and reads no recipe |
| `ac24-390` | PASS | Same mobile path: mobile explicit round trip keeps 180 px; verification keeps draft and 180 px; close focus `chat-title`; cold F5 same KHD-80 state; markerless fail-closed; A→A2 no restore |
| `ac13-1280` | PASS | Open focus `reader-title`; hidden conversation 0 tabbables; Tab → `reader-chat-toggle`; 10-tab cycle never enters hidden conversation; close focus `chat-title`; large text 120%: title width 230.72 / available 231, height 44.375 < 4×25.2, viewport=scrollWidth=1280; Reader overflow 0 |
| `ac13-390` | PASS | Open focus `reader-title`; hidden conversation 0 tabbables; toggle conversation focus `chat-title`; hidden Reader 0 tabbables; 8-tab cycle never enters hidden Reader; return control focus `reader-title`; close focus `chat-title`; large text 120%: title width 351.625 / available 351.625, height 44.375 < 4×25.2, viewport=scrollWidth=390; Reader overflow 0 |
| `ac07` | PASS | Fresh open label «Вопрос по рецепту «Длинный рецепт»», toggle «Задать обычный вопрос»; disengage → «Спросить по рецепту»; ordinary send `web-` no recipe/consent; re-engage → «Задать обычный вопрос»; bound send `recipe-` exact tuple; conversation switch clears contextual composer and closes Reader; return does not resurrect it |
| `scripted-chromium-current.txt` | PASS | Re-ran current-manifest scripted Chromium cases: 10 passed in 16.53s (navigation/accessibility/reload/verification/history × 390/1280), including BFCache `history` draft + 180 px preservation |

### 5.5 Live headers and BFCache observation

With the live server response headers (shell `Cache-Control: no-store`, COOP/CORP/CSP and related headers), Chromium did not restore the app from the back/forward cache: `pageshow.persisted` stayed false on live Back and Forward. Each direction therefore produced a new document, which the app restored through the continuity gate exactly as KHD-80 requires for a cold document (withheld until verification, recipe restored, composer disengaged, empty draft, top of recipe, focus on BODY; GET-only).

The same-document BFCache path (`pageshow.persisted` true, draft and 180 px reading position preserved) is verified at the current fingerprint by the scripted Chromium `history` cases for 390 and 1280 (served without those live headers; 10/10 pass in `scripted-chromium-current.txt`, 2/2 history). This is recorded as a live-environment observation, not a candidate failure; no candidate change was made.

### 5.6 Durable evidence location

Sanitized evidence is preserved outside Git at:

`C:\Users\eliv\Pet_Projects\house_helper-wp3-evidence\2026-12-25`

Evidence-manifest SHA-256: `5e62ac4bca872937f6e0080623859213873248d4782ca04832e34e35ee56de1d` (114 copied files; `README.txt` and `EXCLUSIONS.txt` accompany it).

The durable copy contains five evidence sets kept distinct:

- `current-fingerprint-requalification/` — §5.4 automated Chromium requalification evidence (`requalification-record.md`, before/after fingerprints, `result-*.json`, `scripted-chromium-current.txt`, request log, screenshots).
- `cursor-remediation-current-fingerprint/` — §5.2 remediation evidence (`evidence.md`, manifest, Chromium log, pytest logs and summary, Node results, collection list, enlarged-text screenshots).
- `cursor-partial-live-requalification/` — §5.3 partial live requalification (four screenshots, request log, database snapshot).
- `prior-fingerprint-runtime-qualification/` — §5.1 retained FAIL evidence on `7b1927…` (`qualification-record.md`, before/after fingerprints, screenshots, request log, database snapshot, JS scenario results).
- `audit-and-r2-verification/` — original independent audit report and R2 verification probes/outputs.

The following were **not** copied into the durable Git-adjacent evidence set and are **not** in Git:

- `sessions.json` and any other file containing session tokens
- disposable `qual.db` and its WAL/SHM files
- harness and scratch scripts containing continuity key material, synthetic client secret or token handling (`serve.py`, `seed.py`, `seed_data.py`, `start.py`, `requal.js`, `seed_consent_equality.py`, `concurrent_edit.py`, `check_sessions.py`, `drop_*.py`, `fingerprint.py`, `list_tables.py`, `query_turns.py`, `restart.ps1`, `set_glass.py`, `user_cols.py`)
- `__pycache__`, generated `suite-tmp/` and `browser/` harness artifacts (rendered screenshots were copied)
- `runtime-pids.json` process bookkeeping
- raw `wp3_codex_session.txt` external audit session transcript (the audit report and probe outputs are preserved instead)
- raw HAR files (none were present; none copied)

The original ephemeral directories remain under `C:\Users\eliv\AppData\Local\Temp\`; Temp is not the durable record.

---

## 6. WP-3 acceptance register

All 25 WP-3 acceptance criteria (`A3-WP3-AC-01`…`AC-25`) are **ACCEPTED — PASS** on the accepted evidence. Criterion text is summarized from frozen Scope Lock §7.6; the frozen text controls. This register transcribes the Owner's 2026-12-25 acceptance. It does not re-run the criteria.

Evidence-reference keys:

- **E1** — Accepted 12-file fingerprint `323425f0…` (matched 12/12 before and after requalification and after the remediation regression).
- **E2** — Implementation, R1/R2 remediation, registered JS scenarios (`tests/js/run_scenarios.js` loads `reader_scenarios.js`) and Python suites (Node 556 including 36 WP-3; focused 231; full 4,111 passed / 16 PostgreSQL-only skipped).
- **E3** — Original independent audit (REJECT; F1–F6) and R2 independent verification (F1/F2/F4/F6 CLOSED; F3/F5 retained CLOSED).
- **E4** — Retained prior-fingerprint runtime qualification on `7b1927…` (21 PASS / AC-05, AC-07, AC-13, AC-24 FAIL), used only for behavior unaffected by remediation.
- **E5** — Current-fingerprint automated Chromium requalification on `323425f0…` (§5.4; `result-*.json`, screenshots, request log; scripted Chromium 10/10).
- **E6** — Two approved bounded generation-only exceptions (§3).
- **E7** — KHD-80 applied for same-document continuity and cold-F5 restoration.
- **E8** — Teya technical acceptance and Owner acceptance indexed as KHD-81; this record.

| ID | Criterion (summary) | Final disposition | Traceable evidence |
|---|---|---|---|
| A3-WP3-AC-01 | Desktop recipe-first/secondary collapsible conversation/preserved ordinary conversation/no mandatory three-column. | ACCEPTED — PASS | E2, E4, E5 |
| A3-WP3-AC-02 | One active recipe. | ACCEPTED — PASS | E2, E4, E5 |
| A3-WP3-AC-03 | Canonical quantities primary; annotations supplementary; approximations explicit. | ACCEPTED — PASS | E2, E4 |
| A3-WP3-AC-04 | Source-glass 50–1000 ml/optional/no default/no mutation. | ACCEPTED — PASS | E2, E4, E5 |
| A3-WP3-AC-05 | 20 provisional navigation entries; bounded/session-local/forward-truncating; only consecutive duplicates suppressed, nonconsecutive return valid; revalidated; unavailable not substituted. | ACCEPTED — PASS | E2, E4, E5 |
| A3-WP3-AC-06 | Restoration versioned pointer/revalidation/session-continuity gate (fail closed)/no content/annotations/nav/source-glass/consent; no auto restore on UUID-only evidence. | ACCEPTED — PASS | E2, E4, E5, E7 |
| A3-WP3-AC-07 | Composer indicator/disengage-re-engage/one conversation. | ACCEPTED — PASS | E2, E4, E5, E7 |
| A3-WP3-AC-08 | Mobile fullscreen/explicit transitions/reading position/no auto switch/gestures. | ACCEPTED — PASS | E2, E4, E5 |
| A3-WP3-AC-09 | Non-blocking conversation/drafts/pending/indication without forced navigation. | ACCEPTED — PASS | E2, E4, E5 |
| A3-WP3-AC-10 | `composition_failed` canonical; `reader_disabled` deactivates Reader/intent; hard errors distinct. | ACCEPTED — PASS | E2, E4 |
| A3-WP3-AC-11 | Favorites/Shopping exact source/canonical quantities/safe removal bound to captured Favorite UUID and source; no re-resolution. | ACCEPTED — PASS | E2, E3, E4 |
| A3-WP3-AC-12 | One workspace/controller/composer/responsive state/drafts/pending/scroll. | ACCEPTED — PASS | E2, E4, E5 |
| A3-WP3-AC-13 | Accessibility/focus/keyboard/text-size verified. | ACCEPTED — PASS | E2, E4, E5 |
| A3-WP3-AC-14 | Source-glass clears on close/F5/conversation change/auth loss/disable; no persistence. | ACCEPTED — PASS | E2, E4, E5 |
| A3-WP3-AC-15 | No Cooking Mode/timers/wake-lock/multiple tabs/voice/editing/cross-conversation. | ACCEPTED — PASS | E2, E4 |
| A3-WP3-AC-16 | No schema/migration/new flag/new dependency. | ACCEPTED — PASS | E2, E4 |
| A3-WP3-AC-17 | Web/Telegram regression protection green. | ACCEPTED — PASS | E2, E5 |
| A3-WP3-AC-18 | Split/breakpoint/transition/scroll measurable and accepted; 20 nav preserved. | ACCEPTED — PASS | E2, E4, E5 |
| A3-WP3-AC-19 | Record names files/tests/browser evidence/limitations, runner/environment, counts/skips, baseline/candidate identity and scenario registration; skipped is not PASS. | ACCEPTED — PASS | E8, E1 |
| A3-WP3-AC-20 | Contextual composer: eligible open/nav selects for future; exact tuple at dispatch; `recipe-` key; ordinary distinct; immutable binding; bound reference/consent recovery; current conversation; R above S readable not bindable; unrepresentable boundary explicit. | ACCEPTED — PASS | E2, E4, E5, E7 |
| A3-WP3-AC-21 | Consent: pre-reset is `recipe.message_id <= reset_boundary` (equality included); explicit consent for specific question/recipe/boundary; post-reset supplied consent validates exact tuple/boundary; stale/mismatched refused; no auto/silent refresh; only definitive pre-acceptance refusal leaves key unconsumed; accepted terminal turn keeps key/binding; pre/post acceptance distinct; no silent bound-to-ordinary; distinct ordinary requires explicit resolution/abandonment and a new identity. | ACCEPTED — PASS | E2, E4 |
| A3-WP3-AC-22 | Freshness: A→B→A; Reader lifetime/account epoch; exact tuple; targets; source-glass echo; profileRevision; validated success advances/invalidates revision and rejects stale annotations; definitive pre-write rejection preserves still-valid annotations; ambiguous save fences annotations until authoritative reconciliation; resume revalidation; bounded refresh; cancellation not substitute. | ACCEPTED — PASS | E2, E3, E4 |
| A3-WP3-AC-23 | Independent validity gates: negotiation/top-level; canonical identity/content; canonical valid + annotation invalid/stale; `composition_failed`; applicable `reader_disabled`; hard error; invalid annotations never invalidate canonical; no annotations without identity/freshness. | ACCEPTED — PASS | E2, E3, E4 |
| A3-WP3-AC-24 | Workspace lifecycle: one controller/composer; independent reading/conversation; no write on open/close/render/restore/Back-Forward; rendered draft and reading-position continuity; restoration only after reauthorization and continuity; scroll/focus; hidden surfaces excluded; no auto mobile/keyboard; no forced nav; generation OFF/Reader ON access; canonical quantities; runtime source-glass per recipe/recalc. | ACCEPTED — PASS under KHD-80 | E2, E4, E5, E7 |
| A3-WP3-AC-25 | Favorite removal: two-step confirmation bound to captured verified Favorite UUID + exact source + verified version/state + owner/session/operation; invalidation on account/target/operation change; same-UUID edit invalidates old confirmation and requires review and fresh confirmation of current saved copy, with deletion withheld if copy cannot be verified; client re-read does not guarantee atomic protection from later edit; no re-resolution after navigation; unknown DELETE reconciled only against captured UUID; neighboring positions, replacement Favorite and edited copy covered; existing Favorites editing preserved; no version-conditional DELETE. | ACCEPTED — PASS | E2, E3, E4 |

**Register result:** 25 of 25 criteria accepted. No criterion was skipped, waived or converted to a non-applicable status. A skip in the test suite is recorded in §7 and is not treated as PASS.

### 6.1 Scenario registration, runner and supplied suite counts

New scenario modules are registered through `tests/js/run_scenarios.js`. Creating an unregistered scenario file is not evidence. `tests/js/run_scenarios.js` loads `logic_scenarios.js`, `identity_scenarios.js`, `pending_recovery_scenarios.js`, `paired_asset_scenarios.js` and `reader_scenarios.js`.

Supplied suite counts, transcribed and not re-run by this closure:

- Original audit environment: Windows, Python 3.12.10, Node 24.14.0, disposable SQLite; 229 focused pytest cases; 1,031 affected Web and Telegram regression cases; 544 scenarios initially discovered including 24 WP-3, plus six separate mini-DOM scenarios and three route tests.
- R2 independent verification: full JS 556/556 (36 wp3, 52 wp2, 29 u17), focused 233 passed, identity/continuity/protocol/assets/DOM 713 passed / 3 PostgreSQL-only skips, Web API batch 726 passed / 1 PostgreSQL-only skip, targeted 179 passed; paired bootstrap probe passed.
- Prior runtime qualification on `7b1927…`: local JS 556 PASS / 0 FAIL including 36 WP-3; local pytest 1530 passed / 3 skipped (2 Chromium probes without `HOUSE_HELPER_READER_CHROMIUM`, 1 PostgreSQL-scoped shopping skip).
- Current-fingerprint remediation (§5.2): focused 231 passed / 10 deselected; full Web and Telegram pytest 4,111 passed / 16 skipped / 107 warnings in 570.25s; Node 556 scenarios passed including 36 WP-3; scripted Chromium 10/10.
- Current-fingerprint automated requalification (§5.4): `paired_assets`, `ac05`, `ac07`, `ac13-1280`, `ac13-390`, `ac24-1280`, `ac24-390` and current-manifest scripted Chromium 10/10 all passed.

PostgreSQL was not run for this candidate. The 16 skipped cases are PostgreSQL-only or opt-in PostgreSQL tests and are recorded in §7.2; none is claimed as PASS.

---

## 7. Limitations and skipped tests

The following limitations remain. They are not converted into PASS claims.

### 7.1 Limitations

1. **Evidence classes are separate.** The prior runtime qualification of §5.1 was run on fingerprint `7b1927…` and failed AC-05, AC-07, AC-13 and AC-24. Its PASS entries are retained only for behavior unaffected by remediation. The remediated areas and the final AC-01–AC-25 disposition rest on the current-fingerprint requalification of §5.4 and the current-fingerprint regression §5.2.
2. **Live BFCache was not observed.** Live response headers (`Cache-Control: no-store`, COOP/CORP/CSP) prevent Chromium BFCache, so live Back and Forward produce a cold document restore under KHD-80 (withheld until verification; recipe restored disengaged, empty draft, top of recipe, focus on BODY; GET-only). The same-document BFCache path (draft and 180 px preserved) is verified by scripted Chromium history cases at 390 and 1280, not by a live server response.
3. **Browser and environment.** Current-fingerprint requalification used automated headless Chromium `151.0.7922.34` via Playwright Core 1.62.1, not an interactive browser tab. It ran on HTTP localhost (`127.0.0.1:8781`) with a disposable SQLite fixture, synthetic accounts and a scripted backend; it is not PostgreSQL, Production, HTTPS, a physical device lab or a real provider. No real provider was used (36 scripted-backend invocations).
4. **Native mobile and screen-reader coverage.** No native iPhone Safari run and no physical screen-reader run were performed. Rendered accessibility evidence is the automated Chromium 390/1280 run including 120% enlarged text, real Tab order in scripted cases, hidden-surface tab exclusion and focus-return checks.
5. **Teya report.** Teya technical acceptance is recorded as dated 2026-12-25 with the Owner acceptance. The full Teya report was not supplied and is not reproduced.
6. **Prior runtime record limitations, retained as recorded:** pointer key names are sanitized (`hh.reader.v1.c1.k1.<redacted>` in the record; `hh.reader.v1.<redacted>` in current result JSONs); early blank 117-byte screenshots were noted as discarded and later retained captures replace them; full accessibility snapshots still enumerate hidden gate/login text, while interactive snapshots and real Tab order excluded hidden conversation/Reader controls; the ambiguous profile fence was evidenced by request sequence and code path because Profile hides Reader, so the fenced visual state was not separately photographed; harness injections live only in Temp `serve.py` and are not candidate changes; the consent equality case used a disposable fixture whose `context_reset_boundary` was set equal to the recipe message id.
7. **Fixture reuse.** The current requalification fixture scripts were used once; the disposable `qual.db` and request log are evidence, not reusable state. A future re-run needs a fresh disposable fixture on port 8781.
8. **No independent re-verification by this closure.** This documentary closure performed no Git, test, database, Docker, credential, network, provider, browser or Production operation.
9. **Documentary evidence gap.** No WP-3 candidate CI exists because the candidate is uncommitted. No CI result is claimed for the WP-3 candidate.

### 7.2 Skipped tests

The following skipped tests were recorded and are not treated as PASS:

- **Current-fingerprint full Web and Telegram pytest (4,111 passed, 16 skipped, 107 warnings in 570.25s):**
  - 3 skipped in `tests/test_web_identity_protocol.py` (PostgreSQL-scoped storage boundary; CI requires it when configured).
  - 1 skipped in `tests/test_web_shopping_lists.py` (PostgreSQL-scoped storage/concurrency boundary; CI requires it when configured).
  - 12 skipped opt-in PostgreSQL tests requiring `HOUSE_HELPER_TEST_POSTGRES_URL` to a local throwaway PostgreSQL: 10 in `tests/test_telegram_active_conversations_postgres.py` and 2 in `tests/test_telegram_cross_owner.py`. Together with the 4 protocol/shopping PostgreSQL-scoped skips above, this totals 16.
- **Prior-fingerprint runtime qualification (on `7b1927…` only; 1530 passed, 3 skipped):** 2 Chromium probes skipped without `HOUSE_HELPER_READER_CHROMIUM`; 1 PostgreSQL-scoped shopping skip. Those Chromium probes were run in the current-fingerprint remediation (10/10 passed) and do not remain skipped there.
- **Current-fingerprint focused pytest:** 231 passed, 10 deselected (browser-only selection; the 10 Chromium cases were run separately and passed 10/10).
- **PostgreSQL suites:** not run locally for this candidate; the 16 PostgreSQL-only/opt-in skips above remain unexecuted. No PostgreSQL result is claimed.

---

## 8. Release gates — all seven OPEN

None of the seven release gates is closed, waived or inherited from HH-REL-01 / HH-VIS-REL-01:

1. Compatible rollback artifact
2. Disposable-copy migration and rollback rehearsal
3. Schema 0015 recovery rehearsal
4. Migration, Object Contract and operational-checkout consistency
5. Model-specific context limits and provider-error verification
6. KHD-50 Behavioral Evaluation
7. KHD-29 separate Owner release authorization

KHD-50 remains in force. The HH-BRAND-01-FIX-01 behavioral evaluation remains **FAILED — 24 PASS / 6 FAIL**. FIX-02 remains **OPEN / PAUSED**. AG-03 and AG-04 remain unauthorized. The historical HH-VIS-REL-01-OD-01 exception remains specific to `cd32408e8496c4ba05ff378a110c34257ba6ad84`.

---

## 9. Production, Git and package boundaries

- **Production remains unchanged.** Deployed revision `cd32408e8496c4ba05ff378a110c34257ba6ad84`; image `house-helper:cd32408e8496`; schema `0014`; migration 0015 applied to no Production database. No Production command was run to write this record.
- The accepted WP-3 candidate is **working-tree only**. It is not committed, not pushed, not CI-run as a WP-3 candidate, and not deployed.
- WP-1 was accepted at KHD-74 with CI #112; WP-2 was accepted at KHD-79 on baseline `12773c3`; the accepted WP-2 client implementation is committed at `e6a1d27`, the baseline of this WP-3 candidate.
- **A2-3 is not complete and not released.** A2-4 remains the integrated acceptance/release-evidence increment, not started and not authorized by this record.
- **KHD-80 applied.** Same-document transitions preserve the unsent draft and reading position; cold F5 restores the verified recipe after continuity verification with a disengaged composer, empty draft and top reading position; the frozen seven-field pointer is retained.
- KHD-75, KHD-76, KHD-77, KHD-78, KHD-79 and KHD-80 are unchanged. The affected WP-3 candidate paths are limited to the 12 files in §2.1, including the two approved generation-only exceptions in §3.
- No schema, migration, model, flag, dependency or default change is accepted as part of WP-3.

---

## 10. Documentary evidence gaps

These gaps are stated so that the record is not read as claiming evidence it does not have.

1. **Teya full report.** Teya technical acceptance is recorded as dated 2026-12-25 with the Owner acceptance. The full Teya report was not supplied and is not reproduced.
2. **WP-3 candidate CI.** The candidate is uncommitted, so no WP-3 CI run exists and none is invented. The accepted baseline `e6a1d27` is the KHD-79 commit; no new CI result is claimed by this acceptance.
3. **Prior runtime evidence.** The prior runtime qualification remains FAIL on its own fingerprint `7b1927…`. Its retained PASS entries are not a current-fingerprint qualification and are not substituted for the current-fingerprint requalification of the remediated areas.
4. **Live BFCache.** Live headers prevented BFCache observation; the scripted Chromium history cases cover the same-document path.
5. **PostgreSQL.** PostgreSQL suites were not run locally for this candidate; the 16 skips in §7.2 are recorded and are not PASS.
6. **Unregistered implementation authorization.** WP-3 implementation was performed after KHD-79 without a separately indexed WP-3 implementation-authorization KHD. This record does not create that missing authorization index.
7. **No independent re-verification.** This documentary closure performed no Git, test, database, Docker, credential, network, provider, browser or Production operation.

None of these gaps changes a disposition in §6.

---

## 11. Closure declaration

- The Owner and Teya **ACCEPTED** the WP-3 Adaptive Workspace UI candidate on **2026-12-25**, indexed as **KHD-81**.
- **F1–F6 are CLOSED.**
- **AC-01–AC-25 are ACCEPTED — PASS** on the accepted evidence.
- **KHD-80** is applied for same-document continuity and cold-F5 restoration.
- The accepted 12-file candidate manifest SHA-256 is **`323425f0b08e9bad06b0c76500fbec58515cf65bf8bb2ed90ced936d2c49a15c`** with paired `ASSET_GENERATION` **`c3535305207a9d913ce57d8526efec2e`**; the fingerprint matched **12/12** before and after requalification.
- The two approved bounded generation-only exceptions are recorded.
- Retained prior-fingerprint runtime evidence and current-fingerprint requalification evidence are recorded distinctly, with all limitations and skipped tests.
- Sanitized evidence is preserved outside Git at `C:\Users\eliv\Pet_Projects\house_helper-wp3-evidence\2026-12-25` (evidence-manifest SHA-256 `5e62ac4bca872937f6e0080623859213873248d4782ca04832e34e35ee56de1d`).
- All seven release gates remain **OPEN**.
- Production is **unchanged**.
- All 12 accepted candidate files remain byte-identical to the accepted hashes.
- This record performed no tests, Git, database, Docker, credential, network or Production operation. No commit, push, deployment or release is made by this record.

*End of PP-01-A2-3 WP-3 Acceptance and Closure Record — 2026-12-25.*
