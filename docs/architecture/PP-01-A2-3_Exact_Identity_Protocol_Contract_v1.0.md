# House Helper — PP-01-A2-3 Exact Identity Protocol Contract v1.0

> **WP-1 NORMATIVE REQUIREMENTS: FROZEN / OWNER ACCEPT (2026-12-03, KHD-74) — WP-2 STORAGE PORTION (IA-F03): NOT FROZEN — IMPLEMENTATION: NOT AUTHORIZED — A2-3 PACKAGE: NOT IMPLEMENTED / NOT RELEASED**

| Field | Value |
|---|---|
| Revision | **R5 bounded residual documentary correction** |
| Version | 1.0 (R5) |
| Date | 2026-12-03 |
| Package | PP-01-A2-3 — Adaptive Workspace UI |
| Product | House Helper / Fedya / Kitchen |
| Status | **WP-1 NORMATIVE REQUIREMENTS: FROZEN / OWNER ACCEPT (2026-12-03, KHD-74) — WP-2 STORAGE PORTION (IA-F03): NOT FROZEN — IMPLEMENTATION: NOT AUTHORIZED — A2-3 PACKAGE: NOT IMPLEMENTED / NOT RELEASED** |
| Freeze status | **WP-1 Server Identity Foundation normative boundary FROZEN / OWNER ACCEPT on 2026-12-03 under KHD-74. The WP-2 client-storage portion (this Contract §11.2–§11.5 and §11.5.1; Architecture §8.3; Scope AC-08/10/11/12/23) remains NOT FROZEN while IA-F03 is MAJOR OPEN. Implementation, persistence-helper modification, migration, activation, deployment and release are NOT AUTHORIZED. See Scope §9.1 and §18.** |
| Authority | Owner authorization `AUTHORIZE PP-01-A2-3-DL-01-R5 THREE BOUNDED DOCUMENTARY CORRECTIONS ONLY`; staged-freeze authorization `AUTHORIZE PP-01-A2-3 WP-1 BOUNDED FREEZE PREPARATION ONLY`; `AUTHORIZE PP-01-A2-3 WP-1 BOUNDED NORMATIVE FREEZE AND DOCUMENTARY CLOSURE ONLY`; Owner decision **KHD-74** (2026-12-03); original 35 decisions; R2 Owner adjudications OD-01…OD-07; Owner decision `IA-F01-OD-01` (2026-12-03); Owner governance decision OG-01 (2026-12-03) |
| Normative basis | Frozen A2 v1.0/v1.1, A2-1/A2-2 contracts; Owner-accepted PD/AD/D/TD; IPD-01 as technical evidence; IA-01 independent findings IA-F01…IA-F12; IA-01-R1 findings IA-R1-F01/F02; IA-01-R3 final re-verification; TEYA-DL findings |
| Implementation | **A2-3 PACKAGE NOT IMPLEMENTED / NOT RELEASED. IMPLEMENTATION NOT AUTHORIZED; WP-1 implementation requires a subsequent explicit Owner authorization.** |

This R5 revision is a bounded residual documentary correction of the IA-01-R2 independent verification (R5-C01…R5-C03 and the enumerated editorial and historical items). It retains the R4 structure and rewrites no unaffected text. It preserves the original 35 decisions, the 8 IPD + 6 TEYA-IPD + 11 TEYA-DL + 12 IA + 2 IA-R1 findings (39 total). IPD-01's rejected proposals — one-character string recipe positions and a null text-Favorite sentinel — remain rejected. No independent finding is marked closed by this documentary treatment. The Owner accepted the bounded WP-1 normative freeze on 2026-12-03 (KHD-74); the WP-2 storage portion remains unfrozen under IA-F03, and no implementation is authorized (Scope §9.1; §18 below).

---

## 1. Purpose, scope and authority

### 1.1 Purpose

Define the closed exact decimal-string wire representation and client/server recovery behavior for identities exceeding JavaScript's exact integer range, including history retrieval, recipe reads, bound turns, Favorites, Shopping, turn-status and ambiguity recovery.

### 1.2 In scope

Negotiation; field registry; grammar/domains; guards; error precedence; DTO adapters; ordering/pagination/keying; turn-status; read-only completed-result retrieval; pending v1/v2; full/minimal ambiguity records; rollback privacy; mixed-version behavior; verification; traceability.

### 1.3 Non-goals

Implementation, tests, migration, deployment, activation or release; general API modernization; recursive conversion; raw-JSON rewriting; JavaScript `Number` for exact identities; a new handshake endpoint; a third permanent flag; schema/persistence changes; server global active recipe; server profile revision; Reader layout/navigation/presentation; changes to authentication, profile, Telegram or the released Favorites contract outside the exact boundary.

### 1.4 Evidence classes

1. Owner-accepted normative decision (original 35; OD-01…OD-07; IA-F01-OD-01).
2. Frozen earlier contract.
3. Evidence-supported documentary resolution (source/IPD-01/IA-01).
4. Proposed implementation parameter.
5. Outstanding runtime evidence.
6. Required Owner adjudication.

The independent IA-01 and IA-01-R1 findings are accepted remediation obligations. IA-01-R3 independently verified 13 of the 14 (IA-F01, IA-F02, IA-F04–F12, IA-R1-F01/F02); IA-F03 (MAJOR) remains open with the three corrections transcribed in Scope §9.1. The author's remediation is not independent closure, and no finding is waived.

### 1.5 Normative precedence (R3-11)

**Before freeze:** the existing frozen Architecture v1.0/v1.1 and A2-1/A2-2 normative contracts control. Except for the Owner-accepted WP-1 normative requirements (KHD-74), this R5 package is a draft with no implementation authority. IPD-01 is evidence, not an independent normative authority; IA-01 is an independent audit input, not a normative source. Proposed parameters are not binding.

**After explicit Owner acceptance and freeze:** Architecture Lock v1.2 supersedes earlier requirements only where expressly identified; this Contract defines the approved detailed transport contract within that amendment; the Scope Lock defines the approved bounded implementation and acceptance scope; all unaffected frozen requirements survive.

If documents conflict, stop and reconcile. An implementation agent has no discretion to choose a convenient source.

The R1 authorization spelling is restored as `AUTHORIZE PP-01-A2-3-DL-01-R1 TARGETED DOCUMENTARY REVISION ONLY`; the DL-01 directory-scoped Grep remains an execution failure and is not retroactively authorized.

---

## 2. Definitions, domains and representations

### 2.1 Field codes

| Code | Meaning | String identity? | Accepted range | Max digits | Zero |
|---|---|---|---|---|---|
| **M** | Message ID / exact history cursor | Yes | `1–9223372036854775807` | 19 | No |
| **R** | Recipe Read message ID | Yes | `1–999999999999999999` | 18 | No |
| **S** | Bound recipe message ID | Yes | `1–9007199254740991` | 16 | No |
| **B** | Consent/reset boundary | Yes | `0–9007199254740991` | 16 | Yes |
| **F** | Favorite/Shopping source write ID | Yes | `1–4611686018427387904` (`2^62`) | 19 | No |
| **P** | Recipe position | **No — JSON integer** | `0–4` | n/a | Yes (numeric) |
| **V** | Favorite version | **No — JSON integer** | edit `1–2147483646`; returned/snapshot `1–2147483647` | n/a | No |
| **K** | Opaque operation key | Existing string | 1–128 printable ASCII, no spaces; Web rejects `tg-`; `recipe-` = bound | 128 | n/a |
| **U** | UUID | Existing string | existing UUID domain | n/a | n/a |

**Zero rule (corrected).** Zero is allowed for B among string identity fields. Numeric P, ingredient positions and Shopping item positions may be zero under their own contracts. The local pending baseline `b` is an exact string in `0..M`, so zero is valid there. This is not a global "zero only for B" rule.

### 2.2 Numeric and positional domains

| Field | Domain | Representation |
|---|---|---|
| Recipe position P | `0–4` | JSON integer; URL path decoded single decimal digit `0–4` in exact mode; legacy path may accept leading zeros |
| Favorite recipe index | `0–4`, or text sentinel `-1` | JSON number; `-1` is stored/returned numeric, not null |
| Shopping draft ingredient position | `0–99`, subject to source cardinality | JSON integer |
| Shopping item position | existing nonnegative integer domain (PostgreSQL up to `2147483647`) | JSON integer; not P |
| Local pending baseline `b` | `0–M` | exact canonical string |
| Favorite edit version | `1–2147483646` | JSON integer |
| Favorite returned/snapshot version | `1–2147483647` | JSON integer |
| Shopping Favorite-source `expected_version`, exact mode | `1–2147483647` | JSON integer (OD-04) |
| Shopping Favorite-source `expected_version`, legacy | `1..2^62` plus existing conflict behavior | JSON integer |

Do not conflate ingredient/item positions with recipe-position P. Do not classify versions as strings.

### 2.3 Four representations

| Layer | Exact identity representation |
|---|---|
| JSON request/response identity field | canonical decimal string |
| URL path identity | decoded canonical decimal string in exact mode; legacy lexical grammar preserved |
| Internal Python/DB | integer; no schema change |
| Browser state/storage/key | exact string; no `Number` |

### 2.4 Non-converted fields

P, Favorite index/`-1`, V, UUIDs, K, correlation ids, quantities, counts, capacities, `schema_version`, `registry_revision`, ingredient coordinates, offsets, `profileRevision`, Shopping item positions, counts and ordinary numerics.

### 2.5 Boundary examples

| Literal | M | F | R | S | B |
|---|---|---|---|---|---|
| `9007199254740990` | valid | valid | valid | valid | valid |
| `9007199254740991` | valid | valid | valid | valid (max) | valid (max) |
| `9007199254740992` | valid | valid | valid | invalid | invalid |
| `9007199254740993` | valid | valid | valid | invalid | invalid |
| `999999999999999998` | valid | valid | valid | invalid | invalid |
| `999999999999999999` | valid | valid | valid (max) | invalid | invalid |
| `1000000000000000000` | valid | valid | invalid | invalid | invalid |
| `4611686018427387904` | valid | valid (max) | invalid | invalid | invalid |
| `4611686018427387905` | valid | invalid | invalid | invalid | invalid |
| `9223372036854775807` | valid (max) | invalid | invalid | invalid | invalid |
| `9223372036854775808` | invalid | invalid | invalid | invalid | invalid |

---

## 3. Complete field and route registry

### 3.1 Registry conventions

All paths are relative to `/api` unless prefixed with `/auth`. `N` = existing JSON number. Exact strings are canonical decimal strings. For every row the registry states, where material: HTTP method and registered route; request or response direction; header/path/query/body placement; required, optional, nullable or forbidden; the existing legacy representation; the exact representation; the applicable field domain; and preservation of unchanged fields and semantics. A row is required and non-null unless it says otherwise. `null` at a string field is rejected; omission is the only way to express absence unless the row explicitly permits `null`. Shortened examples in §14 are DTO fragments, not complete authoritative responses unless stated.

The registry is closed. A field or route outside it is not covered by exact mode and requires separate Owner authorization. UUIDs use the existing ASCII hyphenated hex form (either case accepted by the existing path parsers, lowercase server output) and have no decimal range. `X-Expected-User` uses the actual existing `_expected_user` grammar: exactly one header occurrence and a full UUID match; a missing or malformed value is `400 invalid_request`, and a valid different owner is `409 session_mismatch`.

### 3.2 Negotiation and account

| Field | Location | Direction | Legacy | Exact |
|---|---|---|---|---|
| `X-HH-Identity-Format` | header | req | absent | `string-v1`, exactly once |
| `X-HH-Identity-Format-Applied` | header | resp | absent | `string-v1`, after exact selection |
| `X-Expected-User` | header | req | absent/ignored | account UUID |
| `identity_format` | JSON root | req | absent | `"string-v1"` |
| `s1~` | outer resource UUID path | req | absent | `s1~<uuid>` |

### 3.3 Conversations

| Method/path | Field | Existing | Exact |
|---|---|---|---|
| `GET /conversations` | `conversations[].id` | UUID | U |
| `POST /conversations` | `id` | UUID | U |
| `PATCH /conversations/{cid}` | `{cid}`, `id` | UUID | U |
| `DELETE /conversations/{cid}` | `{cid}` | UUID | guarded `s1~<uuid>` |

Source registration: `chat_api.py:548,563,584,606`; `app.py:240` includes the router. No `GET /conversations/{cid}` exists.

### 3.4 History

| Method/path | Direction | Field | Placement | Presence | Existing | Exact |
|---|---|---|---|---|---|---|
| `GET /api/conversations/{cid}/messages` | request | `{cid}` | path | required | UUID path; malformed `conversation_not_found` | U |
| same | request | `before` | query | optional, single occurrence | `[0-9]{1,18}` ASCII digits, leading zeros accepted, numeric `1..2^62`; repeated/malformed `400 invalid_query` | M canonical; leading zeros rejected; exclusive SQL `<` |
| same | request | `limit` | query | optional | existing 1–100 grammar | unchanged |
| same | response | `conversation_id` | body root | always | UUID | U |
| same | response | `messages[].id` | body | always | `N` from the stored ID, no API response cap | M |
| same | response | `messages[].role` | body | always | `user`/`assistant` | unchanged; role must be exactly `user` or `assistant` |
| same | response | `messages[].text` | body | always | string | unchanged |
| same | response | `messages[].created_at` | body | always | timestamp string | unchanged |
| same | response | `messages[].status` | body | always | `completed`/`in_progress`/`failed` | unchanged (history display status) |
| same | response | `messages[].idempotency_key` | body | **omitted** when unavailable/completed | K | K when present; completed history omits it |
| same | response | `messages[].error_code` | body | optional | public code string | unchanged |
| same | response | `messages[].attachments[]` | body | **omitted** without a photo | `id`, `url`, `content_type`, `size`; `url` is same-origin `/api/attachments/{id}` | U and URL unchanged; the UUID embedded in `url` equals `attachments[].id`; a mismatch rejects the history page |
| same | response | `messages[].recipes[]` | body | **omitted** without structured recipes | `position` `N` 0–4, `title` | P numeric, unique `0–4` within the message; each inherits its parent message ID |
| same | response | `has_more` | body | always | boolean | unchanged |
| same | response | `next_before` | body | always present; `null` at end | `N` or `null` | M canonical string or `null`; when non-null it equals the oldest returned ID |

**Ordering and cursor contract.** The server returns a page in its authoritative order (newest-first query, page oldest-first) and applies an exclusive `Message.id < before` predicate. Exact mode requires: distinct ascending IDs within the page; a `next_before` that is null exactly when `has_more` is false; a non-null `next_before` exactly equal to the oldest returned ID; and every later page strictly below the cursor that requested it. The exact decoder rejects duplicate, reversed or non-ascending IDs, a cursor that does not equal the oldest ID, and any numeric coercion or subtraction-based sorting (§9.3).

Source: `chat_api.py:658-697`, `_query_number:250-261`, `_NUMBER:135`, `_message_json:450-471`; `conversations.list_messages:598-660` (order desc, `limit+1`, `Message.id < before`, `expires_at > now`). Tests: `tests/test_web_chat_api.py:1004-1023`.

### 3.5 Recipe Read

| Method/path | Direction | Field | Presence | Existing | Exact |
|---|---|---|---|---|---|
| `GET /api/conversations/{cid}/messages/{mid}/recipes/{position}` | request | `{cid}` | required | UUID; malformed `conversation_not_found` | U |
| same | request | `{mid}` | required | 1–18 ASCII digits, leading zeros allowed; effective maximum R | R canonical; leading zeros rejected |
| same | request | `{position}` | required | text digits, effective `0–4`; leading zeros accepted | single decoded digit `0–4`; no leading zeros |
| same | request | `measures` | optional | exactly the string `1`; malformed or repeated → `400 invalid_query` | unchanged; opt-in |
| same | request | `source_glass_ml` | optional; interpreted **only after a valid `measures=1`** | one `[0-9]{1,4}` ASCII-decimal occurrence; leading zeros accepted; decoded value `50–1000`; malformed or repeated → `400 invalid_measure` | unchanged; ignored (including malformed and repeated) without opt-in; request-scoped |
| same | response | `message_id` | always | `N`, resolved R | R |
| same | response | `position` | always | `N` `0–4` | P numeric |
| same | response | `title` | always | string | unchanged |
| same | response | `servings` | always | existing type | unchanged |
| same | response | `ingredients[]` | always | `{name, amount}` | unchanged |
| same | response | `steps[]` | always | string list | unchanged |
| same | response, opt-in only | `measures` | present **only** when `measures=1`; `null` on `composition_failed`/`reader_disabled` | composition block or null | unchanged; identity tuple adapted to U/R/P |
| same | response, opt-in only | `measures_status` | present **only** when `measures=1` | `available` / `composition_failed` / `reader_disabled` | unchanged |
| same | response, default | measure members | **both omitted** | absent | absent |

