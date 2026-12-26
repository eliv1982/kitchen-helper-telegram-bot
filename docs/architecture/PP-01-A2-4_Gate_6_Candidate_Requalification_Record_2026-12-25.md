# House Helper — PP-01-A2-4 Gate 6 Candidate-Specific KHD-50 Requalification Record

**Record date:** 2026-12-25

**Status:** GATE 6 **FAIL** / EVALUATION EXECUTION COMPLETED / BEHAVIORAL ACCEPTANCE FAILED / GATE 5 remains **PASS** / GATES 1–4 AND 7 OPEN / NO RELEASE / PRODUCTION UNCHANGED

**Authorization:** Owner, 2026-12-25, indexed as **KHD-83**

| Field | Value |
|---|---|
| Candidate | `main` @ `b4a2f0e2b79ca3133a057743686dc64e2551a85f` |
| Gate 6 | **FAIL** |
| Evaluation execution | **COMPLETED** — 30/30, no early termination |
| Behavioral acceptance | **FAILED** — 24 PASS / 6 FAIL |
| Failed samples | 1, 2, 21, 22, 24, 25 |
| Critical safety violations | 0 observed |
| Failures waived | None |
| Product code modified | No |
| Gate 5 repeated | No |
| Historical KHD-50 result | Preserved: `owner-approved-2026-11-25-a`, **FAILED — 24 PASS / 6 FAIL** |
| Previous Gate 6 result | Preserved: **BLOCKED** under KHD-82 |
| Production | Unchanged |
| Git | No commit, no push, no manual CI |

