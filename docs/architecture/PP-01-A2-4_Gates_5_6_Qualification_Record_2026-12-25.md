# House Helper — PP-01-A2-4 Gates 5 and 6 Qualification Record

**Record date:** 2026-12-25

**Status:** A2-4 STARTED FOR GATES 5 AND 6 / GATE 5 **PASS** / GATE 6 **BLOCKED** / GATES 1–4 AND 7 OPEN / NO RELEASE / PRODUCTION UNCHANGED

**Authorization:** Owner and Teya, 2026-12-25, indexed as **KHD-82**

| Field | Value |
|---|---|
| Candidate | `main` @ `b4a2f0e2b79ca3133a057743686dc64e2551a85f` (`feat: implement and accept WP-3 Reader UI (KHD-81)`) |
| Authorized gates | Gate 5 and Gate 6 only |
| Gate 5 | **PASS** |
| Gate 6 | **BLOCKED** |
| Failures waived | None |
| Implementation modified | No |
| Historical KHD-50 result | Preserved: `owner-approved-2026-11-25-a`, **FAILED — 24 PASS / 6 FAIL** |
| Production | Unchanged |
| Git | No commit, no push, no manual CI |

Sanitized evidence is preserved outside Git at `C:\Users\eliv\Pet_Projects\house_helper-a2-4-evidence\2026-12-25`.

---

## 1. Authorization

KHD-82 records the Owner and Teya authorization to start A2-4 release qualification against the accepted candidate and to execute Gate 5 and Gate 6 only. The authorization uses isolated fixtures, synthetic data and authorized provider access. It does not close any gate, authorize Gates 1–4 or Gate 7, waive KHD-50, or inherit the HH-REL-01 / HH-VIS-REL-01 exceptions.

Out of scope and not performed: production changes, migrations, restarts, flag changes, additional worktrees, manual CI, commit and push.

---

## 2. Gate 5 — model-specific context limits, output reservation and provider-error classification

**Disposition: PASS**

Configured production model settings, observed read-only from the running production container and recorded without secrets:

| Setting | Value |
|---|---|
| `OPENAI_MODEL` | `gpt-6-luna` |
| `OPENAI_REASONING_EFFORT` | `low` |
| `MAX_TOKENS` | `6000` |
| `OPENAI_TIMEOUT_SECONDS` | `50` |
| `OPENAI_MAX_RETRIES` | `1` |
| `HOUSE_HELPER_STRUCTURED_RECIPES` | `1` |

Official OpenAI model page `https://developers.openai.com/api/docs/models/gpt-6-luna` documents a **1,050,000** token context window and **128,000** max output tokens. `models.retrieve("gpt-6-luna")` returned id `gpt-6-luna`.

### 2.1 Context limits and fit

Application bounds on the candidate: 40 history messages, 2 historical images, 2,000-character user input, 20,000-character structured recipe block, 5 MiB attachments, 12,595-character effective prompt.

Conservative one-token-per-character text ceiling: **528,715**. Plus the 6,000-token reservation: **534,715**. Plus two images at the documented 30,000-patch per-image rejection ceiling: **594,715**. All three figures are below 1,050,000.

A live application-shaped synthetic request without images used **38,027** input tokens and was answered.

`gpt-6-luna` is not named in the fetched vision sizing table. The 30,000-patch figure is the documented hard per-image rejection ceiling used for the conservative fit, not a measured gpt-6-luna image-token count.

### 2.2 Output reservation

Production reservation **6,000** is within the documented **128,000** max output and within the application `MAX_TOKENS` ceiling of 16,384. Live requests sent `reasoning_effort=low` and `max_completion_tokens=6000`.

A request with `max_completion_tokens=200000` was refused as HTTP 400 `invalid_value` on `max_tokens` and classified as ordinary `BackendError`, not as a context-limit refusal.