The `source_glass_ml` placement, single-occurrence `[0-9]{1,4}` grammar with accepted leading zeros, decoded `50–1000` fence and opt-in-only interpretation are the frozen A2-2 §5.3 rules (lines 140–161); it is never a top-level response member and is ignored, including malformed and repeated values, when `measures` is absent. The two refusals are distinct: malformed or repeated `measures` is `400 invalid_query`; malformed or repeated `source_glass_ml` under a valid opt-in is `400 invalid_measure`.

**Closed status/presence matrix (opt-in read).**

| `measures` | `measures_status` | Meaning |
|---|---|---|
| object | `available` | composition produced for the resolved, authorized recipe identity |
| `null` | `composition_failed` | canonical recipe remains readable; annotation block absent |
| `null` | `reader_disabled` | Reader deactivated; canonical recipe remains readable |
| absent | absent | default read (Shopping and other existing consumers) |

**Precedence and hard errors.** The route keeps its existing order: path parsing, then `measures` opt-in validation, then `source_glass_ml` validation, all before any source lookup; ownership and same-conversation/assistant-role/retention source resolution before profile or composition. `ProfileNotFound` maps to the existing `401 not_authenticated`; a malformed path keeps the appropriate not-found code; malformed or repeated `measures` is `400 invalid_query`; malformed or repeated `source_glass_ml` under a valid opt-in is `400 invalid_measure`; without opt-in `source_glass_ml` is not interpreted at all. Hard errors are never converted into a degraded success. The canonical six fields are the authoritative read; annotations are computed presentation data and are valid only together with their full identity tuple.

Source: `shopping_api.py:534-617`, `_stored_recipe_json:457-469`, `_measures_opt_in:441-454`; route registered in `app.py:243`.

### 3.6 Turn submission, replay and errors

| Method/path | Direction | Field | Placement | Presence | Existing | Exact |
|---|---|---|---|---|---|---|
| `POST /api/conversations/{cid}/messages` | request | `{cid}` | path | required | UUID; malformed `conversation_not_found` | U |
| same | request | `Idempotency-Key` | **HTTP header** (never JSON) | required, exactly one occurrence | K | K |
| same | request | `identity_format` | JSON root | required in exact mode; **forbidden in legacy** (an extra root member is `invalid_request`) | absent | `"string-v1"`; validated and removed before the message parser |
| same | request | `text` | JSON body | required | string; `clean_message_text` trims and refuses empty/unstorable/over-length | unchanged |
| same | request | `recipe` | JSON body | optional; **explicit null rejected** | present for bound submission; omitted for ordinary and for eligible bound recovery | exact object with **exactly** `{message_id, position}`; `message_id` S string, `position` P numeric |
| same | request | `consent` | JSON body | optional; **explicit null rejected**; forbidden without `recipe` | present only when supplying consent | exact object with **exactly** `{message_id, position, reset_boundary}`; S/P/B; must equal the `recipe` tuple |
| same | request | unknown fields | JSON body | forbidden | e.g. extra keys are `invalid_request` | same; no silent ignoring |
| same | response 201 (new) / 200 (replay) | `conversation_id` | body root | always | UUID | U |
| same | response | `user_message.id` | body | always | `N` | M |
| same | response | `user_message.role` | body | always | `"user"` | unchanged |
| same | response | `user_message.text` | body | always | stored (trimmed) text | unchanged |
| same | response | `user_message.created_at` | body | always | timestamp | unchanged |
| same | response | `user_message.status` | body | always | `"completed"` | unchanged |
| same | response | `user_message.attachments[]` | body | **omitted** without a photo | `id`, `url`, `content_type`, `size` (photos attach only to the user message) | U/URL unchanged |
| same | response | `assistant_message.id` | body | always | `N` | M |
| same | response | `assistant_message.role` | body | always | `"assistant"` | unchanged |
| same | response | `assistant_message.text` | body | always | string | unchanged |
| same | response | `assistant_message.created_at` | body | always | timestamp | unchanged |
| same | response | `assistant_message.status` | body | always | `"completed"` | unchanged |
| same | response | `assistant_message.recipes[]` | body | omitted without structured recipes | `position` N, `title` | P numeric; unique positions 0–4 |
| same | response | `assistant_message.attachments[]` | — | **not part of the contract** | the POST DTO attaches photos only to `user_message` | not emitted; clients must not accept a substituted assistant attachment |
| same | response | `truncated` | body | always | bool | unchanged |
| same | response | `replayed` | body | always | bool | unchanged; a 200 replay also carries `Idempotent-Replayed: true` |
| errors | response | `detail`, `message`, `retryable`, `correlation_id` | body | always on application error | existing | unchanged |
| errors | response | `retry_after_seconds` | body | **conditional** on the catalogue's retry codes | existing N | unchanged; `Retry-After` header preserved |
| errors | response | `user_message_id` | body | optional after acceptance | `N` | M |
| errors | response | `reset_boundary` | body | only on consent challenge codes | `N` | B; never on `recipe_boundary_unrepresentable` |

**Validation and error precedence.** Exact mode does not invent a new message validator: after the guard member is removed, the existing `_message_document` order applies — field set, `text` type and `clean_message_text`, then `recipe` object/range, then `consent` object/range and tuple equality against `recipe`. A consent naming another recipe authorizes nothing (`invalid_request`). The existing refusal codes (`recipe_reference_required`, `recipe_bound_key_required`, `recipe_reader_disabled`, `recipe_binding_conflict`, `recipe_consent_required`, `recipe_consent_stale`, `recipe_authorization_expired`, `recipe_source_unavailable`, `recipe_context_limit`, `recipe_boundary_unrepresentable`) keep their existing status and precedence. A 200 replay never re-executes a provider call; the client treats 201 and 200 through one exact DTO adapter.

Source: `chat_api.py:302-407, 484-510, 700-728`, `_turn_json:484-510`, `_message_json` attachments; `turns.py:874-1027`.

### 3.7 Turn-status (new, exact-only)

| Field | Direction | Presence | Exact |
|---|---|---|---|
| `{cid}` | req | required | U |
| `X-Expected-User` | req | required | U |
| `Idempotency-Key` | req | required, exactly one | K |
| `conversation_id` | resp | always | U |
| `status` | resp | always | `pending`, `processing`, `committing`, `completed`, `failed`, `cancelled` |
| `user_message.id` | resp | always | M |
| `user_message.text` | resp | always | string |
| `assistant_message_id` | resp | present; `null` unless `completed`; on `completed` always a non-null M | M when completed; null otherwise |
| `error_code` | resp | **optional**; present only where the durable status permits a catalogued public error | string |

No answer content, key echo, `expires_at` or `result_available`. `error_code` is omitted, not emitted as null, for pending/processing/committing/completed.

**Completed status rule.** A `200 completed` response always carries a non-null assistant M and omits `error_code`. If a completed turn cannot supply a valid retained assistant identity — its assistant message expired, or its association to the same conversation with role `assistant` is missing or invalid — the endpoint returns the existing confirmed `404 turn_not_found` instead of `200 completed`. The durable status is not altered, and no new field, status or endpoint is introduced.

**Exact-only negotiation.** A request with no `X-HH-Identity-Format` to turn-status is `400 invalid_identity_format`; an unsupported token is `400 unsupported_identity_format`. There is no legacy turn-status response.

### 3.8 Favorites

| Method/path | Field | Existing | Exact |
|---|---|---|---|
| `POST /favorites` | `conversation_id` | U | U |
| same | `message_id` | `N` write ID in F (`1–4611686018427387904`) | F canonical string |
| same | `recipe_index` | optional N 0–4; omit for text; null invalid | P numeric or omitted |
| `POST /favorites` response | root `id`, `message_id`, `recipe_index`, `version`, `created`; `201` new / `200` replay | U, numeric stored message ID, numeric `-1`/P, numeric V, boolean `created` | U, exact M **string** (the stored message ID, never the write-time F), numeric `-1`/P, numeric V, boolean `created`; same presence and status |
| `GET /favorites` | `favorites[].id` | U | U |
| same | `favorites[].message_id` | N stored | M |
| same | `favorites[].recipe_index` | N `-1` text / `0–4` structured | numeric `-1` or P numeric |
| same | `favorites[].version` | N | V numeric |
| `GET /favorites/{fid}` | root `id`, `message_id`, `recipe_index`, `version` | same fields | U, M, numeric `-1`/P, V |
| `PATCH /favorites/{fid}` | `expected_version` | required positive `N` at HTTP; persistence enforces the **Favorite edit interval `1–2147483646`** (the successor must fit the stored `1–2147483647` domain) | same numeric interval; no default to `1`, no string, no fallback |
| `PATCH` response | `id`, `message_id`, `recipe_index`, `version` | same | U, M, numeric `-1`/P, V |
| `DELETE /favorites/{fid}` | `{fid}` | UUID | guarded `s1~<uuid>`; the target is the **captured, verified Favorite UUID**, never a re-resolved current selection |
| measures | `measures.favorite_version` | positive N | V numeric; Favorite hints only; never substitutes for Reader source or profile freshness |

**Write-versus-read identity.** The create request names the write ID in F; every Favorite create/read/edit response names the stored message ID in M. F and M are distinct domains and are never interchanged. `created` is present on every create response: `201` with `created:true` on first creation and `200` with `created:false` on replay.

**Safe removal identity.** A Reader-initiated removal reuses the existing explicit two-step confirmation for one captured Favorite UUID. The confirmation is bound to that UUID, its exact source identity (source message ID plus `recipe_index`, or the text kind), the verified version/state of the saved copy, and the current owner/session/operation. If the account, target or pending operation changes, the confirmation is invalidated and must be asked again. An unknown DELETE outcome is reconciled only against the captured UUID; it is never turned into a different deletion.

**Edited-copy outcome.** Editing a Favorite keeps its UUID and increments its version. When the saved copy at the captured UUID has changed since the confirmation captured it (including a version increment), the old Reader confirmation is invalidated; the user must review and freshly confirm the current saved copy through the existing Favorites surface. If the current copy cannot be verified, Reader deletion is withheld. The target is never re-resolved to a different Favorite. A client re-read of the Favorite does not guarantee atomic protection from an edit that occurs after that read, and the existing DELETE has no version predicate. No version-conditioned DELETE or other mutation semantics are claimed or added; a stronger atomic guarantee requires separate escalation and authorization.

Source: `favorites_api.py:313,322,353,395,424`, `_summary_json:162-171`, `_edit:290-310`; persistence versions at `favorites.py:335,803`; client confirmation at `chat-logic.js:7576-7635`.

### 3.9 Shopping

| Method/path | Direction | Field | Placement | Presence | Existing | Exact |
|---|---|---|---|---|---|---|
| `POST /api/shopping-lists` | request | `Idempotency-Key` | **HTTP header** (never JSON) | required | K | K |
| same | request | `source` | JSON body | **required discriminator** | exactly `"message"` or `"favorite"` | unchanged; selects the closed variant below |
| message variant | request | `conversation_id` | body | required | UUID | U |
| message variant | request | `message_id` | body | required | `N` in F | F |
| message variant | request | `recipe_index` | body | required | `N` 0–4 | P numeric |
| message variant | request | `favorite_id`, `expected_version` | body | **forbidden** | alternate-variant fields rejected | forbidden |
| favorite variant | request | `favorite_id` | body | required | U | U |
| favorite variant | request | `expected_version` | body | required | `N` `1..2^62` at HTTP | numeric V `1–2147483647` (OD-04) |
| favorite variant | request | `conversation_id`, `message_id`, `recipe_index` | body | **forbidden** | alternate-variant fields rejected | forbidden |
| both variants | request | `item_states` | body | optional; **`null` permitted** as "no initial overrides" | array or null; every entry exactly `{position, state}`; each position once; `0 ≤ position < MAX_INGREDIENTS` (0–99); state in the existing enum | unchanged |
| `GET /api/shopping-lists` | response (summary) | `lists[].id` | body | always | UUID | U |
| same | response (summary) | `lists[].title`, `lists[].status` | body | always | string; status `active`/`completed` | unchanged |
| same | response (summary) | `lists[].created_at`, `lists[].updated_at` | body | always | timestamp | unchanged |
| same | response (summary) | `lists[].counts.{total,unchecked,at_home,purchased}` | body | always | numeric | numeric; summary only |
| same | response (summary) | `lists[].source`, `lists[].items` | body | **absent** | summary carries neither | absent |
| `GET /api/shopping-lists/{lid}` | response (detail) | `id`, `title`, `status` | body | always | UUID; string; `active`/`completed` | U; status unchanged |
| same | response (detail) | `created_at`, `updated_at` | body | always | timestamp | unchanged |
| same | response (detail) | `source.kind` | body | always | `"message"` or `"favorite"` | unchanged discriminator |
| same | response (detail) | `source.message_id` / `source.recipe_index` | body | present only when `kind="message"` | `N` / `N` | F / P numeric |
| same | response (detail) | `source.favorite_id` / `source.version` | body | present only when `kind="favorite"` | U / N | U / V numeric |
| same | response (detail) | alternate source fields | body | **absent** | no mixed source object | absent |
| same | response (detail) | `items[]` | body | always per item, in list order | item envelope below | same |
| same | response (detail) | `counts.*` | body | **absent** | detail carries no counts | absent |
| `PATCH /api/shopping-lists/{lid}` | request | `{lid}` | path | required | UUID; malformed `shopping_list_not_found` | U |
| same | request | `status` | body root | required; **exactly this one member** | `"completed"` or `"active"`; a missing, non-string or other value is `400 invalid_request` | unchanged |
| same | response | `200` | body | always | the full detail envelope (`id`, `title`, `status`, `source`, `created_at`, `updated_at`, `items[]`); no `counts`, no `created` | same; `completed` locks item mutations (item add, edit and delete are refused) while reopening with `active` and whole-list deletion remain available; a no-op change still answers `200` |
| `POST /api/shopping-lists/{lid}/items` | request | `{lid}` | path | required | UUID; malformed `shopping_list_not_found` | U |
| same | request | body | body root | `name` required; `amount`, `state` optional; unknown members forbidden | `name` string; `amount` string or `null`; `state` in `unchecked`/`at_home`/`purchased`; otherwise `400 invalid_request` | unchanged |
| same | response | `201` | body | always | item envelope: `id`, `position`, `name`, `amount`, `state`, `created_at`, `updated_at`; `amount` may be `null` | U; `position` is a numeric item position (the end of the list), not P; `state` unchanged; no list or counts fields |
| `PATCH /api/shopping-lists/{lid}/items/{iid}` | request | `{lid}`, `{iid}` | path | required | UUID each; malformed `shopping_list_not_found` / `shopping_list_item_not_found` | U each |
| same | request | body | body root | non-empty; any of `name`, `amount`, `state`; unknown members forbidden | `name` string; `amount` string or `null`; `state` in `unchecked`/`at_home`/`purchased`; otherwise `400 invalid_request` | unchanged |
| same | response | `200` | body | always | the same item envelope as item creation | same |
| `POST /api/shopping-lists` | response (create/replay) | detail fields above plus `created` | body | always | detail shape plus boolean `created` | same; `201` with `created:true` and no replay header; `200` with `created:false` **and** `Idempotent-Replayed: true` |
| `DELETE /api/shopping-lists/{lid}[/items/{iid}]` | response | — | body | bodyless | `204` | unchanged |
| list/item paths | request | `{list_id}`, `{item_id}` | path | required | UUID | U; the outer list UUID is guarded on exact DELETE; the item UUID is unchanged |