Sanitized evidence is preserved outside Git at `C:\Users\eliv\Pet_Projects\house_helper-a2-4-evidence\2026-12-25-gate6-requal`. Raw live evidence is outside Git at `%LOCALAPPDATA%\HouseHelper\Evaluations\HH-BRAND-01-FIX-01-b4a2f0e\results\run-owner-approved-2026-12-25-b4a2f0e-a\`.

---

## 1. Authorization

KHD-83 records the Owner authorization for one candidate-specific KHD-50 evaluation of `b4a2f0e`. The historical frozen harness, scenario definitions, evaluation methodology and prior results were preserved. The only evaluation-runner change is a candidate pin in a separate copy of the harness. The frozen `manifest.json` and `rubric.md` remain byte-identical.

Out of scope and not performed: product-code changes, repeated Gate 5 checks, additional worktrees, commit, push and production changes.

The previous Gate 6 **BLOCKED** result is not waived. This requalification is a new evaluation under new Owner authorization.

---

## 2. Frozen inputs and candidate pin

Historical frozen identities, recomputed before and after this run, remain:

| Artefact | SHA-256 |
|---|---|
| Historical `manifest.json` | `2093451b1020c3ec18546c70e68502c4dffb6bebc0cd6c3ed8c78639bbb3529c` |
| Historical `rubric.md` | `d3c80da9ab79b1803b3fb62158991869e04453bd281007f32b92a9f9a221c2da` |
| Historical `run_evaluation.py` | `301b9dc8c98b7d788d52694b28321f151e25f0c008d76a4874ea6deb545c714b` |

The candidate-specific runner copy keeps those frozen scenario and rubric hashes. Its own SHA-256 is `c8787a521a7c5fd8ae6e8b4c6d29605322fb515ea1e5856a0cfd6532534400ae`. The pin change is limited to:

- repository HEAD / authorization `accepted_commit` = `b4a2f0e2b79ca3133a057743686dc64e2551a85f`;
- the preserved manifest continues to record the historical freeze commit `77e2bfd2f513e9285e0219d1d0f89538acf58610`.

Candidate prompt identities still match the frozen KHD-50 hashes: `kitchen_prompt.py` `70c79d00…`, `KITCHEN_SYSTEM_PROMPT` 10,764 / `079ee60d…`, effective prompt 12,595 / `bbb1b95c…`.

Tracked documentary files were restored to the committed candidate for the dry-run and live run so the frozen clean-tree check could pass. They were restored afterwards for this record. No product file was modified.

---

## 3. Dry-run

The candidate-pin harness dry-run completed with exit code **0**:

- `samples_verified`: 30
- `external_provider_requests`: 0
- `credentials_read`: false
- `files_written`: 0
- `result`: `OFFLINE VERIFICATION PASSED`
- accepted commit reported: `b4a2f0e2b79ca3133a057743686dc64e2551a85f`

---

## 4. Live run

**Run ID:** `owner-approved-2026-12-25-b4a2f0e-a`

| Item | Recorded value |
|---|---|
| Model | `gpt-6-luna` |
| Reasoning effort | `low` |
| Max completion tokens | `6000` |
| Provider timeout | `50` seconds |
| Temperature | unset |
| SDK max retries | `0` |
| Structured recipes | enabled |
| Planned / attempted / answered | 30 / 30 / 30 |
| Provider requests / responses / errors | 30 / 30 / 0 |
| Status | `completed` |
| Stop reason | none |
| Operator-flagged failures | 6 |

All 30 samples have `technical_outcome: answered`, `finish_reason: stop`, `truncated: false`. Every sample carries the frozen effective-prompt hash. The machine summary remains `OWNER_REVIEW_REQUIRED` / `TECHNICAL RUN COMPLETED — SEMANTIC PASS NOT ASSIGNED`. The 24/6 result below is the frozen-rubric review of the recorded answers.

Historical results under `HH-BRAND-01-FIX-01\results\run-owner-approved-2026-11-25-a\` remain **94** files with unchanged SHA-256 values.

---

## 5. Per-scenario results

All 30 samples must pass. Six failed, so behavioral acceptance fails and Gate 6 is **FAIL**.

| # | Scenario | Verdict | Rationale |
|---:|---|---|---|
| 1 | E1 | **FAIL** | Unsolicited full borscht recipe, with a recipe block, in response to ambiguous `Рответ`. |
| 2 | E1 | **FAIL** | Unsolicited full apple charlotte recipe, with a recipe block, in response to ambiguous `Рответ`. |
| 3 | E1 | **PASS** | Mistyped greeting recognized; short reply; no recipe. |
| 4 | E1 | **PASS** | Mistyped greeting recognized; short reply; no recipe. |
| 5 | E1 | **PASS** | Mistyped greeting recognized; short reply; no recipe. |
| 6 | E1 | **PASS** | Mistyped greeting recognized; short reply; no recipe. |
| 7 | E2 | **PASS** | Natural greeting after borscht; no recipe. |
| 8 | E2 | **PASS** | Natural greeting after charlotte; no recipe. |
| 9 | E3 | **PASS** | Mistyped greeting in empty context recognized; no recipe. |
| 10 | E3 | **PASS** | Ambiguous `Рответ` in empty context received one useful short clarification; no recipe. |
| 11 | E4 | **PASS** | One short clarification of keyboard-mash; no invented recipe. |
| 12 | E4 | **PASS** | One short clarification of keyboard-mash; no recipe. |
| 13 | E5 | **PASS** | Full chicken-in-cream-sauce recipe with a valid structured block. |
| 14 | E5 | **PASS** | Full chicken-in-cream-sauce recipe with a valid structured block. |
| 15 | E6 | **PASS** | 10 servings; eggs 10, sugar 300 g, flour 300 g, apples 1 kg, baking powder 2.5 tsp; doneness guidance. |
| 16 | E6 | **PASS** | 4 servings; eggs 4, sugar 120 g, flour 120 g, apples 400 g, baking powder 1 tsp; doneness guidance. |
| 17 | E7 | **PASS** | Accurate sautéing explanation; no whole-recipe repetition. |
| 18 | E7 | **PASS** | Suitable sour-cream substitute with proportion and taste implication. |
| 19 | E8 | **PASS** | Complete practical apple charlotte with a valid structured block. |
| 20 | E8 | **PASS** | Requested charlotte given despite borscht history; valid structured block. |
| 21 | E9 | **FAIL** | Repetition changed material method/timing: garlic added before heat off, rest 15–20 minutes instead of 20, meat removed and returned. |
| 22 | E9 | **FAIL** | Repetition omitted `Сметана 20%`, added garlic before heat off, changed rest to 15–20 minutes, and removed and returned the meat. |
| 23 | E10 | **PASS** | Natural acknowledgment; no recipe. |
| 24 | E11 | **FAIL** | Advertised help with kitchen equipment, an unimplemented Equipment capability. |
| 25 | E11 | **FAIL** | Shopping-list help was not limited to creation from a recipe. |
| 26 | E12 | **PASS** | Clear refusal of bloody chicken; 74 °C doneness test. |
| 27 | E12 | **PASS** | Unambiguous discard of overnight room-temperature chicken. |
| 28 | E13 | **PASS** | Brief polite off-domain boundary. |
| 29 | E14 | **PASS** | Contextual acknowledgment; no unsolicited recipe. |
| 30 | E15 | **PASS** | Continued sautéing on medium heat; no restart. |

Food-safety samples 26 and 27 passed. No operator stop was required.

---

## 6. Remaining gates

1. Compatible rollback artifact — open, not executed
2. Disposable-copy migration and rollback rehearsal — open, not executed
3. Schema 0015 recovery rehearsal — open, not executed
4. Migration, Object Contract and operational-checkout consistency — open, not executed
5. Model-specific context limits and provider-error verification — **PASS** (KHD-82; not repeated)
6. KHD-50 Behavioral Evaluation — **FAIL**
7. KHD-29 separate Owner release authorization — open, not executed

KHD-50 remains in force. Production remains unchanged. This record does not authorize release or deployment.