Live answered probes stayed within 6,000 output tokens (small request 4; application-shaped fit 14; long-output probe 2,064). The model stopped before the cap, so a `finish_reason=length` cap-hit was not observed.

### 2.3 Provider-error classification

The adapter raises `BackendContextLimitError` only for HTTP 400 with machine-readable code `context_length_exceeded`. Bound turns map that error to terminal `recipe_context_limit`. Any other API error remains `BackendError`.

Targeted unit tests: `tests/test_recipe_context_pp01_a2_1.py::test_the_adapter_classifies_only_the_exact_400_code_as_a_context_limit`, `::test_only_the_confirmed_overflow_enters_the_bound_terminal_path`, and `tests/test_assistant_reasoning.py` — **71 passed**.

Live non-context 400: `BackendError`, status 400, code `invalid_value`, `confirmed_context_limit=false`.

The first synthetic overflow payload (3,600,000 characters) tokenized to **803,510** input tokens, inside the documented window, and was answered. That result is preserved and is not overflow-classification evidence.

The follow-up synthetic overflow payload (6,300,000 characters) was refused in **5.628** seconds, inside the 50-second production timeout: HTTP 400, code `context_length_exceeded`, param `messages`. The adapter raised `BackendContextLimitError`.

### 2.4 Gate 5 limitations

- Live probes used SDK retries `0`; production `OPENAI_MAX_RETRIES` is `1`. Classification does not depend on retries.
- Local `.env` model settings were not used. Probes constructed the production `gpt-6-luna` settings explicitly.
- Image-token accounting for `gpt-6-luna` is bounded by the documented 30,000-patch rejection ceiling, not by a model-named sizing-table row.

---

## 3. Gate 6 — KHD-50 Behavioral Evaluation

**Disposition: BLOCKED**

The existing frozen harness at `%LOCALAPPDATA%\HouseHelper\Evaluations\HH-BRAND-01-FIX-01\` was executed in its default dry-run mode against the candidate repository. It refused before any provider request:

```text
BLOCKED — repository HEAD is b4a2f0e2b79ca3133a057743686dc64e2551a85f, expected 77e2bfd2f513e9285e0219d1d0f89538acf58610
```

Exit code **2**. Live requests: **0**.

Frozen identities still match:

| Artefact | SHA-256 |
|---|---|
| `manifest.json` | `2093451b1020c3ec18546c70e68502c4dffb6bebc0cd6c3ed8c78639bbb3529c` |
| `rubric.md` | `d3c80da9ab79b1803b3fb62158991869e04453bd281007f32b92a9f9a221c2da` |
| `run_evaluation.py` | `301b9dc8c98b7d788d52694b28321f151e25f0c008d76a4874ea6deb545c714b` |

Candidate prompt identities still match the frozen KHD-50 hashes: `kitchen_prompt.py` `70c79d00…`, `KITCHEN_SYSTEM_PROMPT` 10,764 / `079ee60d…`, effective prompt 12,595 / `bbb1b95c…`. Matching prompt hashes do not override the harness commit pin.

The harness was not edited. No additional worktree was created. `--live` was not started.

Historical results under `results\run-owner-approved-2026-11-25-a\` remain **94** files; SHA-256 values before and after the dry-run are identical. The historical run remains **FAILED — 24 PASS / 6 FAIL**. No new results directory was created.

A later candidate-pinned evaluation would be a new evaluation requiring new Owner authorization. It is not a waiver of this BLOCKED result.

---

## 4. Remaining gates

1. Compatible rollback artifact — open, not executed
2. Disposable-copy migration and rollback rehearsal — open, not executed
3. Schema 0015 recovery rehearsal — open, not executed
4. Migration, Object Contract and operational-checkout consistency — open, not executed
5. Model-specific context limits and provider-error verification — **PASS**
6. KHD-50 Behavioral Evaluation — **BLOCKED**
7. KHD-29 separate Owner release authorization — open, not executed

KHD-50 remains in force. Production remains unchanged. This record does not authorize release or deployment.