Every JSON write in this table also carries the exact-mode root guard of §7.1, validated and removed before these parsers; the path UUIDs are ordinary UUIDs, because the `s1~` guard applies only to a bodyless DELETE (§7.2).

**Immutable capture.** The creation request is the operation's semantic identity: the original key, the exact source identity (message tuple or Favorite UUID plus its snapshot version), and the original `item_states` are captured before dispatch and reused unchanged for any deliberate same-key recovery. The server's account-lifetime ledger and deletion tombstone decide first creation, replay, payload mismatch or deleted-list outcome (§11.6). `source` and `source.kind` are discriminator fields, not identity strings.

**Validation and error precedence (shopping).** Each route keeps its existing order: path UUID parsing, then body parsing, then ownership and lookup. A malformed path is the route's existing not-found code (`shopping_list_not_found` or `shopping_list_item_not_found`); a malformed body is `400 invalid_request`; a completed list refuses item changes with `409 shopping_list_completed`; adding beyond the 200-item cap is `409 shopping_list_items_full`; creating beyond the 100-list cap is `409 shopping_lists_full`; reusing a key for a different payload is `409 shopping_list_key_reused`; a key whose list was deleted is `409 shopping_list_deleted`. First creation versus replay is decided by the server ledger and key fingerprint, not by the client.

Source: `shopping_api.py:281-330, 372-395, 620-775`; creation parser `281`; DTO `372-395`; item model `models.py:1343`; position allocation `shopping_lists.py:700`.

### 3.10 Outside negotiation

`GET/PATCH /profile`, measure fields, `profileRevision`, logout, Telegram link/unlink, attachment byte GET. `/auth/logout` already requires an `X-Expected-User` UUID and refuses a mismatch; the grammar is reused, not newly authenticated. `GET /auth/me` returns `user_id` and `session_expires_at` only. Those fields prove the current account, not uninterrupted session continuity: an exact match of `user_id` (or even of the expiry string) does not exclude a silent same-account session replacement. §12.5 therefore makes restoration fail closed unless continuity can be evidenced independently. No public reset write exists.

### 3.11 Covered route register (verified)

| # | Method | Path | Class |
|---|---|---|---|
| 1 | GET | `/api/conversations` | read |
| 2 | POST | `/api/conversations` | JSON write |
| 3 | PATCH | `/api/conversations/{cid}` | JSON write |
| 4 | DELETE | `/api/conversations/{cid}` | bodyless delete |
| 5 | GET | `/api/conversations/{cid}/messages` | read |
| 6 | POST | `/api/conversations/{cid}/messages` | JSON write |
| 7 | GET | `/api/conversations/{cid}/messages/{mid}/recipes/{position}` | read |
| 8 | POST | `/api/favorites` | JSON write |
| 9 | GET | `/api/favorites` | read |
| 10 | GET | `/api/favorites/{fid}` | read |
| 11 | PATCH | `/api/favorites/{fid}` | JSON write |
| 12 | DELETE | `/api/favorites/{fid}` | bodyless delete |
| 13 | POST | `/api/shopping-lists` | JSON write |
| 14 | GET | `/api/shopping-lists` | read |
| 15 | GET | `/api/shopping-lists/{lid}` | read |
| 16 | PATCH | `/api/shopping-lists/{lid}` | JSON write |
| 17 | DELETE | `/api/shopping-lists/{lid}` | bodyless delete |
| 18 | POST | `/api/shopping-lists/{lid}/items` | JSON write |
| 19 | PATCH | `/api/shopping-lists/{lid}/items/{iid}` | JSON write |
| 20 | DELETE | `/api/shopping-lists/{lid}/items/{iid}` | bodyless delete |
| 21 | GET | `/api/conversations/{cid}/turn-status` | new exact-only read |

Source: decorators at `chat_api.py:516,548,563,584,606,658,700`; `favorites_api.py:313,322,353,395,424`; `shopping_api.py:534,620,631,665,679,698,712,737,763`; routers at `app.py:240-244`. The 21-route count is verified for these covered routes; `GET /attachments/{id}` and `/static` are not covered. Added route 21 is the only scope addition and is explicitly authorized by TD-05.

---

## 4. Negotiation and confirmation

### 4.1 Tokens

`X-HH-Identity-Format: string-v1`; `X-HH-Identity-Format-Applied: string-v1`. Field names case-insensitive; token case-sensitive.

### 4.2 Legacy selection

Absent header selects legacy on covered routes except turn-status, which is exact-only. Legacy responses omit confirmation. Existing bodies, UUID paths, query grammar and JSON types retain handling.

### 4.3 Header grammar

Exactly one occurrence; trim outer SP/HTAB; full-match `[A-Za-z0-9][A-Za-z0-9._-]{0,31}`. Empty/repeated/comma-coalesced/internal-whitespace/control → `400 invalid_identity_format`; well-formed unsupported → `400 unsupported_identity_format`. Neither confirms.

### 4.4 Precedence

Origin (writes, including title policy), authentication, negotiation, `X-Expected-User`, then route availability/path/query/body, ownership and domain in existing order. Recipe Read: path before `measures`, then source glass, then authoritative read/composition. Missing/invalid expected user → `400 invalid_request`; different owner → `409 session_mismatch`.

### 4.5 Confirmation

Echo after exact selection on every application response, including errors/204. No echo on pre-selection Origin/auth errors, negotiation refusals, unrelated routes or router-level errors. Unconfirmed 401 → `/auth/me`. Unconfirmed write = ambiguous.

### 4.6 Content/cache

