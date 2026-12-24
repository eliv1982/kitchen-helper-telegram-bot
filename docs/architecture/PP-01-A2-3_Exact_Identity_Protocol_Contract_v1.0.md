# House Helper — PP-01-A2-3 Exact Identity Protocol Contract v1.0

> **WP-1 NORMATIVE REQUIREMENTS: FROZEN / OWNER ACCEPT (2026-12-03, KHD-74) — WP-2 STORAGE PORTION (IA-F03): FROZEN / OWNER ACCEPTED (2026-12-24, KHD-76; IA-F03 CLOSED AT NORMATIVE/DOCUMENTARY LEVEL) — IMPLEMENTATION: NOT AUTHORIZED — A2-3 PACKAGE: NOT IMPLEMENTED / NOT RELEASED**

| Field | Value |
|---|---|
| Revision | **R5 bounded residual documentary correction** |
| Version | 1.0 (R5) |
| Date | 2026-12-03 |
| Package | PP-01-A2-3 — Adaptive Workspace UI |
| Product | House Helper / Fedya / Kitchen |
| Status | **WP-1 NORMATIVE REQUIREMENTS: FROZEN / OWNER ACCEPT (2026-12-03, KHD-74) — WP-2 STORAGE PORTION (IA-F03): FROZEN / OWNER ACCEPTED (2026-12-24, KHD-76; IA-F03 CLOSED AT NORMATIVE/DOCUMENTARY LEVEL) — IMPLEMENTATION: NOT AUTHORIZED — A2-3 PACKAGE: NOT IMPLEMENTED / NOT RELEASED** |
| Freeze status | **WP-1 Server Identity Foundation normative boundary FROZEN / OWNER ACCEPT on 2026-12-03 under KHD-74. Under the bounded KHD-74 amendment accepted by the Owner on 2026-12-24 (KHD-76; R8), the WP-2 client-storage portion (this Contract §11.2–§11.5 and §11.5.1; Architecture §8.3; Scope AC-08/10/11/12/23) is FROZEN / OWNER ACCEPTED and IA-F03 is CLOSED at the normative/documentary level. WP-2 implementation and server U-17 work are NOT AUTHORIZED; implementation, persistence-helper modification, migration, activation, deployment and release are NOT AUTHORIZED; KHD-75 is unchanged; all seven release gates remain open. See Scope §9.1, §9.2 and §18.** |
| Authority | Owner authorization `AUTHORIZE PP-01-A2-3-DL-01-R5 THREE BOUNDED DOCUMENTARY CORRECTIONS ONLY`; staged-freeze authorization `AUTHORIZE PP-01-A2-3 WP-1 BOUNDED FREEZE PREPARATION ONLY`; `AUTHORIZE PP-01-A2-3 WP-1 BOUNDED NORMATIVE FREEZE AND DOCUMENTARY CLOSURE ONLY`; Owner decision **KHD-74** (2026-12-03); original 35 decisions; R2 Owner adjudications OD-01…OD-07; Owner decision `IA-F01-OD-01` (2026-12-03); Owner governance decision OG-01 (2026-12-03); Owner acceptance of IA-F03 R8 and bounded KHD-74 amendment **KHD-76** (2026-12-24) |
| Normative basis | Frozen A2 v1.0/v1.1, A2-1/A2-2 contracts; Owner-accepted PD/AD/D/TD; IPD-01 as technical evidence; IA-01 independent findings IA-F01…IA-F12; IA-01-R1 findings IA-R1-F01/F02; IA-01-R3 final re-verification; TEYA-DL findings |
| Implementation | **A2-3 PACKAGE NOT IMPLEMENTED / NOT RELEASED. IMPLEMENTATION NOT AUTHORIZED; WP-1 implementation requires a subsequent explicit Owner authorization.** |

This R5 revision is a bounded residual documentary correction of the IA-01-R2 independent verification (R5-C01…R5-C03 and the enumerated editorial and historical items). It retains the R4 structure and rewrites no unaffected text. It preserves the original 35 decisions, the 8 IPD + 6 TEYA-IPD + 11 TEYA-DL + 12 IA + 2 IA-R1 findings (39 total). IPD-01's rejected proposals — one-character string recipe positions and a null text-Favorite sentinel — remain rejected. No independent finding is marked closed by this documentary treatment. The Owner accepted the bounded WP-1 normative freeze on 2026-12-03 (KHD-74); under the bounded KHD-74 amendment accepted by the Owner on 2026-12-24 (KHD-76), the affected WP-2 storage requirements are FROZEN / OWNER ACCEPTED and IA-F03 is CLOSED at the normative/documentary level; WP-2 implementation and server U-17 work remain NOT AUTHORIZED; KHD-75 is unchanged; all seven release gates remain open (Scope §9.1–§9.2; §18 below).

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

The independent IA-01 and IA-01-R1 findings are accepted remediation obligations. IA-01-R3 independently verified 13 of the 14 (IA-F01, IA-F02, IA-F04–F12, IA-R1-F01/F02); IA-F03 (MAJOR) was subsequently CLOSED at the normative/documentary level by the Owner's R8 acceptance on 2026-12-24 (KHD-76), with the three corrections transcribed in Scope §9.1 and the affected WP-2 storage requirements FROZEN / OWNER ACCEPTED. No finding is waived or downgraded.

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

**Zero rule (corrected).** Zero is allowed for B among string identity fields. Numeric P, ingredient positions and Shopping item positions may be zero under their own contracts. The legacy v1 pending baseline `b` is legacy numeric; the v2 `baseline` is the exact canonical decimal string in `0..M` (zero valid). No v2 field is named `b`. This is not a global "zero only for B" rule.

### 2.2 Numeric and positional domains

| Field | Domain | Representation |
|---|---|---|
| Recipe position P | `0–4` | JSON integer; URL path decoded single decimal digit `0–4` in exact mode; legacy path may accept leading zeros |
| Favorite recipe index | `0–4`, or text sentinel `-1` | JSON number; `-1` is stored/returned numeric, not null |
| Shopping draft ingredient position | `0–99`, subject to source cardinality | JSON integer |
| Shopping item position | existing nonnegative integer domain (PostgreSQL up to `2147483647`) | JSON integer; not P |
| Legacy v1 pending baseline `b` / v2 `baseline` | `0–M` | v1 `b` legacy numeric; v2 `baseline` exact canonical decimal string; never conflated |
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

`GET/PATCH /profile` (continuity register §3.12; legacy behavior unchanged), measure fields, `profileRevision`, logout, Telegram link/unlink (outside the continuity register), attachment byte GET (excluded from negotiation; §3.12), and `/auth/me`. `/auth/logout` requires `X-Expected-User`; the grammar is reused, not newly authenticated. `GET /auth/me` returns `user_id`, `session_expires_at` and, when independent continuity key material is configured for a live authenticated session, the opaque non-authenticating `session_continuity` marker of §12.4.1. `user_id` and `session_expires_at` alone prove the current account, not uninterrupted session continuity: a matching UUID or expiry does not exclude a silent same-account session replacement. Continuity is evidenced only by the marker under §12.4.1 and §12.5; restoration fails closed without it. The marker is neither an authentication credential nor a session id. No public reset write exists.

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

### 3.12 Continuity-aware closed route register (`string-v1-continuity`)

`string-v1-continuity` is a distinct negotiated continuity-aware request form preserving `string-v1` behavior unchanged. It requires applied `X-HH-Identity-Format-Applied: string-v1-continuity`, JSON root guard `{"identity_format":"string-v1-continuity"}`, bodyless-DELETE outer-resource prefix `s2~` (Shopping item UUID unchanged), and exactly one `X-HH-Session-Continuity` header matching §12.4.1 on every request.

| # | Method | Path | Class / additional guard |
|---|---|---|---|
| 1 | GET | `/api/conversations` | read |
| 2 | POST | `/api/conversations` | JSON write; root guard |
| 3 | PATCH | `/api/conversations/{cid}` | JSON write; root guard |
| 4 | DELETE | `/api/conversations/{cid}` | bodyless delete; `s2~` |
| 5 | GET | `/api/conversations/{cid}/messages` | read |
| 6 | POST | `/api/conversations/{cid}/messages` | JSON write; root guard |
| 7 | GET | `/api/conversations/{cid}/messages/{mid}/recipes/{position}` | read |
| 8 | POST | `/api/favorites` | JSON write; root guard |
| 9 | GET | `/api/favorites` | read |
| 10 | GET | `/api/favorites/{fid}` | read |
| 11 | PATCH | `/api/favorites/{fid}` | JSON write; root guard |
| 12 | DELETE | `/api/favorites/{fid}` | bodyless delete; `s2~` |
| 13 | POST | `/api/shopping-lists` | JSON write; root guard |
| 14 | GET | `/api/shopping-lists` | read |
| 15 | GET | `/api/shopping-lists/{lid}` | read |
| 16 | PATCH | `/api/shopping-lists/{lid}` | JSON write; root guard |
| 17 | DELETE | `/api/shopping-lists/{lid}` | bodyless delete; `s2~` |
| 18 | POST | `/api/shopping-lists/{lid}/items` | JSON write; root guard |
| 19 | PATCH | `/api/shopping-lists/{lid}/items/{iid}` | JSON write; root guard |
| 20 | DELETE | `/api/shopping-lists/{lid}/items/{iid}` | bodyless delete; `s2~` list UUID only; item UUID unchanged |
| 21 | GET | `/api/conversations/{cid}/turn-status` | exact-only read |
| 22 | GET | `/api/profile` | read |
| 23 | PATCH | `/api/profile` | JSON write; root guard validated/removed before `_changes` |

Closed exclusions and unchanged behavior: `GET /api/attachments/{attachment_id}` is cookie-authenticated read-only media fetched by an image element without custom headers; it has no marker, applied confirmation, recovery state or continuity evidence, is not a mutation, and is a documented mixed-version/rollback exclusion. `GET /api/telegram`, `POST /api/telegram/link`, `DELETE /api/telegram/link`, auth routes, `/healthz`, `/static` and the UI remain outside negotiation/register. `GET /auth/me` returns the marker but is not a register route.

**Ownership preservation across the register.** Every continuity-form route keeps its existing owner binding: the authenticated session cookie alone resolves the owner through `require_user`/`authn.authenticate`; `X-Expected-User` remains a consistency check only; neither the marker nor any client-supplied identifier selects, changes or authenticates the owner. Existing ownership checks, cross-account non-disclosure, two-account isolation, `GET/PATCH /api/profile` owner scope and the existing credential cookie (name, `HttpOnly`, `Secure`/`__Host-` when HTTPS, `SameSite=Lax`, path `/`, no Domain; no new cookie) are unchanged. The marker is never an owner identifier.

#### 3.12.1 Attachment media route exclusion, stale DOM invalidation and browser evidence

`GET /api/attachments/{attachment_id}` is an explicitly excluded read-only media route, not a continuity-form or `string-v1` route:

- **Exclusion and unchanged authorization.** The route remains cookie-authenticated only, exactly as today; an image element cannot attach `X-HH-Identity-Format`, `X-HH-Session-Continuity` or any custom request header. It never requires or accepts a marker, never emits `X-HH-Identity-Format-Applied`, creates no recovery record, provides no continuity evidence and performs no mutation. No query/path/header variant of the route is added. Ownership is resolved solely from the cookie session and the existing `attachments.get_for_user` owner check; another owner's, expired, unknown or malformed attachment ID returns the same existing `404 attachment_not_found` with no owner disclosure. The marker never influences ownership, and the existing credential cookie remains unchanged.
- **Stale DOM invalidation.** On any session replacement/generation change, logout, account switch, auth loss or fail-closed transition, the client removes rendered DOM containing attachments (message/thread/media nodes) as part of the generation reset before presenting new-generation content and ignores any late `load` or `error` event from a prior-generation `img` element. No prior-generation image may remain displayed or be inserted by a late callback; re-fetch occurs only under the current cookie when permitted. Attachment responses retain `Cache-Control: no-store` and `Referrer-Policy: no-referrer`; the client never reads attachment bytes as JavaScript data and makes no claim to erase the browser's HTTP cache, only stale DOM/late-callback visibility.
- **Browser evidence.** Actual browser evidence (evidence class 5) is required at WP-2 (client exclusion/reset behavior) and in A2-4 qualification (old/new/rollback artifacts and proxy/routing): network capture shows image requests carry no identity/continuity custom header and only the credential cookie; two-account/expired/unknown/malformed attachment cases return the same 404 and render no image; session replacement, logout, account switch and auth loss remove stale attachment DOM and suppress late load/error callbacks in recorded DOM/screenshots/network; `no-store`/`no-referrer` headers and unchanged cookie attributes are verified; old `string-v1`, new-continuity, legacy and rollback artifacts behave identically for this excluded route. Static or mocked evidence does not substitute for browser evidence.

#### 3.12.2 Corrected older-server refusal precedence and 15-class mixed-version matrix

Refusal precedence on the continuity-capable server is exactly §4.9 (Origin → authentication → negotiation → `X-Expected-User` → continuity availability/guard → route availability/path/query/body → strict body/path guard → ownership → domain → mutation/serialization). Older artifacts follow their own existing precedence:

- **Older `string-v1` exact server:** on the covered routes receives `X-HH-Identity-Format: string-v1-continuity`; negotiation rejects the unsupported token with `400 unsupported_identity_format` before any route processing, `X-Expected-User` check, body parsing, body/path guard evaluation, key consumption, mutation or read disclosure. It returns no `X-HH-Identity-Format-Applied: string-v1-continuity` confirmation. This is uniform for the 14 covered mutation classes (all except profile update); the new root guard value or `s2~` prefix is never reached there. **Profile-route exception:** `GET /api/profile` and `PATCH /api/profile` were outside older exact negotiation/register; see the older profile-route exception below.
- **Older legacy server:** ignores the identity and continuity headers, returns no applied `string-v1-continuity` confirmation and performs no continuity guard. JSON writes are rejected by legacy strict body validation (unknown root field/invalid body) before mutation; bodyless DELETEs with `s2~` are rejected by legacy UUID/path parsing as the route's existing not-found before mutation. Those responses are unconfirmed; per §4.5/§4.9 the client may not treat an unconfirmed response as proof of refusal, so a write remains ambiguous and is reconciled read-only, never automatically retried or downgraded.
- **Continuity-capable server:** follows §4.9; a wrong/missing root or path guard on a selected continuity-form write is `400 identity_guard_required` after route/body parsing, before mutation. `PATCH /api/profile` uses the same root guard.

| # | Closed mutation class | Method and path | Continuity-form guard | Older legacy result | Older `string-v1` exact result |
|---|---|---|---|---|---|
| 1 | conversation create | `POST /api/conversations` | root `string-v1-continuity` | strict body rejects unknown root before mutation; unconfirmed response | `400 unsupported_identity_format` at negotiation before route/body; no applied confirmation; no side effect |
| 2 | conversation title | `PATCH /api/conversations/{cid}` | root guard | strict body rejects unknown root before mutation; unconfirmed | same negotiation refusal before route/body |
| 3 | conversation delete | `DELETE /api/conversations/{cid}` | outer `s2~` | malformed legacy UUID route not-found before mutation; unconfirmed | same negotiation refusal before route/path |
| 4 | ordinary turn submission | `POST /api/conversations/{cid}/messages` | root guard | strict body rejects unknown root before mutation; unconfirmed | same negotiation refusal before route/body |
| 5 | bound turn submission | `POST /api/conversations/{cid}/messages` | root guard | strict body rejects unknown root before mutation; unconfirmed | same negotiation refusal before route/body |
| 6 | Favorite save | `POST /api/favorites` | root guard | strict body rejects unknown root before mutation; unconfirmed | same negotiation refusal before route/body |
| 7 | Favorite edit | `PATCH /api/favorites/{fid}` | root guard | strict body rejects unknown root before mutation; unconfirmed | same negotiation refusal before route/body |
| 8 | Favorite delete | `DELETE /api/favorites/{fid}` | outer `s2~` | legacy UUID route not-found before mutation; unconfirmed | same negotiation refusal before route/path |
| 9 | Shopping-list create | `POST /api/shopping-lists` | root guard | strict body rejects unknown root before mutation; unconfirmed | same negotiation refusal before route/body |
| 10 | Shopping-list status | `PATCH /api/shopping-lists/{lid}` | root guard | strict body rejects unknown root before mutation; unconfirmed | same negotiation refusal before route/body |
| 11 | Shopping-list delete | `DELETE /api/shopping-lists/{lid}` | outer `s2~` | legacy UUID route not-found before mutation; unconfirmed | same negotiation refusal before route/path |
| 12 | Shopping-item add | `POST /api/shopping-lists/{lid}/items` | root guard | strict body rejects unknown root before mutation; unconfirmed | same negotiation refusal before route/body |
| 13 | Shopping-item edit | `PATCH /api/shopping-lists/{lid}/items/{iid}` | root guard | strict body rejects unknown root before mutation; unconfirmed | same negotiation refusal before route/body |
| 14 | Shopping-item delete | `DELETE /api/shopping-lists/{lid}/items/{iid}` | `s2~` list UUID only; item UUID unchanged | legacy UUID route not-found before mutation; unconfirmed | same negotiation refusal before route/path |
| 15 | profile update | `PATCH /api/profile` | root guard | profile outside old negotiation/register: rejects unknown `identity_format` root member with `400 invalid_request` before any profile change; unconfirmed response | profile outside old negotiation/register: ignores identity/continuity headers; rejects unknown `identity_format` root member with `400 invalid_request` before any profile change; unconfirmed response |

**Older profile-route exception (both older legacy and older `string-v1` exact).** `GET /api/profile` and `PATCH /api/profile` were outside the older exact negotiation/register, so the older-server negotiation refusal does not apply to them. On both older legacy and older `string-v1`-only exact servers the identity/continuity headers are ignored for profile routes: `GET /api/profile` may return an ordinary `200` response with no `X-HH-Identity-Format-Applied: string-v1-continuity` confirmation and is therefore **unconfirmed** (the new client rejects it as unconfirmed and does not apply it as confirmed continuity state); `PATCH /api/profile` rejects the unknown `identity_format` root member with `400 invalid_request` (message `Запрос не удалось разобрать.`, `retryable:false`, no retry fields) **before any profile change**, also without applied confirmation — an unconfirmed write that remains ambiguous, not proof of refusal (§4.5/§4.9), reconciled through a confirmed authoritative profile read. This exception corrects the older-server profile result in all matrices, summaries and acceptance assertions.

