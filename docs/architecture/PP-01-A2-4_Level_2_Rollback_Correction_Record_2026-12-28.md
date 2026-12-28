# House Helper — PP-01-A2-4 Level 2 Rollback Superseding Correction Record

**Record date:** 2026-12-28

**Scope:** Independent Codex audit remediation R1 — **F1 BLOCKER** (Level 2 rollback storage), with the accompanying documentation corrections F2–F5 recorded in [`docs/product/PP-01-A2-4_Release_Record.md`](../product/PP-01-A2-4_Release_Record.md), [`docs/STATUS.md`](../STATUS.md), [`docs/DECISIONS.md`](../DECISIONS.md) and [`docs/product/BACKLOG.md`](../product/BACKLOG.md)

**Status:** Superseding correction **ISSUED** (documentation corrections and single-tab targeted offline investigation only); **Level 2 rollback readiness: UNVERIFIED / NOT AUTHORIZED**; the corrected cleanup procedure is a **partial offline investigation finding only, not an executable or qualified rollback runbook**; safe multi-tab transition qualification is deferred to a separate work package. The previous `level_2: PASS WITH REQUIRED OPERATOR CLEANUP` preparation result is preserved historically but is **not relied upon as readiness**. No production rollback was executed.

**Authorization:** Owner/Teya-approved audit remediation R1; documentation corrections and targeted offline qualification only. No production access, implementation change, historical evidence modification, staging, commit, push or manual CI.

---

## 1. Defect and supersession statement

The original cutover instruction is preserved unchanged outside Git at:

`C:\Users\eliv\Pet_Projects\house_helper-a2-4-evidence\2026-12-27-gate4-a24\runbook\PRODUCTION_CUTOVER_RUNBOOK.md`

Its §5.3 step 2 (original line 215) instructs the operator to run:

```js
HouseHelperStorage.cleanupAll(localStorage)
```

That target is **wrong**. The accepted client storage contract and the shipped client implementation store private recovery namespaces in each tab's **`sessionStorage`**, not in `localStorage`. Calling `cleanupAll(localStorage)` can return `{ok: true}` while leaving all actual recovery namespaces in the tab's `sessionStorage` untouched.

**This record is a separate, clearly identified superseding correction.** It identifies the wrong-storage defect in the original runbook §5.3 step 2 cleanup instruction and records a **partial offline investigation finding only**. It is **not an executable or qualified rollback runbook**, does not authorize Level 2 rollback, and must not be used by an operator to execute a rollback. Safe multi-tab transition qualification is deferred to a separate work package. It does not modify the original runbook, the original Gate 4 evidence, or any original evidence manifest. The original files remain preserved byte-for-byte; their SHA-256 values are recorded in §5. Level 2 rollback remains UNVERIFIED / NOT AUTHORIZED.

Original preserved instruction SHA-256 (`PRODUCTION_CUTOVER_RUNBOOK.md`): `e3009c248705cc1927bae026a6a877083c2ebd6d9e3e38c87879fad02f27fa71`.

---

## 2. Verified accepted contract and actual implementation

### 2.1 Accepted client storage contract

Verified in [`docs/architecture/PP-01-A2-3_Exact_Identity_Protocol_Contract_v1.0.md`](PP-01-A2-3_Exact_Identity_Protocol_Contract_v1.0.md):

- **§11.2** — the v2 pending and mutation containers are stored only in the current continuity-scoped **same-tab `sessionStorage`** namespaces `hh.v2.<marker>.pending` and `hh.v2.<marker>.mutations`.
- **§11.5** — private v2 stores live in the **same-tab `sessionStorage`**; storage unavailable/cleanup failure fails closed; no cross-tab/device/session promise and no invented cross-tab coordination.
- **§12.4 Level 2 emergency safety** — controlled cleanup of known private namespaces (continuity-scoped v2 pending and mutation stores and legacy v1) is required **before the affected tab uses the incompatible legacy frontend**; legacy JavaScript does not clear newer namespaces; loss is accepted; **an artifact that cannot guarantee cleanup is not qualified**, and no remote cleanup of unavailable/non-cooperating tabs is claimed.
- **§12.5 Level 2 rollback row / Duplicate-stale tabs / Unavailable storage rows** — Level 2 cleanup of known private namespaces (continuity v2 and v1) under §8.2(6)(d) before incompatible interface use; **artifact unqualified if cleanup cannot be verified**; any cleanup is limited to the affected tab's accessible storage; **no remote cleanup of non-cooperating tabs**; unavailable storage/cleanup failure fails closed.
- **§8.2(6)(d)** — Level 2 controlled rollback cleanup is a separately authorized cleanup of known private namespaces before incompatible legacy use.