Preserve JSON/media/body/Accept behavior; `measures=1` separate; private `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, correlation/retry headers; merge `Vary: X-HH-Identity-Format` on covered responses including legacy/errors without replacing existing members; no user-JSON cache/ETag; same-origin fetch/redirect refusal.

### 4.7 Capability

After `/auth/me`, confirmed `GET /api/conversations` (optional `limit=1`). Token promises the complete covered contract in that binary. No handshake endpoint.

### 4.8 No downgrade

Exact never becomes legacy; legacy confirmation is never inferred; exact writes are never retried in legacy form.

---

## 5. Error precedence and serialization

### 5.1 Order

Origin → authentication → negotiation → expected user → route availability/path/query/body → strict body/guard → ownership → domain → mutation/serialization.

### 5.2 Codes

| Code | HTTP | Meaning |
|---|---|---|
| `invalid_identity_format` | 400 | Malformed header, or absent header on exact-only turn-status |
| `unsupported_identity_format` | 400 | Well-formed unsupported token |
| `identity_guard_required` | 400 | Exact header without body/path guard |
| `invalid_request` | 400 | Missing/malformed expected user or route body failure |
| `session_mismatch` | 409 | Valid expected user differs from authenticated account |
| `turn_not_found` | 404 | Turn evidence unavailable — no retained turn, or a `completed` status without a valid retained answer — not proof of non-acceptance; the durable status is preserved |

Existing route codes retain status/precedence.

### 5.3 Body

`detail`, `message`, `retryable`, `correlation_id`; the existing **conditional** `retry_after_seconds` (and its `Retry-After` header) for the catalogue's retry codes; optional `user_message_id` (M) after acceptance; and `reset_boundary` (B) only on the consent-challenge codes. No raw value/account/credential/token/SQL/traceback. `recipe_boundary_unrepresentable` carries no boundary. Fixed Russian: the existing formal wire catalogue copy and legacy contract are unchanged, and the informal singular (`ты`, no `ё`) applies to Reader product rendering (PD-04). The error envelope is the existing `error_body` construction; exact mode changes only the numeric identity fields, never the catalogue, status or retry semantics.

### 5.4 Mutation rejection

No domain mutation, durable row, key consumption, provider call or degraded success.

### 5.5 Outcome taxonomy

Prevented; definitive rejection; valid acceptance; unknown outcome. A later refusal does not establish an earlier attempt. A missing turn-status is not non-acceptance.

---

## 6. Grammar, ranges and representations

### 6.1 Forms

```
positive         := [1-9][0-9]*
zero-or-positive := "0" | positive
```

Full match; decoded ASCII; max length; field ceiling. Reject leading zeros, signs, whitespace/newline, exponent, fraction, Unicode digits, empty, booleans, JSON numbers at string fields. One canonical spelling.

### 6.2 URL vs JSON

- Exact URL identity and recipe-position segments use decoded canonical text.
- Recipe position in a URL is a single digit `0–4`; leading zeros are rejected in exact mode. Legacy path parsing keeps its existing leading-zero acceptance.
- Recipe position in JSON is the integer `0–4`, never a string.
- Query `before` exact is M canonical; legacy `[0-9]{1,18}`/`2^62` unchanged.
- `limit` keeps 1–100.

### 6.3 Lengths/maxima

M 19/`9223372036854775807`; F 19/`4611686018427387904`; R 18/`999999999999999999`; S 16/`9007199254740991`; B 16/`9007199254740991`.

### 6.4 Numeric fields

P JSON integer 0–4; Favorite index 0–4 or `-1`; ingredient position 0–99; Shopping item position nonnegative existing domain; V domains per §2.2/OD-04; baseline `b` string 0–M. No string version, no default, no null sentinel.

### 6.5 Boundary fixtures

`9007199254740990`, `9007199254740991`, `9007199254740992`, `9007199254740993`, `999999999999999998`, `999999999999999999`, `1000000000000000000`; `4611686018427387903/04/05`; `9223372036854775806/07/08`; `0`, `1`, `-1`, `""`, `"00"`, `"01"`, `"+1"`, `" 1"`, `"1\n"`, `"1e0"`, `"1.0"`, `"١"`, raw `1`, `1.0`, `1e0`, `null`, `false`; Favorite versions `0/1/2147483645/2147483646/2147483647/2147483648` and a string version; Shopping positions `-1/0/99/100` and source-shorter-than-index; reset width zero/safe max/adjacent.

**Expected outcomes for numeric boundaries.**

| Field | Literal | Outcome |
|---|---|---|
| Recipe P | `0`, `4` | valid JSON integer |
| Recipe P | `5`, `-1`, `"0"` | invalid |
| Favorite edit version | `2147483646` | valid |
| Favorite edit version | `2147483647`, `2147483648` | invalid edit input; `2147483647` is valid returned/snapshot |
| Favorite version string | `"3"` | invalid |
| Shopping exact `expected_version` | `1`, `2147483647` | valid |
| Shopping exact `expected_version` | `0`, `2147483648` | invalid exact mode |
| Shopping legacy `expected_version` | `1..2^62` | existing parser/conflict behavior; no exact-mode fallback |
| Shopping draft ingredient position | `0`, `99` | valid subject to source cardinality |
| Shopping draft ingredient position | `-1`, `100` | invalid |
| Shopping item position | `0`, PostgreSQL max `2147483647` | valid existing domain |
| Shopping item position | `-1`, `2147483648` | invalid |
| Local pending baseline `b` | `"0"`, `"9223372036854775807"` | valid |
| Local pending baseline `b` | `"9223372036854775808"`, `"01"` | invalid |

### 6.6 Forbidden client representations

`Number`, `parseInt`, unary `+`, numeric comparisons/arithmetic, raw-JSON regex rewrite, global revivers, numeric fallback. Temporary `BigInt` only for the exact successor in §10.5 or the exact predecessor/inclusive comparison in §9.3, immediately converted back to a validated string. Cursor/key equality never needs `BigInt`.

---

## 7. Mutation guards

### 7.1 JSON POST/PATCH

Root `"identity_format":"string-v1"` plus matching header; duplicate-key rejection at any depth; validate/remove before field-aware parser; guarded body without header reaches legacy and is refused; exact header without guard → `400 identity_guard_required`; guard never persisted/forwarded/echoed.

### 7.2 Bodyless DELETE

`s1~<uuid>` on the outer resource UUID: conversation/Favorite/Shopping list; item UUID unchanged. Strip after protocol confirmation, then existing UUID validation. No exact header → legacy UUID parser rejects. Exact header with ordinary UUID fails guard. Raw decoded segment; no intermediary prefix stripping.

### 7.3 Expected user

Current `/auth/me` UUID on every covered exact request; consistency guard only; not authentication.

### 7.4 Dual-guard rationale

Capability read alone cannot prevent a later backend change. Body member defeats strict legacy JSON; path form defeats legacy UUID delete. Alternate media types do not solve deletes; reserved namespaces enlarge scope; routing pinning needs separate proof. Static parser analysis is not runtime proof.

### 7.5 Runtime verification

Actual legacy/rollback artifact; backend change between capability and each mutation class; proxy/routing preservation; no committed side effects; capability read insufficient; missing confirmation not proof. U-12 remains outstanding.

---

## 8. Server and client responsibilities

### 8.1 Server

Explicit covered-route declaration; authenticated negotiation; existing `ChatRoute` for correlation/private headers/errors; explicit DTO adapters; field-aware conversion only; integer measure composers; guards before mutation; no side effects; read-only turn-status projection (conditional helper per §10.9); legacy behavior when absent.

### 8.2 Client

Capability after `/auth/me`; exact only on covered routes; confirm header before body; validate types/ranges/nullability/route-resource consistency; no raw-JSON identity extraction; missing/numeric required exact field invalidates state update; exact strings in state/storage/keys; no numeric coercion; account/session epoch, operation identity, conversation and request generation captured before dispatch; superseded results ignored.

**Three kinds of fact are kept separate.** (1) *Local record facts*: the owner, conversation, original key, original protocol and intent, and the normalized question captured by this page before dispatch. (2) *Request correlation*: the headers and key this page itself sends. (3) *Server-confirmed facts*: only what a confirmed response says — for turn-status, the authenticated owner's conversation, the retained `user_message.text`, the durable status, and the assistant message ID when completed. The turn-status DTO does **not** echo the idempotency key, protocol or intent, so the client must never represent those as server-confirmed. A status result is associated with a recovery record only when all local facts and the server-confirmed text agree (§10.10).

### 8.3 State identity

Recipe tuple `(conversation UUID, message ID, position)`. Text Favorite marks source message + kind; structured adds position. Exact message/DOM keys with owner/conversation scope. Favorites/Shopping tuples captured before dispatch; replay matches captured source/version even if later edited/deleted.

### 8.4 Failure handling (corrected)

- Invalid negotiation or incompatible top-level identity/response: discard the payload.
- Valid canonical identity/content with invalid or stale annotations: **retain canonical content, discard only the annotation block**. An invalid annotation block never invalidates independently verified canonical content.
- Never accept annotations whose identity or freshness cannot be established.
- Write failure/ambiguity: error or marker; no silent legacy retry.
- Ambiguous **ordinary** turn recovery: reconcile read-only through turn-status/history; never dispatch a mutating POST under the previous key (§10.10–§10.11). A completed or deterministic terminal result needs no provider execution.
- Ambiguous **bound** recovery: only the existing marked-key recovery path may be attempted, with the original key and normalized text and with recipe/consent omitted; a missing stored turn is refused, never converted into a fresh bound or ordinary submission (§10.11).
- Account mismatch or unproven session continuity: stop dependent work; no disclosure; fail closed (§12.5).
- Adapter failure: existing sanitized service/internal error; no legacy fallback.
- A write committed before serialization failed remains ambiguous; a later read of resource state can confirm state but not, by itself, attribute an attempt.

---

## 9. Ordering, equality, pagination and keying

### 9.1 Server order

Server order authoritative. History query newest-first, page oldest-first; exact mode does not change it.

### 9.2 Equality and comparison

Exact string equality after validation; no aliases; numeric/string not interchangeable; distinct high IDs remain distinct. Ordering compares canonical decimals **first by decimal length, then by ASCII lexical order**; no `Number` coercion, no subtraction-based sort, no float comparison, no locale collation. The existing merge that keys by `id` and sorts with `a.id - b.id` is replaced in exact mode, not reused.

### 9.3 History pagination and decoder validation

`before` is exclusive. `next_before` is the oldest returned ID when `has_more` is true and `null` at the end; it is always present. Exact mode requires all of:

1. IDs within a returned page are **distinct and strictly ascending** in the server's page order; duplicates, reversal and unordered pages are rejected.
2. `has_more` is a boolean; `next_before` is `null` exactly when `has_more` is false.
3. A non-null `next_before` **exactly equals** the oldest returned exact ID.
4. Every older-page message ID is **strictly below** the exclusive cursor that requested that page.
5. The emitted cursor is used directly; the client never derives a cursor by subtracting one from an ID.
6. Where an inclusive comparison or an exact predecessor is genuinely needed (the existing `last.id - 1` retry hint), it is expressed as an inclusive comparison against the same ID or an exact predecessor computed with a temporary `BigInt`, immediately converted back to a validated canonical string. No cursor/key equality needs `BigInt`.
7. A page that fails any of these checks is rejected **before** any affected state is merged, keyed or rendered; it is not partially applied.

The legacy parser's 18-digit limit and numeric coercion are not reused as an exact-mode substitute.

#### 9.3.1 Turn-response, history-page and attachment decoding

An accepted turn (201 new or 200 replay) is applied only when:

- `conversation_id` equals the conversation of the request;
- `user_message.role` is `user` and `assistant_message.role` is `assistant`;
- both IDs are exact canonical strings in M and `user_message.id < assistant_message.id` under the §9.2 comparison;
- the HTTP status, the body `replayed` flag and the `Idempotent-Replayed` header are consistent (201/new and 200/replayed are the only accepted pairings);
- recipe positions are unique integers `0–4` under their parent message;
- an attachment `url` is the same-origin `/api/attachments/{id}` form, its embedded UUID equals `attachments[].id`, and no field can substitute a different path or identity.

A malformed or inconsistent turn is rejected **before** either message, key, recipe position or attachment is merged. The decoder does not reuse the permissive legacy normalizer (numeric coercion, `id`-keyed object merge, subtraction sort) as a substitute.

**History page.** A `GET .../messages` page is applied only when every returned message satisfies the same per-message rules: `role` is exactly `user` or `assistant`; `recipes[].position` are unique JSON integers `0–4` under their parent message; every attachment `url` is the same-origin `/api/attachments/{id}` form and its embedded UUID equals `attachments[].id`. A page with a duplicate or out-of-range recipe slot, a wrong role, a nonmatching attachment identity or a cursor/ordering violation (§9.3) is rejected **before** any message, cursor, recipe or attachment is merged, keyed or rendered. The decoder does not reuse the permissive legacy `normalizeRecipes` behaviour that drops a malformed entry while retaining the rest.

### 9.4 Reader navigation

Session-local in-memory; bounded; forward truncation; revalidate; unavailable never substituted. **Duplicate suppression is consecutive only**: adding the same recipe entry as the immediately preceding entry is suppressed; a deliberate return to the same recipe after an intervening different entry creates a new valid entry. **20 entries is the Owner-accepted provisional bound (OD-06).** Final measurable behavior, split ratio, breakpoint, transition timing and scroll tolerance are WP-3 parameters.

### 9.5 Keying

Account epoch + operation identity + conversation + request generation; exact strings; pending/ambiguity owner + resource identity + local attempt ID/server key; no numeric coercion.

---

## 10. Turn recovery lookup and read-only retrieval

### 10.1 Endpoint

`GET /api/conversations/{cid}/turn-status`; exact-only, authenticated, ownership-scoped, `X-Expected-User`, one existing `Idempotency-Key`. No legacy form.

### 10.2 Read boundary and independent retention predicates

The projection selects by **all** of: the authenticated owner (through conversation ownership), the exact conversation UUID, and the exact original idempotency key. It joins the turn's **retained `user_message_id`** to a message that belongs to the same conversation and whose role is `user`. The retention deadlines are evaluated **separately and strictly**:

- `TurnRequest.expires_at > now` for the turn row;
- `Message.expires_at > now` for the joined user message; and, for a `completed` status, `Message.expires_at > now` for the associated assistant message, which must belong to the same conversation with role `assistant`. A completed turn that cannot supply that valid retained assistant identity is not returned as `200 completed`; it yields the confirmed `404 turn_not_found` of §10.6.

No unqualified `expires_at` predicate may stand for both. A retained turn whose user message has expired yields `404 turn_not_found` evidence unavailability, not a half-populated result; the same applies to a retained completed turn whose assistant message has expired or whose assistant association is missing or invalid. It is a read-only transaction with explicitly selected fields; there is **no** lock, claim, lease renewal, reclaim, admission, write, provider invocation, durable receipt or generation change. Ownership failure keeps the existing neutral `conversation_not_found` behavior; missing or expired evidence is `404 turn_not_found`; neither is proof of non-acceptance.

### 10.3 Response

```json
{
  "conversation_id": "12345678-1234-4234-8234-123456789abc",
  "status": "completed",
  "user_message": {"id": "9007199254740993", "text": "Can I substitute milk?"},
  "assistant_message_id": "9007199254740994"
}
```

`error_code` is omitted unless the durable status permits a catalogued public error. `assistant_message_id` is present and `null` unless `completed`; a `200 completed` response always carries a non-null assistant M and never `error_code`. If a completed turn cannot supply a valid retained assistant identity, the endpoint returns confirmed `404 turn_not_found` instead of `200 completed`. No answer content/key/expiry/result flag.

### 10.4 Status presence

| Status | `assistant_message_id` | `error_code` |
|---|---|---|
| pending | null | omitted |
| processing | null | omitted |
| committing | null | omitted |
| completed | M | omitted |
| failed | null | public code, where permitted |
| cancelled | null | public code, where permitted |

`completed` is never emitted with a null or withheld `assistant_message_id`. When the durable status is `completed` but the required assistant identity is unavailable, the read yields `404 turn_not_found`; the durable status is not altered.

### 10.5 Read-only completed-result retrieval (OD-03)

Read-only retrieval is the **primary** completed-result recovery path. A successful turn-status GET is not justification for a potentially mutating POST.

**Verified history contract.** The registered route is `GET /api/conversations/{cid}/messages`. It supports `limit=1`; `before` is strictly exclusive (`Message.id < before`); the query is newest-first with `limit+1`, so `limit=1` returns the nearest retained message below the cursor; ownership (`owns_conversation`) and retention (`Message.expires_at > now`) remain effective; the response carries `conversation_id`, `messages[].id`, `role`, `text`, `created_at`, `status`. The current legacy `_NUMBER` parser accepts at most 18 ASCII digits, even though a stored message ID — and therefore `next_before` — can be wider; the planned exact M parser is **not yet implemented** and WP-1 must add it without changing legacy behavior. Source: `chat_api.py:658-697`, `_query_number:250-261`, `_NUMBER:135`, `_message_json:450-471`; `conversations.py:598-660`; test `tests/test_web_chat_api.py:1004-1023`.

**Algorithm.**

1. Validate target exact message ID `m` in M.
2. If `m` is below `M` maximum, compute `successor = m + 1` using a temporary `BigInt` only, convert immediately to a canonical decimal string.
3. Request the authorized conversation history with `before=successor&limit=1`.
4. If `m` equals the M maximum (`9223372036854775807`), request `limit=1` with no cursor.
5. Accept only if `conversation_id` matches, exactly one message is returned, its `id` exactly equals `m`, and its `role` equals the expected role (assistant for a completed answer; user for the user message).
6. Apply only if the account epoch, conversation and captured recovery operation still match.
7. A missing, expired, nonmatching or wrong-role message is **unavailable evidence**, not proof of failure or non-acceptance. Never substitute another message.

**Independent retention deadlines.** Three deadlines must not be conflated:

1. **Turn request** (`TurnRequest.expires_at`) — governs the turn-status projection.
2. **User message** (`Message.expires_at`) — governs the retained question and the `user_message` join.
3. **Assistant message** (`Message.expires_at`) — its own clock; it can remain retained (and readable through history) after the turn request has expired or been purged, and it can expire while the turn row survives.

Therefore, a captured and validated **answer identity** may still be addressable by read-only history while the message itself remains retained and every applicable owner, session-continuity, conversation and captured-operation check passes. Turn expiry does **not** automatically expire the assistant message, and §10.5's read is unavailable only when the actual evidence it needs is no longer retained. An unverified, guessed or unrelated message identity is never used as a substitute.

Two concrete cases follow. (1) Completed turn with a retained turn and user message but an expired assistant message: turn-status is the confirmed `404 turn_not_found`, because the `200 completed` contract cannot supply a valid retained assistant M. (2) Expired turn request with a previously captured and validated retained answer: turn-status is `404`, while the retained answer ID remains readable through history only while that message is independently retained and all association checks pass. Neither case substitutes an unrelated message or changes the durable status.

**Conditions.** Missing completed result, wrong role, wrong conversation join, or a message identity that does not exactly match the captured target → **unavailable evidence**, not proof of failure or non-acceptance. Legacy pending records remain read-only; no POST. Reader disabled does not block this read. Ordinary and bound turns use the same read. Maximum M uses the no-cursor branch; the exact conversation, ID and role validations still apply there. Account/conversation change aborts recovery. Do not infer that a read-confirmed completed turn remains replayable indefinitely. No retrieval path invokes a provider, reclaims a lease or mutates durable state.

**Server replay contract.** The existing same-key server replay remains preserved for explicit same-key retry semantics, but it is not the client's completed-result recovery dispatch. No provider call, mutation, reclaim or lease renewal is used for retrieval.

**Required verification cases.** Turn expiry independently of user-message expiry; assistant-message expiry independently of turn expiry; missing user message; wrong user role; wrong-conversation join; missing or wrong-role assistant result; `M` maximum (no-cursor branch); and account/conversation change during retrieval. Each case asserts the exact outcome of §10.2/§10.5 and that no mutation or provider call occurs.

### 10.6 Missing, expired and purged evidence

Ownership failure → existing `conversation_not_found`. Missing, expired or wholly purged evidence → `404 turn_not_found`. A completed turn that cannot supply a valid retained assistant identity (assistant expiry, or a missing/invalid association to the same conversation with role `assistant`) is likewise `404 turn_not_found`, not a `200 completed` with a withheld ID. Neither is proof of non-acceptance. A miss cannot rule out an in-flight acceptance, an earlier expiry, or a purge. No automatic resend and no fresh key are derived from a miss. A distinct ordinary new question may use a fresh key only under the governing prerequisite of §10.11: explicit user resolution or abandonment of the earlier attempt, disclosure that its outcome remains unresolved and may have executed, and a fresh operation identity. Conversation deletion is the existing separate rejection and removes the recovery context with the conversation.

### 10.7 Retention

Turn requests and messages are retained at most 365 days under the existing retention job; history filters `Message.expires_at > now`; a turn past its own expiry is unusable even while its row is still physically present. The three deadlines of §10.5 are independent. A completed turn remains completed, but if its assistant message expires the turn-status read is unavailable (`404`) while a previously captured answer ID is readable through history only while that message is retained. Purge timing is the existing job, not a guarantee made by this contract. No recovery claim extends past the actual retained evidence.

### 10.8 Reader-disabled lifecycle

| Case | Reader OFF | Basis |
|---|---|---|
| Ordinary new submission | unaffected | ordinary chat |
| Ordinary pending v1 read-only | unaffected; no auto resend | legacy recovery |
| Ordinary pending v2 recovery | unaffected; **read-only** reconciliation only; no mutating POST | IA-F01-OD-01; §10.10 |
| Bound read-only status lookup | available; exact-only read | §10 |
| Retained completed bound retrieval | available via history read | §10.5 |
| Completed bound server replay | preserved; client does not POST for recovery | A2-1 |
| New bound admission | `409 recipe_reader_disabled`; no turn/message/key | `turns.py:965` |
| Existing bound pending | not blocked by Reader flag; subject to boundary/source/retention/lease | `turns.py:954-966,993-1027` |
| Existing bound processing/committing | existing completion/cancellation | A2-1 |
| Existing bound failed (retryable) | not blocked by Reader flag; subject to checks | source |
| Existing bound cancelled | terminal; no execution | A2-1 |
| Retry/reclaim existing bound | no Reader-flag check; pre-provider authorization applies | source |
| Deterministic terminal refusal | terminal | A2-1 |
| Reader-disabled pre-acceptance | 409; no writes | source |

**Source evidence.** `turn_runner.py:279-281` states the flag governs whether a **new** bound request may be accepted; recovery, replay and ordinary chat never consult it. `turns.py:954-966` checks the flag only in the `existing is None` new-request branch; `993-1027` is the existing-request path. Therefore an accepted but unfinished bound request is not automatically executable: it remains subject to boundary equality, source availability, retention, lease/attempt and terminal status. This is not a contradiction with A2-1 "safe recovery preserved." If the Owner intended Reader OFF to suspend unfinished bound execution, that would be a separate adjudication because it would change observed current behavior.

### 10.9 Bounded read-only persistence projection (conditional)

Existing interfaces: `turns._find` is private, selects by conversation/key without owner join or user text; `open_turn_request`/`begin_turn` are admission/claim paths; `conversations.list_messages` omits the key for completed turns and cannot query by key. A clean read-only status projection is therefore **not** available from existing public functions.

**Proposed conditional WP-1 helper (not authorized by R5).**
- File: `house_helper/persistence/turns.py`
- Function: `read_turn_status(session, *, user_id, conversation_id, idempotency_key, now)`
- Boundary: select `TurnRequest.status`, `user_message_id`, `assistant_message_id`, `error_code`; join the user message **by `user_message_id`** in the same conversation with `role = user` and read its retained `content`; filter authenticated owner through `owns_conversation`, exact conversation, exact key, **`TurnRequest.expires_at > now`**, and **`Message.expires_at > now`** for the joined user message; expose the assistant ID only when the status and the assistant message's own retention permit it; if the durable status is `completed` but no valid retained assistant identity is available, the projection yields the confirmed `404 turn_not_found` rather than a completed result with a missing or withheld ID; no lock/claim/lease/admission/mutation/provider call.
- Return a read-only dataclass. The text is the server-stored, already-normalized `clean_message_text` value; the projection never re-normalizes or echoes a client-supplied text.
- It must not alter schema, ORM models/constraints, admission, binding, consent/reset, idempotency, retention, reclaim/leases/fencing or transactional mutation.
- Actual source modification requires separate Owner authorization during implementation.

### 10.10 Recovery identity association (IA-F01)

A turn-status result is associated with a local recovery record only when **all** of the following hold:

1. **Authenticated owner** — the session's `user_id` equals the record's owner. `X-Expected-User` is a consistency check, not authentication.
2. **Session continuity** — continuity is established under §12.5. A matching account UUID alone is insufficient; if continuity cannot be evidenced, the record is not restored and never dispatched.
3. **Exact conversation** — the confirmed `conversation_id` equals the record's conversation UUID.
4. **Original operation key** — the request's `Idempotency-Key` is exactly the record's key. The turn-status DTO does not echo it, so the key is a local fact plus the request this page sends, never a server-confirmed field.
5. **Original protocol and intent** — taken from the page's own authoritative record of what it dispatched (`string-v1`, ordinary or bound). The server response does not confirm either; the client must not fabricate server confirmation.
6. **Normalized question text** — the retained `user_message.text` is **exactly equal** to the original question stored in the record, after the server's existing `clean_message_text` normalization (`strip()`, non-empty, storable, length-checked). Comparison is exact over the stored value; a difference in trimming, internal whitespace, code units or truncation refuses association. The client never re-derives the question from rendered text or from a different record.

A record failing any check is **not sendable** and not presented as a retry. Association is a read-only local judgment: it can reconcile an outcome, but it is **not** an admission fence and grants no authority to submit. A v1 record carries no protocol/intent field; it is associated only under the separate read-only rule of §11.1, which never fabricates those facts or continuity.

### 10.11 Recovery behavior (IA-F01-OD-01)

**Owner decision.** For ordinary turns, ambiguous recovery is **read-only** wherever the existing server contract cannot guarantee that a POST targets the original accepted turn. No new atomic existing-turn-only admission mechanism (flag, endpoint, table, migration or server mode) is introduced in A2-3. The existing ordinary submission and definitive pre-acceptance rejection semantics are preserved; this restriction applies only to ambiguous recovery, never to unrelated ordinary functionality.

**Governing prerequisite for a distinct ordinary new question.** After an ambiguous ordinary attempt, a distinct ordinary question may be submitted only when all three hold: (1) the user explicitly resolves or abandons the earlier attempt; (2) the client discloses that the earlier outcome remains unresolved and may have executed; and (3) the new submission uses a fresh operation identity (a new key). No ordinary recovery POST is ever sent under the old key. This prerequisite does not change ordinary definitive pre-acceptance refusal semantics, which are covered separately below.

**Ordinary turns.**

| Situation | Behavior |
|---|---|
| Lost response **before** acceptance | No retained turn is provably this attempt; read-only status/history shows no evidence. The client does not resend under the old key. The user may explicitly start a **new question with a fresh key** only under the governing prerequisite above (explicit resolution/abandonment, and disclosure that the previous outcome is unresolved and may have executed). |
| Lost response **after** acceptance | The retained turn is found read-only by turn-status; the client reconciles state and, when completed, retrieves the answer through §10.5. No mutating POST. |
| Confirmed pending / processing / committing | Read-only status; pending indication; no same-key POST and no new key. |
| Retained completed turn | Read-only answer retrieval via §10.5; the existing server same-key replay remains preserved but is **not** the client's recovery dispatch. |
| Retryable failed turn with an **ambiguous** original outcome | Read-only status/history. A deliberate new attempt is a **new operation** with a fresh key after explicit user resolution/abandonment and disclosure that the earlier attempt may have run (governing prerequisite above). |
| Deterministic terminal refusal | Terminal and read-only; never automatically executable again. |
| Missing or expired turn evidence | `404 turn_not_found` / unavailable; not non-acceptance; no automatic resend. |
| Turn purged while the conversation survives | This is the BLOCKER case: a prior successful GET is **not** evidence that the next ordinary same-key POST cannot create a new turn. No ordinary POST is dispatched; read-only reconciliation only. A distinct ordinary question requires the governing prerequisite and a fresh key. |
| Conversation deleted | Existing conversation-not-found rejection; no recovery and no re-creation. |
| Account or session change during recovery | Abort; invalidate in-flight results; purge known records per §13; no restore on a matching UUID alone. |

A **prior successful turn-status GET is never an atomic admission fence.** It proves only that the turn was retained at the time of that read. It does not prove the row will still exist when a later POST runs; if the row is purged while the conversation remains, `begin_turn` would treat the POST as a new request and could invoke the provider under the same key.

**Bound turns.** For an eligible **previously accepted** bound turn, the existing guarded recovery path is preserved exactly:

- the original `recipe-` key and the original normalized question text;
- `recipe` and `consent` **omitted** from the recovery body, so the existing immutable stored binding is authoritative;
- the exact protocol header and the JSON write guard retained;
- the existing marked-key admission rule refuses recovery when the corresponding turn is absent (`recipe_reference_required`), creating no new turn, message or provider call;
- fingerprint, ownership, retention, reset, source, lease, supersession, attempt, CAS and the final pre-provider check are unchanged; KHD-69's residual is preserved verbatim;
- no reusable consent is persisted or replayed; the Reader-disabled matrix of §10.8 is unchanged.

Supplying `recipe` or `consent` on a recovery attempt is not a recovery: it could admit a fresh bound turn after a purge when the Reader is enabled, so the recovery body omits both. A **definitively rejected pre-acceptance** bound request is distinct from an accepted operation: only that definitive pre-acceptance refusal leaves the key unconsumed, so corrected **current** consent for the same question and source may be submitted with the **same marked key** under the existing A2-1 consent rules. That same-key correction is not an ambiguous bound recovery (which omits `recipe` and `consent`) and is not a fresh distinct ordinary submission (which requires the governing prerequisite above and a new key). An **accepted terminal** bound turn keeps its key and immutable binding and remains terminal; it is never revived. There is **no silent bound-to-ordinary fallback**; an ordinary question is a new operation with a fresh key.

---

## 11. Pending, ambiguity and recovery records

**Freeze status (2026-12-03).** §11.2, §11.3 (including its common envelope, per-kind presence, serialized shapes, example and transitions), §11.4, §11.5 and §11.5.1, and §11.8 items 3 and 5 are **NOT FROZEN for implementation** pending the three IA-F03 corrections, independent re-verification and explicit Owner acceptance (Scope §9.1). The legacy v1 rule of §11.1, the governing prerequisite of §10.11, the independently verified ordinary read-only, guarded bound and Shopping ledger semantics of §§10.11, 11.6 and 11.7, and the eight-slot, privacy, no-auto-resend and immutable-payload constraints remain mandatory. No WP-1 implementation may rely on the unfrozen schema.

### 11.1 `hh.pending.v1` (existing)

Envelope `{v:1,turns:[…]}`: `u` owner, `c` conversation UUID, `k` key, `t` text, `b` nonnegative numeric baseline, `at` time. Limits 6 h/8. Safe integer `b` may become an advisory string; unsafe or ambiguous `b` is discarded and the text/baseline heuristic is disabled for that record while the exact key and text are retained for read-only lookup; a malformed record with a recoverable key may be quarantined read-only; unknown schema/protocol is never interpreted as an ordinary turn. **Legacy v1 records are read-only in the new UI**: they may be reconciled through turn-status/history, but they are never dispatched, manually resent or converted into a same-key POST. Invalid or foreign records are removed under the existing privacy lifecycle; an unknown schema is never overwritten with an empty known one.

**v1 is a separate read-only association contract.** A `v1` record carries no protocol, intent or session-continuity correlation. It may be used only for read-only lookup, and only when admissible provenance (owner, conversation and original key), evidenced session continuity (§12.5) and the server-normalized stored question text all validate against the retained turn. The client must not fabricate the missing protocol, intent or continuity fields. If that evidence cannot be established, the record is not restored and nothing is dispatched. A `v1` record is never converted into a same-key POST or into a fresh submission.

### 11.2 `hh.pending.v2`

The v2 pending store is one instance of the single authoritative persisted schema of §11.3 and defines no separate envelope. It is serialized as `{v:2, kind:"pending_turn", turns:[…]}`, where the container supplies `v` and `kind` and each `turns[]` element carries the `pending_turn` record's remaining fields with exactly the presence, shapes and transitions of §11.3; where any wording here could differ, §11.3 controls. It records **before** dispatch where storage is available, keeps the original timestamp and key across retries, boots into an uncertain state after F5, and reconciles by a confirmed read **before** any user-initiated retry. A restored **ordinary** record is read-only and never dispatches a potentially new operation under the previous key (§10.11). A restored **bound** record may use only the marked-key recovery of §10.11 and retains the exact selected `(conversation, message, position)` tuple for display/conflict detection; the server binding remains authoritative. No reusable consent is stored, and the limits are 6 h/8 in the same-tab store. The `hh.pending.v1` record of §11.1 is a different format: no v2 field, value or default is retrofitted onto it, and a v1 record is never reinterpreted as v2.

### 11.3 Full mutation recovery record (OD-01)

For mutation ambiguity, use a bounded full record: 6 h and 8 slots **in the same-tab store** (the store is per-tab `sessionStorage`; there is no global per-account counter across tabs, devices or sessions).

**Common envelope (authoritative; §11.2 references it).** Every persisted v2 recovery record is a `v:2` JSON object of this one schema; no second envelope exists:

- `v` — **required**, the integer `2`.
- `kind` — **required**: `pending_turn`, `mutation_recovery`, or `uncertainty` (the minimal indicator of §11.4). The pending store serializes as `{v:2, kind:"pending_turn", turns:[…]}` and its container supplies `v` and `kind` for each element.
- `owner` — **required**, the account UUID.
- `continuity` — **required** for every full record: the session-continuity correlation captured with the attempt. Its form is the §12.5 mechanism (`U-17`), never the account UUID alone and never a substitute for evidenced continuity; **forbidden** in the minimal indicator.
- `local_attempt_id` — **required**: a local attempt marker distinct from any server key; it provides no server deduplication.
- `captured_at` — **required**: integer epoch milliseconds, preserved across retries. The six-hour expiry is derived from it; no second timestamp is stored.
- `state` — **required**: `reserved` before dispatch and `unresolved` after an attempted dispatch (see *Transitions*). Resolution removes the record; there is no durable `resolved` state.

**Per-kind presence.** R = required, C = conditional (as stated), F = forbidden. A field absent from a kind is forbidden for it; `v` and `kind` are required in every record and are omitted from the table only for width.

| Field | Ordinary pending | Bound pending | Shopping creation | Favorite mutation | Conversation mutation | Item/list mutation | Minimal indicator |
|---|---|---|---|---|---|---|---|
| `owner` | R | R | R | R | R | R | R |
| `continuity` | R | R | R | R | R | R | F |
| `conversation` | R | R | F | F | F | F | F |
| `resource` | F | F | R (`shopping_list`; list identity unknown) | R (`favorite` + `favorite_id`) | R (`conversation` + `conversation_id` or `null`) | R (`shopping_list` or `shopping_item`) | R (same object) |
| `operation_key` | R | R | R | F | F | F | F |
| `server_key` | C | C | C | F | F | F | F |
| `protocol` | R (`string-v1`) | R (`string-v1`) | R (`string-v1`) | R (`string-v1`) | R (`string-v1`) | R (`string-v1`) | F |
| `intent` | R (`ordinary`) | R (`bound`) | F | F | F | F | F |
| `operation` | F | F | F | R | R | R | C (only when the full record carried it) |
| `text` | R | R | F | F | F | F | F |
| `baseline` | R (exact `0..M`) | R (exact `0..M`) | F | F | F | F | F |
| `selection` | F | R (`{message_id, position}`) | F | F | F | F | F |
| `source_identity` | F | F | R | R | F | F | F |
| `item_states` | F | F | R (may be empty) | F | F | F | F |
| `local_attempt_id` | R | R | R | R | R | R | R |
| `captured_at` | R | R | R | R | R | R | R |
| `state` | R | R | R | R | R | R | R (`unresolved`) |

`server_key` is **conditional**: present only after an `Idempotency-Key` header was actually sent for the attempt, and omitted (never `null`) otherwise. `operation_key` is the captured or reserved key this client will use; it is a local fact and does not prove the header left the client. An unkeyed operation (every Favorite, conversation and shopping item/list mutation) carries neither field, and no server key is invented for it. A Shopping creation record has no `operation` field: `resource.type` with `source_identity.kind` identifies the blocked creation, and its minimal indicator keeps `resource` (identity still unknown) and carries no `operation`.

**Closed per-record-type field allowlist.** A record may retain only the minimum private fields required for its approved recovery purpose:

| Record type | Permitted private fields |
|---|---|
| ordinary pending turn | owner and session-continuity correlation, conversation, original key, normalized question text, original protocol/intent, exact baseline, local attempt marker, captured time, state |
| bound pending turn | the same, plus the exact selected `(conversation, message, position)` tuple for display/conflict; **no consent** |
| Shopping creation | owner and session-continuity correlation, original key (and `server_key` only if one was actually sent), original protocol, exact source identity (**message tuple** or **Favorite UUID + snapshot version**), immutable original `item_states`, local attempt marker, captured time, state |
| Favorite mutation | owner and session-continuity correlation, original protocol, captured Favorite UUID, exact source identity, operation, local attempt ID, captured time, state |
| conversation mutation | owner and session-continuity correlation, original protocol, conversation UUID (or `null` for creation), operation, local attempt ID, captured time, state |
| shopping item/list mutation | owner and session-continuity correlation, original protocol, exact resource identity (list UUID and/or item UUID), operation, local attempt ID, captured time, state |

A record must **not** retain recipe content, measure annotations, reusable consent, tokens, credentials, request bodies beyond the immutable semantic fields above, or any unrelated conversation content. The blanket "no content" rule of earlier drafts is withdrawn; it contradicted the minimum private fields that pending and Shopping records require.

**Serialized field shapes.** The storage mapping for the per-kind fields is:

- `resource` — `{"type":"conversation","conversation_id":"<U>"|null}`, `{"type":"favorite","favorite_id":"<U>"}`, `{"type":"shopping_list","list_id":"<U>"|null}`, or `{"type":"shopping_item","list_id":"<U>","item_id":"<U>"|null}`. A `null` identity is the not-yet-created case; creation is never a separate type.
- `source_identity` — Shopping creation: `{"kind":"message","conversation_id":"<U>","message_id":"<F>","recipe_index":<P>}` or `{"kind":"favorite","favorite_id":"<U>","version":<V>}`, where `version` is the request's original snapshot `expected_version`. Favorite mutation: `{"kind":"text"}` or `{"kind":"structured","message_id":"<M>","recipe_index":<P>}`, the captured, immutable source identity, never re-resolved.
- `operation_key` / `server_key` — the exact key strings, never numeric.
- `selection` — `{"message_id":"<S>","position":<P>}`, qualified by the record's `conversation`.
- `baseline` — the exact canonical decimal string in `0..M`.
- `item_states` — the original array of `{"position":<P>,"state":"<enum>"}` in the request's semantic form; a request that named none is stored as the empty array.

The `item_states` array is the immutable original semantic payload: it is reused unchanged for a deliberate same-key recovery and is never re-read from the draft.

```json
{
  "v": 2,
  "kind": "mutation_recovery",
  "owner": "6f0c2f0e-2b7a-4c1e-9a1d-3f5b7c9d1e2f",
  "continuity": "<opaque session correlation>",
  "resource": {
    "type": "shopping_item",
    "list_id": "0b6a1f7e-3c2d-4e5f-8a9b-0c1d2e3f4a5b",
    "item_id": "7a1c2e3f-4b5d-6e7f-8a9b-0c1d2e3f4a5b"
  },
  "operation": "shopping_item_delete",
  "local_attempt_id": "local-2f8c9a1e-4b7d-4c2a-9e1f-8a3b5c7d9e1f",
  "protocol": "string-v1",
  "captured_at": 1764756000000,
  "state": "unresolved"
}
```

- `local_attempt_id` is a local identifier only; it is **not** a server idempotency key and provides no server deduplication.
- `operation_key` and `server_key` are distinct facts: `operation_key` is the captured or reserved key the client will use; `server_key` is recorded only after an `Idempotency-Key` header was actually sent. An unsent key is never reported as sent, and an unkeyed operation has neither field.
- The record may carry only the allowlisted immutable semantic fields above; no reusable consent.
- Resource-specific types: conversation, favorite, shopping list and shopping item; creation is the `null`-identity case, never a separate type. Do not require a conversation UUID for an unrelated resource operation.
- Record before dispatch where storage is available (state `reserved`), then mark `unresolved` when the attempt is dispatched. Validate schema, kind, owner, resource type/identity, local attempt ID, state and timestamps; reject unknown schema; never overwrite an unknown schema with an empty known one.
- Conflict scope is **resource-specific**, not merely equality of an identifier (§11.5.1). Where the identity is not yet known (creation), scope is the owner plus the operation type/parent context; only that operation type is blocked, and unrelated capabilities remain available.

**Transitions.** The record lifecycle is:

1. **Reservation (pre-dispatch).** Where storage is available, a slot is reserved and the full record written with `state:"reserved"` **before** dispatch. This is a local write; it is not atomic with the network dispatch and is not evidence that the request left the client. No `server_key` exists yet.
2. **Dispatch.** When the attempt is dispatched, the record is marked `state:"unresolved"` in a separate local write. If that write fails or the tab is lost before it, the record remains `reserved`; on restoration a `reserved` record is treated exactly as unresolved and is never read as proof that the request was or was not sent.
3. **Attempted dispatch with a key.** For a keyed operation, `server_key` is added only after the `Idempotency-Key` header was actually sent; a replay or recovery resends the same `operation_key`, and the server ledger decides first creation, replay or mismatch (§11.6).
4. **Six hours.** While `unresolved`, the full record lives at most six hours; at expiry it converts in place to the minimal indicator of §11.4 with the private payload removed and keeps its slot. Expiry is not resolution.
5. **Resolution.** Confirmed reconciliation or explicit user resolution removes the record. There is no durable resolved receipt and no claim that a local write and the network outcome were decided together.

**Ambiguous creation examples (DTO fragments).**

```json
{"resource":{"type":"conversation","conversation_id":null},
 "operation":"conversation_create","local_attempt_id":"local-..."}