**Unconfirmed writes remain ambiguous.** A response to a continuity-form write that lacks `X-HH-Identity-Format-Applied: string-v1-continuity` (for example an older legacy/exact response, a proxy-generated page or a truncated response) is unconfirmed regardless of HTTP status. It is never proof that the write was refused or not applied, even when server-side artifact evidence shows an older server would reject before side effects. The client keeps the write outcome ambiguous, applies no confirmed refusal, reserves/retains any recovery record as unresolved, never automatically resends, never derives a fresh key and never silently downgrades to `string-v1` or legacy; it reconciles only through confirmed authoritative reads and the §8.2/§11.6 recovery rules.

---

## 4. Negotiation and confirmation

### 4.1 Tokens

`X-HH-Identity-Format: string-v1` selects the preserved exact form. `X-HH-Identity-Format: string-v1-continuity` selects the distinct continuity-aware form of §3.12 and §12.4.1. `X-HH-Identity-Format-Applied` echoes exactly the selected token (`string-v1` or `string-v1-continuity`). Field names are case-insensitive; tokens case-sensitive; the applied token proves only the selected form and never continuity by itself.

### 4.2 Legacy selection

Absent header selects legacy on covered routes except turn-status, which is exact-only and requires one of the two exact tokens. Legacy responses omit confirmation. Existing bodies, UUID paths, query grammar and JSON types are unchanged; `string-v1` behavior is preserved unchanged.

### 4.3 Header grammar

Exactly one occurrence of `X-HH-Identity-Format`; trim outer SP/HTAB; full-match `[A-Za-z0-9][A-Za-z0-9._-]{0,31}`. Empty/repeated/comma-coalesced/internal-whitespace/control → `400 invalid_identity_format`; well-formed unsupported → `400 unsupported_identity_format`. Neither confirms. Older servers return `unsupported_identity_format` for `string-v1-continuity`; older legacy servers ignore the header and cannot confirm the token.

### 4.4 Precedence

For `string-v1-continuity` the agreed order is: Origin (writes, including title policy) → authentication → negotiation → `X-Expected-User` → continuity availability/guard (key configuration availability, then `X-HH-Session-Continuity` presence/grammar/mismatch) → route availability/path/query/body → strict body/path guard → ownership → domain → mutation/serialization. `string-v1` and legacy omit the continuity step and preserve their existing order; Recipe Read order is unchanged. For `string-v1-continuity` only: missing/invalid expected user → `400 invalid_request`; different owner → `409 session_mismatch`; then unavailable/invalid key configuration → `503 continuity_unavailable`; missing/malformed/repeated/coalesced/whitespace/control/non-canonical marker → `400 invalid_request`; well-formed marker unequal to the authenticated session's derived marker, unknown key id or MAC mismatch → `409 session_continuity_mismatch`. No route parsing, body handling, key consumption, mutation, provider call or disclosure occurs on any refusal. Every refusal leaves the credential cookie unchanged.

### 4.5 Confirmation

