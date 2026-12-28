# GF-02 / GF-03 — Garden Foundation Contract v1.0

**Record date:** 2026-12-28

**Baseline:** `main` @ `a0c6cc0`, CI #123 PASS.

**Status:** implemented in the working tree only — no commit, push, manual CI, migration or deployment. Pending independent Codex review and Owner/Teya acceptance.

**Authority:** Owner/Teya-approved Garden foundation scope based on GF-01 discovery. This contract records the bounded foundation only; it approves no Garden business logic, data model, migration, live provider adapter or production deployment.

## 1. Scope

GF-02 is this contract; GF-03 is its implementation. Included: an independent server-side Garden switch, the authenticated server route `/garden`, the Russian Garden shell titled «Сад и огород», reciprocal Kitchen ↔ Garden navigation, reuse of existing Fedya branding/authentication/shared UI, and a Garden-owned provider injection seam demonstrated by a synthetic offline fake. Excluded: Garden business logic, inventory/domain tables, migrations, Garden prompts, live/multimodal provider adapters, Telegram mirroring and deployment.

## 2. Switch — `HOUSE_HELPER_GARDEN_ENABLED`

- Independent of the Kitchen switches (`HOUSE_HELPER_STRUCTURED_RECIPES`, `HOUSE_HELPER_RECIPE_READER`); default **off** on `WebSettings` and in `load_web_settings`.
- Only `1`, `true`, `on`, `yes` (case-insensitive, surrounding whitespace ignored) enable it.
- Unset, empty, `0`/`false`/`off`/`no` and **any malformed value fail closed to off without refusing startup** (the value is never logged).
- Off/malformed: the Kitchen shell draws no Garden entry and `GET /garden` answers **404**.
- On: authenticated sessions of the explicitly enabled deployment get the Garden shell.

## 3. Route — `GET /garden`

Order of decisions in `house_helper/web/garden.py`:

1. Switch off/malformed → `404` (plain text, `Cache-Control: no-store`).
2. Signed out, no configured auth service, invalid/expired/revoked session → `303` to `/` (the existing sign-in flow; no redirect target is carried).
3. Authenticated session → `200` `text/html; charset=utf-8`, Russian shell with the shared page headers (`PAGE_HEADERS`: CSP, `no-store`, `nosniff`, `DENY`, same-origin referrer/COOP/CORP, `Content-Language: ru`).

Authentication reuses the existing session cookie and `AuthService.authenticate` (read-only single `SELECT`). The route writes no domain row and no schema change is introduced: Alembic head remains **`0015_recipe_context_binding`**. `GET` only; other methods answer 405.

## 4. Shell and navigation

- **Garden shell:** server-rendered, no scripts at all, no form, no inline style/handler, all references same-origin. Shared assets: `app.css` (shared tokens/branding/responsive rules plus the Garden layout rules), `icon.svg`, `fedya-portrait.webp`. Visible Russian interface: `<title>Сад и огород — House Helper</title>`, `<h1 id="garden-title">Сад и огород</h1>`, module-foundation placeholder that claims no unimplemented capability, and the reciprocal link `<a id="kitchen-link" href="/">Кухня</a>`.
- **Kitchen shell:** `render_shell()` keeps its public signature and output byte-for-byte unchanged (Garden off). `render_kitchen_shell(..., garden=True)` adds, only when the switch is on, the sidebar entry `<a id="garden-link" href="/garden">Сад и огород</a>` and `<script src="/static/garden-nav.js"></script>`. `garden-nav.js` is outside the Kitchen paired-asset mutation set; it performs no mutation, API call or storage access.
- **Draft warning:** `garden-nav.js` intercepts a normal left click on `#garden-link`; when `#composer-input` has non-whitespace text it asks `window.confirm` in Russian and calls `preventDefault()` on decline. Modified/non-primary clicks are not intercepted. It never reads or writes `sessionStorage`/`localStorage`/cookies and registers no unload handler, so the accepted continuity/recovery store is untouched; the browser's same-tab navigation preserves it for the return to Kitchen.

## 5. Isolation and provider seam

- Garden loads **no** Kitchen script (`app.js`, `chat-logic.js`, `identity.js`, `storage.js`, `reader.js`), makes no `/api/` call, accesses no Kitchen recovery storage and writes no domain data.
- Garden makes zero provider requests and performs no Telegram mirroring; `house_helper/web/garden.py` imports no provider, OpenAI or Telegram module.
- **Garden-owned seam:** `house_helper/garden/provider.py` defines the marker `GardenProvider` protocol with only a non-secret `provider_id`; no request/response/message/media/tool contract is fixed, so future multimodal Garden contracts remain open. `create_app(..., garden_provider=...)` stores the optional adapter on `app.state.garden_provider`; the foundation calls nothing on it and ships no live adapter. Tests inject `SyntheticOfflineGardenProvider` and verify the injection and zero accesses.
- Kitchen behavior when Garden is disabled is unchanged (shell equality pinned by test).

## 6. Acceptance evidence (offline)

`tests/test_web_garden.py` (39 cases) and `tests/js/run_garden_nav.js` (Node) cover:

| Criterion | Evidence |
|---|---|
| 1. Unset/OFF/malformed hides entry and denies access | switch tests, served-shell tests, 404 tests |
| 2. ON allows authenticated users | signed-in 200 test |
| 3. Signed-out returns to existing sign-in flow | 303 to `/` tests (no/invalid/revoked session) |
| 4. No Kitchen controller, recovery storage or domain writes | shell/route scans, SQL statement capture (SELECT only), Node storage-throw guard |
| 5. Draft warning preserves recovery contracts | Node confirm cases, no-storage guard test, unchanged Kitchen recovery code |
| 6. Zero live provider requests, no Telegram mirroring | fake never accessed, route/HTML scans |
| 7. Kitchen unchanged when Garden disabled | shell equality and served-page tests |
| 8. Schema remains 0015 | `HEAD_REVISION` assertion, no migration added |
| 9. Russian UI desktop/narrow | Russian shell assertions, shared responsive CSS rules, viewport meta |

Targeted offline re-run with the change: `test_web_garden.py` 39 passed; existing `test_web_ui.py`, `test_web_ui_assets.py`, `test_web_settings.py`, `test_web_boundary.py`, `test_assistant_identity.py`, `test_web_chat_wiring.py`, `test_web_reader_workspace.py` 384 passed; `test_web_ui_dom.py` 213 passed; `test_web_auth.py`/`test_web_chat_wiring.py`/`test_web_ui_assets.py` 334 passed.

## 7. Remaining limitations

- Foundation placeholder only: no Garden conversation, data storage, prompts, Telegram bot, provider integration or multimodal contract.
- No live provider adapter or Garden-owned provider call path exists yet; the seam is injection-only by design.
- No production deployment or flag activation; the Garden switch is not added to deployment configuration in this increment.
- Browser visual inspection on narrow/desktop screens was not performed as part of the offline test run; coverage is DOM/CSS/HTML contract tests only.