```

```json
{"resource":{"type":"shopping_item","list_id":"0b6a...","item_id":null},
 "operation":"shopping_item_add","local_attempt_id":"local-..."}
```

### 11.4 Minimal uncertainty indicator

After the 6-hour full-record payload expires while the outcome is unknown, convert the record **in place** to a minimal indicator; do not treat expiry as resolution:

```json
{
  "v": 2,
  "kind": "uncertainty",
  "owner": "<uuid>",
  "resource": {"type":"shopping_item","list_id":"<uuid>","item_id":"<uuid>"},
  "operation": "shopping_item_delete",
  "local_attempt_id": "local-...",
  "captured_at": 1764756000000,
  "state": "unresolved"
}
```

- No private payload/text/consent is retained merely to preserve uncertainty.
- The indicator occupies a slot until confirmed reconciliation or explicit user resolution.
- Do not silently evict an unresolved indicator when the limit is reached.
- Do not claim indefinite persistence or recovery across closed tabs, devices or sessions.

### 11.5 Capacity, admission and resolution

- **8 slots in the same-tab store**; full records and minimal indicators both occupy a slot. Capacity is not a global per-account, cross-tab, cross-device or cross-session counter.
- A slot is **reserved before dispatch** where storage is available; a record that cannot be written because no slot is free prevents the slot-requiring mutation with an explicit unresolved state. It is not silently admitted or overwritten.
- If all 8 slots are unresolved, read-only reconciliation and explicit resolution remain available; a ninth slot-requiring mutation is blocked while reads, ordinary chat and unrelated resources proceed.
- **Six-hour transition:** while the outcome is unresolved, the full record lives at most 6 hours. At expiry it converts **in place** to the minimal uncertainty indicator, the private recovery payload is removed, and the slot remains occupied. Expiry is not resolution and is not reported as failure.
- No silent eviction or overwrite of an unresolved indicator, including when the limit is reached; capacity rejection is explicit.
- Explicit resolution removes the marker; a new attempt requires a new local attempt ID and is not presented as a retry.
- Confirmed reconciliation closes the marker. Confirmation of resource state alone is not operation attribution; absence of a resource can establish current state without attributing the original attempt.
- Account/logout cleanup clears known formats and invalidates in-flight state; no restore merely because the same account UUID later authenticates.
- Storage unavailable → runtime-only; disclose the loss of F5 continuity; no cross-tab/device/session promise and no invented cross-tab coordination.

#### 11.5.1 Resource-specific conflict overlap

Blocking is by **affected resource and operation relationship**, not by a bare identifier comparison:

| Unresolved operation | Also blocked while unresolved | Not blocked |
|---|---|---|
| Shopping item operation | deletion of the parent list; a conflicting operation on that same item | unrelated lists/items, reads, ordinary chat |
| Shopping list operation | operations on the list's affected child items | unrelated lists |
| Ambiguous creation | a repeat of the same creation type under the owner/parent context; the corresponding resource's dependent creation where it would duplicate | unrelated operation types and capabilities |
| Favorite mutation | a competing mutation of the captured Favorite UUID | other Favorites, the source recipe read |
| Conversation mutation | dependent operations on that conversation that require the unresolved outcome | other conversations |

An unresolved parent deletion and an item operation on the same list conflict even though their identifiers differ; an unresolved item operation does not block the list's read or an unrelated item. Independent resources and unrelated capabilities are never blocked without this relationship.

### 11.6 Shopping same-tab creation (mandatory)

When `sessionStorage` is available, a bounded same-tab record for Shopping creation is **mandatory**, not optional. It preserves the original `Idempotency-Key`, the exact source identity (message tuple, or Favorite UUID plus its **original snapshot version**), the immutable original `item_states`, and the original semantic payload. The record is retained 6 h; the server ledger is account-lifetime with a deletion tombstone.

A deliberate same-key recovery is permitted under the existing ledger and must distinguish:

- **first creation** under a key the ledger has never consumed;
- **replay** of the original creation (same key and same semantic payload);
- **payload mismatch** (`shopping_list_key_reused`);
- **deleted-list tombstone** (`shopping_list_deleted`);
- **expired local evidence** — no safe replay claim;
- **unknown outcome** — keep the original key and payload, block conflicting creation, reconcile.

A ledger **miss can lead to first creation**; the operation is therefore not described as necessarily read-only. No F5, conflict, mismatch or expiry may cause an automatic resend or a fresh key. State confirmation and operation attribution remain distinct.

### 11.7 Expiry and retry eligibility

| Operation | Server retention | Local record | Safe replay claim |
|---|---|---|---|
| Ordinary chat turn (ambiguous) | turn/message ≤ 365 days | ≤ 6 h | **read-only reconciliation only**; no same-key POST; a distinct new question uses a fresh operation identity only after explicit resolution/abandonment and disclosure |
| Bound accepted turn (eligible) | turn/message ≤ 365 days | ≤ 6 h | existing marked-key recovery with original key + normalized text, recipe/consent omitted, only while the stored turn exists |
| Shopping creation | ledger account-lifetime, deletion tombstone | ≤ 6 h | deliberate same-key recovery only while key/payload locally retained and the ledger answers |
| Non-idempotent mutation | no durable operation receipt | 6 h full → minimal indicator | never promised as replay; marker only |

After server retention or local evidence loss, do not present same-key as safe replay. A distinct new ordinary submission with a fresh operation identity is permitted only under the complete governing prerequisite of §10.11: the user explicitly resolves or abandons the earlier attempt, the client discloses that the prior attempt remains unresolved and may have executed, and the new submission uses a fresh key. That is a new operation, not a recovery retry; it does not change definitive pre-acceptance refusal semantics, and the safe bound marked-key recovery and Shopping ledger semantics above are unchanged. Expiry is not failure. A prior read-confirmed turn does not extend its own retention or convert a miss into non-acceptance.

### 11.8 Acceptance cases (OD-01)

1. All 8 same-tab slots unresolved → ninth slot-requiring mutation blocked; reads/ordinary/unrelated allowed.
2. Ninth requires slot → explicit block; no overwrite or silent eviction.
3. Full payload reaches 6 h unknown → converted in place to minimal indicator; private payload removed; slot retained; not failure; no auto resend.
4. Unrelated operation → remains available.
5. User resolves → marker removed; new attempt new local ID.
6. Storage unavailable → runtime-only; disclose the F5 loss.
7. F5 with marker → restore/reconcile read-only; no auto dispatch.
8. Account change → clear; no same-UUID restore.
9. **Ordinary recovery:** retained turn confirmed by GET; row purged before any attempted recovery → client does **not** dispatch a same-key POST; no new turn, message or provider call.
10. **Wrong association:** wrong normalized text, owner, conversation, protocol or intent → record is not sendable.
11. **Bound recovery:** eligible existing marked-key turn recovers with recipe/consent omitted; absent row → `recipe_reference_required`, no new turn/provider; no bound-to-ordinary fallback.
12. **Shopping recovery:** ledger first creation, replay, mismatch, tombstone, expired local evidence and unknown outcome are distinguished; no fresh key from F5/conflict/mismatch/expiry.
13. **Session continuity:** no restoration on UUID-only evidence; Level 2 cleanup verified before incompatible use; unavailable cleanup is not qualified.
14. **Expired but physically present turn:** turn-status/retrieval treats it as unavailable under its own expiry; no same-key POST is dispatched; no provider call.
15. **Conversation survives or is deleted:** a surviving conversation with a purged turn yields read-only unavailability; a deleted conversation yields the existing not-found rejection; neither triggers recovery dispatch.

---

## 12. Mixed-version, rollback and Reader-disabled compatibility

### 12.1 Backend/browser combinations

Old/old: existing, aliasing risk. Old/new incl. open tab: legacy shapes; no exactness; retained/new assets verified separately. New/new: capability/validation/guards/recovery. New/old at capability: no confirmation/no exact mutation. Backend change after capability: guard fails before mutation; no fallback/auto replay. Commit then lost/downgraded/malformed response: unknown; preserve/block/reconcile — an ordinary turn is reconciled read-only (no same-key POST), a bound turn only through the marked-key recovery of §10.11. Rollback while exact UI open: exact-capable Option A permits reads/safe recovery; non-exact artifact blocks guarded writes/suspends exact functions. Inconsistent backends: do not merge/clear; capability unavailable for new exact writes until fresh confirmed read; a new read says nothing about a preceding write.

### 12.2 Legacy mutation behavior

Ordinary chat/turn recovery: header alone distinguishes neither; guard fails strict body before submit. Fresh bound/consent: strings fail legacy int; numeric rewrite may be different operation; same guard. Conversation create/title: extra root key rejected; unknown creation relists/ambiguity. Favorite save/edit: string id rejected; numeric may save/edit; guard rejects; reconcile exact source/version; never overwrite newer. Shopping creation: message strings fail; Favorite source legacy-valid; guard rejects; keep key/payload/ledger. Shopping edits/items: guard rejects; reconcile resource state; no append retry. Deletes: guarded outer UUID fails path; confirmed read may establish absence, not attribution. Profile/logout/Telegram outside.

### 12.3 Paired assets (OD-05)

Paired HTML shell/controller/JavaScript generation compatibility is a **mandatory WP-2 acceptance requirement**. A mismatched bootstrap fails before exact-dependent mutation dispatch. Mechanism (generation id/versioned refs) is WP-2. ETags/`no-cache` revalidate on later load but cannot change a running tab. WP-3 preserves/regression-tests. Stale legacy tab high-ID behavior is a separate release adjudication.

### 12.4 Tiered rollback

**Session continuity is a precondition, not an inference from the account UUID.** A matching `user_id` (and even an identical `session_expires_at` string) is **necessary but not sufficient**: the existing `/auth/me` exposes only those two values, so neither proves that a silent same-account session replacement did not occur. Continuity must be evidenced by a server-confirmed session identity or equivalent evidence available under the existing auth contract; **no auth/session API expansion is authorized here**. Where continuity cannot be established, restoration **fails closed**: prior private state is not restored, and in-flight results for the prior session are invalidated.

**Level 1 continuity.** An exact-capable artifact permits compatible recovery only after authorization **and** session continuity; owner and pending identity remain scoped to the confirmed session.

**Level 2 emergency safety.** The artifact may lack exact support. Controlled cleanup of new private namespaces is required **before the affected tab uses the incompatible legacy frontend**. It must not be assumed that legacy JavaScript clears newer namespaces; inert is not deleted; loss is accepted as the emergency trade-off, not as failure. An artifact that cannot guarantee the required cleanup is **not qualified** for that path, and no claim of remote cleanup of unavailable or non-cooperating tabs is made.

**F5 preservation and the stop condition.** The accepted same-tab F5 restoration requirement is preserved. If the existing auth contract cannot establish both privacy-safe continuity and the required same-tab restoration, WP-2 **must stop and present the precise incompatibility for Owner adjudication**; it must not silently remove F5 restoration or broaden authentication/global browser management without separate approval. Both rollback tiers require verification and Owner authorization; only a potential Level 1 candidate is identified; there is no intermediate deployment.

### 12.5 Rollback privacy lifecycle (OD-02)

| Event | Requirement |
|---|---|
| Current-generation logout | clear all known private formats; invalidate state/in-flight |
| Account switch | same; no cross-account restore |
| Same-account logout then login | do not restore previous records merely because the UUID matches |
| Silent same-account session replacement **without an observed 401** | no restoration: the old UUID match is not continuity; invalidate in-flight results and treat prior records as of an ended session |
| F5 / same-document restoration | revalidate authorization, profile and Reader capability; restore only if continuity is established; otherwise fail closed |
| Duplicate/copied tab | a copied ordinary record is **read-only** and never safely resendable; both tabs may read; only an eligible bound turn may use the marked-key recovery of §10.11, and only Shopping uses its ledger safeguards; never generate a fresh key merely because a tab was copied; no ordinary same-key POST |
| Restoration from browser history | same continuity gate; Back/Forward restoration never resends a question and never restores unproven private state |
| Mixed assets | paired bootstrap; mismatch fails before exact mutation |
| Level 1 rollback | compatible recovery after authorization and session continuity; owner/pending identity |
| Level 2 rollback | controlled cleanup of known private namespaces before incompatible interface use; loss accepted; artifact unqualified if cleanup cannot be verified |
| Return to exact-capable frontend | no auto restore without continuity; distinguish unknown outcome from missing evidence |
| Duplicate/stale tabs | no remote cleanup claim; the affected tab cleans what it can access; non-cooperating tabs cannot be remotely cleaned |
| Unavailable storage | runtime-only; disclose |

Mechanism WP-2; artifact qualification A2-4; no global browser-session management; privacy not reduced to disclosure.

### 12.6 Reader-disabled lifecycle

See §10.8. Ordinary chat is independent; ordinary **ambiguous** recovery remains read-only regardless of the Reader flag; the exact protocol is independent; new bound admission is blocked; existing bound requests are not blocked by the flag but remain subject to all existing checks; completed retrieval and read-only status are available; terminal stays terminal; there is no bound-to-ordinary fallback.

---

## 13. Privacy, account isolation and storage

Owner-scoped identities and pending/ambiguity records; account change seals or clears; `X-Expected-User` is personal data and never appears in URLs, logs or analytics; no-store responses; versioned, owner-scoped namespaces.

Private recovery records retain only the closed per-record-type allowlist of §11.3 — notably the normalized pending question, original operation identity, exact source identity, immutable Shopping creation parameters/initial states, correlation fields, protocol and timestamps. They must **not** retain unnecessary cached recipe content, measure annotations, reusable consent, tokens or credentials. This is a minimum-necessary allowlist, not the withdrawn blanket prohibition that made approved recovery impossible.

`sessionStorage` is same-tab continuity, not an account-wide store; older assets do not clean new namespaces; Level 2 requires controlled cleanup before incompatible use; residue is disclosed; no analytics export; two-account verification. Restoration is gated on the continuity evidence of §12.4–§12.5 and fails closed without it. While continuity is unproven, prior private state is withheld and invalidated; where continuity cannot be established, the affected tab clears the previous-session namespaces it can access, with no promise of remote cleanup.

---

## 14. Wire examples (fragments labeled)

### 14.1 Capability probe

```http
GET /api/conversations?limit=1
X-HH-Identity-Format: string-v1
X-Expected-User: 87654321-4321-4321-8321-cba987654321
```

```http
200 OK
X-HH-Identity-Format-Applied: string-v1
Cache-Control: no-store
Vary: X-HH-Identity-Format
```

### 14.2 History DTO fragment

```json
{
  "conversation_id": "12345678-1234-4234-8234-123456789abc",
  "messages": [{
    "id": "9007199254740992",
    "role": "assistant",
    "text": "Soup.",
    "created_at": "2026-12-03T10:00:00+00:00",
    "status": "completed",
    "recipes": [{"position": 0, "title": "Soup"}]
  }],
  "has_more": false,
  "next_before": null
}
```

### 14.3 Read-only completed-result retrieval

Given `m = 9007199254740994`, request `GET .../messages?before=9007199254740995&limit=1`; accept only a message with `id == "9007199254740994"` and `role == "assistant"`. For `m = 9223372036854775807`, request `limit=1` with no cursor. Missing/nonmatch/wrong role is unavailable evidence.

### 14.4 Recipe Read DTO fragment

```json
{
  "message_id": "999999999999999999",
  "position": 0,
  "measures": {
    "schema_version": 2,
    "recipe_identity": {
      "conversation_id": "12345678-1234-4234-8234-123456789abc",
      "message_id": "999999999999999999",
      "position": 0
    }
  },
  "measures_status": "available"
}
```

This fragment omits canonical title/servings/ingredients/steps; it is not a complete authoritative response.

### 14.5 Bound submission (DTO fragment)

```json
{"identity_format":"string-v1","text":"Can I substitute milk?",
 "recipe":{"message_id":"42","position":0},
 "consent":{"message_id":"42","position":0,"reset_boundary":"64"}}