### 2.2 Actual shipped implementation (HEAD `0cab22dd397116209f8f4ac7b44b70cf6701c305`)

| Evidence | Finding |
|---|---|
| `house_helper/web/static/app.js` (`openSessionStorage`, lines 229–236; controller wiring line 293) | Opens `window.sessionStorage` and passes it as the controller's `storage`. `localStorage` is not used. |
| `house_helper/web/static/chat-logic.js` (`Storage.createStore({ storage: storage, ... })`, line 4092) | The v2 store operates on the passed same-tab `sessionStorage`. |
| `house_helper/web/static/storage.js` (`cleanupAll(storage)`, line 1119) | `cleanupAll` operates on **whatever storage object it is passed**; it removes every known v2 namespace (`hh.v2.<valid marker>.pending` and `.mutations`) and the known `hh.pending.v1` key, preserving malformed/unknown/unrelated keys. It does not choose or verify the storage target itself. |
| Static JavaScript search | `localStorage` occurs **0** times in `identity.js`, `storage.js`, `app.js` and `chat-logic.js`. |
| Accepted asset fingerprints (match WP-3 acceptance record) | `storage.js` `7a6641603f8c057bd7d1a5ad69fcdf4ef39cd4217b4f5f00406936afcebba252`; `identity.js` `417a533e5bda66e13733db35fa3acaf47da3a4d0513974a6fbf996658360c077`; `app.js` `23c64e202c21d197bbfad3d88375db099f3e1820c197d8a79b590bb22c9d8767`; `chat-logic.js` `299c5444d119b79e21958221ce216b26418e57e15ced5c89eadf5fc849f45b77`. |

Conclusion: the implementation is consistent with the accepted `sessionStorage` contract; the defect is in the operator instruction and its qualification evidence, not in the shipped cleanup function. The wrong target is specifically a documentation/rollback-procedure defect.

---

## 3. Partial offline investigation finding (documentation only — NOT an executable or qualified rollback runbook)

This section records a partial offline investigation of the wrong-storage defect. It is **not an executable rollback runbook** and **not a qualified Level 2 procedure**; it authorizes no production action. Level 2 rollback remains **UNVERIFIED / NOT AUTHORIZED**. Safe multi-tab transition qualification is deferred to a separate work package.

### 3.1 Single-tab offline observation

The offline investigation exercised the shipped cleanup helper against one browser tab's real `window.sessionStorage` (single-tab only; see §4 for the synthetic evidence):

```js
(function () {
  var s, cleanup, remaining = [], error = null;
  try {
    s = window.sessionStorage;
    cleanup = window.HouseHelperStorage.cleanupAll(s);
    for (var i = 0; i < s.length; i++) {
      var k = s.key(i);
      if (k === window.HouseHelperStorage.V1_KEY ||
          window.HouseHelperStorage.parseNamespaceKey(k) !== null) {
        remaining.push(k);
      }
    }
  } catch (e) {
    error = String(e);
  }
  return {
    cleanup: cleanup,
    remainingKnownKeys: remaining,
    error: error,
    verifiedClean: !error && !!cleanup && cleanup.ok === true && remaining.length === 0
  };
})()
```

The partial offline observation is that single-tab cleanup with `window.sessionStorage` returned `verifiedClean: true` only when: (1) no exception occurred; (2) `cleanupAll(window.sessionStorage)` returned `ok: true`; and (3) independent post-clean enumeration showed zero remaining known private keys (`hh.pending.v1` or any valid `hh.v2.<marker>.pending`/`.mutations` namespace). Any exception, unavailable/unverifiable storage, failed cleanup or remaining known key is a fail-closed condition for future qualification. This is an offline finding only; it is not an executable procedure and does not authorize loading `fe02edc` or switching the server. Do not interpret `cleanup: {ok: true}` alone, a wrong-storage result, or an unverifiable tab as cleanup success.