Echo the selected exact token (`string-v1` or `string-v1-continuity`) after exact selection on every application response including errors and 204. No echo on pre-selection Origin/auth errors, negotiation refusals (including an older server's `unsupported_identity_format` for `string-v1-continuity`), unrelated routes or router-level errors. Unconfirmed 401 → `/auth/me`. **An unconfirmed write remains ambiguous and is never proof of refusal:** a continuity-form write response without `X-HH-Identity-Format-Applied: string-v1-continuity` (including an older legacy/exact response, proxy page or truncated response) leaves the outcome ambiguous; the client applies no confirmed refusal, retains any reserved/unresolved record, never automatically resends, never derives a fresh key and never downgrades; it reconciles only through confirmed authoritative reads and §8.2/§11.6. A response to a continuity-form request that carries no applied header, `string-v1` or an unknown token never establishes continuity and is never treated as a confirmed exact response.

### 4.6 Content/cache

Preserve JSON/media/body/Accept behavior; `measures=1` separate; private `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, correlation/retry headers; merge `Vary: X-HH-Identity-Format` on covered responses including legacy/errors without replacing members; no user-JSON cache/ETag; same-origin fetch/redirect refusal. Marker/continuity responses are no-store; marker and headers are never cached, logged or placed in URLs; **error responses** never echo the marker or key material (the authenticated `/auth/me` 200 JSON body remains the sole marker delivery).

### 4.7 Capability

After `/auth/me` returns a valid `session_continuity` marker, a confirmed `GET /api/conversations?limit=1` with `X-HH-Identity-Format: string-v1-continuity`, valid continuity guard header and applied `X-HH-Identity-Format-Applied: string-v1-continuity` is the capability read: that token promises the complete closed register of §3.12 in that binary. No handshake endpoint. The existing `string-v1` capability read is unchanged and promises only the §3.11 contract; it never authorizes continuity storage, restoration or marker use.

### 4.8 No downgrade

The continuity form never silently becomes `string-v1` or legacy. A refusal, unsupported token, unavailable key configuration, missing/malformed marker or unconfirmed response is a failed continuity negotiation; the client does not replay the request as `string-v1` or legacy. Legacy confirmation is never inferred; `string-v1` requests are preserved exactly for callers that negotiate `string-v1`, and old clients continue to use `string-v1` unchanged.

### 4.9 Refusal precedence and exact wire refusal matrix

**Precedence (continuity-capable server).** 1. Origin check on writes (`403 forbidden_origin`, existing). 2. Authentication solely from the credential cookie (`401 not_authenticated`; marker never read). 3. Negotiation of `X-HH-Identity-Format` (`400 invalid_identity_format` for malformed/repeated/empty/exact-only absent; `400 unsupported_identity_format` for well-formed unsupported; pre-selection, no applied confirmation). 4. `X-Expected-User` (`400 invalid_request` missing/malformed; `409 session_mismatch` different owner). 5. For `string-v1-continuity` only: key configuration availability (`503 continuity_unavailable`) then `X-HH-Session-Continuity` exactly one canonical value (`400 invalid_request` for missing/malformed/repeated/coalesced/whitespace/control/non-canonical; `409 session_continuity_mismatch` for well-formed unequal marker/unknown key id/MAC mismatch). 6. Route availability/path/query/body (existing route codes, including not-found). 7. Strict body/path guard (`400 identity_guard_required`). 8. Ownership/lookup/domain (existing codes). 9. Mutation/serialization. `string-v1` omits step 5; legacy omits negotiation/expected/continuity/guard steps. No later step runs after an earlier refusal; all refusals have zero side effects and leave the credential cookie unchanged.

| Refusal condition | HTTP / `detail` | Exact wire `message` | `retryable` | Retry fields | Applied confirmation |
|---|---|---|---|---|---|
| Written Origin refusal (existing) | 403 `forbidden_origin` | existing formal catalogue copy unchanged | false | none | absent (pre-selection) |
| Authentication failure (existing) | 401 `not_authenticated` | existing formal catalogue copy unchanged | false | none | absent (pre-selection) |
| Malformed/repeated/absent exact-only identity header | 400 `invalid_identity_format` | `Формат идентификаторов указан неверно.` | false | none | absent (negotiation refusal) |
| Well-formed unsupported token, including `string-v1-continuity` on an older exact covered route | 400 `unsupported_identity_format` | `Этот формат идентификаторов не поддерживается.` | false | none | absent (negotiation refusal; older exact server) |
| Older legacy or older `string-v1` exact profile `GET /api/profile` | ordinary `200` unconfirmed | existing profile body unchanged | n/a | none | absent (`X-HH-Identity-Format-Applied: string-v1-continuity` absent; unconfirmed 200 rejected as continuity-confirmed state) |
| Older legacy or older `string-v1` exact profile `PATCH /api/profile` | 400 `invalid_request` | `Запрос не удалось разобрать.` | false | none | absent; unknown `identity_format` root member rejected before any profile change; unconfirmed write remains ambiguous not proof of refusal |
| Expected user missing/malformed on exact form | 400 `invalid_request` | `Запрос не удалось разобрать.` | false | none | selected exact token |
| Expected user different owner | 409 `session_mismatch` | `Сессия не совпадает с ожидаемым аккаунтом.` | false | none | selected exact token |
| Continuity form selected, key configuration/marker service unavailable | 503 `continuity_unavailable` | `Проверка сессии сейчас недоступна. Попробуйте еще раз чуть позже.` | true | none; no `retry_after_seconds`, no `Retry-After` | `X-HH-Identity-Format-Applied: string-v1-continuity` |
| Continuity form selected, marker missing/malformed/repeated/coalesced/whitespace/control/non-canonical | 400 `invalid_request` | `Запрос не удалось разобрать.` | false | none | `string-v1-continuity` |
| Continuity form selected, well-formed marker mismatch/unknown key id/MAC mismatch | 409 `session_continuity_mismatch` | `Сессия изменилась. Обновите страницу.` | false | none; no `retry_after_seconds`, no `Retry-After` | `string-v1-continuity` |
| Missing/wrong body/path guard on selected exact form | 400 `identity_guard_required` | `В запросе нет обязательного признака формата идентификаторов.` | false | none | selected exact token |
| Route/path/query/body/ownership/domain errors | existing route HTTP/code | existing formal catalogue copy unchanged | existing | existing | selected exact token after selection; absent pre-selection |
| Legacy or `string-v1` request (no continuity form) | unchanged existing/string-v1 catalogue | unchanged | unchanged | unchanged | `string-v1` applied on `string-v1` post-selection responses only; legacy none |

Headers on every post-selection exact error: `Content-Type: application/json`, `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Correlation-ID: hh-<16 lowercase hex>`, `Vary: X-HH-Identity-Format` and `X-HH-Identity-Format-Applied: <selected token>`. Pre-selection Origin/auth/negotiation refusals omit the applied header. The two new continuity codes emit no `retry_after_seconds`, no `Retry-After`, no `user_message_id` and no `reset_boundary`. No error response contains the marker, key material, cookie token, raw session id or supplied request value.

**Preserved catalogue, credential transport and cookie behavior.** `session_continuity_mismatch` and `continuity_unavailable` exist only for the `string-v1-continuity` path; legacy and `string-v1` status/code/message/retry/header behavior is unchanged. Credential transport remains exclusively via the existing `Cookie` request header and `Set-Cookie` response header with the existing session credential cookie's unchanged name/attributes/prefix/path/Domain; no new cookie, credential or auth route is introduced. The marker is not a credential and no marker or diagnostic surface (marker field, continuity header, error response, log, correlation id) may carry a copy of the credential cookie, session token, its digest or raw session id. The five-code UI exemption is preserved unchanged.

---

## 5. Error precedence and serialization

### 5.1 Order

Origin → authentication → negotiation → `X-Expected-User` → session continuity availability/guard (only `string-v1-continuity`) → route availability/path/query/body → strict body/path guard → ownership → domain → mutation/serialization. The existing `string-v1` and legacy orders omit the continuity step and are unchanged. §4.9 is the exact refusal precedence and wire matrix.

### 5.2 Codes

| Code | HTTP | Exact wire `message` | `retryable` | Retry fields |
|---|---|---|---|---|
| `invalid_identity_format` | 400 | `Формат идентификаторов указан неверно.` | false | none |
| `unsupported_identity_format` | 400 | `Этот формат идентификаторов не поддерживается.` | false | none |
| `identity_guard_required` | 400 | `В запросе нет обязательного признака формата идентификаторов.` | false | none |
| `invalid_request` | 400 | `Запрос не удалось разобрать.` | false | none |
| `session_mismatch` | 409 | `Сессия не совпадает с ожидаемым аккаунтом.` | false | none |
| `session_continuity_mismatch` | 409 | `Сессия изменилась. Обновите страницу.` | false | none; no `retry_after_seconds`, no `Retry-After` |
| `continuity_unavailable` | 503 | `Проверка сессии сейчас недоступна. Попробуйте еще раз чуть позже.` | true | none; no `retry_after_seconds`, no `Retry-After` |
| `turn_not_found` | 404 | `Сведения об этом запросе недоступны: возможно, он уже удален.` | false | none |

Existing route codes retain status/precedence and the existing exact catalogue messages, retryability and retry fields. `invalid_request`, `session_mismatch`, `identity_guard_required`, `invalid_identity_format`, `unsupported_identity_format` and `turn_not_found` keep their existing formal catalogue messages and retry semantics. Exact wire responses use `{"detail":<code>,"message":<exact text above>,"retryable":<bool>,"correlation_id":"hh-<16 lowercase hex>"}`; no raw value/account/credential/token/marker/key/session id/SQL/traceback. `retry_after_seconds` (and its `Retry-After` header) appears only for the existing codes in the retry-after catalogue, never for the two continuity codes; `user_message_id` and `reset_boundary` are absent on both continuity codes.

### 5.3 Body

`detail`, `message`, `retryable`, `correlation_id`; the existing **conditional** `retry_after_seconds` (and its `Retry-After` header) for the catalogue's retry codes; optional `user_message_id` (M) after acceptance; and `reset_boundary` (B) only on the consent-challenge codes. No raw value/account/credential/token/marker/key/session id/SQL/traceback; continuity errors never echo a supplied marker or key material. `recipe_boundary_unrepresentable` carries no boundary. Fixed Russian: the existing formal wire catalogue copy and legacy contract are unchanged, and the informal singular (`ты`, no `ё`) applies to Reader product rendering (PD-04). The error envelope is the existing `error_body` construction; exact mode changes only the numeric identity fields, never the catalogue, status or retry semantics of existing codes.

**Continuity error catalogue and UI handling.** `session_continuity_mismatch` and `continuity_unavailable` are exact/continuity-protocol catalogue codes and are not added to the legacy formal wire-catalogue copy. Error responses never contain or echo the marker, key material, credential cookie value, session token, its digest or raw session id; the authenticated `GET /auth/me` 200 response remains the sole marker-delivery response. Credential transport remains exclusively the existing `Cookie` request header and `Set-Cookie` response header; marker and diagnostic surfaces never carry credential copies. `session_continuity_mismatch` (409, message `Сессия изменилась. Обновите страницу.`, `retryable:false`, no retry fields) is generation-stale evidence: the UI shows no new user-facing message, starts a fresh `/auth/me` verification, and follows the §8.2 gate/withhold/cleanup/restart rules only on a definite verification outcome; it is never presented as success or automatically retried. `continuity_unavailable` (503, message `Проверка сессии сейчас недоступна. Попробуйте еще раз чуть позже.`, `retryable:true`, no retry fields) uses the existing generic service-unavailable/fail-closed surface: private state is withheld without destructive cleanup, continuity-form work is disabled, no automatic downgrade occurs and no new UI copy is required. Legacy and `string-v1` responses keep their existing codes/messages/retryability/retry fields/headers unchanged. The existing credential cookie remains the sole authentication cookie unchanged; no new cookie is introduced. The five-code UI exemption is preserved unchanged and is not expanded.


### 5.4 Mutation rejection

No domain mutation, durable row, key consumption, provider call or degraded success. Continuity/negotiation/guard refusals have zero side effects on every route, including profile and bodyless DELETE routes.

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

Root `"identity_format"` with matching header; duplicate-key rejection at any depth; validate/remove before the field-aware parser. `string-v1` requires `"string-v1"`; `string-v1-continuity` requires `"string-v1-continuity"`. Wrong/missing guard → `400 identity_guard_required`; guarded body without matching header reaches legacy/wrong exact form and is refused before mutation. Guard is never persisted, forwarded or echoed. Continuity form also requires the §7.6/§12.4.1 guard. Applies to every JSON write in the relevant register including continuity-form `PATCH /api/profile`. Older servers reject the new value before side effects (§3.12).

### 7.2 Bodyless DELETE

Outer resource UUID: `s1~<uuid>` for `string-v1`; `s2~<uuid>` for `string-v1-continuity`; Shopping item UUID unchanged in both. Selected form's guard is mandatory; missing, other prefix or ordinary UUID is refused before mutation (`identity_guard_required` exact; existing not-found legacy). Strip only the selected literal prefix after confirmation, then existing UUID validation; no intermediary stripping. Legacy UUID parsing rejects both prefixes before mutation; older exact rejects `s2~` before side effects. Continuity form also requires the §7.6/§12.4.1 guard.

### 7.3 Expected user

Current `/auth/me` UUID required on every covered exact request in both forms after negotiation and before the continuity guard on the continuity form; consistency guard only, never authentication. Missing/malformed → `400 invalid_request`; valid different owner → `409 session_mismatch`; no disclosure. Ownership remains resolved solely from the session cookie.

### 7.4 Dual-guard rationale

Capability alone cannot prevent later backend change. Body member defeats strict legacy JSON; path form defeats legacy UUID delete. `string-v1-continuity` adds a distinct value in both guards so older exact/legacy servers refuse the continuity form before side effects.

### 7.5 Runtime verification

Actual legacy/rollback artifact; backend change between capability and each mutation class; proxy/routing preservation; no committed side effects; capability read insufficient; missing confirmation not proof. Mixed-version rejection before side effects is required for every continuity-form mutation class in §3.12. U-12 remains outstanding.

### 7.6 Session continuity guard and negotiated form (U-17 Option A; U-17 R2 OD-01)

`X-HH-Session-Continuity` is a consistency guard only, never authentication, credential, cookie substitute or authorization input. Required exactly once on every `string-v1-continuity` request; absent/ignored on `string-v1` and legacy with no change. The server: (1) resolves the live session solely from the existing cookie via `require_user`/`authn.authenticate` (invalid session remains 401); (2) derives the expected marker from the authenticated live session using independent key material/canonical encoding of §12.4.1, or returns `503 continuity_unavailable` if configuration is unavailable; (3) requires exactly one value matching `c1.<key_id>.<43 base64url chars>`; repeated, comma/coalesced, whitespace, control, alternate encodings or extra characters → `400 invalid_request`; well-formed unequal marker/unknown key id/MAC mismatch → `409 session_continuity_mismatch`; full ASCII value compared with `hmac.compare_digest` in constant time, no short-circuit on MAC bytes, no logging; (4) runs after Origin/authentication/negotiation/expected-user checks and before route parsing/body/guard/ownership/key consumption/mutation/provider/disclosure (agreed order: `X-Expected-User` precedes the continuity guard; §4.9). Marker is never read as expected-user, idempotency key, session id, credential or consent; never persisted or logged, never copied into a credential/cookie, never placed in URL/redirect/analytics/correlation, never forwarded, and never echoed in error responses (the authenticated `/auth/me` 200 body remains the sole marker delivery). Credential transport remains exclusively the existing `Cookie` request header and `Set-Cookie` response header with unchanged session-cookie attributes; marker and diagnostic surfaces carry no credential copies. Legacy and `string-v1` behavior preserved.

---

## 8. Server and client responsibilities

### 8.1 Server

Explicit covered-route declaration; authenticated negotiation; existing `ChatRoute` for correlation/private headers/errors; explicit DTO adapters; field-aware conversion only; integer measure composers; guards before mutation; no side effects; read-only turn-status projection (conditional helper per §10.9); legacy behavior when absent.

### 8.2 Client

Capability after `/auth/me`; exact only on covered routes; confirm header before body; validate types/ranges/nullability/route-resource consistency; no raw-JSON identity extraction; missing/numeric required exact field invalidates state update; exact strings in state/storage/keys; no numeric coercion; account/session epoch, operation identity, conversation and request generation captured before dispatch; superseded results ignored. For `string-v1-continuity` the client additionally follows this generation and race state machine:

1. **Memory state, open verification gate and `confirmedSeq`.** Keep memory-only `sessionGeneration` (last valid marker from an accepted `/auth/me` 200), `verificationSeq` (incremented when each `/auth/me` request begins), `confirmedSeq` (the `verificationSeq` of the latest valid accepted `/auth/me` 200 that is current and not superseded), and per-request `{capturedGeneration, capturedSeq, operationIdentity, requestSeq}`. The **verification gate is open** when the latest begun `verificationSeq` has completed valid and been accepted (`confirmedSeq == verificationSeq`), with a valid current accepted marker and generation, and no newer non-superseded verification is outstanding. Superseded outstanding verifications are ignored and **must not hold the gate**. The gate is closed only while the latest begun (non-superseded) verification is in flight/held, temporarily failed, markerless/unavailable, or awaiting its own completion; a superseded response never closes or holds the gate. A closed gate withholds all private state/results and forbids dispatch and application. At continuity-form dispatch **and** at application, the gate must be open and `confirmedSeq == verificationSeq` (the latest begun verification). On a cold F5/fresh page the gate starts closed with no prior in-memory generation; the first valid accepted `/auth/me` 200 initializes it (clause 8). Never infer generation from `user_id`, `session_expires_at`, storage, absent header or a refusal.
2. **Verification outcomes and superseded responses.** A `/auth/me` response whose `verificationSeq` is lower than the greatest `verificationSeq` begun (superseded by any newer verification, including a forced restoration verification or a later latest-accepted batch-release verification) decides nothing: it never confirms or changes `sessionGeneration`, never advances `confirmedSeq`, never opens the gate, never authorizes cleanup/deletion, never releases held responses and never sets a gate. Only the response for the greatest begun `verificationSeq` may be consumed; if that greatest verification fails temporarily, no lower superseded response is used in its place. Once the greatest begun verification completes valid and is accepted, any older outstanding/superseded verification is ignored and must not hold the gate or delay release. For the greatest begun verification: (a) valid 200 with well-formed same marker → `confirmedSeq = seq`, same generation, gate open; (b) valid 200 with a well-formed marker different from the prior in-memory confirmed generation → definite replacement, cleanup under §8.2(6)(a), generation becomes the new marker, `confirmedSeq = seq`, gate open for the new generation, prior in-flight results invalidated, new generation starts empty with no old restore; (c) definite 401 → session ended, gate closed/auth lost, with any cleanup governed by §8.2(6)(b); (d) network error, timeout, 5xx other than application `login_unavailable` setup, malformed or non-definitive response for the greatest begun sequence → **temporary verification failure**: gate stays closed, private state and in-flight results are withheld, no restore/apply/clean/clear and no replacement inference; retry with a new `verificationSeq`; (e) valid 200 with missing or malformed marker (older/markerless backend) → **continuity unavailable**: gate stays closed, all private state/restoration/disclosure and continuity-form work/results are withheld, all stored namespaces remain inert and **undeleted** (no destructive cleanup), continuity form is disabled, no automatic downgrade and no marker fabrication; a later valid accepted marker may resume only under this gate; (f) `409 session_continuity_mismatch` or `503 continuity_unavailable` are generation-stale/unavailable evidence, not proof of a new session: close the gate, withhold, start a fresh `/auth/me` for 409; the `409`/`503` itself authorizes no cleanup. Any subsequent cleanup follows §8.2(6).
3. **Dispatch.** A continuity-form request may dispatch only while the verification gate is open and `confirmedSeq == verificationSeq` (latest begun). Capture `{sessionGeneration, capturedSeq = confirmedSeq, operationIdentity, requestSeq}` and send the marker header. If the gate is closed, do not reserve a new record and do not dispatch the continuity-form request; hold and re-verify (read-only GETs may proceed only as non-private reads without applying state). If the browser cookie was replaced before the server handles the request (old page/new cookie), the server-derived marker differs and refuses `409` before side effects; the client closes the gate, withholds, starts a fresh verification and does not clean from the 409 alone. If the request carries the old cookie, the server may legitimately process and complete it under the old session; cancellation is not promised (OD-02); its response is never applied unless it passes clause 4.
4. **Response application and private results.** No continuity-form response is applied while the gate is closed or `confirmedSeq != verificationSeq`. For any ordinary (non-private) continuity-form response, apply only after the gate is open for the captured/current generation and the operation identity/`requestSeq` is not superseded; if the latest begun verification is in flight, wait for it; superseded outstanding verification responses decide nothing and do not hold the gate. For any **private result** — any response that creates, advances, resolves, rolls back or discloses private state, recovery record, profile, attachment-containing DOM or UI, or in-flight private result — it may be released only by the **latest accepted verification begun after the result arrived**: one latest accepted verification begun at a later time releases **every eligible private result that arrived before it began** (batch release; no separate verification per result is required). A verification begun before a result arrived cannot release that result. Superseded outstanding verifications must not hold the gate and cannot block release by the latest accepted verification. The releasing verification must complete with a valid well-formed marker for the same captured/current generation, with the gate open and `confirmedSeq` equal to that latest begun `verificationSeq` (strictly greater than each released result's `capturedSeq`). Apply per resource in `requestSeq` order; out-of-order older responses never overwrite newer state; an older/superseded verification response never advances `confirmedSeq` or releases state.
5. **Stale successes/errors.** Old-generation, old-verification, old-operation or superseded responses are stale regardless of status: stale success is not applied/created/resolved, and stale error is not applied/rolled back/shown/resolved against new state. A previously sent, legitimately authenticated request may have completed under the old session; outcome stays unknown to the replacement generation, never automatically resent, re-keyed or attributed. New generation reconciles only from authoritative server reads; old records remain old-generation, are withheld and are never restored or dispatched. Older operation/`requestSeq` responses within the same generation are discarded as superseded.
6. **Unified cleanup authorization and scope.** Destructive deletion of stored private namespaces is authorized **only** by: (a) an accepted greatest-verification valid 200 with a valid well-formed marker different from the current confirmed generation (definite session replacement) — clean exactly the affected prior confirmed generation's continuity-scoped namespace (`hh.v2.<priorMarker>.pending` and `hh.v2.<priorMarker>.mutations`, full and aged entries), invalidate that generation's in-flight results, and never delete other/unknown/older namespaces; (b) a definite 401 or confirmed auth loss from the accepted greatest verification — clean exactly the affected prior confirmed generation namespace; (c) explicit confirmed logout or account switch — existing known-account-format cleanup rules; (d) Level 2 controlled rollback cleanup — separately authorized known private namespaces before incompatible legacy use; (e) **cold-F5 cold-start cleanup authorization** — when there is no prior in-memory confirmed generation, the first accepted valid `/auth/me` 200 with a valid marker `G` authorizes deletion of **definitively foreign known namespaces**, meaning known `hh.v2.<M>.pending` and `hh.v2.<M>.mutations` keys whose key contains a syntactically valid marker `M` different from current `G`; these are known foreign continuity namespaces, not arbitrary/unknown/malformed keys. On that same conclusive cold-F5 cold-start verification, the client also removes the known `hh.pending.v1` key if independent continuity evidence is absent (v1 carries no continuity correlation; its payload is not read, restored or rebound); temporary, markerless and superseded outcomes only withhold `hh.pending.v1` and delete nothing; matching v2 records and unrelated storage keys are preserved. **No other outcome authorizes deletion:** a `409` alone, temporary verification failure, superseded verification response, markerless 200/older backend, `continuity_unavailable` 503, unconfirmed response, unavailable/unverifiable storage or cleanup failure never authorize deletion; they withhold state/results and leave namespaces inert and undeleted. Cleanup is scoped to the affected prior generation except the separately specified explicit logout/account-switch/Level-2 rules, the cold-F5 definitively-foreign-known-namespace rule and the conclusive cold-F5 removal of the known `hh.pending.v1` key when independent continuity evidence is absent; matching v2 records and unrelated storage keys are preserved; no arbitrary/unknown namespace deletion.
7. **No automatic dispatch.** Stale response, guard refusal, replacement, temporary failure, superseded outcome, markerless/unavailable state or closed gate never causes automatic resend, fresh key, bound-to-ordinary fallback or same-key ordinary POST; only permitted paths of §10.11/§11.6 apply under an open gate and current generation. No continuity-bearing record is written and no continuity-form request is dispatched while markerless/unavailable or gate closed; no automatic downgrade; `string-v1` behavior is preserved separately.
8. **Cold-F5 restoration and cleanup.** On a cold F5/fresh page (no prior in-memory `sessionGeneration`/`confirmedSeq`) the gate starts closed and all private state is withheld. The first valid accepted `/auth/me` 200 with well-formed marker `G` sets `sessionGeneration=G`, `confirmedSeq=seq`, opens the gate, and after expiry processing (§11.4) authorizes restoration and disclosure only from matching continuity namespaces `hh.v2.<G>.pending` and `hh.v2.<G>.mutations` passing owner/provenance/schema checks; matching entries restore only their permitted states (ordinary pending read-only, eligible bound marked-key recovery with independently existing stored turn, deliberate Shopping recovery, and the other §11.7 rules) and never auto-dispatch. Cold-start cleanup follows §8.2(6)(e). Definitively foreign known namespaces are not read, restored or disclosed. Removal of the known `hh.pending.v1` key under that clause does not read, restore or rebind its payload. The cleanup preserves matching v2 namespaces, malformed or unknown keys and unrelated keys. Temporary, markerless and superseded outcomes withhold state without restoration or deletion.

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
- Account mismatch or unproven session continuity: stop dependent work; no disclosure; fail closed (§12.5). No continuity-form dispatch or application occurs while the verification gate is closed or `confirmedSeq != verificationSeq`; the latest accepted verification begun after one or more private results arrived releases every eligible private result that arrived before it began (batch release); superseded outstanding verifications must not hold the gate (§8.2 clauses 1, 4, 8).
- Temporary verification failure withholds private state and in-flight results under §8.2. A superseded `/auth/me` response decides nothing and never advances `confirmedSeq`. Neither outcome authorizes deletion. Markerless or malformed responses from older backends and `continuity_unavailable` withhold state without destructive cleanup. Cleanup authorization and scope are governed by §8.2(6), including §8.2(6)(e) on cold start with no prior in-memory confirmed generation.
- Stale success or stale error from an old generation or superseded operation is discarded; no state, record or attribution applied; old request is never automatically resent; an unconfirmed write remains ambiguous, not proof of refusal (§4.5, §4.9).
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

Account epoch + session generation + verification sequence + confirmedSeq + operation identity + conversation + request generation; exact strings; pending/ambiguity owner + resource identity + local attempt ID/server key; no numeric coercion. Responses from a superseded verification, generation, operation or request identity are discarded before state application or record resolution.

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

**Freeze status (IA-F03 / U-17 R2/R3/R4/R8; R8 Owner accepted 2026-12-24, KHD-76).** Under the bounded KHD-74 amendment accepted by the Owner on 2026-12-24 (KHD-76), §11.2–§11.8 are **FROZEN / OWNER ACCEPTED** and IA-F03 is **CLOSED at the normative/documentary level** (Scope §9.1–§9.2). All six finding dispositions are accepted: F01 (older profile-route exception), F02 (batch release/superseded gate/cold-F5 restoration and foreign-known cleanup), F04 (aged pending minimal non-private intent discriminator/paired expiry) and F06 (Cookie/Set-Cookie credential transport, error-scoped marker non-disclosure, authenticated `/auth/me` delivery) corrected and accepted; F03 and F05 CLOSED unchanged. The legacy §11.1 v1 rule, the governing prerequisite of §10.11, the independently verified ordinary read-only, guarded bound and Shopping ledger semantics of §§10.11, 11.6 and 11.7, the eight-slot limit, privacy, no automatic resend and immutable-payload constraints remain mandatory. WP-2 implementation and server U-17 work are NOT AUTHORIZED; KHD-75 is unchanged; all seven release gates remain open; no implementation is authorized by this text.

### 11.1 `hh.pending.v1` (existing, legacy)

Envelope `{v:1,turns:[…]}`: `u` owner, `c` conversation UUID, `k` key, `t` text, `b` **legacy v1-only** nonnegative numeric baseline, `at` time. Limits 6 h/8. Safe integer `b` may become an advisory string; unsafe or ambiguous `b` is discarded and the text/baseline heuristic is disabled for that record while the exact key and text are retained for read-only lookup; a malformed record with a recoverable key may be quarantined read-only; unknown schema/protocol is never interpreted as an ordinary turn. **Legacy v1 records are read-only in the new UI**: they may be reconciled through turn-status/history, but they are never dispatched, manually resent or converted into a same-key POST, and they never enter the continuity-aware form or any v2 store. Failed validation withholds the record. Any destructive cleanup is governed by §8.2(6). An unknown schema is never overwritten with an empty known one.

**`b` is a legacy v1 field only.** v2 has no field named `b`; its field is `baseline` (exact canonical decimal string in `0..M`, including zero). A v2 record is never interpreted as v1 and v1 `b` is never retrofitted to v2 `baseline`.

**v1 is a separate read-only association contract.** A `v1` record carries no protocol, intent or session-continuity correlation. It may be used only for read-only lookup, and only when admissible provenance (owner, conversation and original key), evidenced session continuity (§12.5) and the server-normalized stored question text all validate against the retained turn. The client must not fabricate missing protocol, intent or continuity fields. Because a v1 record carries no continuity correlation, creation of v2 or retroactive binding of v1 to a continuity marker is forbidden; if independent continuity evidence cannot be established, the record fails closed and remains inert, with no restoration or dispatch. Cleanup is governed by §8.2(6), including the known-key removal under §8.2(6)(e) without reading, restoring or rebinding its payload. Temporary, markerless or unavailable, and superseded outcomes only withhold it. A `v1` record is never converted into a same-key POST or into a fresh submission.

### 11.2 `hh.pending.v2` and the mutation store containers

Both containers are instances of the single authoritative §11.3 record schema and define no separate envelope. Each is stored only in the current continuity-scoped same-tab sessionStorage namespace: `hh.v2.<marker>.pending` and `hh.v2.<marker>.mutations`.

- Pending store: `{v:2, kind:"pending_turn", turns:[…]}`; the container's `v` is the store version and `kind` labels the store; each `turns[]` element is a complete §11.3 record with its own `v:2` and `kind` — `pending_turn` (full) or `uncertainty` (aged). Both may coexist; the container's `kind` never overrides an element's `kind`.
- Mutation store: `{v:2, kind:"mutation_recovery", records:[…]}`; the container's `v` and `kind` label the store; each `records[]` element is a complete §11.3 record with its own `v:2` and `kind` — `mutation_recovery` (full) or `uncertainty` (aged).

Pending records record before dispatch where storage and a matching continuity marker are available, keep the original timestamp and key across retries, boot into an uncertain state after F5, and reconcile by a confirmed read before any user-initiated retry. A restored ordinary pending record is read-only and never dispatches a potentially new operation under the previous key (§10.11). A restored bound pending record may use only the marked-key recovery of §10.11 and retains the exact selected `(conversation, message, position)` tuple for display/conflict detection; the server binding remains authoritative. No reusable consent is stored; limits are 8 total same-tab slots across both containers and 6 h. The legacy `hh.pending.v1` format is a different format: no v2 field, value or default is retrofitted onto it, and a v1 record is never reinterpreted as v2.

### 11.3 Authoritative v2 record schema (common envelope and complete per-kind records)

**Common envelope.** Every persisted v2 record — in either container or in any store — is a complete self-contained `v:2` JSON object with exactly these common fields, plus only the fields its kind allows. A field not allowed for a record type is **forbidden** (absent, never `null`, default or empty substitute).

| Field | Presence | Shape and rule |
|---|---|---|
| `v` | required, all kinds | integer `2`; every element's `v` equals its container's `v` |
| `kind` | required, all kinds | one of `pending_turn`, `mutation_recovery`, `uncertainty`; element kind is authoritative |
| `owner` | required, all kinds | account UUID string |
| `continuity` | required full records; forbidden `uncertainty` | the §12.4.1 session continuity marker of the originating generation; equals the record's namespace marker; never an account UUID or expiry alone |
| `local_attempt_id` | required, all kinds | local opaque string distinct from every server key; provides no server deduplication |
| `captured_at` | required, all kinds | integer epoch milliseconds; single timestamp; six-hour expiry derived from it |
| `state` | required, all kinds | `reserved` or `unresolved` on full records; `unresolved` only on `uncertainty` |
| `protocol` | required full records; forbidden `uncertainty` | exact literal `"string-v1-continuity"` |

**Full record kind `pending_turn`.** Required: common envelope fields; `conversation` (conversation UUID); `operation_key` (exact key K the client captured/reserved); `intent` (`ordinary` or `bound`); `text` (normalized question text); `baseline` (exact canonical decimal string `0..M`, including zero). Conditional: `server_key` is present only after the `Idempotency-Key` header was actually sent and is omitted (never `null`) otherwise; `selection` is required when `intent` is `bound` and forbidden when `ordinary`. Forbidden for both intents: `resource`, `operation`, `source_identity`, `item_states`. `selection` is `{"message_id":"<S>","position":<P>}` qualified by the record's `conversation`. A full `pending_turn` records before dispatch and is read-only on restoration for ordinary intent; bound intent permits only §10.11 marked-key recovery.

**Full record kind `mutation_recovery` — Shopping creation.** Required: common envelope fields; `resource` exactly `{"type":"shopping_list","list_id":null}`; `operation_key`; `source_identity`; `item_states`. Conditional: `server_key` present only after an `Idempotency-Key` header was actually sent, omitted otherwise. Forbidden: `operation`, `conversation`, `text`, `baseline`, `selection`, `intent`. `source_identity` is exactly one of `{"kind":"message","conversation_id":"<U>","message_id":"<F>","recipe_index":<P>}` or `{"kind":"favorite","favorite_id":"<U>","version":<V>}` where `version` is the request's original snapshot `expected_version`; it is captured before dispatch and never re-resolved. `item_states` is the immutable original array of `{"position":<ingredient position>,"state":"<enum>"}` in the request's semantic form; `position` is the existing Shopping draft ingredient-position domain `0–99`, subject to the source recipe's ingredient cardinality, as a JSON integer, never recipe-position P (`0–4`). A request naming no item states, including `null`, is stored as `[]`; a valid override at position 5 or above within source cardinality is stored and recovered unchanged; out-of-range/out-of-cardinality positions are refused before mutation, never clamped or converted to P. The array is never re-read from the draft.

**Full record kind `mutation_recovery` — Favorite mutation.** Required: common envelope fields; `resource` exactly `{"type":"favorite","favorite_id":"<U>"|null}`; `operation` one of `favorite_save`, `favorite_edit`, `favorite_delete`; `source_identity`. `favorite_save` requires `favorite_id:null` (creation identity not yet known) and `favorite_edit`/`favorite_delete` require a captured Favorite UUID; a mismatch between operation and nullability is invalid. `source_identity` is exactly `{"kind":"text"}` or `{"kind":"structured","message_id":"<M>","recipe_index":<P>}` captured and immutable. Forbidden: `operation_key`, `server_key`, `conversation`, `text`, `baseline`, `selection`, `item_states`, `intent`.

**Full record kind `mutation_recovery` — Conversation mutation.** Required: common envelope fields; `resource` exactly `{"type":"conversation","conversation_id":"<U>"|null}`; `operation` one of `conversation_create`, `conversation_rename`, `conversation_delete`. `conversation_create` requires `conversation_id:null`; rename/delete require a captured conversation UUID. Forbidden: `operation_key`, `server_key`, `source_identity`, `conversation`, `text`, `baseline`, `selection`, `item_states`, `intent`.

**Full record kind `mutation_recovery` — Shopping list mutation.** Required: common envelope fields; `resource` exactly `{"type":"shopping_list","list_id":"<U>"}` (a list UUID; creation is Shopping creation, not this kind); `operation` one of `shopping_list_status`, `shopping_list_delete`. Forbidden: `operation_key`, `server_key`, `source_identity`, `conversation`, `text`, `baseline`, `selection`, `item_states`, `intent`.

**Full record kind `mutation_recovery` — Shopping item mutation.** Required: common envelope fields; `resource` exactly `{"type":"shopping_item","list_id":"<U>","item_id":"<U>"|null}`; `operation` one of `shopping_item_add`, `shopping_item_edit`, `shopping_item_delete`. `shopping_item_add` requires `item_id:null`; edit/delete require a captured item UUID. Forbidden: `operation_key`, `server_key`, `source_identity`, `conversation`, `text`, `baseline`, `selection`, `item_states`, `intent`.

**Full record kind `mutation_recovery` — Profile mutation (Owner decision R3-OD-01 ACCEPTED for design only).** Required: common envelope fields; `resource` exactly `{"type":"profile"}`; `operation` exactly `"profile_update"`. This record carries **no private profile payload**: `display_name`, profile text size, measures, any field values, request bodies, `operation_key`, `server_key`, `source_identity`, `conversation`, `text`, `baseline`, `selection`, `item_states` and `intent` are all forbidden. `owner` alone identifies the account profile; no user/profile id beyond `owner` is stored. It uses the existing shared 8-slot capacity, reservation state `reserved`→`unresolved`, 6 h expiry/aging and uncertainty mapping (§11.4) with `resource:{"type":"profile"}` and `operation:"profile_update"`. It grants no dispatch authority and never supports automatic retry; reconciliation is through a confirmed authoritative `GET /api/profile` read plus explicit resolution/confirmed response; confirmation of profile state alone is not operation attribution. Owner decision R3-OD-01 (2026-12-24) ACCEPTED for design only: `PATCH /api/profile` remains in the continuity register and uses this shared mutation-recovery lifecycle; implementation remains not authorized.

**Minimal indicator kind `uncertainty`.** Required: `v`, `kind`, `owner`, `resource`, `local_attempt_id`, `captured_at`, `state`; `operation` is present when the full record carried one, and for an aged Shopping creation is the derived `shopping_list_create`; for a pending turn `operation` is omitted. **Pending-turn non-private discriminator:** an aged pending-turn indicator also requires `intent` with exactly `"ordinary"` or `"bound"` (retained from the full pending record solely to preserve the distinct ordinary/bound conflict predicates); `intent` is forbidden for every non-pending indicator and is a minimal non-private discriminator only — it carries no question text, selection, baseline, key, consent, continuity correlation or dispatch authority. Forbidden for all indicators: `continuity`, `protocol`, `text`, `baseline`, `selection`, `operation_key`, `server_key`, `source_identity`, `item_states`, `conversation`; `intent` only as the pending-turn discriminator above. Its `resource` is retained for every mutation kind or derived as `{"type":"conversation","conversation_id":"<U>"}` for an aged pending turn; `resource` and `operation` follow the exact aging mapping of §11.4. The indicator gains no continuity field, reusable key or private payload.

**Closed per-record-type allowlist.** No record may retain recipe content, measure annotations, reusable consent, tokens, credentials, request bodies beyond the immutable semantic fields above, or unrelated conversation content. The permitted private fields are exactly the fields listed for its kind: pending turn — owner, continuity correlation, conversation, original key, normalized question, protocol/intent, exact baseline, local attempt marker, captured time, state; bound adds the exact selection tuple and no consent; Shopping creation — owner, continuity correlation, original key (and `server_key` only if sent), protocol, exact source identity, immutable original `item_states`, local attempt marker, captured time, state; Favorite mutation — owner, continuity correlation, protocol, Favorite UUID or creation null, source identity, operation, local attempt marker, captured time, state; conversation mutation — owner, continuity correlation, protocol, conversation UUID or creation null, operation, local attempt marker, captured time, state; shopping list/item mutation — owner, continuity correlation, protocol, exact resource identity, operation, local attempt marker, captured time, state; profile mutation — owner, continuity correlation, protocol, resource `{"type":"profile"}`, operation `profile_update`, local attempt marker, captured time, state with no profile payload or key; uncertainty — only its §11.4 fields, including for pending-turn indicators the non-private `intent` discriminator only (no question text, selection, baseline, key or consent).

**Serialized shapes.**

- `resource` — `{"type":"conversation","conversation_id":"<U>"|null}`, `{"type":"favorite","favorite_id":"<U>"|null}`, `{"type":"shopping_list","list_id":"<U>"|null}`, `{"type":"shopping_item","list_id":"<U>","item_id":"<U>"|null}` or `{"type":"profile"}`. Nullability is exactly as stated per kind; no other type or extra member exists.
- `source_identity` — as stated per kind above; exact types; `version` and `recipe_index` are numeric domain values, identity fields are exact strings.
- `operation_key` / `server_key` — exact key strings K, never numeric; omitted when absent, never `null`.
- `selection` — `{"message_id":"<S>","position":<P>}`; P numeric `0–4`.
- `baseline` — the exact canonical decimal string in `0..M`; zero valid.
- `item_states` — `[{"position":<integer 0..99>,"state":"<enum>"}]`; ingredient position domain `0–99` subject to source cardinality; array may be empty; immutable.

```json
{
  "v": 2,
  "kind": "mutation_recovery",
  "owner": "6f0c2f0e-2b7a-4c1e-9a1d-3f5b7c9d1e2f",
  "continuity": "c1.k1.AQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyA",
  "resource": {
    "type": "shopping_item",
    "list_id": "0b6a1f7e-3c2d-4e5f-8a9b-0c1d2e3f4a5b",
    "item_id": "7a1c2e3f-4b5d-6e7f-8a9b-0c1d2e3f4a5b"
  },
  "operation": "shopping_item_delete",
  "local_attempt_id": "local-2f8c9a1e-4b7d-4c2a-9e1f-8a3b5c7d9e1f",
  "protocol": "string-v1-continuity",
  "captured_at": 1764756000000,
  "state": "unresolved"
}
```

- `local_attempt_id` is a local identifier only; it is not a server idempotency key and provides no server deduplication.
- `operation_key` and `server_key` are distinct facts: `operation_key` is the captured or reserved key the client will use; `server_key` is recorded only after an `Idempotency-Key` header was actually sent. An unsent key is never reported as sent, and an unkeyed operation has neither field.
- Record before dispatch where storage and a valid continuity marker are available (`state:"reserved"`), then mark `unresolved` when the attempt is dispatched. Validate schema, kind, owner, continuity/namespace, record-specific fields and nullability, local attempt ID, state and timestamps; reject unknown schema; never overwrite an unknown schema with an empty known one.

**Transitions.** The lifecycle is:

1. **Continuity and expiry precondition.** Before any record write, restoration, disclosure, conflict admission or dispatch, and immediately after F5, same-document restoration, visibility change or suspension resume, the client processes expiry against the current clock for every record in every known store of the current tab. Any full record with `captured_at + 6 h <= now` converts in place to its §11.4 indicator and loses its private payload before any restoration, disclosure or dispatch. A record that expired while suspended cannot be used for recovery; expiry processing precedes every other rule. A valid matching continuity marker and continuity-scoped namespace are required for any read, write, restore, disclosure or dispatch; if missing, malformed or mismatched, the client fails closed under §11.5 and §12.5.
2. **Reservation (pre-dispatch).** Where storage is available and a slot is free across all stores in the current continuity namespace, a slot is reserved and the full record written with `state:"reserved"` before dispatch. It is a local write; it is not atomic with network dispatch and is not evidence that the request left the client. No `server_key` exists yet. A `reserved` record grants no dispatch authority and is never proof that a request was or was not sent.
3. **Dispatch.** When the attempt is dispatched, the record is marked `state:"unresolved"` in a separate local write. If that write fails or the tab is lost before it, the record remains `reserved`; on restoration a `reserved` record is treated exactly as `unresolved` and is never proof of non-dispatch. Neither state grants dispatch authority.
4. **Attempted dispatch with a key.** For a keyed operation, `server_key` is added only after the `Idempotency-Key` header was actually sent; a deliberate recovery permitted below resends only the original `operation_key` and payload, and the server ledger or guarded turn admission decides first creation, replay, mismatch or refusal (§10.11, §11.6). No key is invented.
5. **No dispatch authority.** A `reserved`, `unresolved`, expired or indicator record by itself authorizes no dispatch, replay, same-key POST or provider call. Only these already-permitted paths may act: (a) ordinary ambiguous recovery is read-only reconciliation through turn-status/history (§10.11); no ordinary same-key POST; (b) an eligible bound pending record uses only the existing marked-key recovery of §10.11 with the original `recipe-` key and normalized question text, recipe and consent omitted, guarded continuity form, and independent evidence of the existing stored turn; an absent row is refused with no new turn, message or provider call and no bound-to-ordinary fallback; (c) recovery of an admitted ambiguous Shopping creation uses only deliberate same-key recovery of §11.6 with the original key and immutable payload while both are locally retained and the ledger answers; a ledger miss may perform first list creation only through that deliberate recovery (§11.6). A normal first-time Shopping creation with no unresolved Shopping record is not a recovery and remains permitted under the covered route; (d) a non-idempotent Favorite, conversation, item, list or profile mutation is a marker only, reconciled read-only (profile through authoritative `GET /api/profile`), never promised as replay and never automatically retried; (e) a normal first submission is unaffected when no unresolved ambiguous record exists; (f) a definitive pre-acceptance bound refusal leaves the key unconsumed and corrected current consent may be submitted with the same marked key under A2-1, which is not a recovery retry and is not subject to the ordinary fresh-question prerequisite. For **ordinary ambiguous turn recovery only**, a distinct new ordinary question requires explicit resolution or abandonment and disclosure under §10.11, a fresh `local_attempt_id` and a fresh key; eligible bound marked-key recovery stays §10.11-only with no bound-to-ordinary fallback.
6. **Six hours.** While `reserved` or `unresolved`, the full record lives at most six hours from `captured_at`. At expiry (including at the transition 1 processing) it converts in place to the minimal indicator of §11.4 with the private payload removed and keeps its slot. Expiry is not resolution and not failure; it grants no authority and never causes a resend or fresh key.
7. **Resolution.** Confirmed reconciliation or explicit user resolution removes the record. There is no durable resolved receipt and no claim that a local write and the network outcome were decided together. Confirmation of resource state alone is not operation attribution.

### 11.4 Minimal uncertainty indicator, aging mapping and examples

At expiry a full record converts in place, in the same slot, to a valid `uncertainty` record per §11.3. The mapping is exact and applies identically to `state:"reserved"` and `state:"unresolved"`:

| Full record kind | Indicator `resource` | Indicator `operation` | Indicator `local_attempt_id`, `captured_at`, `owner`, `state` |
|---|---|---|---|
| Ordinary pending turn | `{"type":"conversation","conversation_id":"<conversation>"}` | omitted | same owner, local attempt ID, captured time; `intent:"ordinary"` retained as minimal non-private discriminator; `state:"unresolved"` |
| Bound pending turn | `{"type":"conversation","conversation_id":"<conversation>"}` (selection removed) | omitted | same owner, local attempt ID, captured time; `intent:"bound"` retained as minimal non-private discriminator; `state:"unresolved"` |
| Shopping creation | `{"type":"shopping_list","list_id":null}` | `"shopping_list_create"` (derived; full record has none) | same owner, local attempt ID, captured time; `state:"unresolved"` |
| Favorite mutation | retained `{"type":"favorite","favorite_id":"<U>"|null}` | retained `favorite_save`, `favorite_edit` or `favorite_delete` | same owner, local attempt ID, captured time; `state:"unresolved"` |
| Conversation mutation | retained `{"type":"conversation","conversation_id":"<U>"|null}` | retained `conversation_create`, `conversation_rename` or `conversation_delete` | same owner, local attempt ID, captured time; `state:"unresolved"` |
| Shopping list mutation | retained `{"type":"shopping_list","list_id":"<U>"}` | retained `shopping_list_status` or `shopping_list_delete` | same owner, local attempt ID, captured time; `state:"unresolved"` |
| Shopping item mutation | retained `{"type":"shopping_item","list_id":"<U>","item_id":"<U>"|null}` | retained `shopping_item_add`, `shopping_item_edit` or `shopping_item_delete` | same owner, local attempt ID, captured time; `state:"unresolved"` |
| Profile mutation | `{"type":"profile"}` | `"profile_update"` | same owner, local attempt ID, captured time; `state:"unresolved"`; no profile payload |

`intent` is retained only as the minimal non-private discriminator in aged pending-turn indicators (`ordinary` or `bound`); it is removed for every non-pending indicator and retains no question text, selection, baseline, key, consent or reusable payload. Every other field — `continuity`, `protocol`, `text`, `baseline`, `selection`, `operation_key`, `server_key`, `source_identity`, `item_states`, and `conversation` — is removed on aging. The indicator keeps its slot until confirmed reconciliation or explicit resolution; no silent eviction; not failure; no automatic resend; no dispatch authority; no continuity field; namespace supplies continuity gate. `operation` for a Shopping creation is explicitly `shopping_list_create`, satisfying the requirement that the Shopping-creation marker state which conflicting creations it blocks. The aged bound pending case is identical to the aged ordinary case except `intent:"bound"` and no selection.

**Mixed full/aged pending container example** (`hh.v2.<marker>.pending`):

```json
{
  "v": 2,
  "kind": "pending_turn",
  "turns": [
    {
      "v": 2,
      "kind": "pending_turn",
      "owner": "6f0c2f0e-2b7a-4c1e-9a1d-3f5b7c9d1e2f",
      "continuity": "c1.k1.AQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyA",
      "conversation": "12345678-1234-4234-8234-123456789abc",
      "operation_key": "op-7d1e",
      "protocol": "string-v1-continuity",
      "intent": "ordinary",
      "text": "Can I use milk?",
      "baseline": "42",
      "local_attempt_id": "local-2f8c9a1e-4b7d-4c2a-9e1f-8a3b5c7d9e1f",
      "captured_at": 1764756000000,
      "state": "reserved"
    },
    {
      "v": 2,
      "kind": "uncertainty",
      "owner": "6f0c2f0e-2b7a-4c1e-9a1d-3f5b7c9d1e2f",
      "resource": {"type": "conversation", "conversation_id": "12345678-1234-4234-8234-123456789abc"},
      "intent": "ordinary",
      "local_attempt_id": "local-0f1e2d3c-4b5a-6978-8796-a5b4c3d2e1f0",
      "captured_at": 1764720000000,
      "state": "unresolved"
    }
  ]
}
```

**Mixed full/aged mutation store example** (`hh.v2.<marker>.mutations`):

```json
{
  "v": 2,
  "kind": "mutation_recovery",
  "records": [
    {
      "v": 2,
      "kind": "mutation_recovery",
      "owner": "6f0c2f0e-2b7a-4c1e-9a1d-3f5b7c9d1e2f",
      "continuity": "c1.k1.AQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyA",
      "resource": {"type": "shopping_list", "list_id": null},
      "operation_key": "shopping-7d1e",
      "protocol": "string-v1-continuity",
      "source_identity": {"kind": "message", "conversation_id": "12345678-1234-4234-8234-123456789abc", "message_id": "4611686018427387904", "recipe_index": 0},
      "item_states": [{"position": 5, "state": "at_home"}],
      "local_attempt_id": "local-1a2b3c4d-5e6f-4708-8a9b-0c1d2e3f4a5b",
      "captured_at": 1764756000000,
      "state": "unresolved"
    },
    {
      "v": 2,
      "kind": "uncertainty",
      "owner": "6f0c2f0e-2b7a-4c1e-9a1d-3f5b7c9d1e2f",
      "resource": {"type": "shopping_list", "list_id": null},
      "operation": "shopping_list_create",
      "local_attempt_id": "local-9f8e7d6c-5b4a-4392-8170-6f5e4d3c2b1a",
      "captured_at": 1764720000000,
      "state": "unresolved"
    },
    {
      "v": 2,
      "kind": "mutation_recovery",
      "owner": "6f0c2f0e-2b7a-4c1e-9a1d-3f5b7c9d1e2f",
      "continuity": "c1.k1.AQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyA",
      "resource": {"type": "profile"},
      "operation": "profile_update",
      "local_attempt_id": "local-profile-full-1",
      "protocol": "string-v1-continuity",
      "captured_at": 1764756000000,
      "state": "unresolved"
    },
    {
      "v": 2,
      "kind": "uncertainty",
      "owner": "6f0c2f0e-2b7a-4c1e-9a1d-3f5b7c9d1e2f",
      "resource": {"type": "profile"},
      "operation": "profile_update",
      "local_attempt_id": "local-profile-aged-0",
      "captured_at": 1764720000000,
      "state": "unresolved"
    }
  ]
}
```

### 11.5 Capacity, admission, namespace cleanup and resolution

- **Continuity-scoped namespaces.** Private v2 stores live under `hh.v2.<marker>.pending` and `hh.v2.<marker>.mutations` in the same-tab `sessionStorage`. Only the namespace whose marker equals the current confirmed `/auth/me` marker and whose records pass owner, provenance and schema validation may be read, restored or disclosed. Unverified `hh.pending.v1` and nonmatching v2 namespaces are withheld and inert, with no reading, restoration, disclosure or occupancy. Any legacy v1 read-only association follows §11.1. Warm replacement or auth loss is scoped to the affected prior confirmed generation under §8.2(6)(a)–(b). With no prior in-memory confirmed generation, cold-start cleanup follows §8.2(6)(e) and preserves matching v2 namespaces, malformed or unknown keys and unrelated keys. All cleanup is governed by §8.2(6). Cold-F5 restoration reads only matching `hh.v2.<G>.pending`/`.mutations` after expiry processing. Inconclusive verification, including missing or malformed marker evidence or a guard mismatch alone, and unverifiable cleanup fail closed: no restoration or disclosure, no continuity-bearing record written, no record-requiring operation dispatched, no destructive cleanup, and storage is treated as unavailable with disclosure.
- **8 slots total across all stores.** The same-tab capacity is eight records total across the pending container and the mutation container in the current continuity namespace; full records and minimal indicators both occupy one slot; there is no per-container or per-account allowance. Previous or unproven namespaces are withheld and do not count toward occupancy. Admission does not authorize cleanup. Any cleanup before admission follows §8.2(6). Expiry processing runs before admission and does not free a slot (conversion keeps it).
- A slot is **reserved before dispatch** where storage is available; a record that cannot be written because no slot is free prevents the slot-requiring mutation with an explicit unresolved state. It is not silently admitted or overwritten.
- If all 8 slots are unresolved or indicators, read-only reconciliation and explicit resolution remain available; a ninth slot-requiring mutation is blocked while reads, ordinary chat and unrelated resources proceed.
- **Six-hour transition:** while the outcome is unresolved, a full record (reserved or unresolved) lives at most 6 hours. At expiry it converts in place to the minimal uncertainty indicator per §11.4, the private recovery payload is removed, and the slot remains occupied. Expiry is not resolution and is not reported as failure.
- No silent eviction or overwrite of an unresolved record or indicator, including when the limit is reached; capacity rejection is explicit.
- Explicit resolution removes the marker; a new attempt requires a new local attempt ID and is not presented as a retry. Confirmed reconciliation closes the marker; confirmation of resource state alone is not operation attribution.
- Confirmed logout or account switch follows §8.2(6)(c) and invalidates in-flight state. Re-authentication with the same account UUID alone does not permit restoration. Warm same-account replacement follows §8.2(6)(a) and §12.5. Markerless older-backend responses, temporary failures and superseded responses withhold state without deletion.
- Storage unavailable → runtime-only; disclose the loss of F5 continuity; no cross-tab/device/session promise and no invented cross-tab coordination. Cleanup failure is storage unavailable for continuity-bearing work, not silent continuation.

#### 11.5.1 Resource-specific conflict overlap (explicit predicates)

Conflict predicates apply identically to full records (`reserved`/`unresolved`) and to aged indicators in the current owner's same-tab context; an aged indicator retains the resource/operation of §11.4 sufficient to apply the same row. Blocking is by affected resource and operation relationship, never bare identifier equality or global account lock.

| Unresolved record | Explicitly blocked while unresolved | Explicitly not blocked |
|---|---|---|
| Shopping creation (full record, or aged indicator with `operation:"shopping_list_create"`) | **distinct** new Shopping-list creation operations (`shopping_list_create`, `POST /api/shopping-lists`) by the current owner in the same-tab context with a different operation identity/key/payload or any creation other than the original admitted operation, regardless of source identity or whether the record is reserved, unresolved or aged (U-17 R2 OD-04). It does **not** block the original already-admitted dispatch under its original key or the permitted §11.6 deliberate same-key recovery with the original key and immutable payload; an aged indicator has no retained key/payload and therefore permits no same-key recovery but still does not retroactively block the original dispatch. | Shopping item add/edit/delete on existing lists, Shopping-list status/delete on existing lists, Favorite/conversation/turn/profile operations, reads, ordinary chat, other owners, other tabs/devices; a normal first-time Shopping creation with no unresolved Shopping-creation record is permitted |
| Ordinary pending turn in conversation C (full record, or aged indicator with `intent:"ordinary"`) | only a **distinct new ordinary question** in C until the ordinary governing prerequisite of §10.11 is met (explicit resolution/abandonment, disclosure, fresh key/identity); normal first ordinary submissions with no unresolved ordinary pending record are unaffected; bound recovery is never subject to this ordinary prerequisite; no conflict scope broadened by aging | reads of C, other conversations, conversation rename/delete (deletion makes recovery unavailable as existing), Favorites, Shopping, profile, bound pre-acceptance correction and normal first submissions |
| Bound pending turn in conversation C (full record, or aged indicator with `intent:"bound"`) | only §10.11 marked-key recovery with original `recipe-` key + normalized text, recipe/consent omitted; independent existing stored-turn evidence required; absent row refused; no bound-to-ordinary fallback; aged indicator retains no key/text so no same-key recovery is available from it and it grants no dispatch authority; it never imposes the ordinary fresh-question prerequisite; a definitive pre-acceptance bound refusal preserves the same marked key for corrected current consent under A2-1 and is not ordinary recovery | reads of C, other conversations, conversation rename/delete, Favorite/Shopping/profile, normal first submissions, corrected same-key pre-acceptance bound consent; no conflict scope broadened |
| Profile mutation (`profile_update`) | a **distinct new profile_update** (any new `PATCH /api/profile` operation) by the current owner in the same-tab context until confirmed reconciliation or explicit resolution; authoritative `GET /api/profile` read remains available for reconciliation | profile GET/read, other resources, ordinary chat, reads; no automatic retry |
| Favorite creation (`favorite_save`, `favorite_id:null`) | a new `favorite_save` by the current owner in the same-tab context (repeat creation type) | Favorite edit/delete on known UUIDs, other Favorites, source recipe read, reads, other resources |
| Favorite mutation (`favorite_edit`/`favorite_delete` on UUID F) | any `favorite_edit`/`favorite_delete` on the same Favorite UUID F | other Favorites, source recipe read, reads, other resources |
| Conversation creation (`conversation_create`, id null) | a new `conversation_create` by the current owner in the same-tab context | any operation on other conversations, reads, other resources |
| Conversation rename/delete on UUID C | any `conversation_rename`/`conversation_delete` on the same C; for `conversation_delete` also a new turn submission in C | other conversations, reads, Favorite/Shopping/profile |
| Shopping-list status on L | `shopping_list_status`/`shopping_list_delete` on same L and `shopping_item_add`/`shopping_item_edit`/`shopping_item_delete` on items of L | unrelated lists, reads, ordinary chat, Favorite/conversation |
| Shopping-list delete on L | `shopping_list_status`/`shopping_list_delete` on same L and every item add/edit/delete on L | unrelated lists, reads, ordinary chat, Favorite/conversation |
| Shopping-item add on L (`item_id:null`) | a new `shopping_item_add` on the same list L (repeat creation under parent context) and `shopping_list_delete` on L | item edit/delete on existing known items, list status, unrelated lists, reads |
| Shopping-item edit/delete on (L,I) | any `shopping_item_add`/`shopping_item_edit`/`shopping_item_delete` on the same (L,I) and `shopping_list_delete` on L | item add of another item on L, list status, unrelated lists, reads |

A conflict is refused explicitly before any new reservation or dispatch; unrelated operations remain available. A record that fails owner, continuity or schema validation is withheld and does not block admission. Failed validation alone never authorizes destructive cleanup. Cleanup requires authorization under §8.2(6).

### 11.6 Shopping same-tab creation (mandatory)

When same-tab storage and a valid continuity marker are available, a bounded record for Shopping creation is **mandatory**, not optional. **A normal first-time Shopping creation with no unresolved ambiguous Shopping creation record/key is permitted under the normal covered route; the ledger-miss first-creation restriction below governs recovery only.** It preserves the original `Idempotency-Key`, the exact source identity (message tuple, or Favorite UUID plus its original snapshot version), the immutable original `item_states` (ingredient positions `0–99` subject to source cardinality) and the original semantic payload. The record is retained 6 h; the server ledger is account-lifetime with a deletion tombstone. The full record has no `operation`; an aged indicator carries `operation:"shopping_list_create"` and participates in the distinct-creation hold per §11.5.1 (OD-04). The hold blocks distinct new Shopping-list creations only; it never blocks the original admitted dispatch or the permitted deliberate same-key recovery with the original key and immutable payload.

A deliberate same-key recovery is permitted only under the existing ledger and only when the user deliberately initiates it with the original key and immutable payload while both are locally retained and the ledger answers. It must distinguish:

- **first creation on ledger miss** — pinned exclusively to deliberate Shopping recovery of an admitted ambiguous Shopping creation: only a user-initiated deliberate same-key recovery with the original key and immutable payload while both are locally retained and the ledger answers a miss may perform the first list creation under the original key; a ledger miss from F5, automatic flow, conflict, expiry, reserved state alone or a new key never creates a list and the operation is not described as necessarily read-only. This recovery-only rule does not restrict a normal first-time Shopping creation with no unresolved Shopping record;
- **replay** of the original creation (same key and same semantic payload) — ledger answers replay, no duplicate;
- **payload mismatch** (`shopping_list_key_reused`);
- **deleted-list tombstone** (`shopping_list_deleted`);
- **expired local evidence** — no safe replay claim and no dispatch;
- **unknown outcome** — keep the original key and payload, block conflicting creation under §11.5.1, reconcile.

A `reserved`, `unresolved`, expired or indicator record grants no automatic dispatch authority. No F5, conflict, mismatch, expiry, suspension resume or stale response may cause an automatic resend or a fresh key. State confirmation and operation attribution remain distinct.

### 11.7 Expiry and retry eligibility

| Operation | Server retention | Local record | Safe replay claim |
|---|---|---|---|
| Ordinary chat turn (ambiguous) | turn/message ≤ 365 days | ≤ 6 h | **read-only reconciliation only**; no same-key POST; a distinct new question uses a fresh operation identity only after explicit resolution/abandonment and disclosure |
| Bound accepted turn (eligible) | turn/message ≤ 365 days | ≤ 6 h | existing marked-key recovery with original key + normalized text, recipe/consent omitted, only while the stored turn independently exists and is retained; absent row refused |
| Shopping creation | ledger account-lifetime, deletion tombstone | ≤ 6 h | normal first-time creation with no unresolved Shopping record permitted; recovery ledger miss first creation only deliberate same-key recovery while key/payload locally retained and ledger answers; ledger decides replay/mismatch/tombstone |
| Non-idempotent Favorite/conversation/item/list mutation | no durable operation receipt | 6 h full → minimal indicator | never promised as replay; marker only; no auto retry |
| Profile update (non-idempotent) | no durable operation receipt | 6 h full → minimal indicator; no profile payload | never promised as replay; marker only; reconcile through authoritative `GET /api/profile`; no automatic retry |

After server retention or local evidence loss, do not present same-key as safe replay. The fresh-question prerequisite of §10.11 applies **only to ordinary ambiguous turn recovery**: after an ambiguous ordinary attempt, a distinct new ordinary submission requires explicit resolution/abandonment of the earlier attempt, disclosure that its outcome may have executed, and a fresh key/operation identity. It does not restrict a normal first submission when there is no unresolved ordinary ambiguous record and it does not change definitive pre-acceptance bound correction (same marked key with corrected current consent under A2-1) or eligible bound marked-key recovery. Normal first-time Shopping creation with no unresolved Shopping record remains permitted; first creation on a recovery ledger miss is pinned to deliberate Shopping recovery in §11.6; safe bound and Shopping semantics are otherwise unchanged. Expiry is not failure. A prior read-confirmed turn does not extend its own retention or convert a miss into non-acceptance.

### 11.8 Acceptance cases (OD-01, OD-04, F04, F05)

1. All 8 same-tab slots across pending and mutation stores unresolved → ninth slot-requiring mutation blocked; reads/ordinary/unrelated allowed.
2. Ninth requires slot → explicit block; no overwrite or silent eviction.
3. Full payload reaches 6 h unknown (`reserved` or `unresolved`) → converted in place per §11.4 to a valid minimal indicator; private payload removed; slot retained; not failure; no auto resend; no dispatch authority; pending container represents the `uncertainty` entry.
4. Unrelated operation → remains available.
5. User resolves → marker removed; new attempt new local ID.
6. Storage unavailable or cleanup unverifiable → runtime-only/fail closed; disclose the F5 loss; no admission.
7. F5 with marker → expiry processed before restore; same-generation valid marker with open gate restores/reconciles read-only; no auto dispatch; markerless older-backend response withholds state without destructive cleanup; warm replacement or auth loss follows §8.2(6)(a)–(b). Cold-start cleanup follows §8.2(6)(e) and is covered by case 27.
8. Confirmed account switch → cleanup under §8.2(6)(c). Matching the previous UUID alone does not permit restoration.
9. Ordinary recovery: retained turn confirmed by GET; row purged before any attempted recovery → client does not dispatch a same-key POST; no new turn, message or provider call.
10. Wrong association: wrong normalized text, owner, conversation, protocol or intent → record is not sendable.
11. Bound recovery: eligible existing marked-key turn recovers with recipe/consent omitted; independently existing stored turn required; absent row → `recipe_reference_required`, no new turn/provider; no bound-to-ordinary fallback; ordinary fresh-question prerequisite never applied to bound recovery; definitive pre-acceptance bound correction (same marked key, corrected current consent) permitted; normal first submission unaffected.
12. Shopping recovery: ledger first creation on a miss, replay, mismatch, tombstone, expired local evidence and unknown outcome are distinguished; first creation on ledger miss pinned only to user-initiated deliberate Shopping recovery of an admitted ambiguous creation with original key/immutable payload while locally retained and ledger answers; never from F5/conflict/expiry/reserved alone/automatic flow; normal first-time Shopping creation with no unresolved Shopping record is permitted and unaffected; OD-04 hold blocks distinct creations, not original admitted dispatch or permitted same-key recovery; no fresh key/automatic resend.
13. Session continuity: valid matching §12.4.1 marker and open verification gate with `confirmedSeq == verificationSeq` required for dispatch/application; no restoration on UUID/expiry-only evidence; missing or malformed marker evidence or a guard mismatch alone withholds state without destructive cleanup; cleanup follows §8.2(6), including §8.2(6)(e) on cold start; Level 2 cleanup verified before incompatible use; unavailable cleanup not qualified.
14. Expired but physically present turn: turn-status/retrieval treats it as unavailable under its own expiry; no same-key POST; no provider call.
15. Conversation survives or is deleted: surviving conversation with purged turn yields read-only unavailability; deleted conversation yields the existing not-found rejection; neither triggers recovery dispatch.
16. Reserved interrupted write: record written before dispatch but never marked unresolved ages exactly as unresolved; `server_key` never invented; no dispatch/replay from the record; slot retained; same conflict predicates apply.
17. Shopping creation expiry / OD-04: full and aged records block only distinct new Shopping-list creation in the current owner's same-tab context; normal first-time Shopping creation with no unresolved Shopping record is permitted and unaffected; original admitted dispatch and permitted §11.6 deliberate same-key recovery with original key/immutable payload are not blocked (aged indicator has no key/payload so no same-key recovery remains but never retroactively blocks original dispatch); indicator `resource:{"type":"shopping_list","list_id":null}` and `operation:"shopping_list_create"`; item operations and other resources remain available; no fresh key.
18. Ingredient positions: Shopping creation `item_states` with position 5 (valid within source cardinality) survives storage round trip and deliberate same-key recovery unchanged; position outside `0–99` or source cardinality is rejected before mutation, never clamped to P.
19. Mixed full/aged containers: pending container `{v:2,kind:"pending_turn",turns:[…]}` holds full pending and `uncertainty` entries; mutation container `{v:2,kind:"mutation_recovery",records:[…]}` holds full mutation and `uncertainty` entries; each element validates independently; shared capacity is eight total across both.
20. Expiry after suspension: a tab suspended past six hours processes expiry before restoration, disclosure or any dispatch on resume; an expired full record cannot be used for ordinary/bound/Shopping recovery, only its indicator remains.
21. In-flight session replacement and races: old-cookie request, new-cookie request and replacement after verification are distinguished per §8.2 and §12.5; gate open and `confirmedSeq == verificationSeq` required at dispatch/application; latest accepted verification begun after private results arrived releases every eligible private result that arrived before it began (batch release); superseded outstanding verifications must not hold the gate; stale successes/errors and superseded verification responses are discarded; superseded responses decide nothing and never advance `confirmedSeq`; out-of-order responses never overwrite newer state; temporary failure, superseded outcomes, markerless older-backend responses and `409` alone withhold without destructive cleanup; warm replacement cleanup follows §8.2(6)(a)–(b), and cold-start cleanup with no prior in-memory confirmed generation follows §8.2(6)(e); no automatic resend/attribution.
22. Conflict predicates: every row of §11.5.1 is enforced identically for full records and indicators; unrelated operations remain available; a conflicted operation reserves no slot and dispatches nothing. OD-04 full/aged Shopping hold blocks distinct creations only, never original admitted dispatch or permitted same-key recovery.
23. Profile PATCH ambiguity (Owner decision R3-OD-01 ACCEPTED for design only): `profile_update` full record and aged indicator contain no profile payload; shared 8-slot capacity and 6h aging; no automatic retry; authoritative `GET /api/profile` reconciliation; distinct profile_update blocked while unresolved; no private values in storage or diagnostics.
24. Open verification gate and private-result confirmation: no continuity-form dispatch/application while gate closed or `confirmedSeq != verificationSeq`; the latest accepted verification begun after one or more private results arrived releases every eligible private result that arrived before it began (batch release, no per-result verification required); a verification begun before a result arrived cannot release it; superseded outstanding verifications do not hold the gate and cannot delay release.
25. Cleanup authorization and scope: §8.2(6) governs every case. Verify warm cleanup of the affected prior confirmed generation under §8.2(6)(a)–(b) and cold-start cleanup without a prior in-memory confirmed generation under §8.2(6)(e). Failed owner, continuity or schema validation alone is a withhold-only outcome. Verify that markerless older backends, `continuity_unavailable`, temporary failure, superseded verification, `409` alone, unconfirmed responses and cleanup failure leave storage intact.
26. Cold-F5 restoration of matching namespaces: on cold F5/fresh page the gate starts closed; first valid accepted `/auth/me` 200 with marker G opens gate/sets `confirmedSeq=seq`; after expiry processing only `hh.v2.<G>.pending`/`.mutations` passing owner/provenance/schema restore (ordinary read-only, eligible bound marked-key, deliberate Shopping etc.) and never auto-dispatch; other namespaces are not restored/disclosed.
27. Cold-F5 cleanup under §8.2(6)(e): verify cleanup of definitively foreign known v2 namespaces and removal of the known `hh.pending.v1` key when independent continuity evidence is absent, without reading, restoring or rebinding its payload. Matching v2 namespaces, malformed or unknown keys and unrelated keys are preserved. Temporary, markerless and superseded outcomes only withhold.
28. Latest accepted verification batch release and superseded outstanding gate: one latest accepted verification begun after several private results arrived releases all eligible results that arrived before it began; superseded outstanding verifications do not hold the gate, delay release, advance `confirmedSeq` or authorise cleanup.
29. Paired expiry — ordinary pending: full ordinary pending expires to `uncertainty` retaining `intent:"ordinary"` only as minimal non-private discriminator (no text, baseline, selection, key, consent, continuity, protocol); slot retained; ordinary conflict predicate applies (distinct new ordinary question requires ordinary prerequisite); bound recovery/corrected same-key bound consent unaffected; no dispatch authority.
30. Paired expiry — bound pending: full bound pending expires to `uncertainty` retaining `intent:"bound"` only (no selection, text, baseline, key, consent, continuity, protocol); slot retained; ordinary fresh-question prerequisite not imposed; no bound-to-ordinary fallback; no same-key recovery available from aged indicator; no conflict scope broadened; no dispatch authority.

---

## 12. Mixed-version, rollback and Reader-disabled compatibility

### 12.1 Backend/browser and request-form combinations

The `string-v1-continuity` form is a distinct negotiated form. `string-v1` behavior is preserved unchanged, and legacy behavior remains unchanged.

| Combination | Behavior |
|---|---|
| Legacy/legacy | Existing; aliasing risk. No continuity form. |
| New client / legacy backend | Continuity form negotiation is ignored; JSON body guard `"string-v1-continuity"` and `s2~` path guard are rejected by older strict legacy and legacy UUID parsing before side effects; reads lack `X-HH-Identity-Format-Applied: string-v1-continuity` and are rejected unconfirmed. Profile routes are outside older negotiation: `GET /api/profile` may return an unconfirmed `200`; `PATCH /api/profile` rejects the unknown `identity_format` root member with `400 invalid_request` before any profile change (unconfirmed). An unconfirmed write remains ambiguous, not proof of refusal; client withholds state without destructive cleanup, restores nothing, writes no continuity record, never retries/downgrades automatically and reconciles only through confirmed authoritative reads; its own-token string-v1 compatibility remains for the old artifact's mode. |
| New client / old `string-v1`-only exact backend | On covered routes continuity-form negotiation returns `400 unsupported_identity_format` at negotiation before route processing, `X-Expected-User`, body/path guard or side effect, with no applied `string-v1-continuity` confirmation. Profile-route exception: `GET /api/profile` may return an unconfirmed `200`; `PATCH /api/profile` rejects the unknown `identity_format` root member with `400 invalid_request` before any profile change (unconfirmed). `string-v1` requests continue unchanged. Client enters continuity-unavailable fail-closed mode: withholds state without destructive cleanup, no continuity storage/restoration/continuity-bearing write, unconfirmed writes ambiguous, no automatic downgrade/replay. |
| New client / continuity-capable backend | Both forms accepted; selected applied token echoed (`string-v1` or `string-v1-continuity`); continuity form requires matching marker guard and obeys §8.2 and §12.5. |
| Old `string-v1` client / continuity-capable backend | `string-v1` behavior is preserved exactly: no marker header required, no continuity storage, responses carry `string-v1` applied as before. |
| Backend change after capability | A continuity-form mutation service change rejects the continuity form before side effects (`unsupported_identity_format`, guard refusal or unconfirmed response); no fallback or auto replay. |
| Commit then lost/downgraded/malformed response | Unknown; preserve/block/reconcile. Ordinary turn read-only; bound only marked-key recovery of §10.11; Shopping deliberate ledger recovery of §11.6. |
| Rollback while exact UI open | Continuity-capable rollback artifact may support reads/safe recovery only after independent continuity verification; a non-continuity exact artifact preserves `string-v1` compatibility but offers no continuity-aware restoration or continuity-bearing mutation; non-exact artifact blocks guarded writes/suspends exact functions. |
| Inconsistent backends | With inconsistent backend evidence, withhold state without merging or cleanup. Any subsequent cleanup follows §8.2(6). Capability unavailable for new continuity-form writes until fresh confirmed read; a new read says nothing about a preceding write. Mixed replicas/key material fail closed on marker mismatch, never silently accept. |
| Attachment media route (excluded) | `GET /api/attachments/{attachment_id}` remains cookie-authenticated read-only bytes for both old and new; image element sends no custom header; it requires no marker/form and never supplies continuity evidence; ownership from cookie only with same 404 for other owner/expired/malformed; on session replacement/logout/auth loss the page removes rendered attachment DOM and ignores late load/error events; actual browser evidence required (§3.12.1). |
| Profile routes | Legacy and `string-v1` profile requests behavior unchanged. Continuity-form `GET/PATCH /api/profile` follow §3.12; PATCH requires root guard value `string-v1-continuity`. Older legacy and older `string-v1` exact profile routes are outside older negotiation/register: `GET /api/profile` may return an unconfirmed `200`; `PATCH /api/profile` rejects the unknown `identity_format` root member with `400 invalid_request` before any profile change (unconfirmed). Profile PATCH ambiguity uses the `profile_update` mutation-recovery record (Owner decision R3-OD-01 ACCEPTED for design only), shared capacity/aging, no private payload, authoritative GET reconciliation, no automatic retry. |

### 12.2 Legacy mutation behavior

Ordinary chat/turn recovery: header alone distinguishes neither; guard fails strict body before submit. Fresh bound/consent: strings fail legacy int; numeric rewrite may be different operation; same guard. Conversation create/title: extra root key rejected; unknown creation relists/ambiguity. Favorite save/edit: string id rejected; numeric may save/edit; guard rejects; reconcile exact source/version; never overwrite newer. Shopping creation: message strings fail; Favorite source legacy-valid; guard rejects; keep key/payload/ledger. Shopping edits/items: guard rejects; reconcile resource state; no append retry. Deletes: guarded outer UUID fails path; confirmed read may establish absence, not attribution. Profile/logout/Telegram outside. Continuity-form requests carry the distinct guard values and are rejected before side effects by older artifacts; no legacy fallback or resend.

### 12.3 Paired assets and mixed-version evidence (OD-05)

Paired HTML shell/controller/JavaScript generation compatibility is a **mandatory WP-2 acceptance requirement**. A mismatched bootstrap fails before exact-dependent mutation dispatch. Mechanism (generation id/versioned refs) is WP-2. ETags/`no-cache` revalidate on later load but cannot change a running tab. WP-3 preserves/regression-tests. Stale legacy tab high-ID behavior is a separate release adjudication.

**All 15 closed mutation classes requiring mixed-version and rollback evidence (numbered in §3.12.2).** 1 conversation create; 2 conversation title; 3 conversation delete; 4 ordinary turn submission; 5 bound turn submission; 6 Favorite save; 7 Favorite edit; 8 Favorite delete; 9 Shopping-list create; 10 Shopping-list status; 11 Shopping-list delete; 12 Shopping-item add; 13 Shopping-item edit; 14 Shopping-item delete; 15 profile update. For every class evidence must show on actual artifacts: (a) older legacy rejects/does not mutate before side effect (strict body or legacy UUID) with unconfirmed response; (b) older `string-v1` exact rejects `string-v1-continuity` at negotiation with `400 unsupported_identity_format` before route/expected-user/body/path guard/side effect and no applied confirmation for the 14 covered classes; profile-route exception: older `string-v1` exact and older legacy ignore identity headers on `GET/PATCH /api/profile`, `GET /api/profile` may return an unconfirmed `200`, and `PATCH /api/profile` rejects the unknown root member with `400 invalid_request` before any profile change (unconfirmed); (c) old `string-v1` client against new backend unchanged; (d) new client against old backend withholds without destructive cleanup, fails closed, treats unconfirmed writes as ambiguous, no retry/downgrade as `string-v1`/legacy; (e) backend change after capability rejects before side effects; (f) same-class string-v1 behavior/catalogue preserved. Reads require unconfirmed-response rejection where older servers respond. The excluded attachment media route (ownership/stale DOM/browser evidence §3.12.1) and unchanged Telegram link/unlink routes are documented exclusions with no mutation coverage claimed. Unconfirmed writes remain ambiguous, not proof of refusal.

### 12.4 Tiered rollback

**Session continuity is a precondition, not an inference from the account UUID.** A matching `user_id` (and even an identical `session_expires_at` string) is necessary but not sufficient. Continuity is evidenced exclusively by the session continuity marker of §12.4.1 through the negotiated `string-v1-continuity` form, with an open verification gate and `confirmedSeq` equal to the latest begun verification at dispatch and application. Where continuity fails closed, prior private state is not restored or disclosed and in-flight results for the prior session are withheld/invalidated. Markerless or malformed responses from older backends, `continuity_unavailable`, temporary failures and superseded outcomes withhold state without destructive cleanup. Cleanup authorization and scope follow §8.2(6). Warm replacement or auth loss is scoped to the affected prior confirmed generation. Cold-start cleanup follows §8.2(6)(e) when there is no prior in-memory confirmed generation and preserves matching v2 namespaces and unrelated keys.

**Level 1 continuity.** A continuity-capable exact artifact permits compatible recovery only after authorization and matching session continuity; owner and pending identity remain scoped to the confirmed session generation. A `string-v1`-only artifact is not Level 1 qualified for continuity-aware state; it preserves its own `string-v1` compatibility with continuity storage disabled.

**Level 2 emergency safety.** The artifact may lack exact support. Controlled cleanup under §8.2(6)(d) of known private namespaces, including continuity-scoped v2 pending and mutation stores and legacy v1, is required before the affected tab uses the incompatible legacy frontend. It must not be assumed that legacy JavaScript clears newer namespaces; inert is not deleted; loss is accepted as the emergency trade-off, not failure. An artifact that cannot guarantee cleanup is not qualified; no claim of remote cleanup of unavailable/non-cooperating tabs is made.

**F5 preservation and stop condition.** The accepted same-tab F5 restoration requirement is preserved and is met during a live unchanged session generation by the §12.4.1 marker. If marker implementation or verification cannot establish both privacy-safe continuity and the required same-tab restoration, WP-2 stops and presents the precise incompatibility for Owner adjudication; it must not silently remove F5 restoration or broaden auth/global browser management without approval. Both tiers require verification and Owner authorization; only a potential Level 1 candidate is identified; no intermediate deployment.

### 12.4.1 Session continuity marker, independent key material and continuity-aware form (U-17 Option A; U-17 R2 OD-01..OD-04; F01..F03, F06)

**Status.** Owner-adjudicated technical design, Owner accepted as R8 on 2026-12-24 under the bounded KHD-74 amendment (KHD-76); the amendment is accepted at the normative/documentary level and IA-F03 is CLOSED at that level; implementation and server U-17 work are not authorized. Separate server implementation authorization remains mandatory; KHD-75 is unchanged; all seven release gates remain open.

**Independent key material (OD-03, F03).** Marker derivation uses its own server-side key material and never the cookie authentication verifier, session token, `token_hash`, account UUID, password/pepper, provider secret or database credential. Two settings are required together to enable the continuity form (design-only configuration expansion): `HOUSE_HELPER_SESSION_CONTINUITY_KEY_ID` matching `[a-z0-9][a-z0-9_-]{0,15}`, and `HOUSE_HELPER_SESSION_CONTINUITY_KEY`, unpadded base64url of exactly 32 CSPRNG random bytes (256 bits), never derived from another secret, committed or logged. Either both are unset (continuity form unavailable) or both set and valid; partial/malformed configuration refuses startup without printing key material. Unset: `string-v1-continuity` negotiation returns `503 continuity_unavailable`, `/auth/me` omits `session_continuity`, legacy/`string-v1` unaffected. The key configuration is design-only and requires the separate implementation authorization.

**Canonical derivation (F03).** For an authenticated live session row: `message = ASCII("hh.session-continuity.v1\0") || ASCII(key_id) || 0x00 || uuid_bytes(session.id) || uuid_bytes(session.user_id)`; `mac = HMAC-SHA-256(key = continuity_key_bytes, message)`; `marker = "c1." || key_id || "." || base64url_nopad(mac)`, where `uuid_bytes` is the 16-byte canonical big-endian UUID and `base64url_nopad` is RFC 4648 URL-safe without padding. Exact grammar `c1\.[a-z0-9][a-z0-9_-]{0,15}\.[A-Za-z0-9_-]{43}`. Encoding is canonical and unique: no hex/base64 variants, case folding, whitespace, padding, length variants or alternate UUID byte order is accepted. Deterministic for the same session row/key across requests, processes and restarts; every new session row has a new `session.id`/marker. Neither cookie token, `token_hash`, raw `sessions.id`, reversible encoding nor any auth value; stable until key rotation changes live markers.

**Constant-time comparison and duplicate rejection (F03).** Server derives the expected marker from the cookie-authenticated live session and compares the full ASCII header value with `hmac.compare_digest` in constant time, no short-circuit on MAC bytes. Missing, repeated, comma/coalesced, whitespace-bearing, control-containing, non-canonical or malformed values → `400 invalid_request`, rejected before comparison. Well-formed unknown key id, different MAC or any inequality → `409 session_continuity_mismatch`. No failure path logs, echoes or persists supplied or expected marker.

**Replica consistency, restart stability, key rotation and redaction (F03).** Every serving replica must have identical key id/key material before the continuity form is enabled. Derivation reads no local clock, random source, process cache or replica-local state; mixed/misconfigured replicas fail closed (`409` or `503`), never accept each other's markers, and must leave service. Key configuration is persistent environment/secret configuration; ephemeral per-process key forbidden. Key rotation is coordinated cutover of all replicas to a new key id/key: live markers change, old markers fail `409`, the next `/auth/me` returns the new marker. A tab with a prior confirmed generation fails closed and cleans the affected prior generation under §8.2(6)(a) only after accepting the valid new marker. A cold start follows §8.2(6)(e). Old records are never restored. Dual-key acceptance and silent continuity across rotation are forbidden. Markerless/temporary/superseded outcomes never delete. Credential transport is preserved exclusively via the existing `Cookie` request header and `Set-Cookie` response header with unchanged cookie name/attributes/prefix/path/Domain; no new cookie is introduced. The marker and key are never logged by application or access logs, never in URLs, credential cookies, redirects, correlation ids, analytics or metrics, never copied onto marker or diagnostic surfaces, and **error responses** never contain or echo marker/key; the authenticated `GET /auth/me` 200 body remains the sole marker-delivery response. Marker responses are excluded from CORS exposure; reverse proxies forward `X-HH-Session-Continuity` unchanged and redact it from access logs; responses carrying marker/continuity confirmation are `Cache-Control: no-store`, `Referrer-Policy: no-referrer`.

**Non-authenticating semantics.** Derivation/check occurs only after `require_user`/`authn.authenticate` resolves a live session solely from the existing cookie. The marker is never authentication, identity, authorization, `X-Expected-User`, idempotency key, session, consent or login proof; no route admits an unauthenticated request because of it; a correct marker grants nothing beyond the cookie session's existing rights; logout/revocation/identity withdrawal/disablement/expiry/provenance/Origin/CSRF/cookie attributes behave unchanged. Marker without valid cookie is 401; wrong/malformed with valid cookie is a guard refusal with no side effect.

**Negotiated form and delivery (OD-01, F01).** `string-v1-continuity` form with applied `X-HH-Identity-Format-Applied: string-v1-continuity`, root JSON guard `"identity_format":"string-v1-continuity"`, bodyless-DELETE outer prefix `s2~`, exactly one `X-HH-Session-Continuity` header, closed register §3.12. `GET /auth/me` 200 returns `user_id`, `session_expires_at` and `session_continuity` (`c1.<key_id>.<43-character canonical base64url MAC>`) under existing no-store/no-referrer; 401/503, login/static/error and cookies carry none. Marker returned only for a live session with valid key configuration. No additional user interaction, login step, screen, prompt, consent, cookie, endpoint or dependency. Attachment media route excluded unchanged per §3.12.

### 12.5 Rollback privacy lifecycle (OD-02, F02)

The client generation, verification-sequence, `confirmedSeq`, open-gate, batch-release, superseded-gate, cold-F5 restoration/foreign-known cleanup, operation-identity, stale-success/stale-error and temporary-failure rules of §8.2 are normative here. A `/auth/me` response with a lower `verificationSeq` than the latest begun verification is superseded and decides nothing; only the greatest begun sequence updates `confirmedSeq`/generation. Cleanup authorization is governed exclusively by §8.2(6), including the cold-start exceptions in §8.2(6)(e). Previously sent, legitimately authenticated requests may complete under the old session; cancellation is not promised. A stale response is never applied to the replacement generation, never automatically resent, never re-keyed and never attributed to the replacement session.

| Event | Requirement |
|---|---|
| Confirmed current-generation logout | Cleanup of known private formats follows §8.2(6)(c). Invalidate state and in-flight results. |
| Confirmed account switch | Cleanup follows §8.2(6)(c). Invalidate state and in-flight results and prevent cross-account restoration. |
| Same-account logout then login | do not restore previous records merely because the UUID matches; new session row/new marker |
| Silent same-account session replacement **without an observed 401** | no restoration: old UUID match is not continuity; old generation invalidated; in-flight results discarded; for a tab with a prior confirmed generation, cleanup follows §8.2(6)(a); never restored/attributed to new generation; other/unknown namespaces untouched |
| Session replaced during an in-flight request — old-cookie request | A request already carrying the old cookie may be legitimately processed and complete under the old session (OD-02); if its response belongs to an old generation/verification it is discarded after the latest accepted verification begun after the result arrived shows a different generation; all in-flight results invalidated; never retries/attributes to new session; warm cleanup follows §8.2(6)(a)–(b). Cancellation is not promised. |
| Session replaced during an in-flight request — new-cookie request | The old page sends the old marker header while the browser now carries the new cookie; the server derives the new session's marker and refuses `409 session_continuity_mismatch` before any side effect; client closes gate, withholds, begins fresh verification; `409` alone never authorizes cleanup; no retry in new generation |
| Replacement after verification | For a tab with a prior confirmed generation, a fresh accepted `/auth/me` with a valid different marker or definite 401 at the greatest `verificationSeq` updates generation or auth state under §8.2, with open gate and `confirmedSeq == verificationSeq` where applicable. In-flight results are invalidated and cleanup follows §8.2(6)(a)–(b); temporary failure (network/timeout/5xx/malformed) holds without cleanup or inference; superseded response decides nothing; markerless older-backend 200 withholds without destructive cleanup; `continuity_unavailable` 503 withholds without cleanup; `409` alone is stale evidence only |
| Mixed full/aged records across generations | Previous-generation full and indicator records are not read, restored or disclosed and are withheld/inert, not eligible occupancy; any cleanup follows §8.2(6), including §8.2(6)(e) if there is no prior in-memory confirmed generation; capacity counts only current namespace |
| F5 / same-document restoration | process expiry for all records first; revalidate authorization, profile, Reader capability and marker; same-generation valid marker permits only the permitted restoration; otherwise fail closed |
| Duplicate/copied tab | a copied ordinary record is read-only and never safely resendable; both tabs may read only under the same valid generation; only an eligible bound turn may use marked-key recovery of §10.11 and only Shopping uses ledger safeguards; never generate a fresh key merely because a tab was copied; no ordinary same-key POST; capacity is same-tab, no cross-tab claim |
| Restoration from browser history | same continuity/expiry gate; Back/Forward never resends a question, never restores unproven private state and processes expiry before any restore |
| Mixed assets | paired bootstrap; mismatch fails before exact mutation; continuity form refused before side effects by older server |
| Level 1 rollback | continuity-capable exact artifact: compatible recovery after authorization and matching continuity; owner/pending identity; old `string-v1`-only artifact preserves its own mode but is not qualified for continuity state |
| Level 2 rollback | controlled cleanup of known private namespaces (continuity v2 and v1) under §8.2(6)(d) before incompatible interface use; loss accepted; artifact unqualified if cleanup cannot be verified |
| Return to exact-capable frontend | no auto restore without a valid matching marker and open gate/confirmedSeq; distinguish unknown outcome from missing evidence; cleanup follows §8.2(6), including §8.2(6)(e) if there is no prior in-memory confirmed generation. Cold-start cleanup preserves matching v2 namespaces and unrelated keys. |
| Duplicate/stale tabs | Any cleanup is limited to the affected tab’s accessible storage and must be authorized by §8.2(6). There is no remote cleanup of non-cooperating tabs. |
| Unavailable storage / cleanup failure / marker unavailable | runtime-only/fail closed; withhold/disclose; no continuity-bearing record written or record-requiring operation dispatched; no restoration/disclosure; no destructive cleanup |
| Temporary verification failure | gate stays closed; hold/withhold private state and in-flight results; no restore/apply, no clean/clear/delete, no replacement inference; retry with new `verificationSeq`; no dispatch until open gate |
| Marker malformed or missing on `/auth/me` 200 (markerless older backend) | gate stays closed; withhold all private state/restoration/disclosure and continuity-form work/results; leave namespaces inert and undeleted; disable continuity form; never fabricate or infer from UUID/expiry; no automatic downgrade |
| Superseded verification response | decides nothing; never advances `confirmedSeq`, opens gate, releases held results or authorizes deletion; superseded outstanding verification must not hold the gate; only greatest begun sequence consumed |
| Open verification gate / private-result batch release | no continuity-form dispatch/application unless gate open and `confirmedSeq == verificationSeq`; latest accepted verification begun after private results arrived releases every eligible private result that arrived before it began; a pre-arrival verification cannot release a result; superseded outstanding verifications do not hold the gate |
| Cold-F5 restoration of matching namespaces | cold F5/fresh page starts gate closed; first valid accepted `/auth/me` 200 with marker G opens gate/sets confirmedSeq; after expiry only `hh.v2.<G>.pending`/`.mutations` passing owner/provenance/schema restore; permitted states only, no auto dispatch; other namespaces withheld from restoration |
| Cold-F5 cleanup | With no prior in-memory confirmed generation, both cold-start cleanup cases are governed by §8.2(6)(e). Matching v2 namespaces, malformed or unknown keys and unrelated keys are preserved. Temporary, markerless and superseded outcomes only withhold. |
| Key rotation | coordinated; markers change; old markers fail closed; with a prior confirmed generation, the accepted valid new marker triggers cleanup under §8.2(6)(a). A cold start follows §8.2(6)(e); markerless/temporary/superseded never delete; no dual-key continuity |

Mechanism: marker derivation and guard require separate Owner-authorized server implementation; the client generation/cleanup gate is WP-2; artifact qualification A2-4; no global browser-session management; privacy not reduced to disclosure.

### 12.6 Reader-disabled lifecycle

See §10.8. Ordinary chat is independent; ordinary **ambiguous** recovery remains read-only regardless of the Reader flag; the exact protocol is independent; new bound admission is blocked; existing bound requests are not blocked by the flag but remain subject to all existing checks; completed retrieval and read-only status are available; terminal stays terminal; there is no bound-to-ordinary fallback. Continuity form and marker requirements apply to every continuity-bearing request regardless of Reader state; `string-v1` behavior is preserved.

---

## 13. Privacy, account isolation and storage

Owner-scoped identities and pending/ambiguity records; confirmed account switch seals prior state, with cleanup under §8.2(6)(c); `X-Expected-User` is personal data and never appears in URLs, logs or analytics; no-store responses; versioned, owner- and continuity-scoped namespaces.

Private recovery records retain only the closed per-record-type allowlist of §11.3 — notably the normalized pending question, original operation identity, exact source identity, immutable Shopping creation parameters/initial states with ingredient positions `0–99`, correlation fields, protocol and timestamps. They must **not** retain unnecessary cached recipe content, measure annotations, reusable consent, tokens or credentials. This is a minimum-necessary allowlist, not the withdrawn blanket prohibition that made approved recovery impossible.

`sessionStorage` is same-tab continuity, not an account-wide store; older assets do not clean new namespaces; Level 2 requires controlled cleanup under §8.2(6)(d) before incompatible use; residue is disclosed; no analytics export; two-account verification. Private v2 stores live only under `hh.v2.<marker>.pending` and `hh.v2.<marker>.mutations`; a minimal indicator carries no continuity field and is gated by its namespace. Unverified `hh.pending.v1` and nonmatching v2 namespaces are withheld without reading, restoration or disclosure. Legacy read-only association follows §11.1. Restoration is gated on the valid matching marker of §12.4.1 with an open verification gate and `confirmedSeq == verificationSeq` and fails closed without it. Cleanup is governed solely by §8.2(6), including §8.2(6)(e) when there is no prior in-memory confirmed generation. Markerless, unavailable, temporary and superseded outcomes withhold state without cleanup. There is no promise of remote cleanup. On cold F5 the first valid accepted marker G opens the gate and authorizes restoration only from matching `hh.v2.<G>.pending`/`.mutations` after expiry processing; matching v2 records and unrelated storage keys are preserved.

The continuity marker is a non-authenticating correlation value, not an authentication token, raw session id or bearer credential. Credential transport remains exclusively the existing session credential `Cookie` request header and `Set-Cookie` response header with unchanged cookie attributes; marker and diagnostic surfaces (`/auth/me` marker field, `X-HH-Session-Continuity` header, error responses, logs, correlation ids) never carry credential copies (cookie value, session token, its digest or raw sessions.id). The marker is never logged, never placed in a URL, credential cookie, redirect, analytics event or correlation id, and **error responses** never contain or echo the marker; the authenticated `GET /auth/me` 200 response remains the sole marker-delivery response. The independent continuity key is never printed, logged, stored in the application database or included in any response or error. Only the authenticated `/auth/me` response, the `X-HH-Session-Continuity` request guard and the private same-tab correlation/namespace carry the marker; proxies forward the guard unchanged and redact it from access logs.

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

Leading zero; decimal/exponent/sign/whitespace/Unicode digits/empty; raw JSON number at string field; S/B above 2^53−1; R 19 digits; F above 2^62; M above 2^63−1; `"position":"0"` (string position rejected); `"recipe_index":null` (null sentinel rejected). For the continuity form: missing/duplicate/coalesced/whitespace/control/non-canonical `X-HH-Session-Continuity` is `400 invalid_request`; a well-formed marker with unknown key id, wrong MAC or inequality is `409 session_continuity_mismatch`; `string-v1-continuity` without matching body/path guard is `400 identity_guard_required`; continuity form on an unavailable-key server is `503 continuity_unavailable`; an older response without `X-HH-Identity-Format-Applied: string-v1-continuity` is unconfirmed and rejected by the client.

### 14.12 Continuity-aware wire examples (fragments labeled)

`GET /auth/me` (live session, continuity key configured):

```json
{"user_id":"87654321-4321-4321-8321-cba987654321","session_expires_at":"2026-12-24T12:00:00+00:00","session_continuity":"c1.k1.AQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyA"}
```

Capability probe:

```http
GET /api/conversations?limit=1
X-HH-Identity-Format: string-v1-continuity
X-HH-Session-Continuity: c1.k1.AQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyA
X-Expected-User: 87654321-4321-4321-8321-cba987654321
```

```http
200 OK
X-HH-Identity-Format-Applied: string-v1-continuity
Cache-Control: no-store
Vary: X-HH-Identity-Format
```

JSON write (Shopping creation fragment; profile update uses the same root guard value):

```http
POST /api/shopping-lists
Idempotency-Key: shopping-7d1e
X-HH-Identity-Format: string-v1-continuity
X-HH-Session-Continuity: c1.k1.AQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyA
X-Expected-User: 87654321-4321-4321-8321-cba987654321
Content-Type: application/json

{"identity_format":"string-v1-continuity","source":"message",
 "conversation_id":"12345678-1234-4234-8234-123456789abc",
 "message_id":"4611686018427387904","recipe_index":0,
 "item_states":[{"position":5,"state":"at_home"}]}
```

Bodyless DELETE (outer list UUID guarded with `s2~`; item UUID unchanged):

```http
DELETE /api/shopping-lists/s2~12345678-1234-4234-8234-123456789abc/items/7a1c2e3f-4b5d-6e7f-8a9b-0c1d2e3f4a5b
X-HH-Identity-Format: string-v1-continuity
X-HH-Session-Continuity: c1.k1.AQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyA
X-Expected-User: 87654321-4321-4321-8321-cba987654321
```

Older exact server refusal of the new form (negotiation refusal, no applied confirmation):

```http
400 Bad Request
Content-Type: application/json
Cache-Control: no-store
Referrer-Policy: no-referrer
X-Correlation-ID: hh-0123456789abcdef
Vary: X-HH-Identity-Format

{"detail":"unsupported_identity_format","message":"Этот формат идентификаторов не поддерживается.","retryable":false,"correlation_id":"hh-0123456789abcdef"}
```

Continuity mismatch (post-selection exact refusal; exact wire message/retryability/headers):

```http
409 Conflict
Content-Type: application/json
Cache-Control: no-store
Referrer-Policy: no-referrer
X-Correlation-ID: hh-0123456789abcdef
Vary: X-HH-Identity-Format
X-HH-Identity-Format-Applied: string-v1-continuity

{"detail":"session_continuity_mismatch","message":"Сессия изменилась. Обновите страницу.","retryable":false,"correlation_id":"hh-0123456789abcdef"}
```

Continuity unavailable (post-selection exact refusal; no retry_after_seconds or Retry-After):

```http
503 Service Unavailable
Content-Type: application/json
Cache-Control: no-store
Referrer-Policy: no-referrer
X-Correlation-ID: hh-0123456789abcdef
Vary: X-HH-Identity-Format
X-HH-Identity-Format-Applied: string-v1-continuity

{"detail":"continuity_unavailable","message":"Проверка сессии сейчас недоступна. Попробуйте еще раз чуть позже.","retryable":true,"correlation_id":"hh-0123456789abcdef"}
```

Existing `string-v1` examples in §14.1, §14.5, §14.9 and §14.10 remain valid and unchanged. The attachment route `GET /api/attachments/{id}` is excluded from these examples: image element requests cannot carry custom headers; it remains cookie-authenticated read-only bytes with no continuity confirmation.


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

§6.5 corpus; Favorite versions; Shopping positions; reset width; legacy alias pair raw JSON; history fixtures with a duplicate recipe slot and a mismatched attachment identity. No unsafe numeric JavaScript authoritative fixture. Continuity fixtures: canonical marker grammar with valid key id and 43-character canonical base64url MAC; wrong key id/MAC; missing/repeated/coalesced/whitespace/control header; unavailable/partial/invalid key configuration; key rotation; replica mismatch; exact wire corpus for `invalid_identity_format`, `unsupported_identity_format`, `identity_guard_required`, `invalid_request`, `session_mismatch`, `session_continuity_mismatch`, `continuity_unavailable` messages/retryability/retry fields/headers/applied confirmation; refusal precedence matrix; old legacy and old `string-v1` artifacts per all 15 mutation classes including older profile GET unconfirmed 200 and older profile PATCH `400 invalid_request` unknown-root before any profile change; new client with old backend; old client with new backend; `string-v1-continuity` body guard, `s2~` path guard and profile root guard; unconfirmed write ambiguous; open verification gate/`confirmedSeq == latest begun` at dispatch/application; latest accepted verification batch release of every eligible private result arrived before it began; superseded outstanding verifications not holding gate; superseded verification responses/`confirmedSeq`; cold-F5 restoration of matching namespaces; cold-F5 authorized cleanup of definitively foreign known namespaces; conclusive cold-F5 removal of known `hh.pending.v1` key if independent continuity evidence absent without reading/restoring/rebinding payload (matching v2/unrelated keys preserved; temp/markerless/superseded only withhold); in-flight old-cookie/new-cookie/replacement-after-verification sequences with stale success, stale error, out-of-order response and temporary verification failure; markerless older-backend withhold without destructive cleanup; cleanup authorization/scope; expired-after-suspension processing; eight slots across pending and mutation stores; mixed full/aged containers including profile mutation; paired expiry ordinary/bound pending indicators with minimal intent discriminator and distinct conflict predicates; OD-04 distinct-creation hold/original dispatch/permitted same-key recovery; ledger miss first creation deliberate only; item position 5 round trip; profile PATCH ambiguity/authoritative GET/no payload/no retry (Owner decision R3-OD-01 ACCEPTED for design only); independent Telegram ordinary login with email unconfigured/disabled, invitation enrollment and ordinary login with the Bot API listener disabled; attachment ownership/stale DOM/browser evidence fixtures.

Every identity-bearing DTO and public error requires **raw HTTP shape assertions** (byte-level field types, optional/null/omitted presence, numeric-vs-string), owned by WP-1 using explicit request fixtures, **and** a **paired exact client decoder check** (the decoder accepts the valid shape and rejects each malformed variant before applying state), owned by WP-2 together with paired actual HTTP server/client conformance. WP-1 acceptance does not depend on the WP-2 client implementation, and the two proofs combine into the complete conformance proof. The conditional `retry_after_seconds`/`Retry-After`, optional `user_message_id`, consent `reset_boundary`, and the absence of `reset_boundary` on `recipe_boundary_unrepresentable` are part of the shape contract.

### 15.4 Test registration and candidate evidence

Scenario files are not evidence until the existing runner executes them. The wrapper `tests/test_web_ui_logic.py` discovers names through `tests/js/run_scenarios.js`, which loads only `tests/js/logic_scenarios.js`. New scenario modules must therefore be registered through one of those existing files (identified in the Scope allowlist as **conditional** paths) or a separately authorized wrapper change; creating an unregistered scenario file does not establish execution.

Acceptance evidence must record: test runner and environment; database dialect/backend; fixture identity; counts of passed, failed, errors and skips; baseline and candidate identity; candidate fingerprints; stage-specific evidence; focused and affected suites; independent audit; remediation; independent re-audit; and final regression on the accepted candidate. A skipped requirement is never counted as PASS. Owner-controlled Git and CI remain separate.

### 15.5 No execution

No verification executed here. U-12 remains outstanding. IA-01-R3 independently verified 13 of the 14 IA/IA-R1 findings; IA-F03 is **CLOSED at the normative/documentary level** by the Owner's R8 acceptance on 2026-12-24 (KHD-76), with **F03 and F05 CLOSED** unchanged and F01 (older profile exception), F02 (batch release/superseded gate/cold-F5 restoration & foreign-known cleanup), F04 (aged pending non-private discriminator/paired expiry) and F06 (Cookie/Set-Cookie credential transport, error-scoped marker non-disclosure, authenticated /auth/me delivery) corrected and accepted; the affected WP-2 storage requirements are FROZEN / OWNER ACCEPTED; Owner decision R3-OD-01 (profile PATCH mutation-recovery extension) is ACCEPTED for design only (implementation not authorized). WP-2 implementation and server U-17 work remain NOT AUTHORIZED; KHD-75 is unchanged; all seven release gates remain open. Server and client assertions map to gates in Scope §9.2 and Contract §15; no implementation is authorized.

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

These are accepted remediation obligations. IA-01-R3 independently verified 13 of the 14 IA/IA-R1 findings; IA-F03 was subsequently CLOSED at the normative/documentary level by the Owner's R8 acceptance on 2026-12-24 (KHD-76). No finding is waived or downgraded.

| ID | Severity | Original issue | Corrective requirement | Affected document/section | WP | Acceptance/evidence | Disposition | Remaining obligation |
|---|---|---|---|---|---|---|---|---|
| IA-F01 | **BLOCKER** | A confirmed GET cannot fence a later ordinary same-key POST; a purged row can admit a new turn. | IA-F01-OD-01: read-only ordinary recovery; no prior-GET admission proof; bound marked-key recovery only; no new admission mechanism. | Contract §10.10–§10.11, §11.2, §11.7–§11.8, §12.6; Architecture §8.2–§8.4; Scope WP-1/2/3 | WP-1/2, WP-3 bound UX | GET-then-purge, wrong text/owner/protocol, bound absent row, no provider call | **VERIFIED (IA-01-R3)** | Runtime recovery tests; independent re-verification |
| IA-F02 | **MAJOR** | Ambiguous expiry predicate; implicit user-message join; retention deadlines conflated. | Exact owner+conversation+key join by retained `user_message_id`, role `user`; separate strict turn/user/assistant expiries; answer ID addressable only while retained. | Contract §10.2, §10.5, §10.7, §10.9; Architecture §8.2; Scope WP-1 | WP-1/2 | Independent expiry fixtures, wrong role/join/missing answer, M maximum | **VERIFIED (IA-01-R3)** | Conditional helper authorized separately; runtime evidence |
| IA-F03 | **MAJOR** | Shopping recovery optional; blanket content ban; overlap rules underspecified. | Mandatory same-tab Shopping recovery; closed field allowlist; 6 h→indicator; 8 same-tab slots; pre-dispatch reservation; resource-specific overlap; ledger first-creation/replay/mismatch/tombstone. **R2/R3/R4:** F03 and F05 CLOSED and preserved; R4 corrects F01 (older profile exception: GET unconfirmed 200/PATCH 400 invalid_request before any profile change), F02 (latest accepted verification batch release; superseded outstanding verifications do not hold gate; cold-F5 restoration/foreign-known cleanup), F04 (aged pending minimal non-private intent discriminator; paired expiry; no payload/key/dispatch authority; no conflict broadening), F06 (Cookie/Set-Cookie credential transport; error-scoped marker non-disclosure; authenticated /auth/me delivery; no credential copies on marker/diagnostic surfaces). | Contract §3.12, §4–§8, §11–§13, §14.12, §15; Architecture §7.5, §8.3, §9.4–§9.5; Scope WP-2 and §9.2 | WP-2; separate server authorization | Capacity/expiry/allowlist/conflict/ledger/continuity/refusal/browser fixtures | **CLOSED at the normative/documentary level — R8 Owner accepted 2026-12-24 (KHD-76); F03/F05 CLOSED unchanged; F01/F02/F04/F06 corrected and accepted** | WP-2 implementation and server U-17 work NOT AUTHORIZED; R3-OD-01 ACCEPTED for design only; storage/runtime/browser/refusal tests remain for the separate implementation authorization gates; bounded KHD-74 amendment accepted (KHD-76); separate server implementation authorization required; KHD-75 unchanged; seven release gates open |
| IA-F04 | **MAJOR** | UUID/expiry do not prove uninterrupted session; legacy cleanup assumed. | UUID necessary not sufficient; fail closed without continuity; cleanup/invalidations; no remote-cleanup claim; Level 2 unqualified without verified cleanup; preserve F5 and stop/escalate if incompatible. | Contract §3.10, §8.2, §12.4–§12.5, §13; Architecture §7.5, §9.4; Scope WP-2/3/A2-4 | WP-2/3; A2-4 qualification | Same-account replacement, F5, copied tab, history restoration, mixed assets, Level 1/2 | **VERIFIED (IA-01-R3)** | Continuity mechanism and artifact qualification |
| IA-F05 | **MAJOR** | Incomplete wire registry: recipe/consent shape, Shopping discriminators, Recipe Read omissions, retry fields, assistant attachments. | Complete method/direction/placement/presence registry; null rejection; tuple equality; `source`/`source.kind`; default measure omission; conditional retry fields; remove assistant attachments; raw shape + decoder checks. | Contract §3.1, §3.4–§3.9, §5.3, §15.3; Scope WP-1 | WP-1/2 | Raw-byte HTTP + paired decoder assertions | **VERIFIED (IA-01-R3)** | Actual route tests |
| IA-F06 | **MAJOR** | Exact decoder could reuse permissive legacy normalization. | Ascending distinct IDs; strictly decreasing cursors; cursor=oldest; exact comparison; turn roles/order; unique positions; safe attachment URL/UUID; reject before applying state. | Contract §9.2–§9.3, §8.4; Scope WP-1/2/3 | WP-1/2, WP-3 regression | Malformed DTO/order/attachment fixtures | **VERIFIED (IA-01-R3)** | Decoder tests; browser evidence |
| IA-F07 | **MAJOR** | Proxy qualification assigned to both WP-1 and A2-4; AC-11 over-defers. | WP-1 local decode/guard + actual legacy rejection + isolated DB; WP-2 actual mixed versions + pairing + privacy; A2-4 proxy/artifact; Production outside local prerequisites. | Contract §15.2; Architecture §11; Scope §5.3/§5.7/§5.9, §10.4 AC-11 | WP-1/2/A2-4 | Local HTTP/DB; mixed-version; proxy | **VERIFIED (IA-01-R3)** | Actual artifact/environment evidence |
| IA-F08 | **MAJOR** | Amendment rows cite broad frozen clauses; some material amendments unnamed. | Precise original section, replacement, reason, surviving guarantees for mobile presentation, v1.1 transport, A2-1 transport, A2-2 DTOs/freshness, normal capability read, decomposition, Option A prerequisites. | Architecture §2.3–§2.4; Contract §1.5 | All WPs | Clause-by-clause inspection | **VERIFIED (IA-01-R3)** | Owner pre-freeze amendment review |
| IA-F09 | **MAJOR** | Profile save outcomes, consent equality and navigation wording underspecified. | Success/rejection/ambiguous transitions; bounded resume; `recipe.message_id <= reset_boundary`; supplied consent validated post-reset; consecutive-only duplicate suppression. | Architecture §7.4, §7.7, §7.9; Scope WP-3 AC-05/21/22 | WP-3 | Consent equality, stale consent, save-outcome, navigation fixtures | **VERIFIED (IA-01-R3)** | Rendered/freshness evidence |
| IA-F10 | **MAJOR** | "Safe removal" had no observable rule. | Confirmation bound to captured UUID + exact source + owner/session/operation; no re-resolution; stale confirmation invalidation; reconcile unknown delete only against captured UUID; no new DELETE semantics. | Architecture §7.8; Contract §3.8; Scope WP-3 AC-11/25 | WP-2/3 | Adjacent position, replacement Favorite, stale confirmation, ambiguous delete | **VERIFIED (IA-01-R3)** | Rendered workflow evidence |
| IA-F11 | **MAJOR** | Missing decision crosswalk; misleading AC mappings; scenario registration not evidenced. | Decision→WP crosswalk; corrected AC-01…AC-14 mappings; 66-criteria review; runner/dialect/fixture/counts/baseline/fingerprints; registration through `run_scenarios.js`/`logic_scenarios.js`; skipped ≠ PASS. | Scope §10.4, §12; Contract §15.4; Architecture §12 | All WPs | Traceability audit + candidate evidence | **VERIFIED (IA-01-R3)** | Actual execution and independent audit |
| IA-F12 | **MINOR** | Wire examples wrong (`/history`, key in JSON, `server_key:null`, stale consent code, formal Russian, stale BigInt cross-ref). | Registered `/messages`; key in HTTP header; omit absent `server_key`; correct consent code/copy; informal singular, no `ё`; correct arithmetic reference; label fragments. | Contract §10.5, §11.3–§11.4, §14.5–§14.11, §6.6 | WP-1/2 documentation | Example inspection + fixture validity | **VERIFIED (IA-01-R3)** | None independent of the related normative findings |

**Total findings: 8 IPD + 6 TEYA-IPD + 11 TEYA-DL + 12 IA + 2 IA-R1 = 39**, identifiers and severities preserved. No finding was closed by the R5 documentary treatment described here; the later Owner R8 acceptance on 2026-12-24 (KHD-76) closes IA-F03 at the normative/documentary level. IA-F01's original admission BLOCKER is closed independently at the documentary level, while its residual wording and runtime obligations remain; IA-F07 is verified for its original finding; IA-F08's substantive amendment boundaries are verified, with the R4 pinpoint corrections applied. IA-01-R3 independently verified R5-C01 and R5-C03 and 13 of the 14 IA/IA-R1 findings; R5-C02 is IA-F03 (**MAJOR**), with the three corrections transcribed in Scope §9.1; IA-F03 is CLOSED at the normative/documentary level (KHD-76) and the affected WP-2 storage requirements are FROZEN / OWNER ACCEPTED; no finding is waived or downgraded.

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
| U-17 | OWNER-ADJUDICATED TECHNICAL DESIGN (Option A; R2 OD-01..OD-04) — R8 OWNER ACCEPTED 2026-12-24 (KHD-76); IA-F03 CLOSED AT NORMATIVE/DOCUMENTARY LEVEL; F03/F05 CLOSED UNCHANGED, F01/F02/F04/F06 CORRECTED AND ACCEPTED; WP-2 STORAGE FROZEN / OWNER ACCEPTED; WP-2 IMPLEMENTATION AND SERVER U-17 WORK NOT AUTHORIZED | continuity-aware form `string-v1-continuity` and independent-key non-authenticating session continuity marker (§12.4.1); F03/F05 closed design preserved; R8 accepts F01/F02/F04/F06 corrections; Owner decision R3-OD-01 ACCEPTED for design only (profile PATCH mutation recovery retained); Telegram primary, email magic link optional; F5 restoration preserved; bounded KHD-74 amendment accepted (KHD-76); separate server implementation authorization mandatory; KHD-75 unchanged; seven release gates open; WP-2 stop remains if properties cannot be verified |
| U-18 | IA-F03 CLOSED AT NORMATIVE/DOCUMENTARY LEVEL (R8 OWNER ACCEPTED 2026-12-24, KHD-76); OTHER IA/IA-R1 FINDINGS VERIFIED BY IA-01-R3 | IA-F01…IA-F12 remediated in R3/R4/R5; IA-01-R3 verified 13 of 14; IA-F03 closed at the normative/documentary level by R8 Owner acceptance (KHD-76); no finding waived or downgraded |
| U-19 | OPEN IMPLEMENTATION PARAMETER | scenario registration path (`run_scenarios.js`/`logic_scenarios.js`) conditional allowlist |
| U-20 | RELEASE-ONLY DECISION | stale legacy-tab high-ID policy; rollback artifact qualification |

**REQUIRED OWNER ADJUDICATION(S):** stale legacy tab high-ID release risk; U-12 evidence authorization; final U-10 values; any Level 2 artifact qualification blocker; any U-17 continuity marker implementation or verification blocker; **R3-OD-01 (profile PATCH mutation-recovery extension) is ACCEPTED for design only (2026-12-24): `PATCH /api/profile` remains in the continuity register with the shared mutation-recovery lifecycle; implementation remains not authorized.** R8 is Owner accepted on 2026-12-24 (KHD-76): IA-F03 is CLOSED at the normative/documentary level and the affected WP-2 storage requirements are FROZEN / OWNER ACCEPTED; F03/F05 CLOSED unchanged and F01/F02/F04/F06 corrected and accepted; the bounded KHD-74 amendment is accepted; separate server implementation authorization remains mandatory; WP-2 implementation and server U-17 work NOT AUTHORIZED; KHD-75 undisturbed; all seven release gates open.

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

This section records the staged-freeze preparation and the Owner's bounded acceptance. The WP-1 normative requirements are frozen; no implementation effect follows. At KHD-74 the WP-2 storage portion remained unfrozen; under the bounded KHD-74 amendment accepted by the Owner on 2026-12-24 (KHD-76), the affected WP-2 storage requirements are FROZEN / OWNER ACCEPTED and IA-F03 is CLOSED at the normative/documentary level; WP-2 implementation and server U-17 work remain NOT AUTHORIZED; KHD-75 is unchanged; all seven release gates remain open.

**Owner governance decision OG-01 (gate timing only).** The Owner approves separating the WP-1 normative freeze from the outstanding WP-2 client-storage specification. OG-01 changes only the timing of the documentary gate for IA-F03. It is not final normative freeze acceptance, source-implementation authorization, a waiver of any independent finding, or release approval. IA-F03 was **MAJOR and OPEN** at OG-01; its independent closure and Owner acceptance remain mandatory before WP-2 implementation and were subsequently satisfied at the normative/documentary level by the Owner's R8 acceptance on 2026-12-24 (KHD-76). OG-01 is recorded separately, is not one of the 43 accepted substantive decisions, changes none of them, and carries no KHD number. The authoritative boundary, the three obligations and the dependency check are in Scope Lock §9.1.

**Owner acceptance (2026-12-03).** The Owner accepted the WP-1 bounded normative freeze (`OWNER ACCEPT — WP-1 BOUNDED NORMATIVE FREEZE`), recorded as **KHD-74**. The accepted scope is exactly the WP-1 normative boundary in Scope §9.1.B: WP-1 normative requirements are **FROZEN / OWNER ACCEPT**; at KHD-74 the WP-2 storage portion was **NOT FROZEN** (IA-F03 was MAJOR and OPEN; subsequently FROZEN / OWNER ACCEPTED and CLOSED at the normative/documentary level by the Owner's R8 acceptance on 2026-12-24, KHD-76); implementation, persistence-helper modification, migration, activation, deployment and release remain **NOT AUTHORIZED**; the A2-3 package remains **NOT IMPLEMENTED / NOT RELEASED**. No finding is waived or downgraded. The freeze attaches only to those accepted normative requirements; traceability and historical evidence records are not thereby made immutable implementation requirements. This is Owner normative acceptance only; it is not source-implementation authorization, implementation acceptance or Production release authorization.

**WP-1 accepted boundary.** The accepted clauses are listed in Scope §9.1.B. They comprise the verified wire registry (§§2–§7, including §3.5, §3.9 and the 21-route register), the server error and retention contracts (§§5, §10), guarded mutation (§7) and the exact-only read-only projection (§§10.1–§10.11, with the §10.9 helper subject to separate explicit modification authorization). Server admission, immutable binding, consent, both persisted ceilings, retention, the Shopping ledger and all legacy guarantees are preserved. No new client implementation work is assigned to WP-1.

**Excluded WP-2 storage portion at KHD-74 — now FROZEN / OWNER ACCEPTED under the bounded KHD-74 amendment (2026-12-24, KHD-76).** §11.2, §11.3, §11.4, §11.5, §11.5.1 and §11.8 items 3 and 5 were not frozen at KHD-74; the precise list is in Scope §9.1.C. Under the bounded KHD-74 amendment they are **FROZEN / OWNER ACCEPTED** and IA-F03 is **CLOSED at the normative/documentary level**; WP-2 implementation and server U-17 work remain NOT AUTHORIZED; KHD-75 is unchanged; all seven release gates remain open. The legacy v1 rule of §11.1, the governing prerequisite of §10.11, the independently verified ordinary read-only, guarded bound and Shopping ledger semantics, eight same-tab slots, privacy, no automatic resend and the immutable-payload constraints remain mandatory. No client storage implementation, workaround or reliance on the unresolved schema is authorized.

**Bounded dependency check.** No WP-1 clause or criterion in Scope §9.1.B reads, validates or depends on the same-tab v2 record schema. The server ledger and the conditional server-side read-only helper are independent of it. No unresolved IA-F03 requirement is needed for WP-1 implementation or acceptance; an implementation-time dependency is a stop condition, not a blanket independence claim.

**Bounded KHD-74 amendment — Owner acceptance of R8 (2026-12-24, KHD-76).** The Owner accepted R8 on 2026-12-24. IA-F03 is CLOSED at the normative/documentary level and the affected WP-2 storage requirements (§11.2–§11.8 as listed in Scope §9.1.C) are FROZEN / OWNER ACCEPTED. All six finding dispositions are recorded: F01 (older profile-route exception), F02 (latest accepted verification batch release; superseded outstanding verifications do not hold the gate; cold-F5 restoration/cleanup), F04 (aged pending minimal non-private `intent` discriminator/paired expiry) and F06 (Cookie/Set-Cookie credential transport, error-scoped marker non-disclosure, authenticated `/auth/me` delivery) corrected and accepted; F03 and F05 CLOSED unchanged. Owner adjudications OD-01..OD-04 (U-17 R2) and Owner decision R3-OD-01 (profile PATCH mutation recovery, design only) are preserved. WP-2 implementation and server U-17 work remain NOT AUTHORIZED; KHD-75 is unchanged; all seven release gates remain open; no finding is waived or downgraded.

---

**IA-F03 / U-17 R2 remediation proposal (applied through R8; Owner accepted 2026-12-24, KHD-76).** This proposal incorporates Owner adjudications OD-01..OD-04 (U-17 R2; distinct from original A2-3 OD-01..OD-07) and addresses the six independent-review findings F01..F06 as recorded in Scope §9.2. It does not alter KHD-74, KHD-75 or any accepted WP-1 requirement and does not authorize implementation, server work, tests, Git or CI; all seven release gates remain open. The Owner accepted R8 on 2026-12-24 (KHD-76): IA-F03 is **CLOSED at the normative/documentary level** and the affected WP-2 storage requirements are **FROZEN / OWNER ACCEPTED**; WP-2 implementation and server U-17 work remain **NOT AUTHORIZED**; separate server implementation authorization is required before any implementation; KHD-75 remains undisturbed.

**IA-F03 / U-17 R4 targeted corrections (applied as R8; Owner accepted 2026-12-24, KHD-76; IA-F03 CLOSED at the normative/documentary level).** Prepared against R3 patch SHA-256 `7fcc584ffec74b2c31a460866a31eae8304facfe064492103ef74c767d656c3b`. F03 and F05 are **CLOSED** and not reopened/redesigned; R4 corrects only F01 (older profile exception), F02 (latest accepted verification batch release; superseded outstanding verifications do not hold gate; cold-F5 restoration of matching namespaces and authorized cleanup of definitively foreign known namespaces; both acceptance cases added), F04 (minimal non-private intent discriminator in aged pending-turn indicators; paired expiry cases; no payload/key/dispatch authority; no conflict broadening) and F06 (existing Cookie/Set-Cookie credential transport preserved; no credential copies on marker/diagnostic surfaces; marker non-disclosure scoped to error responses; authenticated /auth/me marker delivery preserved). Owner decision R3-OD-01 ACCEPTED for design only retained; all Owner decisions, Telegram login requirements, KHD-74/KHD-75, credential cookie, legacy/string-v1 catalogue behavior, five-code UI exemption and all seven release gates preserved. IA-F03 is CLOSED at the normative/documentary level; the affected WP-2 storage requirements are FROZEN / OWNER ACCEPTED; WP-2 implementation and server U-17 work remain NOT AUTHORIZED; KHD-75 is unchanged; all seven release gates remain open; no implementation authorized.

*End of PP-01-A2-3 Exact Identity Protocol Contract v1.0 (R5) — WP-1 NORMATIVE REQUIREMENTS FROZEN / OWNER ACCEPT (2026-12-03, KHD-74) — WP-2 STORAGE PORTION (IA-F03) FROZEN / OWNER ACCEPTED (2026-12-24, KHD-76; IA-F03 CLOSED AT NORMATIVE/DOCUMENTARY LEVEL) — IMPLEMENTATION NOT AUTHORIZED — A2-3 PACKAGE NOT IMPLEMENTED / NOT RELEASED. R5 is a bounded residual documentary correction of the IA-01-R2 independent verification; this preparation is not an implementation authorization or independent closure.*