```

This is a body-only DTO fragment with illustrative values; the actual request also requires the `Idempotency-Key` HTTP header and the exact identity header, and the key is never placed in the JSON body.

### 14.6 Consent error (DTO fragment)

```json
{"detail":"recipe_consent_stale",
 "message":"Контекст диалога изменился. Подтвердите использование рецепта заново.",
 "retryable":false,"correlation_id":"0123456789abcdef0123456789abcdef",
 "reset_boundary":"65"}
```

The JSON above reproduces the **existing formal wire catalogue copy** verbatim; it illustrates the legacy wire text, not the Reader's approved product rendering. Code, HTTP status, retry fields and the legacy contract are unchanged. The Reader-facing approved informal singular rendering of the same stale challenge is `Контекст диалога изменился. Подтверди использование рецепта заново.` (no `ё`). `recipe_consent_required` is the pre-reset challenge; its existing wire copy is `Этот рецепт был до сброса контекста. Подтвердите, что хотите использовать его в этом вопросе.` and its informal singular Reader rendering is `Этот рецепт был до сброса контекста. Подтверди, что хочешь использовать его в этом вопросе.` `recipe_boundary_unrepresentable` carries no `reset_boundary`.

### 14.7 Turn status (completed; DTO fragment)

```json
{"conversation_id":"12345678-1234-4234-8234-123456789abc",
 "status":"completed",
 "user_message":{"id":"9007199254740993","text":"Can I substitute milk?"},
 "assistant_message_id":"9007199254740994"}