### 3.2 Multiple open tabs and safe transition — deferred to a separate work package

- The accepted contract (§11.2, §11.5, §12.5) records that `sessionStorage` is per-tab (per top-level browsing context), not account-wide or cross-tab, and that there is no cross-tab coordination or remote cleanup of non-cooperating tabs.
- Safe multi-tab transition is **not qualified by this record or its single-tab offline verification**. Identification and coordination of every open tab/window/browser/device/user, duplicated or copied tabs, closed or navigated-away tabs, uncooperating or inaccessible tabs, and any safe transition to an incompatible frontend are **deferred to a separate work package** requiring separate authorization and qualification.
- **Until that separate work package is authorized, qualified and accepted, Level 2 rollback remains UNVERIFIED / NOT AUTHORIZED.** No Level 2 rollback is authorized; this record is not a runbook and must not be followed as one.

### 3.3 Why the superseded instruction fails

`HouseHelperStorage.cleanupAll(localStorage)` is not a valid cleanup for production:
- `localStorage` and `sessionStorage` are distinct Storage objects for the same origin;
- actual recovery namespaces (`hh.v2.<marker>.pending`/`.mutations` and `hh.pending.v1`) are in the tab's `sessionStorage`;
- the call can return `ok: true` while doing nothing to the actual sessionStorage residue (verified as the wrong-storage negative control in §4).

Never substitute `localStorage` for `window.sessionStorage`, and never assume a cleanup call made in one tab or storage area clears another.

---

## 4. Targeted offline verification (synthetic data only)

**Evidence directory (outside Git, new; original evidence untouched):**