```

No `error_code` field on completed; it is not emitted as null.

### 14.8 Favorite root fragment

```json
{"id":"7a1c2e3f-4b5d-6e7f-8a9b-0c1d2e3f4a5b",
 "message_id":"4611686018427387904","recipe_index":-1,"version":3}
```

Text sentinel is numeric `-1`; structured uses numeric `0–4`.

### 14.9 Shopping source request fragments

Message source (HTTP fragment):

```http
POST /api/shopping-lists
Idempotency-Key: shopping-7d1e
X-HH-Identity-Format: string-v1
X-Expected-User: 87654321-4321-4321-8321-cba987654321
Content-Type: application/json

{"identity_format":"string-v1","source":"message",
 "conversation_id":"12345678-1234-4234-8234-123456789abc",
 "message_id":"4611686018427387904","recipe_index":0,
 "item_states":[{"position":0,"state":"at_home"}]}
```

Favorite source (HTTP fragment):

```http
POST /api/shopping-lists
Idempotency-Key: shopping-9b3c
X-HH-Identity-Format: string-v1
X-Expected-User: 87654321-4321-4321-8321-cba987654321
Content-Type: application/json

{"identity_format":"string-v1","source":"favorite",
 "favorite_id":"7a1c2e3f-4b5d-6e7f-8a9b-0c1d2e3f4a5b",
 "expected_version":2147483647}
```

Exactly one source variant; the alternate-variant fields are absent; both require the key in the HTTP header. `item_states` is optional and may be `null` to mean no initial overrides. The two fragments use different illustrative keys because they are different requests; one key with two different payloads is `shopping_list_key_reused`.

### 14.10 Shopping item DELETE

```http
DELETE /api/shopping-lists/s1~12345678-1234-4234-8234-123456789abc/items/7a1c2e3f-4b5d-6e7f-8a9b-0c1d2e3f4a5b
X-HH-Identity-Format: string-v1
X-Expected-User: 87654321-4321-4321-8321-cba987654321
```

### 14.11 Rejected

Leading zero; decimal/exponent/sign/whitespace/Unicode digits/empty; raw JSON number at string field; S/B above 2^53−1; R 19 digits; F above 2^62; M above 2^63−1; `"position":"0"` (string position rejected); `"recipe_index":null` (null sentinel rejected).

---

## 15. Verification requirements

### 15.1 Evidence classes (OD-07)

1 static; 2 mocked; 3 actual HTTP/local; 4 local DB; 5 rendered browser; 6 actual legacy artifact; 7 actual rollback artifact; 8 operational proxy/routing; 9 Production release rehearsal. Lower classes do not substitute. Local development uses isolated fixtures; Production is not a prerequisite.

### 15.2 Gate allocation

- WP-1: server parser/DTO/raw HTTP/guard/DB evidence using explicit request fixtures (including M-width and M-max history behavior), actual legacy parser/artifact rejection, guarded mutation, isolated DB side effects.
- WP-2: exact client decoder (temporary `BigInt` successor), malformed-response state rejection, paired actual HTTP server/client conformance, actual frontend/backend compatibility, backend change after capability, recovery, paired assets, account/storage privacy.
- WP-3: rendered Reader, accessibility/focus/reading position, composer lifecycle, freshness/navigation/responsive.
- A2-4: selected rollback artifact qualification, actual proxy/routing, integrated/release evidence, seven gates.

### 15.3 Fixtures and wire assertions

§6.5 corpus; Favorite versions; Shopping positions; reset width; legacy alias pair raw JSON; history fixtures with a duplicate recipe slot and a mismatched attachment identity. No unsafe numeric JavaScript authoritative fixture.

Every identity-bearing DTO and public error requires **raw HTTP shape assertions** (byte-level field types, optional/null/omitted presence, numeric-vs-string), owned by WP-1 using explicit request fixtures, **and** a **paired exact client decoder check** (the decoder accepts the valid shape and rejects each malformed variant before applying state), owned by WP-2 together with paired actual HTTP server/client conformance. WP-1 acceptance does not depend on the WP-2 client implementation, and the two proofs combine into the complete conformance proof. The conditional `retry_after_seconds`/`Retry-After`, optional `user_message_id`, consent `reset_boundary`, and the absence of `reset_boundary` on `recipe_boundary_unrepresentable` are part of the shape contract.

### 15.4 Test registration and candidate evidence

Scenario files are not evidence until the existing runner executes them. The wrapper `tests/test_web_ui_logic.py` discovers names through `tests/js/run_scenarios.js`, which loads only `tests/js/logic_scenarios.js`. New scenario modules must therefore be registered through one of those existing files (identified in the Scope allowlist as **conditional** paths) or a separately authorized wrapper change; creating an unregistered scenario file does not establish execution.

Acceptance evidence must record: test runner and environment; database dialect/backend; fixture identity; counts of passed, failed, errors and skips; baseline and candidate identity; candidate fingerprints; stage-specific evidence; focused and affected suites; independent audit; remediation; independent re-audit; and final regression on the accepted candidate. A skipped requirement is never counted as PASS. Owner-controlled Git and CI remain separate.

### 15.5 No execution

No verification executed here. U-12 remains outstanding. IA-01-R3 independently verified 13 of the 14 IA/IA-R1 findings; IA-F03 remains open with the three corrections in Scope §9.1.

---

## 16. Traceability: 35 decisions, 39 findings, AC-01…AC-14

### 16.1 Original 35

PD-01…PD-12, AD-01…AD-10, D01…D05, TD-01…TD-08 are preserved in Architecture Lock v1.2 §12.1 (35-row table) and mapped to WP-1/2/3 in Scope Lock §12. None is reopened.

### 16.2 OD-01…OD-07 and IA-F01-OD-01

| ID | Contract location |
|---|---|
| OD-01 | §11.2–§11.8 (refined by IA-F03: same-tab capacity, allowlist, mandatory Shopping) |
| OD-02 | §12.4–§12.5, §13 |
| OD-03 | §10.5 |
| OD-04 | §2.2, §3.8, §3.9, §6.4 |
| OD-05 | §12.3 |
| OD-06 | §9.4 |
| OD-07 | §15.2 |
| **IA-F01-OD-01** | §10.11; §11.2, §11.7–§11.8; §12.6 — read-only ambiguous ordinary recovery; no atomic existing-turn-only mechanism |

### 16.3 IPD-F01…F08 (8)

| ID | Severity | Disposition | Section | WP | Remaining |
|---|---|---|---|---|---|
| IPD-F01 | BLOCKER | dual guard; actual artifact proof | §7, §12 | WP-1/2, A2-4 | U-12 |
| IPD-F02 | BLOCKER | preserve both ceilings; no schema | §2, §3.6, §12 | WP-1/3 | future expansion separate |
| IPD-F03 | MAJOR | exact strings/no Number | §8, §9, §14 | WP-2/3 | browser evidence |
| IPD-F04 | MAJOR | turn-status/read-only retrieval/source capture | §10, §11 | WP-1/2/3 | history cursor limits |
| IPD-F05 | MAJOR | paired assets/Option A/Level 2 | §12 | WP-1/2, A2-4 | U-12 |
| IPD-F06 | MAJOR | ambiguity markers/no auto resend | §11 | WP-2 | attribution limits |
| IPD-F07 | MINOR | M-width cursors | §3.4, §9.3 | WP-1/2 | legacy unchanged |
| IPD-F08 | NOTE | runtime evidence | §12 | A2-4 | U-12 |

Verification/remaining for the IPD findings: actual legacy artifact and no-side-effect evidence (F01/F05); boundary/DTO/HTTP fixtures (F02/F03/F07); read-only retrieval and recovery (F04); ambiguity/storage tests (F06); actual mixed-version/intermediary evidence (F08/U-12). None is closed by documentary treatment.

### 16.4 TEYA-IPD-F01…F06 (6) — original severities restored

| ID | Severity | Issue | Disposition | Section | WP |
|---|---|---|---|---|---|
| TEYA-IPD-F01 | **MAJOR** | string positions | rejected; JSON integer 0–4 | §2, §3, §6, §14 | WP-1/2 |
| TEYA-IPD-F02 | **MINOR** | null text sentinel | rejected; numeric `-1` | §3.8, §6, §14 | WP-1/2 |
| TEYA-IPD-F03 | **MAJOR** | retry limits | 365-day turn/account-lifetime ledger | §11 | WP-2 |
| TEYA-IPD-F04 | **MAJOR** | v1/v2 privacy | cleanup/residue rules | §11–§13 | WP-2, A2-4 |
| TEYA-IPD-F05 | **MAJOR** | rollback distinction | Level 1/2 | §12.4 | WP-1, A2-4 |
| TEYA-IPD-F06 | **MAJOR** | Reader-disabled matrix | §10.8 matrix; A2-1 semantics | §10.8, §12.6 | WP-1/3 |

Verification/remaining: F01/F02 DTO and HTTP fixtures; F03 clock/expiry/ledger tombstone; F04 two-account and rollback residue; F05 Level 1/2 artifact qualification; F06 Reader-flag/replay/terminal matrix. No finding is marked closed by documentary treatment.

### 16.5 TEYA-DL-F01…F11 (11)

| ID | Sev. | Original issue | Corrective requirement | Section | WP | AC/evidence | Disposition | Remaining obligation |
|---|---|---|---|---|---|---|---|---|
| TEYA-DL-F01 | MINOR | TEYA-IPD severities lost/"not supplied" | restore MAJOR/MINOR table | §16.4; B §1.5 | all | table inspection | corrected | none documentary |
| TEYA-DL-F02 | MAJOR | ambiguity expiry/capacity/resource identity | full 6h/8 + minimal indicator; resource types; local attempt ID | §11.2–§11.8 | WP-2 | WP2 ambiguity ACs; 8 cases | corrected | runtime storage tests |
| TEYA-DL-F03 | MAJOR | rollback privacy choice open | Level 2 controlled cleanup before incompatible use | §12.4–§12.5, §13 | WP-2, A2-4 | WP2 privacy ACs; artifact qualification | corrected | Level 2 artifact qualification |
| TEYA-DL-F04 | MAJOR | paired assets deferred to WP-3 | WP-2 owns initial implementation/acceptance | §12.3; Scope WP-2 | WP-2 (WP-3 regression) | mismatched bootstrap/backend-change tests | corrected | actual mixed-version evidence |
| TEYA-DL-F05 | MAJOR | same-key POST as retrieval | read-only history retrieval primary; algorithm | §10.5 | WP-1 | WP1 read-only retrieval AC | corrected | actual HTTP evidence |
| TEYA-DL-F06 | MAJOR | numeric domain inconsistencies | M/F/R/S/B; P/index/ingredient/item/baseline/version split | §2, §3, §6 | WP-1 | boundary fixture matrix | corrected | DTO/DB tests |
| TEYA-DL-F07 | MAJOR | incomplete wire registry | complete registry/route verification | §3, §14 | WP-1 | route/field/AC matrix | corrected | actual route tests |
| TEYA-DL-F08 | MAJOR | blanket pending v2 inert | full Reader-disabled matrix | §10.8, §12.6; B §8.4 | WP-1/3 | matrix ACs | corrected | runtime flag tests |
| TEYA-DL-F09 | MAJOR | workspace coverage gap | composer/consent/freshness/gates/lifecycle ACs | §8.4; Scope WP-3 | WP-3 | WP3 AC-20…AC-24 | corrected | rendered/UX evidence |
| TEYA-DL-F10 | MAJOR | gates/allowlist/evidence | OD-07 allocation; actual paths; conditional helper | §15; Scope §5–§10 | WP-1/2/3, A2-4 | gate matrix | corrected | U-12 and actual evidence |
| TEYA-DL-F11 | MAJOR | precedence/status/cross-refs | unified precedence; status labels; refs fixed | §1.5; B §1.2/§2.4; Scope §3 | all | consistency review | corrected | independent audit |

Total historical findings: **8 + 6 + 11 = 25**, identifiers and severities preserved.

### 16.6 IA-F01…IA-F12 (12) — independent audit findings

These are accepted remediation obligations. IA-01-R3 independently verified 13 of the 14 IA/IA-R1 findings; IA-F03 remains open. Author remediation is **not** independent closure, and no finding is waived.

| ID | Severity | Original issue | Corrective requirement | Affected document/section | WP | Acceptance/evidence | Disposition | Remaining obligation |
|---|---|---|---|---|---|---|---|---|
| IA-F01 | **BLOCKER** | A confirmed GET cannot fence a later ordinary same-key POST; a purged row can admit a new turn. | IA-F01-OD-01: read-only ordinary recovery; no prior-GET admission proof; bound marked-key recovery only; no new admission mechanism. | Contract §10.10–§10.11, §11.2, §11.7–§11.8, §12.6; Architecture §8.2–§8.4; Scope WP-1/2/3 | WP-1/2, WP-3 bound UX | GET-then-purge, wrong text/owner/protocol, bound absent row, no provider call | **VERIFIED (IA-01-R3)** | Runtime recovery tests; independent re-verification |
| IA-F02 | **MAJOR** | Ambiguous expiry predicate; implicit user-message join; retention deadlines conflated. | Exact owner+conversation+key join by retained `user_message_id`, role `user`; separate strict turn/user/assistant expiries; answer ID addressable only while retained. | Contract §10.2, §10.5, §10.7, §10.9; Architecture §8.2; Scope WP-1 | WP-1/2 | Independent expiry fixtures, wrong role/join/missing answer, M maximum | **VERIFIED (IA-01-R3)** | Conditional helper authorized separately; runtime evidence |
| IA-F03 | **MAJOR** | Shopping recovery optional; blanket content ban; overlap rules underspecified. | Mandatory same-tab Shopping recovery; closed field allowlist; 6 h→indicator; 8 same-tab slots; pre-dispatch reservation; resource-specific overlap; ledger first-creation/replay/mismatch/tombstone. | Contract §11.3–§11.7, §13; Architecture §8.3; Scope WP-2 | WP-2 | Capacity/expiry/allowlist/conflict/ledger fixtures | **OPEN — IA-01-R3; three corrections required (Scope §9.1)** | Independent re-verification of the three corrections and explicit Owner acceptance before WP-2 implementation; storage-lifecycle runtime tests |
| IA-F04 | **MAJOR** | UUID/expiry do not prove uninterrupted session; legacy cleanup assumed. | UUID necessary not sufficient; fail closed without continuity; cleanup/invalidations; no remote-cleanup claim; Level 2 unqualified without verified cleanup; preserve F5 and stop/escalate if incompatible. | Contract §3.10, §8.2, §12.4–§12.5, §13; Architecture §7.5, §9.4; Scope WP-2/3/A2-4 | WP-2/3; A2-4 qualification | Same-account replacement, F5, copied tab, history restoration, mixed assets, Level 1/2 | **VERIFIED (IA-01-R3)** | Continuity mechanism and artifact qualification |
| IA-F05 | **MAJOR** | Incomplete wire registry: recipe/consent shape, Shopping discriminators, Recipe Read omissions, retry fields, assistant attachments. | Complete method/direction/placement/presence registry; null rejection; tuple equality; `source`/`source.kind`; default measure omission; conditional retry fields; remove assistant attachments; raw shape + decoder checks. | Contract §3.1, §3.4–§3.9, §5.3, §15.3; Scope WP-1 | WP-1/2 | Raw-byte HTTP + paired decoder assertions | **VERIFIED (IA-01-R3)** | Actual route tests |
| IA-F06 | **MAJOR** | Exact decoder could reuse permissive legacy normalization. | Ascending distinct IDs; strictly decreasing cursors; cursor=oldest; exact comparison; turn roles/order; unique positions; safe attachment URL/UUID; reject before applying state. | Contract §9.2–§9.3, §8.4; Scope WP-1/2/3 | WP-1/2, WP-3 regression | Malformed DTO/order/attachment fixtures | **VERIFIED (IA-01-R3)** | Decoder tests; browser evidence |
| IA-F07 | **MAJOR** | Proxy qualification assigned to both WP-1 and A2-4; AC-11 over-defers. | WP-1 local decode/guard + actual legacy rejection + isolated DB; WP-2 actual mixed versions + pairing + privacy; A2-4 proxy/artifact; Production outside local prerequisites. | Contract §15.2; Architecture §11; Scope §5.3/§5.7/§5.9, §10.4 AC-11 | WP-1/2/A2-4 | Local HTTP/DB; mixed-version; proxy | **VERIFIED (IA-01-R3)** | Actual artifact/environment evidence |
| IA-F08 | **MAJOR** | Amendment rows cite broad frozen clauses; some material amendments unnamed. | Precise original section, replacement, reason, surviving guarantees for mobile presentation, v1.1 transport, A2-1 transport, A2-2 DTOs/freshness, normal capability read, decomposition, Option A prerequisites. | Architecture §2.3–§2.4; Contract §1.5 | All WPs | Clause-by-clause inspection | **VERIFIED (IA-01-R3)** | Owner pre-freeze amendment review |
| IA-F09 | **MAJOR** | Profile save outcomes, consent equality and navigation wording underspecified. | Success/rejection/ambiguous transitions; bounded resume; `recipe.message_id <= reset_boundary`; supplied consent validated post-reset; consecutive-only duplicate suppression. | Architecture §7.4, §7.7, §7.9; Scope WP-3 AC-05/21/22 | WP-3 | Consent equality, stale consent, save-outcome, navigation fixtures | **VERIFIED (IA-01-R3)** | Rendered/freshness evidence |
| IA-F10 | **MAJOR** | "Safe removal" had no observable rule. | Confirmation bound to captured UUID + exact source + owner/session/operation; no re-resolution; stale confirmation invalidation; reconcile unknown delete only against captured UUID; no new DELETE semantics. | Architecture §7.8; Contract §3.8; Scope WP-3 AC-11/25 | WP-2/3 | Adjacent position, replacement Favorite, stale confirmation, ambiguous delete | **VERIFIED (IA-01-R3)** | Rendered workflow evidence |
| IA-F11 | **MAJOR** | Missing decision crosswalk; misleading AC mappings; scenario registration not evidenced. | Decision→WP crosswalk; corrected AC-01…AC-14 mappings; 66-criteria review; runner/dialect/fixture/counts/baseline/fingerprints; registration through `run_scenarios.js`/`logic_scenarios.js`; skipped ≠ PASS. | Scope §10.4, §12; Contract §15.4; Architecture §12 | All WPs | Traceability audit + candidate evidence | **VERIFIED (IA-01-R3)** | Actual execution and independent audit |
| IA-F12 | **MINOR** | Wire examples wrong (`/history`, key in JSON, `server_key:null`, stale consent code, formal Russian, stale BigInt cross-ref). | Registered `/messages`; key in HTTP header; omit absent `server_key`; correct consent code/copy; informal singular, no `ё`; correct arithmetic reference; label fragments. | Contract §10.5, §11.3–§11.4, §14.5–§14.11, §6.6 | WP-1/2 documentation | Example inspection + fixture validity | **VERIFIED (IA-01-R3)** | None independent of the related normative findings |

**Total findings: 8 IPD + 6 TEYA-IPD + 11 TEYA-DL + 12 IA + 2 IA-R1 = 39**, identifiers and severities preserved. No finding is marked closed by documentary treatment. IA-F01's original admission BLOCKER is closed independently at the documentary level, while its residual wording and runtime obligations remain; IA-F07 is verified for its original finding; IA-F08's substantive amendment boundaries are verified, with the R4 pinpoint corrections applied. IA-01-R3 independently verified R5-C01 and R5-C03 and 13 of the 14 IA/IA-R1 findings; R5-C02 remains open as IA-F03 (**MAJOR**), with the three corrections transcribed in Scope §9.1. No finding is closed or waived by this preparation.

### 16.6.1 IA-R1-F01…F02 (2) — IA-01-R1 targeted re-audit findings

The IA-01-R1 targeted re-audit introduced two findings. They are registered separately; both were independently verified by IA-01-R3, and no finding is waived.

| ID | Severity | Original issue | Corrective requirement | Affected document/section | WP | Acceptance/evidence | Disposition | Remaining obligation |
|---|---|---|---|---|---|---|---|---|
| IA-R1-F01 | **MAJOR** | WP-1 acceptance depended on a WP-2 paired decoder while §9 made WP-1 acceptance a prerequisite to WP-2 (an acceptance cycle); client successor logic was assigned to WP-1. | WP-1 owns server parser/DTO/raw HTTP/guard/DB evidence with explicit request fixtures, including M-width and M-max history behavior. WP-2 owns the exact client decoder, temporary `BigInt` arithmetic, malformed-response state rejection and paired actual HTTP server/client conformance. WP-3 owns Reader integration and regression. No later package is required for earlier acceptance; the combined proof is preserved. | Scope §5.1, WP1-AC-12/24, WP2-AC-05/20, §9, AC-04/06; Contract §15.3; Architecture §11 | WP-1/2/3 | Server raw HTTP/DB; client decoder; paired conformance | **VERIFIED (IA-01-R3)** | Actual implementation evidence at each gate |
| IA-R1-F02 | **MINOR** | Architecture §1.5–§1.6 omitted the R3 author dispositions, Teya's separate PARTIAL evidence-gate disposition, the R3 author's execution failure for two directory-scoped filtered Greps over `docs`, and the IA-01-R1 dispositions. | Append the R3 and IA-01-R1 records, preserving the execution failure without retrospective waiver and keeping author PASS-with-limitation distinct from Teya PARTIAL. | Architecture §1.5–§1.6 | documentary | History inspection | **VERIFIED (IA-01-R3)** | None independent of the review |

### 16.7 AC-01…AC-14

Detailed mapping in Scope Lock §10.4; summary in §15. AC coverage is preserved; Owner corrections (positions, `-1`, ceilings, cursor width, rollback distinction) applied. The corrected mapping distinguishes local foundational evidence (WP-1/WP-2) from operational proxy/artifact qualification (A2-4), and maps independent canonical/annotation validity to WP-3.

---

## 17. Unresolved register (U-01…U-20)

| ID | Status | Detail |
|---|---|---|
| U-01 | EVIDENCE-SUPPORTED RESOLUTION | IPD-01, IA-01, the R3 assignment and the IA-01-R1 re-audit supplied; 39 findings registered |
| U-02 | EVIDENCE-SUPPORTED RESOLUTION | 21-route registry verified; discriminators/presence corrected |
| U-03 | EVIDENCE-SUPPORTED RESOLUTION | AC mapping in Scope §10.4; decision crosswalk in Scope §12 |
| U-04 | OWNER-ACCEPTED NORMATIVE (OD-01, refined by IA-F03) | same-tab 6h/8 + minimal indicator; store mechanism WP-2 |
| U-05 | EVIDENCE-SUPPORTED RESOLUTION | turn-status fields; independent expiry predicates; read-only history algorithm |
| U-06 | EVIDENCE-SUPPORTED RESOLUTION | error envelope verified; conditional `retry_after_seconds` restored |
| U-07 | EVIDENCE-SUPPORTED RESOLUTION | favorites_api/UUID; Favorite edit interval named directly |
| U-08 | OWNER-ACCEPTED NORMATIVE (OD-04) | version domains |
| U-09 | OWNER-ACCEPTED NORMATIVE (OD-05) + OPEN IMPLEMENTATION PARAMETER | pairing guarantee; mechanism WP-2 |
| U-10 | OWNER-ACCEPTED NORMATIVE (OD-06) + OPEN IMPLEMENTATION PARAMETER | 20 provisional; final values WP-3 |
| U-11 | OWNER-ACCEPTED NORMATIVE (OD-02) + OPEN IMPLEMENTATION PARAMETER | Level 2 controlled cleanup; mechanism WP-2 |
| U-12 | OUTSTANDING RUNTIME EVIDENCE | actual legacy/rollback artifact, local HTTP/DB, mixed versions; deployment proxy A2-4 |
| U-13 | EVIDENCE-SUPPORTED RESOLUTION | 365-day turns; account-lifetime ledger; three independent deadlines |
| U-14 | EVIDENCE-SUPPORTED RESOLUTION | read-only history retrieval algorithm; legacy parser width caveat |
| U-15 | EVIDENCE-SUPPORTED RESOLUTION | all 39 findings registered |
| U-16 | OWNER-ACCEPTED NORMATIVE (IA-F01-OD-01) | ambiguous ordinary recovery is read-only; atomic existing-turn-only recovery deferred |
| U-17 | OPEN IMPLEMENTATION PARAMETER + REQUIRED OWNER ADJUDICATION IF BLOCKED | acceptable session-continuity evidence within the existing auth contract; WP-2 stops and escalates if F5 restoration and privacy cannot both hold |
| U-18 | AUTHOR REMEDIATION PENDING INDEPENDENT VERIFICATION | IA-F01…IA-F12 remediated in R3/R4/R5; IA-01-R3 verified 13 of 14 and left IA-F03 OPEN (Scope §9.1); not closed |
| U-19 | OPEN IMPLEMENTATION PARAMETER | scenario registration path (`run_scenarios.js`/`logic_scenarios.js`) conditional allowlist |
| U-20 | RELEASE-ONLY DECISION | stale legacy-tab high-ID policy; rollback artifact qualification |

**REQUIRED OWNER ADJUDICATION(S):** stale legacy tab high-ID release risk; U-12 evidence authorization; final U-10 values; any Level 2 artifact qualification blocker; U-17 continuity incompatibility if WP-2 cannot satisfy both requirements under the existing auth contract.

### 17.1 Guarantee vs parameter vs evidence

| Topic | Normative now | Parameter | Runtime evidence | Owner choice |
|---|---|---|---|---|
| OD-05 assets | pair shell/controller; mismatch fails before exact mutation; WP-2 owns | build-id/versioned refs | actual mixed-version/backend switch | stale legacy tab high-ID policy |
| OD-06 presentation | 20 provisional; bounded/session-local/revalidated | split/breakpoint/transition/scroll | rendered/accessibility | final measurable values |
| OD-02 rollback | Level 2 controlled cleanup before incompatible use; no remote cleanup claim | cleanup timing/namespace | artifact qualification | none among inert/clean/retain — cleanup is selected |
| IA-F01 recovery | ordinary ambiguous recovery read-only; no new admission mechanism; bound marked-key recovery preserved | none | GET-then-purge, bound absent row, provider-call counts | atomic existing-turn-only recovery deferred |
| IA-F04 continuity | UUID necessary not sufficient; fail closed; Level 2 cleanup verified; F5 preserved | continuity evidence mechanism / cleanup | same-account replacement, copied tab, mixed assets | auth-expansion or incompatibility adjudication |

**Evidence limitations:** no implementation, tests, Git, DB, browser, network, mixed-version, proxy, rollback or Production operation. Static source is not runtime proof. IPD-01 limitations remain.

---

## 18. WP-1 bounded normative freeze preparation (2026-12-03)

This section records the staged-freeze preparation and the Owner's bounded acceptance. The WP-1 normative requirements are frozen; no implementation effect follows, and the WP-2 storage portion remains unfrozen.

**Owner governance decision OG-01 (gate timing only).** The Owner approves separating the WP-1 normative freeze from the outstanding WP-2 client-storage specification. OG-01 changes only the timing of the documentary gate for IA-F03. It is not final normative freeze acceptance, source-implementation authorization, a waiver of any independent finding, or release approval. IA-F03 remains **MAJOR and OPEN**; its independent closure is mandatory before WP-2 implementation. OG-01 is recorded separately, is not one of the 43 accepted substantive decisions, changes none of them, and carries no KHD number. The authoritative boundary, the three obligations and the dependency check are in Scope Lock §9.1.

**Owner acceptance (2026-12-03).** The Owner accepted the WP-1 bounded normative freeze (`OWNER ACCEPT — WP-1 BOUNDED NORMATIVE FREEZE`), recorded as **KHD-74**. The accepted scope is exactly the WP-1 normative boundary in Scope §9.1.B: WP-1 normative requirements are **FROZEN / OWNER ACCEPT**; the WP-2 storage portion is **NOT FROZEN** (IA-F03 remains MAJOR and OPEN); implementation, persistence-helper modification, migration, activation, deployment and release remain **NOT AUTHORIZED**; the A2-3 package remains **NOT IMPLEMENTED / NOT RELEASED**. No finding is waived or downgraded. The freeze attaches only to those accepted normative requirements; traceability and historical evidence records are not thereby made immutable implementation requirements. This is Owner normative acceptance only; it is not source-implementation authorization, implementation acceptance or Production release authorization.

**WP-1 accepted boundary.** The accepted clauses are listed in Scope §9.1.B. They comprise the verified wire registry (§§2–§7, including §3.5, §3.9 and the 21-route register), the server error and retention contracts (§§5, §10), guarded mutation (§7) and the exact-only read-only projection (§§10.1–§10.11, with the §10.9 helper subject to separate explicit modification authorization). Server admission, immutable binding, consent, both persisted ceilings, retention, the Shopping ledger and all legacy guarantees are preserved. No new client implementation work is assigned to WP-1.

**Excluded WP-2 storage portion (NOT FROZEN).** §11.2, §11.3, §11.4, §11.5, §11.5.1 and §11.8 items 3 and 5 are not frozen for implementation; the precise list is in Scope §9.1.C. The legacy v1 rule of §11.1, the governing prerequisite of §10.11, the independently verified ordinary read-only, guarded bound and Shopping ledger semantics, eight same-tab slots, privacy, no automatic resend and the immutable-payload constraints remain mandatory. No client storage implementation, workaround or reliance on the unresolved schema is authorized.

**Bounded dependency check.** No WP-1 clause or criterion in Scope §9.1.B reads, validates or depends on the same-tab v2 record schema. The server ledger and the conditional server-side read-only helper are independent of it. No unresolved IA-F03 requirement is needed for WP-1 implementation or acceptance; an implementation-time dependency is a stop condition, not a blanket independence claim.

---

*End of PP-01-A2-3 Exact Identity Protocol Contract v1.0 (R5) — WP-1 NORMATIVE REQUIREMENTS FROZEN / OWNER ACCEPT (2026-12-03, KHD-74) — WP-2 STORAGE PORTION (IA-F03) NOT FROZEN — IMPLEMENTATION NOT AUTHORIZED — A2-3 PACKAGE NOT IMPLEMENTED / NOT RELEASED. R5 is a bounded residual documentary correction of the IA-01-R2 independent verification; this preparation is not an implementation authorization or independent closure.*