`C:\Users\eliv\Pet_Projects\house_helper-a2-4-evidence\2026-12-28-level2-rollback-remediation\`

- `verify_level2_storage.mjs` — loopback-only HTTP harness serving the actual shipped `identity.js` and `storage.js` from the repository, running headless Chrome with real browser `sessionStorage` and `localStorage` on a fresh loopback origin; no external network; no repository modification.
- `result.json` — sanitized results.
- `evidence-manifest-sha256.txt` — hashes of the two files above.

**Environment:** Google Chrome `159.0.8154.113` headless (`--headless=new`), loopback origin only, HEAD `0cab22dd397116209f8f4ac7b44b70cf6701c305`, actual shipped assets with the SHA-256 values in §2.2; synthetic marker-shaped keys (`c1.synth1.…`, `c1.synth2.…`) and synthetic JSON payloads only; no real account data, credentials, tokens or production access.

**Results (`result.json` → `browser_verification.all_required_assertions_pass: true`):**

| Check | Result |
|---|---|
| **Wrong-storage negative control** — seed synthetic known v2 namespaces for two markers plus `hh.pending.v1`, malformed/unknown/unrelated keys in `sessionStorage`; seed a known-shaped key and unrelated key in `localStorage`; call `HouseHelperStorage.cleanupAll(window.localStorage)` | `cleanup_result.ok: true` (misleadingly OK); **all 5 known `sessionStorage` keys remained intact** with values unchanged; 5 preserved malformed/unknown/unrelated `sessionStorage` keys intact; `localStorage` known-shaped key removed and `localStorage` unrelated key preserved. Post-check `verifiedClean` for `sessionStorage`: **false**, `reason: "known_namespaces_remain"`. **Demonstrates the superseded instruction fails to clean the actual storage.** |
| **Correct target cleanup** — seed the same synthetic known v2/v1 namespaces, malformed/unknown/unrelated keys in `sessionStorage`; seed a known-shaped key and unrelated key in `localStorage`; call `HouseHelperStorage.cleanupAll(window.sessionStorage)` | `cleanup_result.ok: true`; removed exactly the 5 known keys (both markers' `.pending` and `.mutations` plus `hh.pending.v1`); zero known keys remained; the 5 malformed/unknown/unrelated `sessionStorage` keys were preserved with their values intact; `localStorage` was byte-for-byte untouched (both its known-shaped and unrelated synthetic keys remained). Post-check `verifiedClean`: **true**, `reason: "verified_clean"`. |
| **Fail-closed controls** — opaque storage without enumeration; storage whose `removeItem` throws | Opaque storage: `cleanupAll` `{ok: false, reason: "unverifiable"}`; post-check `verifiedClean: false`, `reason: "storage_unverifiable"`. Throwing removal: `cleanupAll` `{ok: false, reason: "storage"}`; post-check `false`, known key remains. Both fail closed as required. |
| **Actual storage wiring** | `app_uses_window_sessionStorage: true`; `app_passes_openSessionStorage_to_controller: true`; `chat_logic_uses_passed_storage_for_store: true`; `localStorage_occurrences_in_static_js: 0`. |

**Limitations of this targeted verification:**

- **Single-tab browser verification only:** one browser profile/tab was used for this offline verification. It does not verify or qualify any multi-tab transition; per-tab isolation is established by browser `sessionStorage` semantics and the accepted contract (§11.2, §11.5, §12.5), not by an automated multi-tab run in this evidence set. Safe multi-tab transition qualification is deferred to a separate work package.
- The verification covers only the cleanup helper in one tab: storage-target behavior, wrong-storage negative control, preservation of unrelated keys and the post-cleanup fail-closed check. It does not execute a production rollback and does not qualify any Level 2 rollback procedure end to end.
- **Level 2 rollback readiness remains UNVERIFIED / NOT AUTHORIZED.** The corrected cleanup description is a partial offline investigation finding only, not an executable or qualified rollback runbook; independent requalification and safe multi-tab transition qualification are not performed here.

---

## 5. Preserved original artifacts and supersession

The following original files were read only and remain unchanged; their SHA-256 values are recorded here for audit and were not written by this remediation:

| Original artifact (outside Git) | SHA-256 |
|---|---|
| `2026-12-27-gate4-a24/runbook/PRODUCTION_CUTOVER_RUNBOOK.md` | `e3009c248705cc1927bae026a6a877083c2ebd6d9e3e38c87879fad02f27fa71` |
| `2026-12-27-gate4-a24/rollback/browser-level2-cleanup.json` | `c3cb6c5a307dcfcc98f5b57e7f879e6d375446c47f12714dee3935fc318cb94a` |
| `2026-12-27-gate4-a24/disposition.json` | `2283db161dafc635ecf4fdc6891752ae216a5d4f8bbed73f082e46968a2fd991` |
| `2026-12-27-gate4-a24/evidence-manifest-sha256.txt` | `52c9df2a964527d867c21c415931a64d26b0517d9466dcbea9ffdc9fde3d76d1` |

All six preserved evidence manifests re-verified unchanged on 2026-12-28 (Gate 1/4 prep 12/12, Gate 1 rollback 19/19, Gate 2/3 16/16, Gate 4 preparation 18/18, cutover 18/18, Reader activation 9/9 OK).

**Preserved historical Level 2 preparation result:** `2026-12-27-gate4-a24/disposition.json` still contains `"level_2": "PASS WITH REQUIRED OPERATOR CLEANUP — RC HouseHelperStorage.cleanupAll removes known v2 namespaces and hh.pending.v1 and preserves malformed/unrelated keys; fe02edc frontend cannot clean residue; cleanupAll is not auto-invoked by app.js"`. It is preserved as history but **superseded for Level 2 rollback readiness**: its cleanup instruction targeted the wrong storage and its evidence did not qualify per-tab `sessionStorage`. It must not be cited as a current PASS for Level 2 readiness.

**Disposition:** Level 2 rollback readiness = **UNVERIFIED / NOT AUTHORIZED**. The corrected cleanup description is a partial offline investigation finding only, not an executable or qualified rollback runbook; safe multi-tab transition qualification is deferred to a separate work package. No production rollback was executed; no new investigation or test was performed for R2; no production access occurred; no code, test, historical evidence, runbook or manifest was modified.
