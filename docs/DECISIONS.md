# House Helper — Decision register

**Compiled:** 2026-10-18 from owner-provided handoff. **These IDs are new index labels, not original ADR numbers.** Do not claim more precision than the source supports.

| ID | Decision | State / source |
|---|---|---|
| KHD-01 | Kitchen Helper prioritizes a real cooking Web MVP for the owner's mother, not a generic household platform. | ACCEPTED — Stage 2A summary |
| KHD-02 | All end-user UI, messages, recipe text and errors are in Russian. | ACCEPTED — Stage 2A summary |
| KHD-03 | Three equally important chat intents: ingredients, specific dish, free inspiration. | ACCEPTED — Stage 2A summary |
| KHD-04 | Multiple user conversations, durable history, device sync; each message expires after 365 days. | ACCEPTED product requirement; Web history and device sync DEPLOYED (REPORTED 2026-10-31). *[Updated 2026-10-24: the 365-day physical deletion is RELEASED as code in R4C-D2 (KHD-30); its systemd timer is installed on the technical deployment, and the first scheduled run is not yet verified.]* *[Updated 2026-10-25: the first scheduled run was verified and accepted; it found nothing expired.]* *[Updated 2026-10-27: the Web product part is released as code — history persists and conversations are listed under titles derived on reading (KHD-34); not deployed.]* *[Updated 2026-10-31: history and cross-device synchronization are deployed and inside the accepted Functional Alpha.]* |
| KHD-05 | Saved recipes and long-term preferences are separate from history and survive history cleanup. | ACCEPTED product requirement; favorites DEPLOYED; long-term preferences not built. *[Updated 2026-10-27: saved recipes are released as code (table `favorite_recipes`, migration `0007_favorite_recipes`, KHD-34), not deployed; long-term preferences are not built.]* *[Updated 2026-10-31: favorites are deployed and inside the accepted Functional Alpha; long-term preferences remain a P1 proposal (`docs/product/BACKLOG.md`, HH-ALPHA-01).]* |
| KHD-06 | Preference extraction distinguishes explicit preferences, justified hypotheses and one-off wishes; user corrections take precedence. | ACCEPTED product requirement; not implemented |
| KHD-07 | Shared User with independently approved Telegram OIDC and passwordless email identities; closed allowlist. No automatic merging. | ACCEPTED; backend pieces RELEASED |
| KHD-08 | Modular Python monolith; Telegram and FastAPI processes share transport-neutral core. | ACCEPTED architecture *[Updated 2026-10-28: the standalone `bot.py` is still its own process. For the Telegram bot that shares conversations with the Web, the process split is superseded by KHD-35: that bot runs inside the single Web process.]* |
| KHD-09 | SQLite, SQLAlchemy and Alembic, with explicit DB migration; no automatic migration on Web startup. | ACCEPTED architecture |
| KHD-10 | User ownership checks are server-side; `User`, `conversation_id` and `ConversationKey` are distinct; Web/Telegram histories not automatically unified. | ACCEPTED architecture *[Updated 2026-10-28: the last clause is superseded by KHD-35 and KHD-36 for a Telegram account that a person has explicitly linked: their Web and Telegram conversations are then one store. The rest of the row is unchanged and still binds: ownership stays server-side, and the three identifiers stay distinct. Nobody's history is unified with anyone else's, and an account that is not linked is answered with one fixed notice and nothing is stored.]* |
| KHD-11 | Absolute Web session expiration is 14 days; idle timeout deferred. | ACCEPTED for current release; later review deferred |
| KHD-12 | Email matching preserves case-sensitive local-part; lowercases only domain; legacy emails from pre-0004 must be independently reverified. | RELEASED R3B-2 correction |
| KHD-13 | No auto commit/push; independent Codex risk audit before explicit ACCEPT and separate release command. | ACCEPTED engineering workflow |
| KHD-14 | Product-level Web voice STT/TTS, per-step speech and graceful fallback belong to MVP. | ACCEPTED requirement; not implemented |

## Proposed / deferred — NOT approved implementation decisions

- **KH-FAV-TG-01 Telegram recipe favorites — IMPLEMENTED IN THE WORKING TREE 2026-11-06; NOT approved, committed, released or deployed:** an answer that carries structured recipes gets one inline `Сохранить рецепт` button (or one `Сохранить «<title>»` button per recipe when there are several). A click saves that one recipe through the existing `favorite_recipes` table and `persistence.favorites.save_favorite`; there is no new table, migration, configuration or provider call. The callback data names only `(message id, recipe position)`; the sender is resolved from the update, the user from the current Telegram link inside the saving transaction, and ownership from that user's own conversation. The owner has not reviewed or accepted this implementation; the state, test evidence and residuals are in `STATUS.md`, "Working tree — KH-FAV-TG-01 Telegram recipe favorites (IMPLEMENTED, NOT RELEASED)".
- **KH-FAV-TG-02 Telegram favorites browsing and command menu — IMPLEMENTED IN THE WORKING TREE 2026-11-06; NOT reviewed, committed, released or deployed:** `/favorites` opens the linked user's own saved recipes, read-only, through the existing `persistence.favorites.list_favorites` and `get_favorite`; there is no new table, migration or provider call. Titles are individual buttons in the newest-first order of `list_favorites` (ties by id), eight per page, with `fl:<page>` navigation and `fo:<favorite id hex>:<page>` opening; the detail is the favorite's current `content` (for a structured favorite: title, servings, ingredients and amounts, steps and notes, as the website shows it), split into Telegram-sized messages, with `◀ Назад к избранному` returning to the page it was opened from. The callback data is a name, never an authorization: the sender comes from the update, the user from the current Telegram link, `get_favorite` is asked with that user's id, and every send rechecks the tie under the binding lock; an unknown, foreign, deleted or malformed id is one fixed Russian notice. For a save, the user the click was authorized for is carried into the saving transaction as `expected_user_id`; the transaction resolves the tie again with the link held and refuses (`BindingChanged`, nothing read or written) when the two differ, and the persistent confirmation is sent on the owner that transaction validated — so an A → B → A handover of the Telegram account cannot save B's recipe and then confirm it under A's name. A page removed by deletions falls back to the last page. A new save now leaves one short confirmation message with an `Открыть избранное` button; a repeated save adds none, and the original multi-recipe keyboard is never rewritten. At start the bot registers a fixed three-command menu through `setMyCommands` (`/start` — «🏠 Начало», `/favorites` — «📚 Избранное», `/help` — «ℹ️ Помощь»), a whole-list replacement, so restarts are idempotent; failure is one warning and never stops polling. **Prerequisites:** the bot's token and username already configured; no BotFather `/setcommands` is needed, and any default-scope list set there is replaced by the application's three (the owner should be told before deployment); exactly one `getUpdates` consumer, as before; real Telegram clients (the menu rendering and every callback) and a live deployment are NOT verified. *[Updated 2026-11-07: the command-menu part of this description is superseded by KHD-41: the menu is `/dialogs`, `/new`, `/favorites`, `/help`; `/start` remains functional but is no longer listed, and `/unlink` stays in `/help` only.]*
- **KH-MENU-01A smart meal recommendations — COMMITTED as `3194b5b` and DEPLOYED (owner-reported); OWNER ACCEPT pending:** a correction to the one shared `KITCHEN_SYSTEM_PROMPT` (`house_helper/core/kitchen_prompt.py`), with no new mode, persistent inventory, table, migration, auth feature, provider setting or price API. The prompt separates "cook from what I have" from "choose dishes (including for a holiday)"; records ingredient availability as confirmed present, confirmed absent or unknown (an unmentioned item is not treated as missing); sends only confirmed-absent items to the shopping list and asks the person to check unknown ones; treats named ingredients as a base rather than a boundary, so missing ones may be suggested for purchase *[superseded in part by KH-MENU-01A-FIX-01 below: the live smoke test showed "base" was read as a mandatory foundation; they are now an optional resource when the task shifts to an open dish choice with shopping allowed]*; gives 2–4 concrete, varied named dishes rather than generic categories; gives a full recipe only after a dish is chosen; answers "cheaper/budget" requests with inexpensive products and cheaper substitutions while forbidding invented current or exact prices; scopes an explicit no-shopping ban to the frame it names (a dish, a meal, an occasion or a period), with task-scoped, period and indefinite cases, a change of task not cancelling an ongoing ban, explicit permission within the task superseding it, and one short question for a materially ambiguous scope; carries a shopping-list follow-up from the chosen dish; keeps preferences stated in the conversation but says that persistent culinary preferences are not stored and does not promise memory after it. KH-F07A continuity (the working set, additions, removals, substitutions, quantities as limits, no invented availability), the 40-message window, KH-TG-DLG-01 dialog selection, favorites and account isolation are preserved. Both channels send this same text (`StandaloneOpenAIBackend` and `api_client.SYSTEM_MESSAGE`), and the conversation assembly was not changed. **Limitation:** prompt compliance is model behaviour; deterministic tests pin the contract, the three-state/scoped rules and the ordered history both channels send, not that a real model obeys it. A real-provider evaluation is outstanding, and the earlier 40-message window still bounds continuity. The owner has not accepted this implementation; the state and test evidence are in `STATUS.md`, "KH-MENU-01A smart meal recommendations".
- **KH-MENU-01A-FIX-01 live smoke remediation + Codex-FAIL remediation — IMPLEMENTED IN THE WORKING TREE 2026-11-07; NOT approved, committed, released or deployed:** after the baseline `3194b5b` was deployed (REPORTED), a real Web smoke test found (1) inventory anchoring — an open festive request that allowed shopping still produced dishes centered on the earlier inventory, even after the person said using it was optional; (2) availability collapse — salt, water and oil were silently assumed and unmentioned eggs, cucumbers and mayonnaise became definite purchases; (3) an unexplained ideas -> chosen dish -> full recipe -> save-to-favorites workflow. **Decision: the smallest prompt-and-help correction; no intent router, new state, storage, migration, or Telegram saving feature.** The history assembly was verified correct on both channels, so no routing was needed. The shared prompt now (a) makes earlier ingredients an optional resource after a shift to an open dish choice with shopping allowed, requires at least one of 2-4 varied dishes not to be built on them, allows an open menu to name dishes requiring new main ingredients (not substitutions from the inventory), removes the anchoring on an explicit opt-out, forbids artificial exclusion, and defines "varied" as different in main product or cooking method; (b) asks for the exact offer `«Выберите понравившееся блюдо, и я дам полный рецепт. Его можно будет сохранить в избранное»` after a list of dishes. An independent Codex audit then FAILed that working tree on three points, and the same working tree carries the remediation. **R1:** the salt/oil/water exception is removed entirely — every ingredient, staples included, is confirmed present, confirmed absent or unknown, and nothing is assumed available by default or as a stated assumption; the prompt says not to interrogate about each basic product and to use conditional wording. **R2:** the Web explanation is no longer reachable only in an empty conversation: a `«Помощь»` disclosure in the conversation header opens the same explanation (one shared string) in empty and active conversations, on desktop and in the narrow layout, sends no request and does not clear or change the conversation; Telegram `/help` behavior is preserved. **R3:** necessity and availability are separate dimensions — a dish may require an ingredient the person never mentioned, unknown availability does not make it optional, a required confirmed-missing item is a definite purchase (`«точно купить»`), a required item of unknown availability is checked before buying (`«проверить»`), and only genuinely optional additions use `«если есть»` / `«можно добавить»`. KH-F07A continuity, the scoped no-shopping rules, budget/diet conditions, the recipe protocol and structured recipe extraction are preserved. The prompt grew from **6,960** to **8,049 characters** in the first correction (+1,089, +15.6%) and to **8,462** after the Codex-FAIL remediation (+413 over 8,049, +5.1%); the test ceiling is **8,550**. **Limitation:** prompt compliance is model behaviour; the deterministic regressions pin the clauses, the help entry's behaviour in the Node mini DOM, the help wording and the ordered live sequence on both channels, not a real model's compliance. No real-provider evaluation, live re-test, CI run, independent Codex re-review or owner acceptance has happened for this working tree. The state and test evidence are in `STATUS.md`, "Working tree — KH-MENU-01A-FIX-01 live smoke remediation + Codex-FAIL remediation (IMPLEMENTED, NOT RELEASED)".
- **R3B-3 Admin Bootstrap — no longer only proposed:** the narrow operator CLI `python -m house_helper.admin provision-email` is implemented and was ACCEPTED by the owner after a final independent Codex PASS; it is RELEASED only once GitHub CI succeeds (see `STATUS.md`). Its scope is exactly: create the first `User` with an approved email allowlist entry in one transaction (email-first), or re-approve an explicitly confirmed revoked email. It does not create Telegram identities, a second user, merges or migrations. The command contract is in the root `README.md`, section "Первый пользователь"; the code and tests are the authority.
- **Telegram initial linking — operator side RELEASED in R4C-Auth A2 (2026-10-21), Web side RELEASED in R4C-Auth A3 (2026-10-22) — code only, not live deployed:** the owner ACCEPTED (after a final independent Codex PASS) and released as `c20a26e` a closed, operator-controlled enrollment: the operator creates a user and issues a Telegram invitation (two hours, single use, revocable; migration `0005_identity_invitations`; `enroll-user`, `reissue-invitation`, `revoke-invitation`, `enrollment-status`). The limit of two users is a temporary policy of the enrollment command, not a database rule. The owner then ACCEPTED (after a final independent Codex PASS) and released as `9159842` the Web side: the person opens a secret-in-fragment invitation link, signs in through Telegram OIDC, and the verified `sub` is linked to the invited user — invitation consumption, `sub` allowlisting, identity link and session issuance in one atomic transaction, with the invitation bound to the OIDC state on the server (migration `0006_oidc_state_invitation`). This completes the accepted Telegram Web onboarding decision in code: initial `sub` acquisition is only through a verified Telegram login, never typed in or guessed; the two users stay independent; later logins use the ordinary Telegram button; the 14-day absolute session (KHD-11) is unchanged. **It is not verified against a real Telegram, BotFather is not configured, nothing is deployed, migration `0006` is applied nowhere and no user or invitation exists** (see `STATUS.md`). *[State at the A3 release. Updated 2026-10-24: a technical instance is deployed and its database is at `0006_oidc_state_invitation`; Telegram login is disabled there, no real Telegram login has happened and no real user is enrolled.]* The earlier email-first linking workflow remains a **proposal**, not an accepted security design. Remembered-device authentication is not decided or built.
- **R3C idle timeout:** deferred; current absolute session lifetime remains 14 days.
- **Live domain, proxy topology, SMTP provider and real Telegram integration:** not selected or verified as of the handoff. *[Updated 2026-10-23: the domain (`house.elivcloud.org`) and the proxy topology (the existing Traefik) are now recorded as accepted deployment direction, KHD-23, with the R4C-D1 kit — neither is verified live. The SMTP provider and real Telegram integration remain not selected / not verified.]* *[Updated 2026-10-24: the domain and the proxy are now live in the technical deployment at `https://house.elivcloud.org` (HTTPS and `/healthz` pass). The SMTP provider and real Telegram integration are still not selected / not verified.]*


## Approved direction — House Helper domains, UX and diagnostics (2026-10-18)

These decisions were confirmed by the project owner in the Kitchen Helper project discussion on **2026-10-18**. They are **approved product/architecture direction**, not evidence that any related feature has been implemented, audited, or deployed. They do not enlarge the currently approved Kitchen MVP scope.

| ID | Decision | Status |
|---|---|---|
| **KHD-15** | **House Helper** is the long-term umbrella product; **Kitchen** is the first working domain, with **Garden, Vegetable Garden and Home** as potential later domains. Keep current repo/name and the accepted Kitchen MVP scope unchanged for now. | ACCEPTED direction; later domains DEFERRED |
| **KHD-16** | One consistent assistant identity/interaction style, with domain-specific instructions, allowed capabilities, and safeguards. Do not build separate independent agents or user accounts merely because a new domain is introduced. | ACCEPTED design direction; implementation DEFERRED |
| **KHD-17** | When multiple domains exist, the user explicitly chooses the current domain from the UI. Within that domain, natural conversation remains possible. A cross-domain switch is offered to the user rather than performed silently by automatic topic guessing. | ACCEPTED UX direction; multi-domain UI DEFERRED |
| **KHD-18** | Separate domain-specific preferences, memories, histories, and permissions as appropriate. Reuse shared services where justified, but do not automatically transfer kitchen preferences into garden/home behavior or merge unrelated histories. | ACCEPTED privacy/architecture direction; implementation DEFERRED |
| **KHD-19** | Soft topical boundaries: full assistance in-domain, brief useful responses for adjacent topics, short polite redirection for unrelated requests. Avoid repetitive rigid refusals; respond appropriately to a user in distress. Topic boundaries are not a replacement for domain-specific safety rules. | ACCEPTED behavior direction; Kitchen-specific implementation PLANNED |
| **KHD-20** | Use the existing n8n deployment for an optional, shared **House Helper — Error Monitoring** notification workflow, not for core request handling. Server logs are primary; n8n receives a sanitized, minimal event and can alert the operator via Telegram. An n8n outage must never block the assistant's response. | ACCEPTED design direction; integration NOT IMPLEMENTED |
| **KHD-21** | First user's visual preference: a **light UI** with **royal/deep blue**, **rich green**, and **light blue**. Use **red** for legible error feedback. Exact HEX values remain a *design proposal*, subject to contrast/readability checks. | USER PREFERENCE CONFIRMED; precise palette PROPOSED |
| **KHD-22** | For Web beta, failures should display a readable Russian message, an unobtrusive correlation/error ID, and a useful retry action where applicable. Match that ID to safe backend logs so a screenshot supports diagnosis. Never surface internal tracebacks or secrets. | ACCEPTED beta UX direction; NOT IMPLEMENTED |

### Why / alternatives / boundaries

- **House Helper umbrella vs separate apps:** favors reuse of auth, safe diagnostics and shared core while keeping each domain's rules and data distinct. Building several independent agents/apps now was rejected as unnecessary complexity.
- **Explicit domain selection vs automatic switching:** keeps user control, predictability and clear topic boundaries; automatic guess-based transitions are not approved.
- **Soft redirection vs blanket refusals:** preserves a natural conversation without turning Kitchen Helper into a general-purpose chatbot. The current release is still about cooking.
- **n8n as optional notifications vs n8n in the critical path:** keeps cooking functionality and local diagnostic evidence available even if automation is offline; no recipes, transcripts, credentials, magic links, or personal data in n8n diagnostic payloads.
- **Visual palette:** user confirmed family of colors only; sample HEX codes in chat were illustrative, not design-system tokens.

### Implementation boundary

Do **not** modify the accepted R3B-3 Admin Bootstrap code or its audit to implement these decisions. Design the Kitchen Web UI and its error correlation in a later scoped increment; implement n8n notifications only after local structured error reporting exists and its privacy/safety boundaries are verified. Future Garden/Vegetable Garden/Home features need their own product criteria before implementation.

## Accepted deployment direction — R4C-D1 (2026-10-23)

These decisions record the deployment approach the owner ACCEPTED with R4C-D1 (final independent Codex PASS, owner ACCEPT; code RELEASED as `2f51d2f`). They describe a **repository-only kit: nothing is deployed**, and none of them is evidence of a live deployment. *[State at the D1 release. Updated 2026-10-24: the kit has since been used for a technical deployment at `https://house.elivcloud.org`; each row's status says what is live.]* They add no product decision. The target host and proxy come from the read-only R4C-0 infrastructure inventory (2026-10-19). Procedures live in `deploy/RUNBOOK.md`, not here; the gates are in `STATUS.md`.

| ID | Decision | Status |
|---|---|---|
| **KHD-23** | Reuse the existing Netherlands VPS (`eliv-server`) with its existing Traefik, Let's Encrypt resolver and external Docker network. The target public URL is `https://house.elivcloud.org`. No new VPS, domain, second proxy or certificate manager. | ACCEPTED — R4C-D1; kit RELEASED, NOT deployed; DNS and TLS not provisioned *[Updated 2026-10-24: applied — the technical instance is live at that URL on the existing VPS and Traefik, over HTTPS]* |
| **KHD-24** | The initial application image is built on the existing VPS from an approved commit's checkout. | ACCEPTED — R4C-D1; not performed *[Updated 2026-10-24: applied — the technical deployment runs image `house-helper:6370bf78980e`, commit `6370bf7`]* *[Updated 2026-10-28, REPORTED by the owner: production runs image `house-helper:66ab4ec32de3` (the tag is the first twelve characters of commit `66ab4ec32de3cecf76ca6d980ae6084f7b3914c0`), schema `0007_favorite_recipes`.]* *[Updated 2026-10-31, REPORTED by the owner and independently verified by Cursor: production runs image `house-helper:3d09d45f6318` (tag of commit `3d09d45f6318dc8e0a007c9b71738a6be65b5a3c`) at schema `0009_message_attachments`, with Telegram sign-in and the in-process Telegram bot enabled and email sign-in disabled.]* |
| **KHD-25** | Database migrations are separate, explicit operator steps; they never run automatically on Web startup. A startup guard refuses to serve a database whose schema is not the image's. (Applies KHD-09.) | ACCEPTED — R4C-D1; RELEASED in the kit |
| **KHD-26** | SQLite on a persistent Docker volume. Every upgrade is preceded by a verified backup (the upgrade script refuses to migrate otherwise), and rollback is the saved database plus the version that wrote it, not `alembic downgrade`. Backup and recovery procedures must be rehearsed before they are relied on. | ACCEPTED — R4C-D1; tooling RELEASED; off-host copy, schedule, retention and a live recovery rehearsal NOT done |
| **KHD-27** | Runtime configuration and secrets are supplied outside the repository: the repository holds only a sanitized template of names, and the real environment file is created on the host outside the checkout (mode 0600). | ACCEPTED — R4C-D1; template RELEASED, no real file exists *[Updated 2026-10-24: the real environment file now exists on the VPS, outside the repository; the running service reads it, with Telegram login, email login and OpenAI disabled]* |
| **KHD-28** | The initial HSTS `max-age` is 86400 seconds, subject to live validation; a longer value is for after HTTPS has been proven in real browsers. | ACCEPTED as the initial value — R4C-D1; live validation NOT done |
| **KHD-29** | No live deployment — DNS, VPS, BotFather, a real database, real users — happens without separate, explicit owner approval. Every kit step that changes something outside the repository is marked **[OWNER]**. | ACCEPTED — R4C-D1; in force |

### Why / alternatives / boundaries

- **Reuse vs new infrastructure:** R4C-0 found Traefik, the resolver, the network and spare capacity already on the VPS; a second proxy, a certificate manager, another VPS or another domain were rejected as unnecessary. The kit does not touch the shared Traefik or the other applications on the host.
- **Build on the VPS:** no image registry or build pipeline is introduced. Image delivery by building on the server is documented but has not been exercised on the VPS. *[Updated 2026-10-24: it has since been used for the technical deployment, image `house-helper:6370bf78980e`.]*
- **Explicit migrations and verified backup first:** a schema change cannot be undone by running it backwards (`alembic downgrade` deletes data), so a migration happens only right after a backup that has been checked and verified; a start-up that migrates by itself was rejected (KHD-09).
- **Short initial HSTS:** a browser keeps the commitment, so it starts short and is raised only after live validation.
- **Not decided here:** the off-host backup destination, backup frequency and retention; the scheduled cleanup of authentication artifacts and the 365-day physical deletion (a separate increment, proposed as R4C-D2 — Scheduled Cleanup & Retention, scope to be designed; both stay mandatory before their respective real-user-data use, KHD-04) *[Updated 2026-10-24: R4C-D2 was designed, accepted and released as code — KHD-30–KHD-32 below; both still stay open until the first scheduled run is seen (the timer is installed on the technical deployment)]*; Remembered Device; operational SMTP/email activation; any additional Kitchen functionality.

## Accepted retention direction — R4C-D2 (2026-10-23)

These decisions record the retention approach the owner ACCEPTED with R4C-D2 (final independent Codex PASS, owner ACCEPT; code RELEASED as `489ff30`). They describe **released code that is not installed, not scheduled and not deployed; no real database has been processed**, and none of them is evidence that any real data has been cleaned. *[State at the release. Updated 2026-10-24: the timer is now installed and active on the technical deployment; its first scheduled run is not yet verified, and no real data is claimed cleaned.]* *[Updated 2026-10-25: the first scheduled run was verified and accepted; it found no expired record and deleted nothing, so still no real data is claimed cleaned.]* They implement KHD-04 and add no product decision. The command and procedures live in `deploy/RUNBOOK.md` (section 14); the gates are in `STATUS.md`.

| ID | Decision | Status |
|---|---|---|
| **KHD-30** | Retention is enforced by physical SQL deletion, row by row. A message or turn request is deleted 365 × 24 hours after its own creation; a sign-in artifact (session, OIDC state, emailed sign-in link, Telegram invitation) at its own `expires_at`, used or not; a conversation only when it is empty and idle for 365 days. `users`, allowlist entries and identity links are never touched, and the cleanup names its tables one by one so that future favourites and long-term preferences (KHD-05) are not deleted with the history they came from. (Implements KHD-04.) | ACCEPTED — R4C-D2; code RELEASED, scheduled on no host *[Updated 2026-10-24: timer installed on the technical deployment; first scheduled run not yet verified]* *[Updated 2026-10-25: first scheduled run verified and accepted]* |
| **KHD-31** | One explicit operator command, `purge-expired`: it deletes by default, `--dry-run` is the explicit preview (a snapshot, not a promise), and it has no option for a date, an age or a table. It runs beside the web service under the shared maintenance lock. No scheduler runs inside the application; scheduling is an opt-in systemd timer on the host, installed only on the owner's approval. | ACCEPTED — R4C-D2; command and units RELEASED, nothing installed *[Updated 2026-10-24: the units are installed on the technical deployment and the timer is active; first scheduled run not yet verified]* *[Updated 2026-10-25: first scheduled run verified and accepted]* |
| **KHD-32** | Deletion is logical, not forensic erasure. The cleanup does not `VACUUM` or checkpoint the database; a deleted row survives in every older backup, so until the backup retention, off-host copy and encryption are decided the 365-day promise holds for the live database only. R4C-D2 invents no backup policy. | ACCEPTED — R4C-D2; backup policy UNDECIDED, a BLOCKER before real data |

### Why / alternatives / boundaries

- **Delete by default vs a dry-run default:** a scheduled run that only counts would delete nothing, so the dry-run default was dropped; the explicit flag is the way to look.
- **No date or scope option:** a mistyped date would delete a year of history.
- **Host timer vs scheduler inside the application:** keeps the web process free of background work and the schedule an operator-visible, disable-able fact on the host.
- **D1 left unchanged:** `upgrade.sh`, `compose.yaml` and `dbtool.py` are D1's. A cleanup holding the shared lock can make `upgrade.sh` report a failed migration that never started; the documented precaution is to stop the timer around an upgrade or a restore. Making the script tell a refused migration from a failed one is **not decided** and left to a later owner decision.
- **Not decided here:** the backup destination, frequency, retention and encryption; where a failed cleanup run is reported; `VACUUM` or checkpointing as a later, separately tested step; what the users are told about retention.

## Accepted exception — temporary full-disk access for the off-host backup (2026-10-25)

This records an **owner decision given in Task A1 (2026-10-25)**, with a conflicting earlier rule it replaces only in part: `deploy/RUNBOOK.md` 15.4 item 3 (from the offsite-backup release `3b6b2bc`) said that a token with full disk access is never to be used to get past a refusal and that such a case "is decided again by the owner". The owner has decided it again, **temporarily and conditionally**. The code that implements it is **CODE RELEASED in Git** (code commit `487cb78`; final head `158b11d`, push-triggered CI green; independent Codex final verdict `PASS — READY FOR OWNER ACCEPT / COMMIT`, then owner ACCEPT, both REPORTED by the owner and covering the reviewed code release only, not any activation; release record in `docs/STATUS.md`; production still runs `6370bf7`, and `158b11d` is the repository head, not a deployed commit) and **PRODUCTION NOT ACTIVATED: nothing is installed on the VPS, no OAuth credential exists, no production system was changed.**

| ID | Decision | Status |
|---|---|---|
| **KHD-33** | The off-host backup may run, **temporarily and only when explicitly asked for** (`--access-mode full-disk-temporary`; the default stays `app-folder`), with a stable `rclone` that has no Yandex `app_folder` option and an OAuth token the owner has authorised to reach the whole Disk. The exception is bounded by: one fixed folder (`NAME:house-helper-backup`, no other path accepted, no command ever names the root of the Disk); the owner's own OAuth application (rclone's built-in one stays refused); an OAuth configuration that only root can change (root-owned path, no links, no group/other write, a single link); age encryption for public keys only (the private identity never on the VPS, in n8n or in the repository); the same verification, commit-record and retention rules as the default mode. It ends when a stable `rclone` with the `app_folder` option exists (migration and revocation: RUNBOOK 15.12.9). | ACCEPTED as an exception — Task A1; **code RELEASED in Git (`487cb78`, final head `158b11d`), production not activated**; the independent Codex audit's corrections A–E are incorporated in the released code; the owner's explicit approval of any activation is still required |

### Why / alternatives / boundaries

- **Why an exception rather than waiting:** the app-folder design needs an `rclone` that does not exist as a stable release (checked on the real 1.75.2, which lacks the option); the owner wants an off-host backup before then.
- **Rejected:** rclone's built-in OAuth application (shared; wider); a development or beta `rclone` on the VPS; inferring the mode from the configuration or an environment variable (an ambiguous request is not run); a configurable folder in this mode (the folder is the only limit left, so it is one constant); applying the root-ownership rule to the default mode too (its token is narrow; the existing tests and behaviour stay as they were).
- **Found with the real binary (rclone 1.75.2):** `copyto --immutable` and `moveto --immutable` replace an existing different object; the tool now also passes `--ignore-existing` (RUNBOOK 15.12.6). Yandex Disk itself was never exercised.
- **Two gaps the last review found, closed in the repository:** (1) a foreign `.partial` created after the first listing (during the rename or the retention) was in no listing the run read, so a run that committed its point could end with exit 0; every run that commits now ends with a **closing listing**, taken last of all, and exit 6 follows from it (a closing listing that cannot be taken is also 6, never 0; no `.partial` is deleted; RUNBOOK 15.1). It is an observation at one moment, not a guarantee against a writer that comes later. (2) The operator's manual quarantine renamed onto a fixed `.quarantined` destination, which the real 1.75.2 replaces; RUNBOOK 15.11 now stops the timer, takes an exact inspected name, a unique checked destination, `--ignore-existing --error-on-no-transfer` and a listing of both names afterwards, and sends an ambiguous result to the owner instead of a retry (run against the real binary on its `local` backend, not against Yandex Disk, and not claimed atomic).
- **Not decided here:** the date the exception must end by; the monitoring/alerting (assigned elsewhere; interfaces preserved in RUNBOOK 15.12.10); the live restore rehearsal from a real point; the activation itself.

## Accepted product direction — History & Favorites (2026-10-27)

These decisions record what the owner ACCEPTED with the History & Favorites implementation (REPORTED by the owner, 2026-10-27). *[State at that release: the code was not deployed and migration `0007_favorite_recipes` was applied to no database. Updated 2026-10-31: it is deployed — production runs `0009_message_attachments`, which includes `0007_favorite_recipes` (REPORTED; `docs/STATUS.md`).]* They refine KHD-04 and KHD-05; they replace nothing.

| ID | Decision | Status |
|---|---|---|
| **KHD-34** | (1) A conversation's title is **derived on reading** from its first unexpired user message (60 code points, then "…"); no title is stored, so the title expires with its message and retention (KHD-30) is unchanged. (2) Favorites are **independent of conversation retention**: a favorite is a copy of the answer, with no foreign key to the history and no expiry, and `purge-expired` does not know the table. (3) At most **100 favorites per user**. (4) **Any assistant response** can be saved, not only a detected recipe; the text is copied from the database, never taken from the request. (5) The topbar toggle is labelled "Меню". No further product change was approved. | ACCEPTED — owner, 2026-10-27; code RELEASED and DEPLOYED (REPORTED, 2026-10-31) *[Updated 2026-11-26: PP-01-A1 (KHD-54) adds an optional stored user title in the existing nullable `conversations.title` column, which wins over the derived title and lives until reset or conversation deletion. The derived-title rule, the message-level 365-day retention, the favourite independence/cap and the other clauses above are unchanged; a stored title adds no message, no activity and no retention eligibility.]* |

### Why / alternatives / boundaries

- **Derived, not stored, titles:** a stored title would be a second copy of conversation text that the purge would have to know about; deriving it on reading keeps the 365-day promise exactly as it was.
- **Favorites outside the 365 days:** the point of KHD-05 is that a saved recipe survives history cleanup. The cost is that the promise "everything is deleted after a year" no longer covers it; what the users are told about retention has to say so (`deploy/RUNBOOK.md` 14.7), and a saved recipe is in every backup taken after the upgrade.
- **The limit of 100:** everything else expires, favorites do not, so they need their own bound.
- **Not decided here:** the upgrade of the production database (an owner-approved step under `deploy/RUNBOOK.md` section 9, see 9.1); automatic extraction of preferences, search, renaming and folders for favorites; what the users are told about retention.

## Accepted architecture — Telegram bot inside the Web process, mirroring and photos (2026-10-28)

These decisions record what the owner APPROVED in the finalization brief of **2026-10-28** for the Telegram + photos work. *[State at that release: the code was released in the repository on top of baseline `66ab4ec` (`66ab4ec32de3cecf76ca6d980ae6084f7b3914c0`) but was not deployed, and migrations `0008_telegram_links` and `0009_message_attachments` were applied to no database; production ran image `house-helper:66ab4ec32de3` and schema `0007_favorite_recipes`.]* *[Updated 2026-10-31, REPORTED by the owner and independently verified by Cursor: the controlled upgrade through `0009_message_attachments` was performed, the bot is enabled, and production runs image `house-helper:3d09d45f6318` at schema `0009_message_attachments`. The accepted Functional Alpha records real Telegram use by two users; a real photo and a real vision answer are claimed only if the owner's acceptance records them.]* They change KHD-08 and KHD-10 only as the rows above say, and they do not touch backup, purge, OIDC or the standalone `bot.py`.

| ID | Decision | Status |
|---|---|---|
| **KHD-35** | **In-process Telegram long polling is approved for the two-user SQLite alpha.** The bot runs inside the one Web process (plain `httpx`, no Telegram library in `house_helper/web`; no webhook, public route, secret path, second container or `setWebhook` step) and answers through the same turn runner, tables, limits and idempotency as the page. Conditions: **exactly one active `getUpdates` consumer for the bot token, and exactly one Web application instance** (the image runs one worker, and SQLite has one writer). The application never sets, reads or deletes a webhook and never takes the token over. If another consumer or a webhook holds the token (Telegram answers 409) or the token is refused (401), the bot **reads nothing**, writes one `ERROR` line, retries (409: every 30 seconds) or stops (401), the Web page shows the bot as not answering, and no pairing code is issued for it; the website works throughout. **Sign-in with Telegram (OIDC) is independent of the Bot API listener**: other credentials (the Login client id and secret against the bot token), other routes, no shared state. A Telegram account is tied to a person only by a one-time pairing code (10 minutes, stored as a digest) from a signed-in session; the OIDC `sub` and the bot's numeric id are never compared. | ACCEPTED — owner, 2026-10-28; code released and DEPLOYED (production image `house-helper:3d09d45f6318`, schema `0009_message_attachments`; REPORTED 2026-10-31) |
| **KHD-36** | **Web-to-Telegram mirroring is ON by default after the person has explicitly linked a Telegram account.** What a person types on the page is copied to their Telegram chat (labelled, then the answer). There is **no per-user toggle in this release**; it ends by unlinking. The Russian linking panel and the bot's messages say so. A turn that came from Telegram is never copied back, a replayed request is not copied twice, and a Telegram failure never changes the Web answer. | ACCEPTED — owner, 2026-10-28; code released and DEPLOYED (production image `house-helper:3d09d45f6318`, schema `0009_message_attachments`; REPORTED 2026-10-31) |
| **KHD-37** | **Telegram photo upload, vision and the Web history display of photos are in scope; Web image upload is DEFERRED** (there is no Web upload endpoint). A photo is kept in the database (table `message_attachments`, so it is in every backup), recognised by its bytes as JPEG, PNG or WebP, at most 5 MiB, one per message, shown to the model (the newest two of a conversation), served only to its owner, and deleted with its message after 365 days (an upload that was never sent: after one hour). The people are told in Russian that messages and photos are processed by OpenAI, that history expires after 365 days and that favorites remain until removed (consistent with KHD-34). | ACCEPTED — owner, 2026-10-28; code released and DEPLOYED (production image `house-helper:3d09d45f6318`, schema `0009_message_attachments`; REPORTED 2026-10-31) |
| **KHD-38** | **Telegram delivery rules after the independent reviews (2026-10-28, two rounds).** (1) *A duplicate delivery is not a duplicate generation.* An update that Telegram delivers again does not run the assistant a second time once an attempt at it has begun. By what the first delivery left in the database under the key `tg-<update id>`: a **completed** turn is replayed (the answer may reach the chat twice); an attempt that is **still running** (its 90-second lease is live) answers the repeat with the fixed "still preparing" notice (`STILL_BUSY`) and nothing new is started; a **failed or expired** attempt (failure, timeout, lease run out, restart) is not retried and gets a fixed notice to write the message anew; the page's own "send again" still runs a failed message again. The record is the committed claim of the turn (`attempt_count > 0`). An update that **never reached a claim** (dropped before it, or acknowledged and lost with the process) left no record and is handled as a new message. (2) *An update id belongs to the bot, not to the account's current owner (second round).* It is looked up across owners, before anything is fetched and again inside the claim's transaction, with the account's link held (a share lock on the link row on PostgreSQL, reasoned and not run here; the writer lock on SQLite): an update that was admitted for another user is **dropped** with a fixed "the connection changed" notice, in every state of the first attempt (completed, failed, in flight), and nothing of its text, photo or answer is read, stored, sent to the assistant or sent to the new owner; the first owner's rows are untouched. **No migration and no new table:** the turn request that the claim writes already is the record, and the owner of its conversation is the owner of the update. The website refuses idempotency keys that start with `tg-` (400), so a key made up on the page cannot stand for somebody's update. (3) *The tie is checked again where it matters:* when a queued message's turn comes, inside the claim, and under a per-chat binding lock immediately before an answer or a copy is sent. Unlinking takes that lock, removes a link only with a statement that names its account, and keeps the lock until its database unit has ended even if the unlinking task is cancelled meanwhile (`WebDatabase.run_to_completion`); an unlink that finds no link only withdraws the pairing codes and removes nothing, so a link made after it looked is never cut; queued work whose tie is gone is dropped, never redirected. This is not exactly-once delivery of anything that leaves the process: an answer already generated can reach Telegram twice, an acknowledged message in flight when the process is killed gets no answer, and the operator's `revoke`/`disable` (another process) cannot take the in-process lock. | ACCEPTED — owner (remediation briefs for the review findings, 2026-10-28, REPORTED; second round: three reproduced blockers); independent final verdict PASS and owner ACCEPT of the implementation and security remediation, 2026-10-28, REPORTED; code released and DEPLOYED (production image `house-helper:3d09d45f6318`, schema `0009_message_attachments`, bot enabled; REPORTED 2026-10-31) |

### Why / alternatives / boundaries

- **Polling inside the Web process vs a webhook or a separate bot process:** a second process would be a second writer on SQLite and would have to reimplement the turn lifecycle; a webhook needs a public route, a secret and a `setWebhook` call, and cannot coexist with polling on one token. In-process polling needs none of these and goes through code that is already tested. The price is the one-consumer, one-instance condition above, which is why a conflict is made visible instead of silently ignored.
- **A minimal signal, not a monitoring system:** the start-up poll waits for nothing, so a refused token or a second consumer shows within a second; the state is one field (`TelegramChat.failure`) read by the pairing routes; the log has one line for the start, one `ERROR` for a blocked or refused bot and one for the recovery. `/healthz` stays a liveness check of the process. Whether the separate monitoring work stream watches those lines is not decided here (the lines are listed in `deploy/RUNBOOK.md` 16.5).
- **Mirroring by default, no toggle:** the owner chose the simple behaviour and accepted that unlinking is the only way to stop it; the cost of a toggle (state, UI, tests, a second meaning of "linked") was not wanted for two users.
- **Web upload deferred:** it adds an upload endpoint, a file input, client-side limits and a second abuse surface; the Telegram path already exercises storage, validation, display and retention.
- **Redelivery and ties (KHD-38):** the owner chose to fix the two findings without redesigning the integration. The assistant is protected by what the database already records (the claim is committed before the provider is called), a delivery-time check and a lock are enough for the two-person alpha, and neither a queue nor a persisted polling offset is introduced. The alternative of persisting the offset was rejected: it would not stop a redelivery caused by a lost acknowledgement, and it would add state. In the second round the cross-owner finding was closed without a table: the claim's turn request is already written in the same transaction as the admission, so reading it across owners (and holding the link while doing so) is atomic with the claim; a table of update ids would add a migration, a retention rule and an upgrade step for no stronger guarantee. The price is a scan of `turn_requests` by key (small: two people, 365 days); an index on the key is the remedy if that ever matters, as a decision of its own.
- **Not decided here:** more than one Web instance or more than one reader of the token (that needs a webhook or a queue, a new decision); groups, voice, documents sent as files, albums grouped into one message; a per-user mirroring toggle; Web photo upload; whether the monitoring watches the new log lines.

## Accepted milestone — Functional Alpha (2026-10-31)

This records an **owner acceptance**, not a new product scope. It changes no earlier decision; it fixes how the current state is described.

| ID | Decision | Status |
|---|---|---|
| **KHD-39** | **The Functional Alpha is ACCEPTED on 2026-10-31.** The accepted scope is the two-user Kitchen alpha: successful account isolation between the two users; Telegram authentication; cooking workflows; history; favorites; cross-device synchronization. Production evidence: image `house-helper:3d09d45f6318` (commit `3d09d45f6318dc8e0a007c9b71738a6be65b5a3c`) at schema `0009_message_attachments`; Telegram sign-in and the in-process Telegram bot enabled; email sign-in disabled; `GET /healthz` HTTP 200. The acceptance does not cover email sign-in, voice/STT/TTS, long-term preferences, Web photo upload, equipment-aware cooking, family recipe digitization or any other item in `docs/product/BACKLOG.md`; those remain proposals. | ACCEPTED — owner, 2026-10-31 (REPORTED; production facts independently verified by Cursor on 2026-10-31) |

## Accepted implementation direction — KH-F07A ingredient context continuity (2026-11-05)

This records the owner's approval of the targeted **KH-F07A** implementation brief (Option A, an expanded 40-message context window), built on repository baseline `9b71713abd87133e221853fa72f850b969d794da` (schema `0010_structured_recipe_favorites`, after the released KH-F06, KH-UX-01 and KH-UX-01B). It is a decision to implement, **not a release record**: the code is implemented and tested in the working tree only — not committed, pushed or deployed.

| ID | Decision | Status |
|---|---|---|
| **KHD-40** | **KH-F07A — ingredient continuity inside the existing conversation context.** (1) `MAX_HISTORY_MESSAGES` is **40** for both channels, and one request carries no more than **40 messages including the one being answered**. The web chat already applied the limit that way (`build_context`); the Telegram service now sends its own bounded view (`context_manager.model_context`) because a pending message could otherwise sit on top of 40 stored messages and make 41. The stored Telegram history is still trimmed only after a completed exchange, so a failed or cancelled turn loses nothing. (2) Ingredient continuity is **prompt-only**: the shared Russian `KITCHEN_SYSTEM_PROMPT` treats confirmed ingredients as a working set, adds new ones to the earlier ones, applies explicit removals and substitutions, treats named quantities as limits, separates confirmed from hypothetical ingredients, gives the latest explicit correction precedence, does not treat a suggested recipe as consumption or as evidence of availability, asks rather than pretending to remember, and keeps this temporary set apart from long-term preferences. (3) There is **no separate ingredient persistence**: no ingredient table or migration, no pantry inventory, no automatic stock deduction, no long-term preference extraction, no persistent culinary preferences, no cross-conversation ingredient memory and no summarization. (4) Conversation and account isolation, message expiry, the reset boundary and failed-turn exclusion are unchanged; retention stays **365 days**. (5) The promise is bounded by the window: in a long conversation early information can stop being considered, and no continuity beyond the available context is promised. | ACCEPTED — owner approved the KH-F07A implementation (Option A with a 40-message window, 2026-11-05); implemented and tested in the working tree, **NOT committed, pushed or deployed** |

### Why / alternatives / boundaries

- **Prompt-only vs persistent ingredient state:** a table or pantry would become a second source of truth beside conversation history and would need its own schema, retention, correction and deletion rules. The owner chose to first try the cheaper bounded correction; the conversation window now carries twice as much context.
- **40, not more:** it doubles the previous 20 and stays a simple constant both channels share. The worst-case per-request input grows roughly proportionally (see the KH-F07A implementation report); no model or provider configuration changes accompany it.
- **Bounding the Telegram request view:** the product promise is "no more than 40 messages in total, the current one included". Applying the bound to the request, not to stored history, keeps the deliberate deferred-trim rule: a failed turn rolls back the pending message without having discarded an earlier completed pair.
- **Not decided here:** a real-provider evaluation of whether the model follows the ingredient rules; summarization or structured ingredient state for long conversations; a pantry; long-term preferences (HH-ALPHA-01). Those would each be a new scoped proposal.
- **Future Help copy (draft, not implemented — there is no Help interface yet):** «House Helper учитывает до 40 последних сообщений текущего разговора. Вы можете дополнять список продуктов, уточнять количества и сообщать, каких ингредиентов больше нет. В длинных разговорах ранняя информация может перестать учитываться. При необходимости напомните помощнику важные детали.»

## Accepted implementation direction — KH-TG-DLG-01 Telegram conversation navigation (2026-11-07)

This records the owner's selection of **our own database-backed Telegram conversation navigation**, without Telegram native Topics, additional paid services or new premium dependencies, and the product decisions D1–D7 given with the implementation brief. It is a decision to implement, **not a release record**: the code is implemented and tested in the working tree on top of `493ef0e` (schema `0010_structured_recipe_favorites`), not committed, pushed, reviewed, released or deployed. It replaces the command-menu part of the KH-FAV-TG-02 working-tree description (three commands) with the four-command list below; everything else in KH-FAV-TG-02 stands.

| ID | Decision | Status |
|---|---|---|
| **KHD-41** | **KH-TG-DLG-01 — a per-user Telegram conversation cursor.** (D1) Conversation timestamps are shown in Europe/Moscow and explicitly labelled `МСК`. (D2) After an explicit Telegram conversation selection, Web completions are mirrored to Telegram only for the selected conversation; before a selection row exists, the legacy mirroring of every Web conversation is preserved. (D3) Selecting a conversation restores its context for later messages and sends a short confirmation; complete historical messages are not replayed into Telegram. (D4) If the selected conversation was deleted, the next message creates and selects a new conversation; there is never a silent fallback to an unrelated one. (D5) `/dialogs` shows all accessible conversations, newest activity first, eight per page, with pagination that reaches every conversation (no fixed page ceiling; a page is clamped against the list actually read) and an active-conversation indication. (D6) `/unlink` stays functional and documented in `/help`, outside the main menu. (D7) The native menu is exactly `/dialogs` (🗂 Диалоги), `/new` (✏️ Новый диалог), `/favorites` (📚 Избранное), `/help` (ℹ️ Помощь), in that order; `/start` stays functional but leaves the visible list; no persistent reply keyboard. The cursor is one row per user in `telegram_active_conversations` (migration `0011`), separate from the website, whose opened conversation it never changes; selection writes no conversation activity time. Redelivered updates resolve to their first conversation before the cursor; switching is serialized with message processing and completed-turn delivery; ownership is checked in persistence; a conversation deleted between resolution and claim is recovered once with the same idempotency key only when the update was never admitted (an admitted update whose conversation is gone is not run again elsewhere); unlinking removes the cursor, and the resolution holds the link in the transaction that may write it. There is no separate LLM call for titles or navigation. | ACCEPTED — owner selected this design and D1–D7 in the KH-TG-DLG-01 brief (2026-11-07); implemented and tested in the working tree; an independent Codex audit returned FAIL on seven findings and the remediation is in the working tree, **NOT committed, pushed, re-reviewed, released or deployed** |
| **KHD-42** | **KH-TG-DLG-01 — a durable, bot-scoped Telegram update admission ledger.** The second independent audit's remaining BLOCKER: after a conversation (and the turn request in it) was deleted, a redelivery had no durable record and could run again in another conversation, or in another person's history after a re-pairing. The ledger is one table, `telegram_update_admissions`, in the same migration `0011`: primary key `(bot_id, update_id)` with `bot_id` the numeric part of the bot token (Telegram update ids are per bot), and only `kind`, `admitted_at` and `expires_at` beside it. No user, conversation, message, photo, answer or credential is stored, and there is deliberately NO foreign key to users, conversations, turn requests or Telegram links: deleting any of them must not erase the admission. A marker is written in the SAME transaction that claims the turn (`persistence.telegram.admit_update`, inside the runner's `authorize`), so a claim that rolls back leaves no marker. A new claim that meets an existing marker is refused (the original request is gone); a replay/retry whose turn request survives stands. Markers live 48 hours (`TELEGRAM_ADMISSION_RETENTION`: Telegram's documented 24-hour update retention plus processing margin) and the purge deletes them at that ceiling. Because expiry alone is not enough, two policies refuse an update the ledger and the turn requests do not know: one older than 24 hours plus 5 minutes of clock skew (or without a usable `date`) is stale, and one dated before the ledger's cutover (a reserved `kind='cutover'`, `update_id=0` row per bot, written at the first start) is a pre-migration update whose provenance is gone. At that first start the bot also backfills markers from the turn requests of the last 48 hours (`tg-<id>` keys, earliest admission wins); requests that were already cascaded away cannot be reconstructed, so unknown pre-cutover updates are refused with a clear Russian request-to-resend notice instead of being guessed at. The migration resets no offset, drops no pending update and deletes no row; all of this is application behaviour after the migration. | ACCEPTED — owner's final deduplication brief (2026-11-07), implemented and tested in the working tree on the same uncommitted `0011`; **NOT committed, pushed, re-reviewed, released or deployed** |
| **KHD-43** | **KH-TG-DLG-01 — admission-safety corrections after the third independent audit.** Four findings. (1) A failed ledger preparation failed open: the cutover stayed unknown and new messages were still admitted. The ledger now has an explicit readiness state (`LedgerState`: pending/preparing/ready/failed); no new Telegram text or photo is admitted until a preparation has committed, the poller reads and acknowledges nothing while it is not ready (so Telegram keeps the updates; the offset is in memory only), a failed preparation commits nothing (the cutover row and every recovered marker are one transaction), and the cutover written by a retry is the process start, so messages that arrived during the failure are not refused as pre-migration ones. The website is not held back; `failure` reports `ledger` while it lasts. (2) An update the first look saw as ADMITTED_HERE could be resolved afresh if its conversation was deleted before the resolution after the marker's purge. Provenance now travels through the attempt: `conversation_for_message(admitted_here=True)` refuses before creating or selecting anything, and the timestamp policy is asked independently of the ledger (a purged marker can no longer make an old update new). (3) The timestamp policy gained a 5-minute future bound and is asked again in the claim's own transaction, because a marker ages from the admission while the message's date does not move; missing, malformed or non-finite dates still fail closed. (4) The polling regression now blocks the acknowledgement at the fake server before the higher offset is applied, keeps the original update pending across a restart without reinjection, and verifies same-owner and re-paired-owner refusals (no provider call, download, conversation or cross-owner write). The six findings closed by the earlier audits stay closed; the 48-hour markers, the cutover row, migration `0011`, the cursor and web availability are unchanged. | IMPLEMENTED — correction in the working tree on 2026-11-07; **NOT committed, pushed, re-reviewed, released or deployed** |

### Why / alternatives / boundaries

- **Our own cursor vs Telegram native Topics or an external service:** Topics are a group feature and not the private-chat navigation this product needs; a paid service or a new premium dependency adds an external failure surface to a two-user SQLite alpha. One small table beside the conversation store keeps the same ownership, retention and transaction rules.
- **A dedicated table vs a column on `conversations` or `telegram_links`:** the cursor is per user and has a third state (the selected conversation was deleted). A `conversation_id` with `ON DELETE SET NULL` in its own table expresses all three states without touching existing conversation rows; a composite `(user_id, conversation_id)` foreign key cannot use `SET NULL` (it would null the key column too), so ownership is checked in persistence on every write and resolution.
- **No historical replay (D3):** the conversation is restored where it is stored; re-sending the history would be a second copy and would clutter the chat. The short confirmation and the next message's own context are the restoration.
- **The admission ledger vs storing the update id on `telegram_links` or `conversations` (KHD-42):** either would be scoped to the very rows the blocker deletes or hands over, so the record would disappear exactly when it is needed; a link is also absent before pairing and changes on re-pairing. A separate table keyed by `(bot_id, update_id)`, with no foreign key, is the smallest record that survives every deletion. The cutover instant is a reserved row in that same table rather than a second singleton table: one primary key, one expiry index and one retention decision.
- **Cutover rather than trusting the backfill alone (KHD-42):** the backfill can only recover updates whose turn requests still exist. For a pre-migration update whose conversation was deleted, no provenance exists, and processing it would risk exactly the duplicate/cross-account outcome the ledger exists to prevent. Refusing it with a request-to-resend sentence, only for updates sent before the cutover and unknown to both records, is the conservative choice the brief asks for; the cost is that a message sent before the upgrade and never processed at all must be written again.
- **Per-chat serialization:** the selection is written under the same lock as a message's whole turn and a completed turn's delivery, so it cannot split a turn; the callback is acknowledged before it waits, so the button never spins.
- **Not decided here:** a way to select a conversation from the website for Telegram; a per-user mirroring toggle; showing the Telegram cursor on the website; edit/rename/delete of conversations from Telegram; remembered-device authentication; anything about the legacy standalone `bot.py`.

## Accepted implementation direction — HH-BRAND-01 unified assistant identity (2026-11-24)

This records the owner's acceptance of the HH-BRAND-01 Revised Scope Lock Proposal, subject to the final copy amendments in the authorization of 2026-11-24, on baseline `93f39f498131705e52dd42dad466253f0a57a6e1`. It is a decision to implement, **not a release record**: the code and tests are in the working tree only — not committed, pushed, reviewed, released or deployed.

| ID | Decision | Status |
|---|---|---|
| **KHD-44** | **HH-BRAND-01 — one assistant identity, informally addressed.** (1) **House Helper** remains the platform brand; **Федя (Fedya)** is the assistant's identity; **Kitchen** and future capabilities (Equipment, Shopping, Budget) are functional domains, not identities. (2) Fedya addresses the person informally («ты») in three categories: conversational responses, greetings and introductions, and assistant-facing help and conversational hints. Neutral application, authentication, security, privacy, validation, error, recovery and operational wording may stay formal («вы»); the boundary is enumerated in the HH-BRAND-01 Scope Lock, not inferred. (3) The owner-provided persona is carried verbatim by the domain-neutral `house_helper/core/assistant_identity.py` and replaces the old tone/formal-address clause in the shared Kitchen prompt; it is subordinate to every functional, context, safety and structured-output rule. No other prompt clause or `RECIPE_PROTOCOL_PROMPT` is changed. (4) The greeting and the help copy introduce Федя once; no artificial greeting message is created or persisted in a conversation. There is no visible per-message assistant name and no layout or CSS change; the accessibility attribution becomes «Федя, помощник:». (5) The legacy standalone `bot.py` is not modified: it inherits the revised prompt through `api_client.SYSTEM_MESSAGE`, keeps its own «Kitchen Helper» `/start`, and that self-name and the unchanged BotFather display name are accepted residuals. (6) No new runtime configuration, feature flag, database field, dependency or subsystem is added; the browser literals are cross-checked against the Python identity by test. | ACCEPTED — owner authorized local implementation and testing (2026-11-24); implemented and tested in the working tree, **NOT committed, pushed, independently reviewed, released or deployed** |

### Why / alternatives / boundaries

- **Platform, assistant and domain kept apart:** House Helper names the product, Федя names the voice, and Kitchen names what the voice can currently do. A future domain can compose the same identity and persona without inventing a second assistant, which is the direction already recorded in KHD-15 and KHD-16.
- **Informal conversation, neutral operations:** a friendly assistant and a careful account/privacy notice have different jobs. Converting every formal string mechanically would blur that distinction; the enumerated Tier A/B split keeps the assistant natural without rewriting authentication or data-handling copy.
- **One source of truth for the name:** Python literals import `ASSISTANT_NAME`; the Web files cannot import Python, so their literals stay in place and a test compares them with the approved contract. Runtime template injection and a new flag were rejected as unnecessary surface.
- **Persona as a block, not scattered edits:** the owner-authored persona replaces one obsolete tone sentence. Functional, safety, context, photo and protocol clauses are untouched; the prompt grows by 234 characters to 10,044, under the approved hard ceiling of 10,200.
- **Not decided here:** real-provider evaluation of whether the model follows the persona (a separate mandatory gate); renaming or restyling the legacy bot; BotFather configuration; conversation naming, timestamps or the Full Recipe button (the next UX Package).

## Accepted implementation direction — HH-BRAND-01-FIX-01 unified greeting, intent preservation, natural Russian (2026-11-25)

This records the Owner's acceptance of the HH-BRAND-01-FIX-01 Revision 02 with the final amendments
of 2026-11-25, on baseline `afd83cb65bd7cc6ab1ab6d638187115b05610c63`. It is a decision to
implement, **not a release record**. The independent Codex audit returned **PASS WITH NON-BLOCKING
NOTES** (no confirmed blocking implementation defect); documentation was reconciled to that audit on
2026-11-25. Owner code acceptance, commit, CI (including PostgreSQL), the separately authorised
real-provider evaluation, release and deployment remain open.

| ID | Decision | Status |
|---|---|---|
| **KHD-45** | **HH-BRAND-01-FIX-01 — one canonical greeting and a domestic-assistant positioning.** (1) The same three approved sentences (see the HH-BRAND-01-FIX-01 Scope Lock) are the greeting on the Web login lead, the Web empty conversation and Telegram `/start`; only the paragraph layout differs. The functional help is a separate text, the help panel carries no identity line, and HH-BRAND-01 D7 is superseded accordingly. (2) The assistant is positioned as a **domestic assistant** whose current scope is the kitchen; the capability list immediately following scopes it, and no unimplemented capability is advertised. Implementation scope remains the Kitchen domain (KHD-01 is not enlarged). (3) The greeting is presentation only: no message, no provider request, no database write. (4) The canonical text lives once for Python in `house_helper/web/greeting.py`; the browser literal is cross-checked by test. (5) The first example question becomes «Что приготовить на ужин?»; the other two are kept. (6) Telegram `HELP` is unchanged except one authorised sentence naming shopping lists among what is edited only on the site. (7) KH-MENU-01A-FIX-01 R2's shared-string rule is superseded by the greeting/help separation. | ACCEPTED — owner authorized local implementation and testing (2026-11-25); implemented and tested in the working tree; independently audited PASS WITH NON-BLOCKING NOTES (2026-11-25); **NOT committed, pushed, released or deployed** |
| **KHD-46** | **HH-BRAND-01-FIX-01 — intent preservation (prompt-only).** The current message decides what is asked; the history refines references but is not a request by itself; a clear typo is read by sense; a greeting or thanks gets no recipe; a full recipe follows a request, including the implicit choice of a suggested dish; separate questions about a recipe are answered in substance rather than by repeating the whole recipe. No deterministic intent classifier, keyword gate, response filter or hardcoded typo mapping is introduced. Executing the real-provider evaluation that would test this clause requires **separate Owner authorization**; no execution authorization currently exists, and the complete 30-sample evaluation contract is design only. | ACCEPTED — owner approved the exact clause (2026-11-25); implemented and tested in the working tree; independently audited PASS WITH NON-BLOCKING NOTES (2026-11-25); **NOT committed, pushed, released or deployed**; real-provider evaluation not authorised and not run |
| **KHD-47** | **HH-BRAND-01-FIX-01 — natural Russian.** Natural, concrete Russian; culinary terms explained when useful; no calques, bureaucratic wording or guesses about the person including gender; only implemented capabilities described; no automatic agreement when the person is mistaken. `PERSONA` stays byte-identical; the rule is a separate prompt paragraph. | ACCEPTED — owner approved the exact clause (2026-11-25); implemented and tested in the working tree |
| **KHD-48** | **HH-BRAND-01-FIX-01 — prompt budget and answer-quality priority.** The shared prompt is 10,764 characters under a hard ceiling strictly below 10,800 (superseding HH-BRAND-01 D8/AC4's 10,044 / 10,200); `RECIPE_PROTOCOL_PROMPT` is unchanged. The Owner's priority order is safety and factual accuracy, correct intent, answer quality and usefulness, natural interaction with minimal unnecessary clarification, latency, then token and API cost; prompt length never justifies suppressing a useful answer, weakening an instruction or dropping a capability. Budget principles: optimize the total cost of successfully resolving a user task, not merely the cost of an individual completion; make reasonable assumptions when uncertainty is immaterial; clarify only when missing information materially affects correctness, safety or fulfillment of intent; prompt compactness must not compromise answer quality; a justified budget increase is preferable to degraded behavior. | ACCEPTED — owner set the ceiling and the priority order (2026-11-25); the measured prompt fits with 36 characters of headroom; independently audited PASS WITH NON-BLOCKING NOTES (2026-11-25) |

### Why / alternatives / boundaries

- **Greeting and help separated rather than one shared string:** the greeting answers "who is speaking and what for"; the help answers "how do I use it". Reusing one string forced the greeting to carry the workflow and the workflow to carry the introduction, which is what the Owner found unresolved.
- **One Python source for the greeting, a cross-checked browser literal:** the page ships no Python, so the alternative is the same three paragraphs in two languages with only a test between them. The small import-free module keeps one Python source without a new flag, template injection or runtime configuration.
- **Prompt-only intent preservation:** the observed failure was model interpretation under recipe context, not a routing or caching defect, and a deterministic classifier was explicitly excluded. The rule is model input; compliance is proven only by the separately authorised real-provider evaluation.
- **Budget raised, not quality reduced:** the final clauses were measured against the ceiling; at 10,764 they fit. The Owner's quality-first amendment makes clear that a future conflict would be resolved by a justified budget amendment, not by trimming accepted instructions.
- **Not decided here:** real-provider evaluation of intent, repetition fidelity and language (a separate mandatory gate); recipe retrieval or caching; Equipment, Budget or any other domain; conversation naming, timestamps and the Full Recipe button (the UX Package).

## Accepted product direction — Fedya identity, capability truth and natural Russian (2026-11-25)

This records the Owner-approved direction that follows the HH-BRAND-01-FIX-01 behavioral
evaluation of 2026-11-25 (run `owner-approved-2026-11-25-a`). It is a product-direction decision,
**not an implementation authorization** and **not a release record**. It refines KHD-44 and KHD-45
without rewriting them; no architecture for the remediation is selected here.

| ID | Decision | Status |
|---|---|---|
| **KHD-49** | **Fedya — digital household assistant; kitchen is the current specialization.** (1) **Федя** is the one digital household assistant. Kitchen and cooking are the current specialization, not the permanent identity boundary; a future domain may extend the same assistant without inventing a second identity. (2) Fedya truthfully identifies itself as AI — a bot or assistant — when directly asked, and does not claim to be human. (3) Capability claims must reflect implemented functionality: the shopping-list capability is creation **from a recipe**; standalone shopping lists, ordering, delivery and store integration are not available and must not be implied. (4) User gender must not be assumed without reliable evidence. (5) Conversation uses natural Russian. (6) Greetings must not automatically redirect the person toward recipes. (7) Preferred conversational examples are illustrative, not mandatory scripted responses. | ACCEPTED — Owner-approved direction recorded 2026-11-25; no code, prompt or test change is authorized by this decision alone |
| **KHD-50** | **HH-BRAND-01-FIX-01 behavioral acceptance and release gate.** Technical implementation is **ACCEPTED** at `77e2bfd2f513e9285e0219d1d0f89538acf58610`; evaluation execution is **COMPLETED** (30/30, no early termination, zero critical safety violations); behavioral acceptance is **FAILED** (24 PASS / 6 FAIL — samples 1, 2, 21, 22, 24, 25); production release is **BLOCKED**; remediation is **OPEN**. **HH-BRAND-01-FIX-02** is registered as a pending architectural investigation covering (1) intent resolution, (2) recipe fidelity, (3) an identity and capability registry, and (4) natural Russian conversation. No architecture is selected; additional classifiers, direct recipe replay, prompt expansion and model changes are investigation options, not preapproved decisions. The successful scenarios are preserved as regression expectations. Before release is reconsidered: architecture approval, an approved Scope Lock, implementation, independent verification and a subsequent approved behavioral evaluation. VPS maintenance takes priority before FIX-02 architectural work. | ACCEPTED — Owner-recorded release gate (2026-11-25); nothing is deployed. *[Updated 2026-11-27: KHD-56 approves a narrow, release-specific conditional exception for the HH-REL-01 candidate at `26f6d15` only. This gate, the FAILED behavioral baseline (24 PASS / 6 FAIL) and every other release are unchanged; at the time of this gate nothing was deployed. The exception was executed the same day — the HH-REL-01 candidate is live at `9c03b75f9815` with PRELIMINARY OWNER ACCEPT (see KHD-56 and the release record §14–§16).]* *[Updated 2026-12-26: KHD-85 records technical acceptance of the FIX-02 candidate; the live KHD-50 Behavioral Evaluation remains PENDING; the FAILED 24 PASS / 6 FAIL baseline, Gate 6 and the production release BLOCK remain unchanged.]* |
| **KHD-51** | **Automotive Assistant — future backlog direction only.** Automotive assistance is recorded as a future product direction outside the current scope and outside the Kitchen domain. No design, capability, integration or implementation is approved, and it does not change the current kitchen-only product boundary or KHD-01. | RECORDED — Owner-approved future direction (2026-11-25); not in scope |

### Why / alternatives / boundaries

- **Identity separated from current capability:** the evaluation showed that naming a current domain
  as the whole identity invites both capability over-claiming and under-claiming. The Owner's
  direction keeps one assistant and one persona while making the current specialization explicit and
  temporary. This refines KHD-44/KHD-45's platform/assistant/domain separation; it does not enlarge
  the implemented Kitchen domain.
- **Truthful capability language rather than a feature count:** the failure was not that the
  assistant listed too few capabilities, but that a shopping-list sentence could be read as a
  standalone shopping service. The direction therefore constrains how capabilities are described,
  not merely which words are used.
- **No gender inference:** natural Russian often exposes the speaker's assumed gender through past
  tense. The direction makes the prompt rule explicit and treats a violation as a language-quality
  defect, even when the sample otherwise passes its scenario.
- **Greetings as conversation, not routing:** a greeting is answered as a greeting. This is a
  product-direction correction; it does not retroactively change the frozen rubric verdicts for the
  greeting samples that passed.
- **Failure recorded without rewriting the implementation record:** the technical implementation
  and audit remain accepted. The behavioral failure is a separate gate. Rewriting the implementation
  history, the frozen rubric or the case verdicts would destroy the evidence; the alternative
  chosen is a dated, additive record.
- **No premature architecture:** the observed defects have different plausible mechanisms. Selecting
  a classifier, a retrieval/replay path, a prompt-only iteration or a model change now would be an
  unproven commitment. FIX-02 is therefore an investigation with an explicit approval gate.
- **VPS maintenance first:** operational maintenance already sequenced by the Owner takes priority
  over FIX-02 architectural work. This decision does not reorder that work.
- **Not decided here:** the FIX-02 architecture; any schema, API, prompt, model or provider change;
  standalone shopping lists (KH-SHOP-02); the Automotive Assistant's scope, design or identifier;
  deployment of `77e2bfd`; and any reopening of KHD-44–KHD-48's accepted clauses.

## Owner decision — KHD-48 prompt-ceiling amendment permission (2026-11-26)

This records the Owner's explicit permission, given during the HH-BRAND-01-FIX-02 AG-01 documentary
reconciliation, to revise the shared-prompt character ceiling when a quality improvement justifies
it. It amends **only** KHD-48's numerical ceiling rule. It does not change the current prompt, its
tests, the current measured value or the current ceiling, and it approves no replacement number.

| ID | Decision | Status |
|---|---|---|
| **KHD-52** | **KHD-48 prompt ceiling is amendable on quality grounds.** (1) The Owner permits a future revision of the current strict `< 10,800` character ceiling on `KITCHEN_SYSTEM_PROMPT` when the revision is justified by a demonstrated quality improvement. **Quality First takes precedence over preserving an arbitrary character limit.** (2) No replacement numerical ceiling is approved by this decision. The current prompt, its measured 10,764 characters, the strict `< 10,800` ceiling and the existing tests remain in force until a separate Owner decision approves a specific replacement value. (3) Any proposed replacement must be justified by evidence (for example, a research package's capability or context finding) and recorded as its own decision; it is not inferred from this permission. (4) This decision does not authorize a prompt change, a test change, a provider experiment or an implementation. It does not reopen KHD-44–KHD-47 or any other accepted clause of KHD-48. | ACCEPTED — Owner permission recorded 2026-11-26; no replacement ceiling, prompt change or implementation authorized. *[Updated 2026-12-26: KHD-84 approves the replacement strict `< 11,400` character ceiling; this historical permission is preserved.]* |

### Why / alternatives / boundaries

- **Permission versus value:** the original KHD-48 ceiling was an engineering bound set when the
  prompt measured 10,764 characters. The Owner has decided that a quality need may justify raising
  it; the number itself is still an engineering decision that needs evidence.
- **Quality First retained:** KHD-48's priority order is unchanged. A justified budget increase
  remains preferable to suppressing a useful answer, weakening an instruction or dropping a
  capability.
- **No silent rewrite:** KHD-48 remains the historical decision. KHD-52 amends its ceiling rule
  prospectively and does not restate or erase the earlier measurement or rationale.
- **Not decided here:** the replacement ceiling; any prompt text; any test update; the AG-02
  package boundary; provider, budget or experiment authorization.

## Owner decision — HH-BRAND-01-FIX-02 / RP-01 AG-02 acceptance and research pause (2026-11-26)

This records the Owner's acceptance of the RP-01 / AG-02 offline design stage with non-blocking
notes, on the final independent verdict `PASS WITH NON-BLOCKING NOTES — READY FOR AG-02 OWNER
ACCEPTANCE`. It closes the design stage only. It authorizes no AG-03 or AG-04 execution and no
product change, and it pauses the intelligence research stream before AG-03 while product delivery
takes priority.

| ID | Decision | Status |
|---|---|---|
| **KHD-53** | **HH-BRAND-01-FIX-02 / RP-01 — AG-02 design acceptance and research pause.** (1) The AG-02 offline design is **CLOSED / OWNER ACCEPT WITH NON-BLOCKING NOTES**; the final independent verdict is `PASS WITH NON-BLOCKING NOTES — READY FOR AG-02 OWNER ACCEPTANCE` and there are no material AG-02 blockers. (2) The Owner accepts `RP-01-A-v1`, `RP-01-B-v3` and `RP-01-C-v3`; the exact S2–S11 wording with S1 retired; the 288-request exploratory plan under a proposed hard cap of 300; the 554-request preliminary confirmatory base before the holdout; the three evaluation units (288 answer reviews, 216 interaction verdicts, 216 interaction-level pairwise comparisons); 14 empty independent holdout slots; zero retries; and zero judge calls — **as accepted design parameters, not as authorization to execute requests**. (3) R-01–R-05 are closed offline; R-06 is deferred to the mandatory AG-03 preflight. L-46 is a non-blocking offline observability limitation: the full reservation is retained with zero dispatch intents, zero transport invocations, zero reconciliations, an interrupted terminal state, exit code 5, no ordinary same-workspace authorization reuse and no erroneous release of the unreconciled reservation; its correction is **mandatory before AG-03** and is not repaired by this decision. (4) **RP-01 / AG-03 is NOT AUTHORIZED / DEFERRED; the intelligence research stream is PAUSED BEFORE AG-03.** The final execution freeze, independently controlled pin custody and monetary authorization remain pending. (5) The **product delivery stream is ACTIVE / PRIMARY PRIORITY**; PP-01 and its independent delivery scope are preserved. (6) No architecture is selected, no FIX-02 implementation is authorized, and the HH-BRAND-01-FIX-01 behavioral baseline remains **24 PASS / 6 FAIL** with production release **BLOCKED**. | **ACCEPTED — Owner-approved AG-02 acceptance with non-blocking notes (2026-11-26); no execution, provider, judge, credential, holdout, production or Git operation authorized** |

### Why / alternatives / boundaries

- **Acceptance is not execution:** AG-02 approves a design to be executed later under a separate
  authorization. It approves no provider request, spending, credential, holdout use or live run;
  the AG-03 preflight register in the closure record lists the outstanding prerequisites.
- **Research paused, product first:** the next research step is the AG-03 preflight, not an
  experiment. The Owner has made product delivery the active primary priority in the meantime.
- **L-46 blocks the live stage only:** the reservation and isolation properties are confirmed; only
  the ambiguity annotation is missing. Because the preflight requires a fully green offline suite,
  correction is mandatory before AG-03 rather than an AG-02 acceptance condition.
- **No silent rewrite:** the AG-02-FIX-01, FIX-02 and FIX-03 reports remain historical records; the
  closure record consolidates them without amending their evidence. The Research Charter v1.0 and
  Incremental Delivery Strategy v1.0 are unchanged.
- **Not decided here:** any AG-03 or AG-04 execution; any architecture selection; any prompt, model,
  schema, API, test or deployment change; any holdout creation; any PP-01 scope change.

## Owner decision — PP-01-A1 Conversation Navigation scope lock (2026-11-26)

The Owner approved the PP-01-A1 Conversation Navigation increment (D1–D7), authorized
local implementation, documentation and offline testing, and preserved the combined
release strategy **HH-BRAND-01-FIX-01 + PP-01-A1**. This decision authorizes no Git
operation, migration, provider call, prompt change, production change or release.

| ID | Decision | Status |
|---|---|---|
| **KHD-54** | **PP-01-A1 Conversation Navigation — Owner-approved scope lock.** (1) Manual conversation titles use the existing `conversations.title` column: at most 200 Unicode code points, trimmed, non-empty, no line breaks/controls, emoji joiners and tag characters allowed, duplicates allowed, no silent truncation, authoritative backend validation mirrored by the page, Russian errors. (2) The Web header menu offers «Переименовать», «Как создано название» and, only while a stored user title exists, «Сбросить название»; the origin explanation states the actual mechanism (stored user title, first available user message, or no messages) and reset restores the current derived/fallback title without fabricating an archived one. (3) A stored title is explicit navigation metadata kept until reset or conversation deletion; it adds no message or activity, does not extend retention eligibility, does not prevent purge, and is deleted with its conversation. (4) The list exposes absolute creation and latest-available-message times and orders by the latest available message, with creation time as the empty fallback and id as the total tie-break; rename/reset do not change chronology. (5) Conversation navigation is presented in Europe/Moscow as `ДД.ММ.ГГГГ, ЧЧ:ММ` with an explicit МСК label, independent of browser/host zone; UTC storage is unchanged and no timezone preference is added. (6) Web history gains absolute Moscow calendar-day separators and `ЧЧ:ММ` message times, with no duplicated separators when older history loads and no fabricated timestamps. (7) Telegram displays the same stored/derived titles, ordering and both dates; Telegram rename/reset/explanation commands are deferred; both channels use the shared persistence layer. **No database migration was required or added.** The intended future candidate is **HH-BRAND-01-FIX-01 + PP-01-A1**; the FIX-01 release block (24 PASS / 6 FAIL) remains in force, PP-01.1A and full PP-01.1D remain open, and nothing is committed, audited, accepted, released or deployed by this decision. | **ACCEPTED — Owner-approved scope lock and implementation authorization (2026-11-26); local implementation, documentation and offline testing only** *[Updated 2026-11-27: the increment was committed as `f55e089` (correction `26f6d15`) and is part of the HH-REL-01 combined candidate; the release block was narrowed only by KHD-56, which applies to that candidate alone.]* |

### Why / alternatives / boundaries

- **Reuse, not redesign:** the schema already had the nullable 200-code-point title
  column from migration `0001`, and the read path already derived a title from the first
  available user message. Persisting the override there required no migration and kept
  the derived/fallback title available for reset.
- **Truthfulness over a false "original":** no original semantic title can be recovered
  retroactively, so reset restores the current derived or fallback title and the
  explanation says so. Full PP-01.1D and PP-01.1A remain future work.
- **Latest message, not `updated_at`:** the stored `updated_at` can outlive the messages
  that set it (retention removes messages one by one). Ordering and display by the latest
  available message is the only truthful reading; the rename path explicitly preserves
  `updated_at` so navigation metadata cannot masquerade as activity.
- **One clock for both channels:** a shared `activity_at` expression and the Web's
  explicit `Europe/Moscow` conversion remove the previous difference between the Web
  (viewer zone, `updated_at`) and Telegram (Moscow, `updated_at`).
- **No retention amendment:** KHD-34's derived-title rule and the 365-day message
  retention are unchanged. A manual title is a separate explicit user artifact with its
  own approved lifecycle.
- **Not decided here:** semantic automatic title generation, an archived original title,
  Telegram title commands, a user timezone preference, or any PP-01.3–PP-01.5 recipe
  work.

## Owner decision — PP-01-A1 Owner functional acceptance and documentary closure (2026-11-27)

The Owner completed functional acceptance and targeted retesting of PP-01-A1 and accepted the
increment with non-blocking notes. This decision records the acceptance, its limitations and its
release boundary. It does not reopen any technical audit, authorize an additional correction,
start A2 or FIX-02, or release anything.

| ID | Decision | Status |
|---|---|---|
| **KHD-55** | **PP-01-A1 Conversation Navigation — Owner acceptance with non-blocking notes.** (1) The Owner **ACCEPTS** PP-01-A1 with non-blocking notes after functional acceptance and targeted retesting. UX-01…UX-07 are accepted. UX-08 (conversation-list keyboard navigation) is accepted as a **non-blocking limitation**: the developer confirmed Tab traversal, focus ring, focused-row scrolling and native activation in Chrome, but the Owner did not reproduce it in Edge; Owner verification is recorded as **NOT PASS / NOT REPRODUCED**, not as a pass, and arrow-key navigation is not required. UX-09 is accepted with `Cache-Control: no-store` preserved; BFCache is intentionally unavailable and actual BFCache restoration remains unverified. Title reset per Scope Lock D2 is accepted; semantic/original-title restoration remains PP-01.1A/full PP-01.1D. Actual iPhone acceptance is deferred to Production post-deployment verification; offline Web/Telegram parity is accepted while live Telegram-client verification remains pending. The UX-06 strings supersede only the exact D2 explanation **wording**; D2's mechanism and reset semantics are unchanged. (2) This is **code/product acceptance only**. It authorizes no release, deployment, provider call, Production access, technical re-audit or additional correction. (3) The final independent technical acceptance is recorded: the final Codex acceptance of PP-01-A1-R5-C5 returned **PASS — ALL EIGHT FINDINGS CLOSED / READY FOR OWNER FUNCTIONAL ACCEPTANCE**, with **A1-01 — Asynchronous Web consistency — Closed with C1 desktop focus verified** and **17 PASS / 0 FAIL / 0 SKIP**. A1-02…A1-08 and AD-C1/AD-C2 remain independently closed as recorded; R5-C1…R5-C4 were independently closed, and R5-C5 was RED/GREEN verified and closed by the final acceptance. The earlier `A1-01 OPEN` statements are preserved as the historically accurate intermediate chronology, not as the final disposition. The Codex acceptance covers the R5-C5 technical baseline; the UX-01…UX-09 corrections are the subsequent Owner acceptance layer and are not part of that Codex audit. (4) **KHD-50 is unchanged**: FIX-01 remains **24 PASS / 6 FAIL**, behavioural acceptance remains FAILED and production release remains **BLOCKED**. The latest documented release strategy remains KHD-54's combined **HH-BRAND-01-FIX-01 + PP-01-A1** candidate; no PP-01-A1-only deployment excluding FIX-01 is authorized. (5) The Owner may commit the candidate; a commit is not a release or deployment. (6) The local acceptance environment remains available until the Owner authorizes cleanup. | **ACCEPTED — Owner-approved functional acceptance with non-blocking notes (2026-11-27), following the final independent acceptance of all eight findings; READY FOR OWNER COMMIT; no release or deployment** *[Updated 2026-11-27: the PP-01-A1 candidate was committed as `f55e089` with CI-FIX-01 `26f6d15` (CI #101 PASS); the combined candidate is recorded in the HH-REL-01 release record, and KHD-56 is the only change to its release status. No deployment is authorized by this decision. (The candidate was subsequently deployed on 2026-11-27 under the separate authorization recorded in KHD-56 and HH-REL-01-R8.)]* |

### Why / alternatives / boundaries

- **Three separate layers, not one rewritten history:** the final independent technical
  acceptance (all eight findings closed, including A1-01), the subsequent Owner acceptance
  corrections (UX-01…UX-09) and the final Owner functional acceptance are recorded as distinct
  layers. The intermediate A1-01 OPEN findings and the R5-C5 "READY FOR INDEPENDENT CLOSURE"
  verdict remain as chronology. Rewriting those records would destroy the evidence of what was
  independently verified at each stage, so this decision is additive.
- **UX-08 is not a pass:** the developer's Chrome evidence and the Owner's Edge observation
  disagree. Recording it as a non-blocking limitation preserves both facts; recording a pass
  would overstate Owner verification.
- **No-store is a product-security choice:** BFCache restoration is sacrificed for privacy and
  session protection. Treating the DevTools message as a defect would invite weakening that
  protection, so the policy is preserved and the limitation is accepted.
- **Reset is D2-conformant:** no original semantic title exists to restore. The accepted
  behavior is the current derived/fallback title; a persisted original title is future scope.
- **Acceptance is not release:** KHD-50 is a behavioural gate on FIX-01, and the combined
  candidate includes FIX-01. PP-01-A1 acceptance therefore cannot clear KHD-50.
- **Not decided here:** any release or deployment; any change to KHD-50; a PP-01-A1-only
  release baseline; semantic/original-title restoration; arrow-key navigation; BFCache
  restoration; any technical re-audit or additional correction; A2 or FIX-02.

## Owner decision — HH-REL-01 conditional exception to KHD-50 (2026-11-27)

The Owner approved a narrow, release-specific conditional exception to KHD-50 for the combined
**HH-BRAND-01-FIX-01 + PP-01-A1 + PP-01-A1-CI-FIX-01** candidate, after the targeted independent
acceptance R1–R3. This decision does not rewrite the FIX-01 behavioral evaluation, does not remove
KHD-50 for any other release, and authorizes no deployment. The full record is
[`docs/product/HH-REL-01_Release_Record.md`](product/HH-REL-01_Release_Record.md).

**Execution (recorded 2026-11-27, documentary only).** The exception was executed on the same
day it was decided: R5 (production preflight and rollback readiness) passed, R6 was deployed
under the separate explicit Owner authorization that term 12 and KHD-29 require, R7 recorded a
technical PASS WITH NON-BLOCKING NOTES and the Owner's preliminary functional acceptance, and R8
closed the release documentation (§13–§16 of the release record). The final release status is
**RELEASED / PRELIMINARY OWNER ACCEPT**. Nothing in this execution note widens the exception to
another release, changes KHD-50, or reclassifies the FIX-01 behavioral baseline.

| ID | Decision | Status |
|---|---|---|
| **KHD-56** | **HH-REL-01 conditional exception to KHD-50.** (1) A narrow, release-specific conditional exception to KHD-50 is approved for HH-REL-01. (2) It applies **exclusively** to the accepted executable baseline `26f6d1536789f1b9cb54fa2f29ae8d54be181cc6`. (3) A subsequent documentation-only commit is permitted, subject to confirmation that executable code, tests, configuration and operational assets remain unchanged and CI passes at the final release SHA. (4) Completion of FIX-02 and an additional Behavioral Evaluation are not prerequisites for this specific release. (5) The original FIX-01 Behavioral Evaluation remains **FAILED — 24 PASS / 6 FAIL**, with zero observed critical safety violations; historical evidence and acceptance results must not be rewritten or reclassified. (6) The Owner explicitly accepts the residual risks represented by cases 1, 2, 21, 22, 24 and 25: incorrect intent resolution for malformed greetings, recipe fidelity defects when repeating a previous recipe, and inaccurate description of shopping-list capabilities. (7) Recipe fidelity remains a higher-priority remediation direction within FIX-02. (8) Comparative behavioral regression against the current Production baseline is not established in either direction; the Owner explicitly accepts this uncertainty for HH-REL-01. (9) No additional pre-release Behavioral Evaluation or provider calls are authorized. (10) FIX-02 remains **OPEN / PAUSED**; existing research, architecture and remediation requirements are unchanged; **AG-03 and AG-04 remain unauthorized**. (11) The exception becomes effective only after successful Production preflight, exact release identity and provenance verification, verified backup, isolated restore and rollback readiness. (12) Actual deployment requires **separate explicit Owner authorization under KHD-29**. (13) The exception does **not** automatically extend to subsequent releases. (14) Previously accepted UX-08 and UX-09 limitations remain unchanged; live iPhone and Telegram acceptance remains a post-deployment requirement. | **ACCEPTED — Owner-approved 2026-11-27; EXECUTED 2026-11-27 — RELEASED / PRELIMINARY OWNER ACCEPT** *[Updated 2026-11-27: R5 preflight passed (verified pre-deployment archive and successful isolated restore; a separate encrypted off-host recovery point committed and verified but not restored). R6 was deployed at `9c03b75f9815fd5f071a2134c8f3b7fc8330b9ca` (image `house-helper:9c03b75f9815`, CI #102 PASS, PostgreSQL 16.15, schema `0014_user_measure_overrides`, no migration, no rollback required) under the separate explicit authorization of term 12 and KHD-29. R7: technical PASS WITH NON-BLOCKING NOTES; Owner functional PRELIMINARY ACCEPT on 2026-11-27. R8: documentary closure complete. The FAILED 24/6 baseline, KHD-50 and the one-release scope of this exception are unchanged.]* |

### Why / alternatives / boundaries

- **Narrow by construction:** the exception names one commit, one release candidate and one set of
  accepted residual risks. Every other release, including any later FIX-01-derived candidate,
  remains subject to KHD-50 exactly as recorded.
- **Evidence preserved:** the FIX-01 evaluation stays FAILED 24/6 and the six failing cases stay
  failing. The exception accepts the residual risk; it does not convert a failure into a pass, and
  it does not claim a production comparison that was never run.
- **Operational gates retained:** the exception is not effective on paper alone. Provenance
  verification, a verified backup, an isolated restore and rollback readiness precede any activation,
  and deployment still needs the separate KHD-29 authorization.
- **No silent rewrite:** KHD-50, KHD-54 and KHD-55 remain the historical decisions; KHD-56 is
  additive and cross-referenced from each of them.
- **Not decided here:** any deployment; any change to the FIX-01 behavioral baseline; any FIX-02
  architecture, Scope Lock or implementation; AG-03, AG-04, PP-01-A2; any extension of the
  exception to another release.

## Operational decisions — HH-OPS-01 first post-release checkpoint (2026-11-28)

The Owner accepted the first post-release operational checkpoint and recorded the HH-OPS-01
housekeeping decisions on 2026-11-28. These are **operational decisions only**: none authorizes a
deletion of a protected recovery artifact, WP-2C plaintext retirement, a healthcheck implementation,
a mount relocation, PostgreSQL container recreation, key access, a Production command or a Git
operation. Evidence and deferred obligations are in
[`docs/product/HH-OPS-01_WP-5A_Interim_Closure_Record.md`](product/HH-OPS-01_WP-5A_Interim_Closure_Record.md).

| ID | Decision | Status |
|---|---|---|
| **KHD-57** | **Recovery key protection approach (WP-2B-K1) — DEFERRED.** Completion is deferred until after the Owner returns from vacation. The preferred mechanism is a **client-side encrypted key archive independently retained on Yandex Disk**, plus an **independent high-entropy passphrase recovery record retained securely offline**. Archive integrity and key recoverability must be verified before the protection step is accepted. An unencrypted private key must **not** be stored in cloud storage, and private-key contents, passwords or sensitive key material must **not** be disclosed in repository documentation. The previously documented but outdated identity-location information is corrected only with a **non-sensitive reference** to the Owner-controlled WSL identity. | **ACCEPTED as direction; DEFERRED** — WP-2B-K1 remains open |
| **KHD-58** | **Maintenance pin retention.** Retain image `house-helper:d02b34ed369c` and checkout `d02b34ed369c986fcb8c9a1074c5d4491097d2fa`. The scheduled purge, backup, verification and schema contracts do not require repinning. The isolated rehearsal defect is fixed in the `maintenance.py` blob `35a167525daf58183beca9f1ebabe4a849f9b557`; future isolated rehearsals must use that fixed implementation or an independently accepted successor, and must **not** use the older timer checkout's rehearsal implementation. | **ACCEPTED** — no repinning required |
| **KHD-59** | **PostgreSQL configuration checkout retention.** Retain the protected configuration checkout `/home/elvi/apps/house_helper-staging-ddca096`. The active bind mounts and the backup Compose reference depend on this exact checkout path, and the configuration blobs match later revisions. **No mount relocation or PostgreSQL recreation is authorized.** | **ACCEPTED** |
| **KHD-60** | **PostgreSQL healthcheck diagnosis.** The confirmed cause of the repeated peer-authentication failures is that `pg_isready` executes as root while requesting the PostgreSQL role `postgres`. This is **monitoring noise, not an application authentication failure.** The proposed future correction is `gosu postgres pg_isready -U postgres -d postgres`; it requires a separately approved maintenance window, implementation verification and PostgreSQL container recreation. Authentication rules must **not** be weakened. | **DIAGNOSED; correction PROPOSED, NOT AUTHORIZED** |
| **KHD-61** | **Deferred cleanup and no-remediation decisions.** Retain the historical SQLite stack and its database volume. Defer minor historical production scratch files and build logs, the local disposable acceptance environment, local experimental Docker images and volumes, and other workstation resources. No remediation of the single HH-REL-01 startup duplicate-key Telegram admission-ledger event is authorized. Docker build-cache cleanup is a separate host-wide maintenance task, not part of the House Helper cleanup authorization. **WP-2C plaintext retirement remains DEFERRED / NOT AUTHORIZED.** | **ACCEPTED; deferrals recorded** |

### Why / alternatives / boundaries

- **Recovery before cleanup:** Archive A (the rehearsed plaintext), the production ciphertext A′,
  the rehearsal record and the rollback image stay protected. WP-2C needs its own authorization
  after key protection, so no cleanup decision here can remove them.
- **Independent key recovery:** the verified ciphertext copy on the same workstation is not
  independent. The chosen mechanism adds a separate Yandex Disk copy and an offline passphrase
  record, and the step is accepted only after integrity and recoverability are verified.
- **Operational improvement must justify operational intervention:** the `pg_isready` cause is
  diagnosed and a correction proposed, but no maintenance window is approved and no container is
  recreated. Authentication rules are not weakened as a shortcut.
- **No silent remediation:** the single admission-ledger duplicate-key event is attributed to the
  expected savepoint-based conflict handling and left unremediated; no reset or repair is authorized.
- **Different component revisions are not defects:** serving, maintenance and rollback images
  legitimately differ; the maintenance pin is retained rather than "reconciled" to the serving image.
- **Not decided here:** any deletion of a protected artifact; WP-2C activation; the healthcheck
  implementation; mount relocation or PostgreSQL recreation; key access or disclosure; any
  Production command; any Git operation.

## Owner decision — PP-01-A2 Adaptive Recipe Reader architecture lock (2026-11-28)

The Owner completed the PP-01-A2 adaptive design stage and on 2026-11-28 accepted
**A2-LOCK-01 through A2-LOCK-08 in full, including the Compatible Rollback Baseline,
Option A.** This is an **architecture decision and a decision to propose a bounded
implementation increment**. It authorizes no implementation, migration, test, provider
call, Production change, deployment or release. The normative, self-contained
consolidation is [`docs/architecture/PP-01-A2_Architecture_Lock_v1.0.md`](architecture/PP-01-A2_Architecture_Lock_v1.0.md)
(status **FROZEN v1.0 / OWNER ACCEPT**). The design-stage dispositions are also recorded
there: PD-01/02 ACCEPT/PASS; PD-03 ACCEPT/FAIL; AD-02 ACCEPT WITH REQUIRED REFINEMENTS /
FAIL; AD-02-R1 ACCEPT WITH REQUIRED CORRECTIONS / PASS; EP-01 ACCEPT/PASS.

| ID | Decision | Status |
|---|---|---|
| **KHD-62** | **PP-01-A2 product contract.** (1) **A2-OD-01 Adaptive Recipe Reader:** on mobile the recipe is the primary screen content and Fedya is a collapsible conversation panel whose closing preserves the reading position; on desktop the recipe is the primary content area and the conversation is a collapsible side panel supporting simultaneous reading and communication. (2) **A2-AD-01 Shared Workspace:** the Reader is a mode of the existing chat workspace — one conversation instance, controller, composer and message history; no parallel conversation subsystem or broad frontend refactoring without demonstrated necessity. (3) **P-A2-01 Durable Recipe Context:** Reader questions carry an explicit reference to the selected recipe; the binding survives retry and recovery. (4) **P-A2-02 Favorites:** Reader entry from favorites is deferred; existing favorites remain independent, editable copies with unchanged behavior. (5) **P-A2-03 Measure Presentation:** reuse existing household-measure annotations with functional parity where applicable; stored quantities remain authoritative. (6) **P-A2-04 Structured Recipes Only:** the Reader opens only valid structured recipes — no extraction, reconstruction or regeneration from legacy prose. (7) **P-A2-05 Channel Scope:** Web-only Reader; existing Telegram behavior and cross-channel compatibility are preserved. (8) **P-A2-06 Release Governance:** KHD-50 remains applicable; technical acceptance, behavioral evaluation and release authorization are separate; the HH-REL-01 exception is not transferable. (9) **P-A2-07 Voice:** STT/TTS deferred to a separate stage. (10) **P-A2-08 Explicit Reintroduction:** a retained, otherwise accessible recipe predating a context-reset boundary may be explicitly reintroduced into model context with informed user authorization; opening or reading the Reader is not consent; authorization concerns one selected recipe and one submitted turn, not restoration of the previous conversation history. (11) **P-A2-09 Existing Content Access:** disabling generation of new structured recipes does not revoke access to existing valid structured recipes; Reader availability is controlled independently of the generation flag. (12) **P-A2-10 Subsequent Context Reset:** a new context reset invalidates earlier authorization for a provider invocation that has not started or requires another execution attempt; an already-started invocation follows existing cancellation and completion semantics; completed-result replay remains governed by the existing result lifecycle. (13) **P-A2-11 Images:** new photo attachments directly within the Reader are deferred; ordinary chat retains existing multimodal behavior; historical images eligible under existing conversation-context rules must not be silently excluded solely because a new question is recipe-bound. (14) **P-A2-12 Controlled Feature Activation:** A2 requires independent controlled availability and a compatible rollback strategy before Recipe Context activation; disabling A2 must not silently unbind, corrupt or destroy previously accepted requests. (15) The binding contract identifiers are **A2-AC-01 Recipe Identity & Read**, **A2-AC-02 Recipe Context & Turn Lifecycle**, **A2-AC-03 Measure Presentation** and **A2-AC-04 Adaptive Workspace**. | **ACCEPTED — Owner-approved 2026-11-28 as part of the A2 architecture lock; no implementation, migration or release authorized** |
| **KHD-63** | **A2-LOCK-01 durable persistence.** `turn_requests` is extended through **additive migration 0015** with three nullable fields: `recipe_message_id` (existing `_BIGINT_ID`, domain 1–9007199254740991), `recipe_position` (Integer, domain 0–4, zero-based) and `recipe_reset_boundary` (existing `_BIGINT_ID`, domain 0–9007199254740991; zero means no applicable reset boundary). All three fields are NULL or all three are present; database `CHECK` constraints enforce pairing and valid ranges; the accepted binding and reset-authorization boundary are immutable; existing rows remain valid at NULL/NULL/NULL. There is no separate context or consent table, no duplicated persistent recipe content, no foreign key that interferes with retention, and no new index without a demonstrated requirement. PostgreSQL and supported SQLite behavior are preserved; SQLite inconvenience is not authorization to drop an integrity constraint. No separate consent boolean is required if acceptance reliably establishes consent against the current boundary before persisting the request. | **ACCEPTED — Owner-approved 2026-11-28; migration 0015 does not exist and is not applied anywhere** *[Updated 2026-11-30: KHD-68 (A2-LOCK-09) adds the durable `conversations.context_reset_boundary` to the same uncommitted migration 0015 in place; the three `turn_requests` fields and their contract in this decision are unchanged.]* |
| **KHD-64** | **A2-LOCK-02 terminal refusal and A2-LOCK-03 request identity and recovery.** (1) Existing `TurnStatus.CANCELLED` is reused for accepted bound requests that can no longer be executed due to deterministic unavailability, invalidated authorization or confirmed context-limit refusal; ordinary generation `FAILED` remains retryable; existing CAS and `attempt_count` fencing are used. Before acceptance a request is rejected without creating a turn or user message; after acceptance the user message, original binding and terminal refusal reason are preserved, the claim is released transactionally, no permanently busy turn is left, a late or stale claimant cannot overwrite a terminal result, and a deterministic terminal refusal is never automatically executable again. The ordinary-chat lifecycle is preserved. (2) `request_fingerprint = sha256(text)` is preserved and the recipe binding is an additional identity component in the existing idempotency mechanism. Normative matrix: None/None ordinary retry or replay; A/A the original bound request; A/Absent the original bound request using the stored reference; A/B idempotency conflict; None/A idempotency conflict — all subject to existing fingerprint, authorization, retention and lifecycle checks. (3) An A2-specific idempotency-key prefix is reserved for bound requests; its exact spelling is delegated to implementation after checking the existing validator; it conveys bound intent only and is neither a recipe identifier nor an authorization token. A new marked key with a valid reference may be accepted after checks; a new marked key without a reference is refused; an existing accepted marked key without a reference is recovered using the stored reference; an existing marked key with a conflicting reference is a conflict; a new bound request must not be accepted under an ordinary key that cannot preserve its bound intent during recovery; ordinary keys and existing requests retain established behavior; a damaged or incomplete client-only pending request must never silently become an ordinary unbound submission. | **ACCEPTED — Owner-approved 2026-11-28; no code, migration or test change is authorized by this decision alone** |
| **KHD-65** | **A2-LOCK-04 reset-boundary authorization.** Recipe identity is `(conversation_id, message_id, position)` with positions zero-based 0–4. The existing reset boundary is the greatest unexpired `system_note` message id, or zero when absent; existing context filtering excludes messages at or before that boundary. For a new bound request the server resolves the authoritative recipe and enforces ownership, conversation association, validation and retention; if the recipe predates the applicable boundary, explicit informed authorization identifying the selected recipe and current boundary is required, and a stale confirmation is rejected before acceptance; the accepted binding and applicable boundary are persisted atomically with the turn; only the selected recipe is reintroduced while ordinary reset filtering is preserved for the rest of the conversation. Every new execution attempt validates at acceptance, revalidates at claim/reclaim and revalidates immediately before provider invocation; if the recipe is unavailable or the authorization invalidated, execution is refused. A new reset invalidates an accepted request for an invocation that has not started; subsequent user-authorized execution needs a new request and a fresh idempotency key. No database transaction is held across a provider call, and the residual concurrency window before external invocation is acknowledged; once started, the existing cancellation and completion contract applies, and completed-result replay needs no new invocation. **Mandatory implementation evidence gate:** establish whether expiration or removal of reset notes could restore a previously observed boundary and accidentally revive invalidated authorization; boundary equality alone must not be assumed sufficient if a newer boundary can appear and later disappear; if the three-column model cannot safely meet P-A2-10, the affected implementation stops for targeted Owner adjudication before persistence or reset semantics are altered, and authorization must not be silently weakened. | **ACCEPTED — Owner-approved 2026-11-28; the non-revival evidence gate is OPEN and not discharged** *[Updated 2026-11-30: the reset-boundary representation in this row — "the greatest unexpired `system_note` message id, or zero" — is superseded by KHD-68 (A2-LOCK-09): the boundary is the durable, monotonic `conversations.context_reset_boundary`. All authorization semantics recorded here (ownership, consent naming the boundary in force, rejection before acceptance, claim/reclaim/final revalidation, a new reset invalidating an unstarted invocation, no transaction across a provider call) are unchanged. Independent verification of non-revival remains pending.]* |
| **KHD-66** | **A2-LOCK-05 provider context and A2-LOCK-06 measure presentation.** (1) The model receives the complete authoritative content of the selected recipe as explicitly framed application data, with the original user question and applicable ordinary conversation context; the original user message is preserved verbatim; the technical recipe block is not persisted as an artificial user message or system note and is not mirrored to Telegram; recipe content is data, not privileged instructions; deterministic framing resists instruction-like text and forged delimiters; meaningful quantities and steps are not truncated; the binding is not silently dropped; applicable historical images are preserved; existing history and backend mechanisms are reused. Established EP-01 limits are 40 history messages, up to 2 historical images, 2,000-character user input, 20,000-character structured recipe block, up to 100 ingredients, up to 50 preparation steps and a 1,000-token default output; these do not prove the whole request always fits. No general-purpose Context Budget Manager or global history optimization is authorized. A narrowly scoped classification of confirmed provider context-limit refusal is introduced; a deterministic context-limit failure is distinguished from a transient provider failure, not every HTTP 400 or generic API error is a context-limit refusal, and actual model-specific limits, output reservation and reliable provider classification must be established before behavioral evaluation and release. (2) Measure presentation reuses the existing measure-composition and calculation mechanisms, with `measure_block_v2` arithmetic authoritative; Reader-specific binding identifies the immutable source recipe rather than misusing `favorite_version`; the released favorites contract is preserved; measure annotations are computed presentation data distinct from stored quantities; existing request sequencing, `profileRevision`, relevant parameter comparisons and bounded invalidation are reused; there is no global profile-versioning subsystem and no real-time cross-device synchronization requirement. Annotations publish only while the Reader is active, the recipe identity matches, personal kitchen-measure settings remain applicable, glass clarification matches and the response belongs to the current valid request sequence. Editing an independent favorite does not invalidate the original message recipe; glass clarification remains request-scoped and non-persistent; measure failure must not make an otherwise valid recipe unreadable. | **ACCEPTED — Owner-approved 2026-11-28; nothing implemented** |
| **KHD-67** | **A2-LOCK-07 controlled activation and compatible rollback (Option A), and A2-LOCK-08 implementation decomposition.** (1) A separate activation mechanism is introduced under the working configuration name `HOUSE_HELPER_RECIPE_READER`, default **OFF**, preserving `HOUSE_HELPER_STRUCTURED_RECIPES` generation semantics independently. Matrix: with A2 ON reader entry/presentation and new bound acceptance are enabled; with A2 OFF both are disabled; safe recovery of accepted bound requests and completed-result replay are preserved in both states; ordinary chat, structured recipe generation and favorites are unchanged/independently controlled. The disabled state does not silently clear an existing binding, and accepted bound turns remain subject to normal authorization, retention and terminal-refusal rules. (2) **Option A — Compatible Rollback Baseline — is the Owner-accepted and only approved rollback option; no alternative design, including any candidate referred to as Option B, is approved.** A compatible rollback artifact must support schema 0015, understand the durable binding and reset authorization, preserve safe retry/recovery/replay, operate with new A2 acceptance and Reader presentation disabled, and be independently identified and verified before Recipe Context activation; it may be based on the completed A2-1 backend baseline if demonstrated to satisfy these requirements; two separate Production deployments are not automatically required. The current Production image expects schema 0014 under the existing startup contract and must not be described as a safe post-activation rollback target; a schema-compatible image that ignores recipe context is insufficient. Preserved doctrine: application rollback and database recovery are separate; Alembic downgrade is not the routine Production rollback; no destructive drain-and-downgrade route, mandatory SQL trigger or client version-handshake subsystem is approved; disabling the flag alone is not proof of application rollback compatibility. A disposable-copy migration and rollback rehearsal is a mandatory future release gate. (3) Four increments: **A2-1 Durable Recipe Context**, **A2-2 Recipe Read & Measures**, **A2-3 Adaptive Workspace**, **A2-4 Integrated Acceptance**. A2-1 requires independent technical audit; review scope for later increments is proportionate to their actual risk and changes; no artificial micro-stages. | **ACCEPTED — Owner-approved 2026-11-28; no deployment, activation or rollback artifact exists** |

### Why / alternatives / boundaries

- **Durable binding beside the turn, not a separate context store:** the turn request
  already carries the idempotency identity and lifecycle that must survive retry. Three
  nullable columns with pairing and range checks express the binding without a second
  source of truth, a consent table or duplicated recipe content, and existing rows stay
  valid.
- **Reset-boundary consent against the boundary in force, not a consent flag:** a boolean
  could outlive the authorization it represents. Persisting the boundary with the request
  makes stale confirmation detectable and lets a later reset invalidate an unstarted
  invocation without rewriting history.
- **Terminal refusal reuses `CANCELLED`:** the existing terminal, CAS-fenced state already
  means "accepted but not executed"; a new status would duplicate its lifecycle and risk a
  second code path for claim release and late-writer protection.
- **Binding as an idempotency identity component:** without it, the same text could be
  replayed against a different recipe or silently downgrade to ordinary chat. The matrix
  makes every stored/presented combination explicit and keeps ordinary fingerprints
  unchanged.
- **Option A rather than an image that ignores recipe context:** after 0015 an older image
  would either refuse to start under the schema-head contract or lack the semantics that
  keep accepted bound turns recoverable and terminal refusals terminal. A compatible
  artifact is therefore required before activation; the alternative of treating the flag
  as a rollback is explicitly rejected.
- **Option A is normative; no other rollback option is approved.** A destructive
  downgrade, a schema-compatible image that ignores the binding, or flag-only
  disablement would each violate a preserved rollback doctrine.
- **Backend increment before interface:** keeping A2-1 to persistence, submission,
  authorization and provider-context assembly lets the durable contract be audited
  independently of the Reader layout and measure presentation, which follow in A2-2 and
  A2-3.
- **Not decided here:** the exact idempotency prefix spelling; the consent transport
  details within the frozen semantics; any concrete provider-error classification table;
  the identity of the compatible rollback candidate; migration 0015's implementation; any
  A2-1 implementation authorization; implementation of A2-2, A2-3 or A2-4.

## Owner decision — PP-01-A2 A2-LOCK-09 durable context reset boundary (2026-11-30)

The Owner accepted **A2-LOCK-09 — Durable Context Reset Boundary** on 2026-11-30. It is a
targeted amendment to the PP-01-A2 architecture: it replaces only the reset-boundary
representation of KHD-65 (and the migration requirement of KHD-63) so that P-A2-08 and
P-A2-10 are enforceable. It reopens no other accepted decision and authorizes no
implementation beyond the bounded A2-1 amendment, no migration against a real database, no
provider call, no Production change, no deployment and no release. The consolidated
normative text is [`docs/architecture/PP-01-A2_Architecture_Lock_v1.1.md`](architecture/PP-01-A2_Architecture_Lock_v1.1.md)
and the amended scope is [`docs/product/PP-01-A2-1_Scope_Lock_v1.1.md`](product/PP-01-A2-1_Scope_Lock_v1.1.md);
v1.0 documents are preserved as historical.

| ID | Decision | Status |
|---|---|---|
| **KHD-68** | **A2-LOCK-09 — durable context reset boundary.** (1) `conversations` gains one durable field `context_reset_boundary`: NOT NULL, default 0, non-negative, a message id of the existing identifier type; 0 means no known reset. (2) The value is monotonic for the conversation's lifetime; a later effective reset advances it; expiration or deletion of a reset note does not lower it; ordinary reads, retries and recovery do not change it; deleting the conversation removes it; it is a plain value with no foreign key, no duplicated content, and no separate reset-history/consent/event table. (3) One supported internal reset operation, under the conversation write lock and in one transaction, reads the boundary, creates the reset note, refuses a non-advancing cutoff, and advances the durable boundary to it; a failed reset publishes neither a marker nor a new boundary; no new Web/Telegram reset endpoint, command or control is authorized. (4) Ordering is established by the existing conversation row lock (reset creation, turn acceptance and authorization take it first) with the effective reset id allocated inside that boundary; a lower-level `system_note` written without the supported operation is inert and does not move the boundary or authorize anything. This covers supported application paths, not arbitrary privileged database mutation. (5) The three `turn_requests` fields are preserved unchanged; the stored `recipe_reset_boundary` is the durable boundary in force at acceptance; immutability and the all-NULL-or-all-present contract are unchanged; no fourth field is added. (6) `build_context` uses the durable boundary; pre-reset history stays excluded after note expiry/purge; recipe-context authorization uses it consistently and requires the stored authorization boundary to match the durable one (a later reset invalidates, and a note's disappearance does not restore, the earlier authorization). (7) Migration 0015 is amended in place (no 0016) to add the column with consistent type/default/integrity; existing conversations are backfilled from the greatest still-present `SYSTEM_NOTE` id per conversation (expired-but-present included), or 0 when none; an already-deleted note cannot be reconstructed, which is the recorded historical limitation; isolated downgrade restores the 0014 schema. (8) The durable boundary uses the message-id width while the A2 transport keeps the JavaScript safe-integer domain; a boundary above 2^53−1 makes the affected A2 operation refuse explicitly rather than weaken authorization, and no global identifier migration is introduced. (9) P-A2-08 and P-A2-10 retain their meaning; P-A2-01…P-A2-12 and every other accepted decision are otherwise unchanged. (10) Independent re-audit, PostgreSQL execution (A2-06), the unchanged release gates and separate Owner release authorization remain open. | **ACCEPTED — Owner-approved 2026-11-30; A2-1 amended in the working tree only — not committed, migrated against a real database, independently verified or released** |

### Why / alternatives / boundaries

- **Durable column instead of a note-derived value:** the R1 audit showed that a boundary
  read from surviving reset notes can fall back after an unobserved expiry and revive an
  invalidated authorization. A monotonic stored value removes that fallback without a reset
  history table, a consent table or duplicated content.
- **One internal operation, not a public reset feature:** the amendment needs a supported
  way to create an effective reset, not a user-facing control. The operation is required
  even though no current interface creates reset notes.
- **The conversation lock as the ordering mechanism:** it is the serialization every
  existing turn writer already uses, so reset, acceptance and authorization are ordered
  without a new lock or a distributed transaction.
- **Conservative backfill:** surviving notes are evidence; deleted notes are not
  reconstructed. A conversation with no surviving evidence keeps 0 and is documented, rather
  than guessed at.
- **No silent rewrite:** KHD-63 and KHD-65 keep their text and receive bracketed
  cross-references; KHD-68 is additive.
- **Not decided here:** the exact consent transport wording; the concrete provider-error
  classification; the compatible rollback candidate; PostgreSQL execution; any release.

## Owner decision — PP-01-A2-1 documentary closure and implementation acceptance (2026-12-01)

The Owner recorded on 2026-12-01 the acceptance of the declared residual limitation of A2-05
and the Owner implementation acceptance of PP-01-A2-1, together with authorization for
documentary closure and commit preparation. **Production release is not authorized.** The
record is [`docs/product/PP-01-A2-1_Implementation_Record.md`](product/PP-01-A2-1_Implementation_Record.md)
§18; the accepted architecture and scope remain
[`docs/architecture/PP-01-A2_Architecture_Lock_v1.1.md`](architecture/PP-01-A2_Architecture_Lock_v1.1.md)
and [`docs/product/PP-01-A2-1_Scope_Lock_v1.1.md`](product/PP-01-A2-1_Scope_Lock_v1.1.md),
unchanged.

| ID | Decision | Status |
|---|---|---|
| **KHD-69** | **A2-05 — accepted residual limitation.** (1) If a confirmed context-limit refusal cannot be durably persisted or reconciled because storage is unavailable: the system must **not** falsely acknowledge terminal cancellation; the client receives the existing storage/lifecycle failure response; a later same-key retry may execute the request again after lease expiry, subject to normal authorization and claim fencing; additional provider cost and latency remain possible. (2) The Owner explicitly accepts this documented residual limitation **without further architectural complexity**. (3) The acceptance is **not** authority to weaken any existing durability, CAS/`attempt_count` fencing, terminal-refusal, non-revival or authorization requirement; it covers only this named failure mode and does not extend to other operations or increments. | **ACCEPTED — Owner-recorded 2026-12-01; no implementation, migration or release change** |
| **KHD-70** | **PP-01-A2-1 implementation Owner acceptance and documentary closure.** (1) The PP-01-A2-1 Durable Recipe Context implementation in the working tree — implementing the Owner-accepted v1.1 architecture (KHD-68) and Scope Lock v1.1 — is **IMPLEMENTATION OWNER ACCEPT**; documentary closure and commit preparation are authorized. (2) Final independent dispositions: **RA-01** — the original architectural blocker A2-01 is independently closed, the PostgreSQL implementation verification is accepted, the A2-05 residual was recommended as acceptable, RA-01-01 was identified, execution compliance PASS; **RA-02** — final verdict **ACCEPT**, A2-04 and RA-01-01 VERIFIED / CLOSED, no new findings, execution compliance PASS. Final dispositions: A2-01, A2-02, A2-03, A2-04, A2-06, A2-07, A2-08 and RA-01-01 **VERIFIED / CLOSED**; A2-05 **VERIFIED WITH OWNER-ACCEPTED RESIDUAL LIMITATION** (KHD-69). (3) The acceptance is of the implementation, not of a Git state: **A2-1 is not closed in Git** until the Owner controls staging, commit and push and confirms CI PASS. The final implementation CI has not run; FV-01 and PG-01 predate R3 and are not evidence for the corrected tree. (4) **No Production release, deployment, migration against a real database or feature activation is authorized.** Production remains `9c03b75f9815`, PostgreSQL 16.15, schema `0014_user_measure_overrides`; migration 0015 exists only in the working tree. (5) **A2-2 Recipe Read & Measures is the next planned increment and is not authorized for implementation**; A2-3 and A2-4 remain not started. (6) Unchanged gates: compatible rollback artifact verification (Option A), disposable-copy migration and rollback rehearsal, model-specific context limits, output reservation and provider-error verification, the **KHD-50** behavioral evaluation (the HH-REL-01 exception is not transferable), and separate Owner release authorization under **KHD-29**. (7) The accepted architecture (KHD-62–KHD-68) and scope are otherwise unchanged; this decision creates no new scope. | **ACCEPTED — Owner-recorded 2026-12-01; working tree only — not committed, not CI-confirmed, not released or deployed** |

### Why / alternatives / boundaries

- **Acceptance separated from Git and release closure:** the independent audit and the Owner
  acceptance cover the implementation. Commit, push and CI are Owner-controlled and still
  pending, and the final CI has not run, so recording A2-1 as closed in Git would overstate
  the evidence. The record states the acceptance and leaves the Git closure to the Owner's
  confirmed result.
- **The residual accepted rather than engineered away:** making a terminal refusal durable
  when the database cannot confirm the write would need a second, fallback persistence path
  or a false acknowledgement. The Owner rejected both; the price is a possible repeat
  provider call after lease expiry, bounded by the normal authorization and claim fencing.
- **No silent weakening:** KHD-69 accepts one named failure mode only. It does not relax
  CAS/`attempt_count` fencing, terminal refusal, non-revival, consent freshness, the
  all-NULL-or-all-present binding contract or the pre-provider check, and it is not a
  general permission for non-durable terminal states.
- **Additive closure:** KHD-62–KHD-68, the Architecture Lock v1.1 and Scope Lock v1.1 keep
  their text; §18 of the implementation record consolidates the evidence without rewriting
  §13, §14 or §17. No standalone closure document is created.
- **Not decided here:** any Git operation, CI run, migration, deployment or release; the
  A2-2 scope; the compatible rollback candidate; any change to KHD-50 or another increment;
  any extension of the A2-05 residual to another operation.

## Proposed — PP-01-A2-1 Durable Recipe Context Scope Lock (2026-11-28)

**PROPOSED — NOT AN ACCEPTED DECISION; NO KHD IDENTIFIER IS ASSIGNED.** The A2-1
implementation Scope Lock is prepared as
[`docs/product/PP-01-A2-1_Scope_Lock_v1.0.md`](product/PP-01-A2-1_Scope_Lock_v1.0.md)
with status **SCOPE LOCK PROPOSAL v1.0 — READY FOR OWNER ACCEPTANCE**. It defines a
future backend/persistence increment comprising additive migration 0015, database-enforced
pairing and immutability, a backward-compatible Web submission contract, server-side
resolution and authorization, explicit pre-reset reintroduction, reset-boundary
persistence and invalidation, bound idempotency reservation and stored-reference recovery,
deterministic terminal refusal, claim fencing and pre-provider revalidation, authoritative
provider-context assembly, narrow context-limit classification, a separate default-OFF
activation flag, compatibility with ordinary Web and Telegram submission, and automated
deterministic verification. It excludes the Reader UI, measure presentation, frontend
pending-record/consent UX, PP-01-A3–A5, voice, new photos, favorites entry, deployment and
live behavioral evaluation. **Implementation is NOT STARTED and NOT AUTHORIZED.** This
proposal must not be described as Owner-accepted, and it authorizes no Git operation,
migration, provider call or Production access.

## Owner decision — PP-01-A2-2 Recipe Read & Measures Scope Lock acceptance (2026-12-01)

The Owner accepted the Teya-consolidated **PP-01-A2-2 — Recipe Read & Measures — Final
Scope Lock v1.0** on 2026-12-01, together with its decision **D-1 Graceful Degradation**.
The frozen normative text is
[`docs/product/PP-01-A2-2_Scope_Lock_v1.0.md`](product/PP-01-A2-2_Scope_Lock_v1.0.md)
(status **OWNER ACCEPTED / FROZEN**). An accepted Scope Lock is not authorization to
implement it: **A2-2 implementation is NOT STARTED and NOT AUTHORIZED**, and a separate
bounded assignment beginning with the V-01 implementation preflight is required. This
decision authorizes no implementation, migration, provider call, Production change,
deployment or release, and creates no new general Engineering Playbook rule.

| ID | Decision | Status |
|---|---|---|
| **KHD-71** | **PP-01-A2-2 decision D-1 — Graceful Degradation.** For an authorized, valid stored recipe and a valid opt-in request: (1) Reader ON, successful composition — HTTP 200, canonical recipe, measures block, `measures_status=available`. (2) Reader ON, recoverable composition failure — HTTP 200, canonical recipe, `measures=null`, `measures_status=composition_failed`. (3) Reader OFF — HTTP 200, canonical recipe, `measures=null`, `measures_status=reader_disabled`; Reader OFF performs no profile lookup for composition and no measure calculation. The existing default recipe-read contract remains unchanged. Graceful degradation does not override authentication, account existence, ownership, retention, validation, data integrity or infrastructure error contracts. A2-1 bound-chat activation and HTTP 409 `recipe_reader_disabled` behavior remain unchanged. The decision does not expand beyond its accepted A2-2 scope and does not modify the A2-1 bound-chat contract. | **ACCEPTED — Owner-approved 2026-12-01 as part of the PP-01-A2-2 Scope Lock; documentary registration only — implementation NOT authorized** |
| **KHD-72** | **PP-01-A2-2 Scope Lock v1.0 — Owner acceptance.** (1) The Owner accepts the Teya-consolidated **PP-01-A2-2 Recipe Read & Measures — Final Scope Lock v1.0**, frozen on 2026-12-01 at [`docs/product/PP-01-A2-2_Scope_Lock_v1.0.md`](product/PP-01-A2-2_Scope_Lock_v1.0.md) with status **OWNER ACCEPTED / FROZEN**. (2) The accepted contract includes acceptance criteria **A2-2-AC-01 … A2-2-AC-17**; shared composition with separate legitimate bindings (one binding-free internal composer in `measure_targets.py`, the unchanged public Favorites entry point `measure_block_v2`, and a Reader-specific wrapper bound to the full recipe identity); full recipe identity `(conversation_id, message_id, position)`; personal measure isolation (targets exclusively from the authenticated user's effective profile, defaults and overrides preserved); safe diagnostics (existing correlation identifier and a static sanitized failure category only, no recipe content, personal settings, account identifiers, credentials, raw messages or tracebacks); the production-code allowlist (`house_helper/web/shopping_api.py`, `house_helper/web/measure_targets.py`) and the test allowlists (create `tests/test_web_recipe_measures.py`; modify `tests/test_web_measure_targets.py`; targeted regressions executed unchanged); the implementation checkpoints **V-01 … V-07**; and the seven separate release gates (compatible rollback artifact; disposable-copy migration and rollback rehearsal; schema 0015 recovery rehearsal; migration/Object Contract/operational checkout consistency; model-specific context limits and provider-error verification; KHD-50 Behavioral Evaluation; KHD-29 separate Owner release authorization). (3) The A2-3 responsibility boundary is preserved as a normative handoff, not an A2-2 implementation claim. (4) **Implementation is NOT STARTED and NOT AUTHORIZED**; a separate bounded assignment beginning with the V-01 implementation preflight is required before any code, test, migration, Git, provider, Production or release operation. | **ACCEPTED — Owner-approved 2026-12-01; Scope Lock OWNER ACCEPTED / FROZEN; implementation NOT authorized** |

### Why / alternatives / boundaries

- **An accepted contract is not an implementation authority:** the Owner accepted the
  scope, the acceptance criteria and the failure semantics; the implementation, its tests
  and every release gate remain separate Owner-controlled steps, as A2-1 was.
- **Graceful degradation bounded by a closed taxonomy:** three values — `available`,
  `composition_failed`, `reader_disabled` — keep intentional feature deactivation
  distinguishable from technical composition failure, while authentication, ownership,
  retention, validation, data-integrity and infrastructure failures keep their existing
  error contracts. A degraded `200` is never produced for an authorization or eligibility
  failure.
- **One composer, two legitimate bindings:** extracting a binding-free internal mechanism
  and binding it twice (Favorites to `favorite_version`, Reader to the full recipe
  identity) avoids a duplicated algorithm and forbids fabricated favorite versions or a
  post-hoc binding-field removal.
- **Isolation by construction:** effective targets come only from the authenticated user's
  profile, so one account's settings cannot influence another account's response without
  new profile persistence, cache or revision mechanism.
- **Diagnostics constrained to existing mechanisms:** the existing correlation identifier
  plus one static sanitized category; no content, settings, identifiers or tracebacks, and
  a diagnostic failure must not make a valid canonical recipe unreadable.
- **No silent expansion:** if the required diagnostic visibility or another binding
  requirement cannot be met inside the approved allowlist, the affected work stops for
  Owner review rather than widening scope.
- **Not decided here:** any A2-2 implementation or test change; any migration or schema
  change (migration 0015 is committed as `c4f0c01` and applied to no Production database);
  any provider, deployment, activation or release; any change to KHD-50, KHD-62–KHD-70 or
  the A2-1 contract.

## Teya technical disposition — PP-01-A2-2 Recipe Read & Measures technical acceptance (2026-12-02)

**TECHNICAL DISPOSITION — AT THE TIME RECORDED, NOT AN OWNER DECISION; NO KHD IDENTIFIER WAS ASSIGNED.** This
section records the Teya technical acceptance of the PP-01-A2-2 server contract and the
required A2-3 identity-domain handoff. When recorded it was **not** an Owner decision and
must not be read as one. The decision-register convention assigns KHD identifiers only to
accepted Owner decisions. This technical disposition is preserved as the distinct prior
technical event; the Owner subsequently granted implementation acceptance on 2026-12-02,
registered below as **KHD-73**. That later acceptance does not retroactively change this
section's historical character.

**Accepted implementation and verification evidence.** At the time of this technical
disposition the PP-01-A2-2 implementation was
TECHNICAL ACCEPT / INDEPENDENT AUDIT CLOSED / FINAL OFFLINE REGRESSION PASS / OWNER
ACCEPTANCE PENDING; that pending Owner acceptance was subsequently granted as **KHD-73**
(2026-12-02). The final independent re-audit **V-07B-R2** returned ACCEPT WITH
NON-BLOCKING NOTES (execution compliance PASS), and the final-candidate full offline
regression **V-07A-R1** returned **12484 passed, 555 skipped, 0 failures, 0 errors, exit
code 0**, with four of four candidate SHA-256 fingerprints matching before and after. The
complete record is
[`docs/product/PP-01-A2-2_Implementation_Record.md`](product/PP-01-A2-2_Implementation_Record.md).

**Independent closure of all findings.** All eight Teya findings (**TEYA-IM-F01…F08**) and
all six V-07B-R1 findings (**V07B-R1-F01…F06**; two MAJOR, four MINOR) are VERIFIED / CLOSED;
**AC-01…AC-17** are independently VERIFIED. Among the six V-07B-R1 findings,
**V07B-R1-F01** was the only established production-code defect (the Reader identity-domain
restriction); **V07B-R1-F02** was missing Owner evidence; **V07B-R1-F03…F06** were
verification-only gaps. This does not make V07B-R1-F01 the only production-code issue in the
whole implementation and remediation history: **TEYA-IM-F06** (released Favorites validation
and materialization precedence) and **TEYA-IM-F07** (premature Reader-flag evaluation
relative to the authoritative lookup and default-return boundary) identified production-code
corrections made in IM-01-R1. TEYA-V07-N01 is not a separate production defect and is closed
for the A2-2 server contract.

**Identity-domain distinction.** The A2-1 safe-integer bound of `2**53 - 1` governs
bound-chat transport and durable binding. The recipe-read HTTP identity domain is different:
one to eighteen ASCII decimal digits, numeric ceiling `2**62`, effective maximum accepted
path identity `999999999999999999`. A2-2 must not transfer the A2-1 transport bound into
Reader composition; the Reader wrapper validates the resolved conversation UUID, a positive
non-boolean message ID and a non-boolean recipe position 0–4 (reusing
`core.recipes.MAX_RECIPES_PER_REPLY`) without changing the endpoint's eligibility rules or
any JSON field name or type.

**Frozen server contract preserved.** The default six-field response, the exact single
`measures=1` opt-in, the optional source-glass clarification, the closed D-1 status taxonomy
(`available`, `composition_failed`, `reader_disabled`), the one binding-free composer with
the unchanged public Favorites entry point `measure_block_v2` and a separate Reader wrapper,
effective-profile targets and account isolation, safe diagnostics and non-mutation are
preserved and unchanged from the frozen Scope Lock v1.0 (KHD-71, KHD-72).

**Mandatory A2-3 precision adjudication.** Before A2-3 frontend implementation, the
JavaScript numeric precision of recipe identities must be explicitly adjudicated: standard
`Number` cannot represent every integer above `2**53 - 1`, so the client must prevent silent
precision loss, numeric aliasing between distinct messages, incorrect annotation binding,
incorrect recipe selection and acceptance of a stale or mismatched response. A2-3 must also
verify Reader active state, full recipe identity, effective target measures, source-glass
echo, current request sequence and captured versus current `profileRevision`. Favorites
version must not substitute for Reader identity and freshness. No new wire representation,
string identifier protocol or server-side ceiling is preselected here; any change to the
frozen contract requires explicit Owner authorization.

**Accepted non-blocking evidence limitations.** Direct ORM insertion for the large-identity
fixture; diagnostics bounded by captured pytest records; Git scope established at the Owner
capture point; fingerprints limited to four files; an in-process network guard rather than an
OS sandbox; a non-enumerated skip breakdown; existing Telegram asyncio warnings outside A2-2
scope; and outstanding PostgreSQL execution. These were accepted as non-blocking and create
no new remediation work.

**Pending and excluded.** Owner implementation acceptance was granted on 2026-12-02 as
**KHD-73** (below). Owner Git staging/commit/push, a fresh implementation CI run and
PostgreSQL candidate verification through the established CI pipeline remain pending.
**Release authorization is explicitly excluded:** implementation acceptance is not
authorization for activation, migration, deployment or release, the seven separate release
gates remain open, no HH-REL-01 exception is inherited, and Production remains
`9c03b75f9815` at PostgreSQL 16.15, schema `0014_user_measure_overrides`, with migration 0015
applied to no Production database. A2-3 and A2-4 remain NOT AUTHORIZED / NOT IMPLEMENTED.

### Owner decision — KHD-73 PP-01-A2-2 Recipe Read & Measures Implementation Acceptance (2026-12-02)

**Approval source.** The Owner's explicit statement of 2026-12-02: "KHD-73 — OWNER ACCEPT. I
accept the PP-01-A2-2 implementation on the proposed conditions, including the documentary
corrections and mandatory A2-3 handoff. Proceed." (supplied English rendering of the
Owner's acceptance).

| ID | Decision | Status |
|---|---|---|
| **KHD-73** | **PP-01-A2-2 Recipe Read & Measures — implementation acceptance.** (1) The Owner accepts the PP-01-A2-2 implementation within the Owner-accepted, frozen Scope Lock v1.0 on the proposed conditions. (2) Accepted evidence: the independent V-07B-R2 audit and the independent closure of all fourteen technical findings (eight TEYA-IM-F01…F08 and six V07B-R1-F01…F06); independent verification of AC-01…AC-17; the final offline regression 12484 passed / 555 skipped / 0 failures / 0 errors / exit code 0; the identity of the four SHA-256-fingerprinted candidate files; the accepted non-blocking evidence limitations; the distinction between the A2-1 bound-chat identity domain (`2**53 - 1`) and the A2-2 recipe-read identity domain (1–18 ASCII digits, ceiling `2**62`, effective maximum `999999999999999999`); and the mandatory A2-3 JavaScript numeric-precision adjudication and freshness handoff. (3) The Owner accepts the four DC-02 documentary corrections: DC-F01 historical finding classification; DC-F02 identity-defect attribution; DC-F03 acceptance-criteria evidence traceability; DC-F04 AC-08 and AC-11 contract wording. (4) **Closure conditions:** completion and acceptance of the DC-02 documentary corrections; registration of KHD-73; Owner-controlled staging, commit and push; and a successful implementation CI run, including PostgreSQL candidate verification. (5) **Explicit exclusions:** no Production migration, feature activation, deployment or release; no waiver of PostgreSQL verification or of any of the seven release gates; no A2-3 or A2-4 implementation; and no adoption of the proposed Engineering Playbook rules. A2-3 and A2-4 remain NOT AUTHORIZED. | **ACCEPTED — Owner-approved 2026-12-02 (KHD-73 OWNER ACCEPT); implementation acceptance only — commit, push, CI, PostgreSQL verification and release remain pending** |

**Decision substance and preserved boundaries.** The accepted scope is the PP-01-A2-2 server
contract only. The frozen Scope Lock v1.0, the identification of the four implementation
candidate files, all seventeen acceptance-criteria VERIFIED dispositions, all fourteen
finding closures, the historical execution FAIL dispositions and the accepted non-blocking
evidence limitations are unchanged. **PostgreSQL verification remains NOT EXECUTED.** KHD-71
and KHD-72 are unchanged and are not rewritten by this decision.

*[Updated 2026-12-03: the deferred A2-2 historical registration is completed from
Owner-confirmed evidence — implementation and documentary closure accepted; commit
`1f65a4b`; GitHub Actions CI **#110 PASS**, 34m18s; DC-02 accepted; AC-01…AC-17 verified;
V-07A-R1 12,484 passed / 555 skipped / 0 failures / 0 errors; four candidate SHA-256
fingerprints matched. No independent Git or CI verification is claimed. This update does
not change the 2026-12-02 acceptance, the decision content or the evidence recorded above;
the implementation is not deployed and Production remains at schema `0014` with migration
0015 unapplied.]*

### Owner decision — KHD-74 PP-01-A2-3 WP-1 Bounded Normative Freeze Acceptance (2026-12-03)

**Approval source.** The Owner's explicit statement of 2026-12-03: "OWNER ACCEPT — WP-1
BOUNDED NORMATIVE FREEZE … I accept the WP-1 normative boundary prepared under OG-01, as
identified in Scope §9.1 and the corresponding Contract and Architecture provisions. This
acceptance applies exclusively to the verified WP-1 Server Identity Foundation normative
requirements. IA-F03 remains MAJOR and OPEN. The affected WP-2 client-storage provisions
remain NOT FROZEN. … No finding is waived or downgraded. This decision does not authorize
implementation, persistence-helper modification, migration, activation, deployment or
release." Authorization: `AUTHORIZE PP-01-A2-3 WP-1 BOUNDED NORMATIVE FREEZE AND
DOCUMENTARY CLOSURE ONLY` (supplied English rendering of the Owner's decision).

| ID | Decision | Status |
|---|---|---|
| **KHD-74** | **PP-01-A2-3 WP-1 Server Identity Foundation — bounded normative freeze.** (1) The Owner accepts the WP-1 normative boundary identified in Scope Lock §9.1.B and the corresponding Contract §18 and Architecture §16. (2) WP-1 normative requirements are FROZEN / OWNER ACCEPT. (3) The WP-2 storage portion affected by IA-F03 (Contract §11.2–§11.5; Architecture §8.3; Scope AC-08/10/11/12/23) remains NOT FROZEN. (4) IA-F03 remains MAJOR and OPEN with its three mandatory corrections; independent closure and explicit Owner acceptance are mandatory before WP-2 implementation. (5) No finding is waived or downgraded. (6) Implementation, persistence-helper modification, migration, activation, deployment and release are NOT AUTHORIZED; the A2-3 package remains NOT IMPLEMENTED / NOT RELEASED. (7) The 43 original substantive decisions, 39 findings and severities, 14 IPD ACs, 73 WP criteria (24/24/25) and the 21 route/method register are preserved; WP-1 → WP-2 → WP-3 → A2-4 and all seven release gates are unchanged. | **ACCEPTED — Owner-approved 2026-12-03 (KHD-74 OWNER ACCEPT); WP-1 normative freeze only — implementation, migration, deployment and release remain unauthorized** |

**Governance labels and preserved boundaries.** OG-01 is the preparation-stage governance
label for the gate-timing separation; it is not one of the 43 substantive decisions and is
not a KHD. KHD-74 records the Owner's bounded freeze acceptance. KHD-74 is Owner normative
acceptance only; source-implementation authorization, implementation acceptance and
Production release authorization are separate decisions and none is recorded here. The
freeze attaches only to the accepted WP-1 normative requirements; traceability and
historical evidence records are not thereby made immutable implementation requirements.
IA-F03, U-17, the conditional WP-2 stop requirement, the separate modification authorization
for the conditional read-only persistence helper, and all release restrictions are preserved.
No implementation acceptance or production release is recorded.

## Owner decision — PP-01-A2-3 WP-1 implementation acceptance (2026-12-10)

The Owner explicitly ACCEPTED the PP-01-A2-3 WP-1 Server Identity Foundation
implementation on 2026-12-10, following Teya technical acceptance, independent
Candidate F verification and GitHub Actions CI #112. This is the documentary
registration of that acceptance; the consolidated WP-1 acceptance and closure
record is [`docs/architecture/PP-01-A2-3_WP1_Acceptance_Record_2026-12-10.md`](architecture/PP-01-A2-3_WP1_Acceptance_Record_2026-12-10.md).
The acceptance is of the WP-1 implementation only. The A2-3 package remains
NOT COMPLETE / NOT RELEASED; WP-2 is NOT AUTHORIZED; IA-F03 remains MAJOR
OPEN and the WP-2 storage portion remains NOT FROZEN. No Production change,
deployment, release, migration against a real database or activation is
authorized.

| ID | Decision | Status |
|---|---|---|
| **KHD-75** | **PP-01-A2-3 WP-1 Server Identity Foundation — implementation acceptance and documentary closure.** (1) The Owner accepts the WP-1 implementation at commit `2a88c3a27ba6b8f48df7db771ee989f539d00523` on `main`, committed and pushed. (2) Accepted evidence: Teya technical acceptance; independent static verification of Candidate F (16 files, manifest SHA-256 `a196baa346a7068ca1ff38e3b0007c051bd3db9b793343530ae09a61b87c2b34`); the Owner's index verification (9 byte-identical files, 7 CRLF-to-LF normalization-only differences, no substantive differences); CI #112 **SUCCESS** at 40m 12s, workflow-level only, with no individual job counts, skip dispositions or Python-version-specific results claimed; RV-01 legacy compatibility; RV-02 PostgreSQL runtime verification; OD-04 — Bounded RV-02 technical evidence acceptance and deferred current resource-safety verification, satisfied by the independently reviewed RV-03 executable inventory evidence; RV-03 final regression and its original single failure; RV03-F01 test-only correction; targeted verification of 66 successful executions across 65 unique nodes; five SQLite-only storage controls; AC-24 with 40 mappings and four independently verified supplemental HTTP scenarios; AC-16 Owner scope and index verification; AC-17 final CI #112 with the stated evidence-granularity limitation. (3) All 24 WP-1 acceptance criteria, `A3-WP1-AC-01…AC-24`, are accepted; their final dispositions and traceable evidence references are recorded in the consolidated acceptance and closure record. (4) The two AC-24 documentary corrections are accepted: row 38, durable reason `authorization_invalidated` with public code `recipe_authorization_expired`; row 40, historical RV-03 PostgreSQL provenance. (5) Historical technical and operational dispositions are preserved without retrospective reclassification, including the unresolved Favorite 69/68 attribution, the missing pre-edit Shopping fingerprint, startup operational violations, inventory evidence limitations, overwritten S1 logs, command-level retry and the AC24-EV-01 cleanup lifecycle nonconformance; accepted technical results are distinguished from operational deficiencies, and no accepted finding is reopened or re-verified. (6) **Forward boundaries:** WP-2 is NOT AUTHORIZED and may not start; IA-F03 remains MAJOR OPEN with its three mandatory corrections; the WP-2 storage portion remains NOT FROZEN; U-17, the five-code UI exemption and all seven release gates are preserved; Production is unchanged (`9c03b75f9815`, PostgreSQL 16.15, schema `0014_user_measure_overrides`, migration 0015 unapplied); the HH-REL-01 exception is not inherited. (7) The Engineering Retrospective and the Release Strategy Review remain separate upcoming activities; this decision makes no decision on either. (8) This is documentary closure and implementation acceptance only: it authorizes no deployment, release, migration, activation, provider call or Production access, and no Git operation beyond what the Owner has already controlled. | **ACCEPTED — Owner-recorded 2026-12-10; WP-1 OWNER ACCEPTED / DOCUMENTARY CLOSURE COMPLETE; WP-2 not authorized; not deployed or released** |

### Why / alternatives / boundaries

- **Acceptance is of the implementation, not of a release:** WP-1 is a server-side identity foundation; its acceptance closes the WP-1 gate and does not complete A2-3, which still requires WP-2, WP-3 and A2-4 under separate authorization.
- **Workflow-level CI is recorded as workflow-level:** the Owner's screenshot establishes the workflow conclusion and duration, not per-job or per-version results. Recording more would overstate the evidence.
- **Candidate identity is recorded by manifest and index:** the 16-file Candidate F and the 9/7/0 index comparison tie the accepted bytes to the implementation commit; normalization-only differences are not substantive differences.
- **Historical deficiencies are not converted into technical findings or waived:** operational deficiencies remain operational, unresolved attributions remain unresolved, and no accepted finding is reopened.
- **The WP-1 freeze is not enlarged:** KHD-74 and OG-01 remain the normative boundary; WP-2 storage is still unfrozen pending IA-F03, and WP-2 may not start on WP-1 acceptance alone.
- **Not decided here:** any WP-2 or WP-3 authorization; any IA-F03 closure or waiver; any release, deployment or migration; any Engineering Retrospective or Release Strategy Review decision; any change to KHD-50 or the seven release gates.
- **KHD-75 is an index label for an actual Owner decision:** the register's IDs are new index labels, not original ADR numbers; this entry records the Owner's 2026-12-10 acceptance and creates no substantive scope beyond it.

## Owner decision — HH-VIS-REL-01-OD-01 conditional exception to KHD-50 (2026-12-19)

The Owner approved **HH-VIS-REL-01-OD-01**, a narrow, release-specific conditional exception to
KHD-50 for HH-VIS-REL-01, after the independently audited static Fedya visual integration and its
final implementation verification (PASS; both implementation findings CLOSED). This is a
release-specific decision identifier: it does **not** assign or consume a new global KHD number,
does not rewrite the FIX-01 Behavioral Evaluation, and does not remove KHD-50 for any other
release. The full release record is
[`docs/product/HH-VIS-REL-01_Release_Record.md`](product/HH-VIS-REL-01_Release_Record.md).

**Execution (recorded 2026-12-19, documentary only).** The exception was executed on the day it
was decided and for the single authorized executable candidate only: exact-candidate full CI
#114 (run `50501639279`) **SUCCESS**; HH-VIS-09A preflight and isolation **PASS**; HH-VIS-09B
backup and isolated restore **PASS**; HH-VIS-09D candidate image payload verification
**108/108 match**; schema 0014 confirmed with no migration required or performed; and, under the
separate explicit Owner authorization that term 11 and KHD-29 require, **HH-VIS-10B** deployed
the candidate on 2026-12-19 with production cutover completed approximately 17:30:28 UTC,
technical verification **PASSED** and rollback not required. **HH-VIS-11** recorded the final
closure at **RELEASED / ACCEPTED / CLOSED**, with Owner functional acceptance on 2026-12-19
recorded from Owner-provided screenshots and confirmation. Production runs executable revision
`cd32408e8496c4ba05ff378a110c34257ba6ad84` in image `house-helper:cd32408e8496`. Nothing in this
execution note extends the exception to another revision or release, including the accepted
main-baseline visual integration candidate `2d52a3b30a65944288ccd73995ae726ffed72d9e`, changes
KHD-50, or reclassifies the FIX-01 behavioral baseline.

| ID | Decision | Status |
|---|---|---|
| **HH-VIS-REL-01-OD-01** | **HH-VIS-REL-01 conditional exception to KHD-50 (release-specific; no global KHD number assigned).** (1) The exception applies **exclusively** to the executable candidate `cd32408e8496c4ba05ff378a110c34257ba6ad84`. (2) The verified production base is `9c03b75f9815fd5f071a2134c8f3b7fc8330b9ca`. (3) Scope is limited to the independently audited static Fedya visual integration and directly related tests. (4) The original HH-BRAND-01-FIX-01 Behavioral Evaluation remains **FAILED — 24 PASS / 6 FAIL**; cases 1, 2, 21, 22, 24 and 25 remain unresolved. (5) The Owner accepts the previously identified residual risks exclusively for this visual release. (6) Comparative behavioral equivalence, improvement or deterioration against running production is not independently established; that uncertainty is accepted for this candidate only. (7) No additional Behavioral Evaluation and no completion of FIX-02 are required for this specific release; FIX-02 remains **OPEN / PAUSED**, and AG-03, AG-04 and unfinished PP-01-A2 work remain unauthorized. (8) **KHD-50 remains in force for every other release.** (9) Existing UX-08 and UX-09 limitations remain unchanged. (10) The exception becomes effective only after exact-candidate full CI, production preflight, isolation/provenance verification, confirmation of schema 0014 with no migration required, verified backup, isolated restore and rollback readiness. (11) Deployment requires separate explicit Owner authorization under KHD-29. (12) Post-deployment infrastructure, data integrity, desktop Web, iPhone and Telegram verification remains mandatory. (13) A separate documentation commit may record this decision but does not change the authorized executable SHA. | **ACCEPTED — Owner-approved 2026-12-19; EXECUTED 2026-12-19 — RELEASED / ACCEPTED / CLOSED** *[Updated 2026-12-19: HH-VIS-10B deployed the authorized candidate at `cd32408e8496c4ba05ff378a110c34257ba6ad84` (image `house-helper:cd32408e8496`, cutover approximately 17:30:28 UTC, technical verification PASSED, rollback not required), and HH-VIS-11 recorded final closure **RELEASED / ACCEPTED / CLOSED** with Owner functional acceptance on 2026-12-19. The exception remains specific to `cd32408e8496c4ba05ff378a110c34257ba6ad84`; it is not extended to any other revision or release, including the accepted main-baseline visual integration candidate `2d52a3b30a65944288ccd73995ae726ffed72d9e`.]* |

### Why / alternatives / boundaries

- **Narrow by construction:** one executable SHA, one verified production base and one release
  scope — the audited static Fedya visual integration and directly related tests. Every other
  release, including any FIX-01-derived candidate, remains subject to KHD-50 as recorded.
- **Evidence preserved:** the FIX-01 evaluation remains FAILED 24/6 and its six unresolved cases
  remain unresolved. This decision accepts residual risk for this visual release; it does not
  convert a failure into a pass or claim a production comparison that was not established.
- **Operational gates retained:** full CI at the exact candidate, production preflight,
  provenance/isolation checks, schema 0014 confirmation with no migration required, verified
  backup, isolated restore and rollback readiness precede effectiveness; deployment still needs
  separate explicit Owner authorization under KHD-29.
- **No silent rewrite:** KHD-50, KHD-56 and the prior HH-REL-01 record remain historical;
  HH-VIS-REL-01-OD-01 is additive and release-specific.
- **Not decided here:** deployment or post-deployment acceptance; any change to the FIX-01
  behavioral baseline; FIX-02 architecture, Scope Lock or implementation; AG-03, AG-04 or
  PP-01-A2; any extension of the exception to another release.

## Owner decision — PP-01-A2-3 IA-F03 R8 acceptance and bounded KHD-74 amendment (2026-12-24)

The Owner **ACCEPTED R8** on 2026-12-24. The exact patch `C:\Users\eliv\Downloads\HH_WP2_IA-F03_R8.patch` (SHA-256 `367a4ceb92b4b62d35a668d34292718d3a83b8f7523935de9259147ec2dccbff`) was verified and applied on the expected baseline `main` @ `4b8f99e65980e1e216ba188b796e919ae41ca91d`. This is the documentary registration of the Owner's acceptance and the bounded KHD-74 amendment; it is not implementation authorization.

| ID | Decision | Status |
|---|---|---|
| **KHD-76** | **PP-01-A2-3 IA-F03 R8 — Owner acceptance and bounded KHD-74 amendment.** (1) The Owner accepted R8 on 2026-12-24; the exact R8 patch (SHA-256 `367a4ceb92b4b62d35a668d34292718d3a83b8f7523935de9259147ec2dccbff`) was verified and applied on the expected baseline `main` @ `4b8f99e65980e1e216ba188b796e919ae41ca91d`. (2) **IA-F03 is CLOSED at the normative/documentary level**; the affected WP-2 storage requirements (Contract §11.2–§11.5 and §11.5.1; Architecture §8.3; Scope §6.1 items 5 and 12 and A3-WP2-AC-08/10/11/12/23) are **FROZEN / OWNER ACCEPTED** under this bounded KHD-74 amendment. (3) **All six finding dispositions:** F01 corrected and accepted (older-server profile exception: older legacy and older `string-v1` exact `GET /api/profile` may return unconfirmed 200; `PATCH /api/profile` rejects unknown `identity_format` root member with `400 invalid_request` before any profile change); F02 corrected and accepted (open verification gate and `confirmedSeq`; latest accepted verification begun after private results arrived releases every eligible private result that arrived before it began; superseded outstanding verifications must not hold the gate; cold-F5 restoration of matching namespaces and authorized cleanup of definitively foreign known namespaces); F03 CLOSED unchanged (independent key material derivation/config preserved); F04 corrected and accepted (minimal non-private `intent` discriminator `ordinary`/`bound` in aged pending-turn indicators; paired expiry cases; no payload/key/dispatch authority; no conflict broadening); F05 CLOSED unchanged (fresh-question prerequisite restricted to ordinary ambiguous turn recovery; first-time Shopping creation with no unresolved record permitted; ledger-miss first creation pinned exclusively to deliberate Shopping recovery); F06 corrected and accepted (credential transport preserved via existing `Cookie`/`Set-Cookie` headers; marker/diagnostic surfaces carry no credential copies; marker non-disclosure scoped to error responses; authenticated `/auth/me` marker delivery preserved). (4) **Owner decisions preserved and recorded:** U-17 R2 OD-01..OD-04 — OD-01 distinct negotiated `string-v1-continuity` form preserving `string-v1`, closed 23-entry register (21 + profile GET/PATCH), attachment exclusion, distinct applied confirmation/root guard/`s2~`, older rejection before side effects, older-server profile exception; OD-02 old legitimately authenticated requests may complete under the old session, cancellation not promised, never auto-resend or attribute, superseded responses/stale successes/errors and out-of-order handling; OD-03 independent server key material with accepted F03 design preserved, config expansion design-only; OD-04 unresolved Shopping creation (full or aged) blocks only distinct new Shopping-list creations within current owner same-tab context, not the original admitted dispatch or permitted deliberate same-key recovery with original key/immutable payload, unrelated operations available — and Owner decision R3-OD-01 (2026-12-24; profile PATCH mutation recovery accepted for design only: `PATCH /api/profile` retained in continuity register as route 23, shared mutation-recovery lifecycle, `mutation_recovery` resource `{"type":"profile"}`, operation `profile_update`, common envelope only, no private profile payload or key values, shared 8-slot capacity and 6h aging to an uncertainty indicator, no automatic retry, reconciliation through authoritative `GET /api/profile`, conflict predicate blocking a distinct new `profile_update` while unresolved; authoritative profile read remains available; legacy/`string-v1` profile behavior unchanged; implementation not authorized). (5) **Forward boundaries:** WP-2 implementation and server U-17 work are **NOT AUTHORIZED**; persistence-helper modification, migration, activation, deployment and release are NOT AUTHORIZED; the A2-3 package remains NOT IMPLEMENTED / NOT RELEASED. **KHD-75 is unchanged.** All seven release gates remain preserved and open (compatible rollback artifact; disposable-copy migration and rollback rehearsal; schema 0015 recovery rehearsal; migration/Object Contract/operational checkout consistency; model-specific context limits and provider-error verification; KHD-50 Behavioral Evaluation; KHD-29 separate Owner release authorization). Production is unchanged (`9c03b75f9815`, PostgreSQL 16.15, schema `0014_user_measure_overrides`, migration 0015 unapplied); the HH-REL-01 exception is not inherited. (6) The 43 original substantive decisions, 39 findings and severities, 14 IPD ACs, 73 WP criteria (24/24/25), five-code UI exemption, Telegram login requirements (primary Telegram; optional email magic link fallback; independent Telegram login without email including ordinary login, invitation enrollment and Bot API listener disabled), legacy/`string-v1` catalogue behavior, credential cookie and U-17 stop/escalation are preserved; no finding is waived or downgraded. | **ACCEPTED — Owner-approved 2026-12-24 (R8 OWNER ACCEPT); bounded KHD-74 amendment; IA-F03 CLOSED at normative/documentary level; affected WP-2 storage FROZEN / OWNER ACCEPTED; WP-2 implementation and server U-17 work NOT AUTHORIZED; KHD-75 unchanged; all seven release gates preserved and open** |


### Why / alternatives / boundaries

- **Normative/documentary closure only:** IA-F03 is closed at the normative/documentary level by the Owner's acceptance of R8. No runtime implementation verification, code change, test execution, CI run, commit or push is claimed or authorized.
- **Bounded KHD-74 amendment:** only the affected WP-2 storage requirements become FROZEN / OWNER ACCEPTED. The WP-1 accepted boundary is not enlarged; KHD-75 is unchanged; OG-01 remains the gate-timing governance label; no finding is waived or downgraded.
- **All six finding dispositions are recorded:** F01 and F02, F04 and F06 are corrected and accepted by R8; F03 and F05 remain CLOSED unchanged. Owner adjudications U-17 R2 OD-01..OD-04 and Owner decision R3-OD-01 are preserved.
- **Implementation remains separate:** WP-2 implementation, server U-17 work, persistence-helper modification, migration, activation, deployment and release require separate explicit authorization. Production is unchanged; the HH-REL-01 exception is not inherited; all seven release gates remain open.
- **KHD-76 is an index label for an actual Owner decision:** it records the Owner's 2026-12-24 R8 acceptance and bounded KHD-74 amendment and creates no authority beyond it.

## Owner decision — PP-01-A2-3 KHD-76 U-17 Server Foundation implementation authorization (2026-12-24)

The Owner authorized the bounded implementation of **KHD-76 U-17 Server Foundation** on
2026-12-24 on baseline `main` @ `e4c8ba8` (CI #117 SUCCESS). The three frozen normative
documents control: the Exact Identity Protocol Contract v1.0 (R5), the PP-01-A2
Architecture Lock v1.2 (R5) and the PP-01-A2-3 Scope Lock v1.0 (R5), as accepted by
KHD-74 and KHD-76. This is an implementation authorization only; no implementation
acceptance is recorded.

| ID | Decision | Status |
|---|---|---|
| **KHD-77** | **PP-01-A2-3 KHD-76 U-17 Server Foundation — bounded server implementation authorization.** (1) The Owner authorizes implementation of the bounded U-17 server foundation only: independent continuity key configuration and marker derivation; authenticated `/auth/me` marker delivery; `string-v1-continuity` negotiation, guards and confirmation; the closed 23-route register and all 15 mutation classes; the exact error catalogue and precedence; preservation of legacy/`string-v1` behavior and the credential cookie; and server-side Telegram-only authentication verification, including invitation, bot-disabled and optional-email cases. (2) The three frozen normative documents are the controlling specifications; accepted requirements are not redesigned. (3) Scope restrictions: no client-side WP-2 implementation, schema changes, production access, real provider calls, new worktrees, manual CI, commit or push; unrelated untracked files and all seven release gates are preserved. (4) **Implementation acceptance is NOT recorded.** Independent audit, Owner-controlled Git/CI, WP-2 authorization, release and deployment remain separate; KHD-75 and KHD-76 are unchanged; Production is unchanged (`9c03b75f9815`, PostgreSQL 16.15, schema `0014_user_measure_overrides`, migration 0015 unapplied). | **ACCEPTED — Owner-authorized 2026-12-24; bounded server implementation authorization only; implementation acceptance NOT recorded; WP-2 not authorized; all seven release gates preserved and open** |

### Why / alternatives / boundaries

- **Bounded by the frozen specifications:** the Exact Identity Protocol Contract, Architecture Lock and Scope Lock as frozen under KHD-74/KHD-76 control; the accepted requirements are not redesigned.
- **Server-side only:** no client-side WP-2 implementation, schema change, production access, real provider call, new worktree, manual CI, commit or push.
- **Acceptance remains separate:** this decision authorizes implementation only; it records no implementation acceptance, audit result, CI result, release or deployment.
- **KHD-77 is an index label for an actual Owner authorization:** it records the Owner's 2026-12-24 bounded authorization and creates no authority beyond it.

## Owner decision — PP-01-A2-3 KHD-77 U-17 Server Foundation candidate acceptance (Owner and Teya, 2026-12-24)

The Owner accepted the fingerprinted KHD-77 U-17 Server Foundation candidate, with Teya technical acceptance, on 2026-12-24. The accepted candidate is the working tree on `main` @ `e4c8ba8f29e4018ed7760df48ad6ffa0248585e4` (CI #117 SUCCESS), verified at **16/16 candidate file fingerprints** before and after the runtime evidence. This entry is documentary registration only; no tests, CI, repeated audit, commit or push were performed for it.

| ID | Decision | Status |
|---|---|---|
| **KHD-78** | **PP-01-A2-3 KHD-77 U-17 Server Foundation — Owner and Teya acceptance of the fingerprinted candidate.** (1) The Owner accepts, with Teya technical acceptance, the KHD-77 U-17 Server Foundation candidate on baseline `main` @ `e4c8ba8f29e4018ed7760df48ad6ffa0248585e4` (CI #117 SUCCESS). (2) **Accepted findings:** the four KHD-77 implementation-audit findings are resolved and accepted: noncanonical base64url markers rejected with `400 invalid_request` before comparison with canonical unequal MAC tested separately as `409 session_continuity_mismatch`; `Vary: X-HH-Identity-Format` restored on early continuity-profile refusals with applied confirmation absent; continuity-form Shopping-item DELETE path/guard precedence corrected while legacy/`string-v1` behavior is preserved; competing-failure precedence tests and zero-side-effect marker-refusal assertions strengthened across all 15 mutation classes. (3) **Accepted evidence:** SQLite new continuity tests 100 passed and combined new/affected targeted suites 989 passed / 4 skipped (the 4 PostgreSQL-only tests then 4 passed on PostgreSQL); PostgreSQL 16.15 preflight (`server_version_num=160015`), PostgreSQL-only tests 4 passed and U-17 continuity tests 100 passed; actual older-artifact legacy `1f65a4bf7a25b0cde00e270cccd615f94871ad48` and string-v1 `2a88c3a27ba6b8f48df7db771ee989f539d00523` all-15-class mixed-version results; matching, mismatched and unavailable mixed-replica HTTP results; and the historical legacy 503 observation recorded below. (4) **Accepted pre-closure candidate fingerprints:** 16/16 match before and after verification; the exact pre-closure hashes are recorded below. Subsequent KHD-78 documentary registration changes only `docs/DECISIONS.md` and `docs/STATUS.md`; all 14 source/test candidate files remain byte-identical to the accepted hashes. (5) **Boundaries:** acceptance is of the KHD-77 server foundation candidate only. **WP-2 client implementation is NOT YET AUTHORIZED**; no client implementation, schema/migration/model/flag/dependency change, production access, deployment or release is authorized or claimed. KHD-75, KHD-76 and KHD-77 are unchanged; Production remains `9c03b75f9815`, PostgreSQL 16.15, schema `0014_user_measure_overrides`, migration 0015 unapplied; all seven release gates remain preserved and open. | **ACCEPTED — Owner and Teya accepted 2026-12-24; KHD-77 server foundation candidate; WP-2 client implementation NOT YET AUTHORIZED; all seven release gates preserved and open** |

### Accepted findings and evidence

- **Accepted findings (all four resolved and accepted):** (a) noncanonical base64url markers are rejected `400 invalid_request` before comparison, with a canonically spelled unequal MAC tested separately as `409 session_continuity_mismatch`; (b) early continuity-profile Origin/authentication refusals carry `Vary: X-HH-Identity-Format` with no applied confirmation, preserving unchanged legacy/`string-v1` profile behavior; (c) continuity-form Shopping-item DELETE path/guard precedence is corrected while legacy/`string-v1` order is preserved; (d) competing-failure precedence tests and zero-side-effect marker-refusal assertions cover all 15 mutation classes.
- **SQLite evidence:** isolated per-test migrated SQLite databases with synthetic Telegram/email fixtures: new continuity tests **100 passed, 0 skipped**; combined new and affected targeted suites (U-17 continuity, identity protocol, profile, Shopping lists, auth, UI logic) **989 passed, 4 skipped**; the 4 skips were the PostgreSQL-only tests, which were subsequently run on PostgreSQL and passed (4/4). Actual older-artifact, mixed-replica and follow-up HTTP verification used isolated synthetic SQLite fixtures.
- **PostgreSQL evidence:** PostgreSQL 16.15 preflight passed (`server_version_num=160015`, host `127.0.0.1`, port `55432`, user `hh_test`, database `postgres`); the four PostgreSQL-only tests **4 passed in 17.68s**; the U-17 continuity tests on PostgreSQL **100 passed in 97.19s** (48 non-failing pytest warnings about sync tests carrying the module asyncio mark).
- **Actual older-artifact results:** legacy artifact `1f65a4bf7a25b0cde00e270cccd615f94871ad48` and string-v1 exact artifact `2a88c3a27ba6b8f48df7db771ee989f539d00523`, all 15 mutation classes exercised with snapshot comparisons and zero provider calls:
  - legacy JSON writes (classes 1, 2, 6, 7, 9, 10, 12, 13, 15) answered unconfirmed `400 invalid_request`; legacy bodyless DELETEs (classes 3, 8, 11, 14) answered unconfirmed route not-found (`404 conversation_not_found`, `favorite_not_found`, `shopping_list_not_found`, `shopping_list_not_found`); legacy classes 4 and 5 answered unconfirmed `400 invalid_request` in the follow-up run described below; every class left the snapshot unchanged with zero provider calls.
  - string-v1 exact artifact classes 1–14 answered unconfirmed `400 unsupported_identity_format` at negotiation before route/body/path processing and with no applied confirmation; class 15 profile update answered unconfirmed `400 invalid_request`; `GET /api/profile` returned unconfirmed `200` without applied confirmation for both artifacts; every class left the snapshot unchanged with zero provider calls.
- **Mixed-replica results:** isolated synthetic SQLite HTTP replicas: matching replicas returned equal `/auth/me` markers and a continuity capability request on replica B with replica A's marker succeeded `200` with `X-HH-Identity-Format-Applied: string-v1-continuity`; mismatched key material produced different markers and replica B refused replica A's marker `409 session_continuity_mismatch` (message `Сессия изменилась. Обновите страницу.`, `retryable:false`, applied `string-v1-continuity`); replica B without continuity key material omitted the marker from `/auth/me` `200` and answered `503 continuity_unavailable` (message `Проверка сессии сейчас недоступна. Попробуйте еще раз чуть позже.`, `retryable:true`, applied `string-v1-continuity`); snapshot unchanged, failures empty.
- **Historical legacy 503 observation:** the first mixed-version pass against legacy artifact `1f65a4b` recorded unconfirmed `503 chat_unavailable` (message `Помощник сейчас недоступен.`, `retryable:false`) for classes 4 (ordinary turn) and 5 (bound turn) because the legacy process was started without an assistant configured. This is recorded as a historical harness/configuration observation, not as the accepted rejection evidence and not as a product defect. The follow-up with the legacy assistant configured and outbound provider blocked returned unconfirmed `400 invalid_request` for both classes, with snapshot unchanged, sink hits 0 and provider-call counter unchanged (00).
- **16/16 candidate fingerprint verification:** the accepted candidate fingerprint set was recorded before verification at `2026-12-24T19:13:20.0791261+03:00` and after verification at `2026-12-24T19:23:30.7119671+03:00`; all **16/16** entries matched.

**Accepted pre-closure candidate hashes (SHA-256, 16/16):**

| File | Accepted pre-closure SHA-256 |
|---|---|
| `docs/DECISIONS.md` | `9562bb520a23d97d607134e26a00076666f5b9d05301a34ce5df7d0f294b3fed` |
| `docs/STATUS.md` | `03b73f96692f450756ab081d5c204ef7136ff326e369e263ee88e8cb70f37188` |
| `house_helper/web/auth.py` | `843d50bdf0acb223d0b54c8952df8fc0931641fec9e7798d270513a550fffde1` |
| `house_helper/web/chat_api.py` | `647a053a321b52a29304a48345ef7bbfbc14ea5f7b6e8f2fa26879866438d0e1` |
| `house_helper/web/diagnostics.py` | `5364e1a6b9483f16e0beb479e9c5ab3a8569a81a46adbab791091dce4d3dd0c9` |
| `house_helper/web/identity_protocol.py` | `6bf85e17399bfaf5d89cae926f22830c9aa2058900a03ae5569ea92e11dc0971` |
| `house_helper/web/profile_api.py` | `73ba5a22a293f7dab43b3eb8672b4f2867523b46d84047f8a89cc07edb7d7d42` |
| `house_helper/web/session_continuity.py` | `ccaa7ec2b7be752e150c0f8fb2b6fffb790926b6420ef9e81c10916b6aa595f0` |
| `house_helper/web/settings.py` | `31444157381e52ce8fb047f0a060c1157bda443e80481b0760f163df2426a3af` |
| `house_helper/web/shopping_api.py` | `18ca0493ff58b9949a215e4d6ddab889a12f3987cba603015a6c89d87c9e1f16` |
| `tests/auth_support.py` | `1d9d9b0e4bb3e08066c569d9169910957f926b19150197eb4ee5fe131f4ad2b5` |
| `tests/conftest.py` | `5389a3dcddf5a3055753d01330e7cde84fc30c5214eee07f91b831ebcb2f16f5` |
| `tests/email_support.py` | `760a06ca52e84f6a6813c1ed9e92cb5c2051c9e11e07c6a381aeec4bd0a2358d` |
| `tests/continuity_support.py` | `0830e8d4047241f2b22ebb1f4d69e8de5b2f1b1eba8852711db2cde61131335b` |
| `tests/test_web_identity_continuity.py` | `cffeeca103cace36b443ec2014ce497fc18cf4f08c347decf0efb7fbc39afd95` |
| `tests/test_web_session_continuity.py` | `0c7f8769c281c1041a2b41d8d6c4aadaac33224db659b3b40688be672d2bf891` |

**Subsequent documentary change:** KHD-78 registration modifies only `docs/DECISIONS.md` and `docs/STATUS.md`; those two documentary files therefore no longer carry their accepted pre-closure hashes. The remaining 14 source and test files are byte-identical to the accepted pre-closure candidate hashes above; no source or test file was changed for this acceptance record.

### Why / alternatives / boundaries

- **Acceptance is bounded to the fingerprinted server candidate:** KHD-78 accepts the KHD-77 U-17 server foundation evidence and candidate only; it does not authorize WP-2 client implementation or any later work package.
- **Evidence classes are kept distinct:** SQLite targeted tests, PostgreSQL targeted tests, actual older-artifact/mixed-replica HTTP, and the 16/16 fingerprint check are recorded separately; the historical legacy 503 observation is preserved without converting it into product rejection evidence.
- **Documentary-only closure:** this entry records acceptance; it performs no tests, CI, repeated audit, commit or push, and makes no production, deployment or release claim.
- **KHD-78 is an index label for an actual acceptance:** it records the Owner and Teya acceptance of 2026-12-24 and creates no authority beyond it; KHD-75, KHD-76 and KHD-77 are unchanged.

## Owner decision — PP-01-A2-3 WP-2 Client Identity Foundation candidate acceptance (Owner and Teya, 2026-12-25)

The Owner accepted the fingerprinted WP-2 R3 Client Identity Foundation candidate, with Teya technical acceptance, on 2026-12-25. The accepted candidate is the uncommitted working tree on `main` @ `12773c341d729e12c7b23aae3fc883b4a01fa1a4`. CI #119 PASS on that baseline is the supplied pre-implementation result. This entry is documentary registration only; no tests, CI, repeated audit, commit, push or production change were performed for it.

| ID | Decision | Status |
|---|---|---|
| **KHD-79** | **PP-01-A2-3 WP-2 Client Identity Foundation — Owner and Teya acceptance of the fingerprinted R3 candidate.** (1) The Owner accepts, with Teya technical acceptance, the WP-2 R3 candidate on baseline `main` @ `12773c341d729e12c7b23aae3fc883b4a01fa1a4`. (2) **Accepted candidate:** 16 files; UTF-8 manifest with LF endings and a final LF; manifest SHA-256 `273666033a379854290c79829b1a1c4fb5794c93d2758f2f40206e3059c7c5f3`; paired `ASSET_GENERATION` `437cc3806a16c5cf52ceac1b161d1a7f`; continuity form `string-v1-continuity`. The fingerprint matched 16/16 before runtime qualification (`2026-12-25T12:14:36.664674+03:00`) and after (`2026-12-25T12:35:03.011446+03:00`). (3) **Findings:** F1–F10 are **CLOSED**. Original severities: F1–F3 CRITICAL; F4–F9 MAJOR; F10 MINOR. Closure path: original Codex audit REJECT; R1 closed F1/F2/F6/F9/F10; R2 closed F7; independent Cursor R3 QA closed F3/F4/F5 after Codex R3 verification aborted under `cyber_policy`; runtime qualification closed F8 PASS. (4) **Runtime qualification:** PASS on 2026-12-25 against actual artifacts legacy `1f65a4bf7a25b0cde00e270cccd615f94871ad48`, string-v1 `2a88c3a27ba6b8f48df7db771ee989f539d00523`, rollback `cd32408e8496c4ba05ff378a110c34257ba6ad84` and continuity server HEAD plus the WP-2 client, on disposable SQLite. All specified artifact-matrix, mixed-client, backend-switch, Level 2 cleanup and browser attachment cases passed. (5) **Allowlist exceptions:** all five approved bounded exceptions outside frozen Scope Lock §6.4 are accepted: `tests/js/dom_scenarios.js`; `tests/test_web_ui.py`; `tests/js/harness.js`; `tests/js/integration_journeys.js`; `docs/architecture/PP-01-A2-3_WP-2_Runtime_Verification_Cases.md`. The frozen Scope Lock is not amended. (6) **Limitations:** native iPhone Safari and physical screen-reader coverage remain deferred; qualification used the Cursor IDE Chromium/Electron browser on HTTP localhost; disposable SQLite, not production PostgreSQL; the candidate-bound runtime-cases document remains historically NOT RUN / OUTSTANDING. (7) **Boundaries:** acceptance is of the WP-2 client candidate only. WP-3 is not authorized. The candidate is not committed, pushed, CI-run or deployed. Production remains `cd32408e8496c4ba05ff378a110c34257ba6ad84`, schema 0014, migration 0015 unapplied. All seven release gates remain preserved and open. KHD-75, KHD-76, KHD-77 and KHD-78 are unchanged. Subsequent KHD-79 documentary registration changes only `docs/DECISIONS.md`, `docs/STATUS.md` and the new acceptance record; all 16 candidate files remain byte-identical to the accepted hashes. | **ACCEPTED — Owner and Teya accepted 2026-12-25; WP-2 R3 candidate; F1–F10 CLOSED; runtime qualification PASS; all seven release gates preserved and open; Production unchanged** |

### Accepted findings, exceptions and evidence

- **Accepted findings (F1–F10 CLOSED):** F1 fail-closed markerless/malformed-marker bootstrap and no dispatchable v1 restoration; F2 no automatic ordinary-turn POST resend; F3 continuity verification, private-data visibility, batch release and cross-generation isolation, including the later capability-probe race; F4 expiry, logout/auth-loss cleanup and `server_key` dispatch-boundary semantics, including partial 401 handling; F5 recovery actions, disclosures, fresh-key abandonment and deliberate Shopping recovery, including the aged Shopping AC-11 disclosure; F6 exact HTTP status/`created`/replay combinations; F7 `app.js` generation validation, including omitted generation fail-closed against baseline `app.js`; F8 actual mixed-artifact and real-browser evidence; F9 frozen five-code UI exemption restored; F10 legacy Shopping DELETE mock corrected to `shopping_list_not_found`.
- **Five approved bounded allowlist exceptions:** (1) `tests/js/dom_scenarios.js` — original loader/assertion maintenance, later expanded for the historical compatibility seam and F7/recovery cases; (2) `tests/test_web_ui.py` — script URL/order only; (3) `tests/js/harness.js` — markerless historical fixtures via the compatibility seam; (4) `tests/js/integration_journeys.js` — the same seam for HTTP journeys; (5) `docs/architecture/PP-01-A2-3_WP-2_Runtime_Verification_Cases.md` — bounded runtime-cases documentation. None of these paths is on frozen Scope Lock §6.4. The exceptions do not amend the Scope Lock.
- **Runtime evidence:** sanitized qualification evidence is preserved outside Git at `C:\Users\eliv\Pet_Projects\house_helper-wp2-evidence\2026-12-25` (evidence-manifest SHA-256 `252b721e5254131fd55801cc45c71c941948c02cf3e662e8d5e8b78859fd884c`). Raw HARs, credentials, session tokens, continuity key material and the disposable database are not in Git.
- **16/16 candidate fingerprint verification:** all 16 accepted files matched the R3 hashes before and after runtime qualification. The exact accepted SHA-256 hashes are recorded in [`docs/architecture/PP-01-A2-3_WP-2_Acceptance_Record_2026-12-25.md`](architecture/PP-01-A2-3_WP-2_Acceptance_Record_2026-12-25.md).

**Accepted R3 candidate hashes (SHA-256, 16/16):**

| File | Accepted SHA-256 |
|---|---|
| `docs/architecture/PP-01-A2-3_WP-2_Runtime_Verification_Cases.md` | `5b19762d2c83bd1342cc8e139fec69daf75a795547de42e8d25ff2f02fa278f2` |
| `house_helper/web/static/app.js` | `3198ee5ddd20aa4bdefee248b795c704861d997c306ac8e8371795ccc642b02f` |
| `house_helper/web/static/chat-logic.js` | `d087488653dd65dd9f81cd8e7efb3d1f824be9cac0e6f8f5c0503e41b1bbb2ad` |
| `house_helper/web/static/identity.js` | `b0970f4380a9c1187c727be81fd0fdff939c54b1d1a4d72e02edf53489e6ffd1` |
| `house_helper/web/static/storage.js` | `ac2c3ac3722b4254bf3b00d3c6f4d8abf79afee506570535b27440096dc6949f` |
| `house_helper/web/ui.py` | `0ff61f8a7dc7c9337ac6f7b868c42ef4c7eaef0240180aa7b461ef0d16fbfc6f` |
| `tests/js/dom_scenarios.js` | `87887c48df3855b0f6651dcd3447082ebf18a35decd92c4bb704a6fd8f292319` |
| `tests/js/harness.js` | `6546b7e3ea3c7f2fabae6c4316fd7d29be61170c0f06e92ad52bc7e879cc1a15` |
| `tests/js/identity_scenarios.js` | `05c5cb2dac7852fc469d9be29330035fca8d47917019c9381f0cf4717d983fb6` |
| `tests/js/integration_journeys.js` | `a93920b9ebbe385fb18261ff469b80ffca9637f5f645d216c8c59611eeea85e8` |
| `tests/js/paired_asset_scenarios.js` | `619a610beaeb049580cb7d61125ad59e2e6af0005b013cd1aad1a8d2c23a341b` |
| `tests/js/pending_recovery_scenarios.js` | `65fc37d538a12efd9136e71af913b7da202bbfe187205547dfd6a3c2215b2b55` |
| `tests/js/run_scenarios.js` | `99e901023a5feacb24d8ba58c1cdb3cd0e85a5c18f2c992b373f0e45442e403f` |
| `tests/test_web_ui.py` | `953ae429fa57c979e45be12cc4b6989d3f0fc89561f6fe715455bc81fd14a1c7` |
| `tests/test_web_ui_assets.py` | `9ef4f761804008371c3b789e2fe84a2b6a2021a1a25c5f98100e424daa477a90` |
| `tests/test_web_ui_integration.py` | `f89cfb077f16d9dc54c0df3a50ed804b69723f99394122d1b2755e706798e747` |

**Subsequent documentary change:** KHD-79 registration modifies `docs/DECISIONS.md` and `docs/STATUS.md` and adds `docs/architecture/PP-01-A2-3_WP-2_Acceptance_Record_2026-12-25.md`. All 16 candidate files remain byte-identical to the accepted hashes above.

### Why / alternatives / boundaries

- **Acceptance is bounded to the fingerprinted WP-2 client candidate:** KHD-79 accepts the WP-2 R3 evidence and candidate only; it does not authorize WP-3 or any later work package.
- **Evidence classes are kept distinct:** independent audit and remediation, R3 QA, fingerprint checks and actual-artifact/browser runtime qualification are recorded separately. Scripted scenarios are not treated as runtime PASS.
- **Documentary-only closure:** this entry records acceptance; it performs no tests, CI, repeated audit, commit or push, and makes no production, deployment or release claim.
- **KHD-79 is an index label for an actual acceptance:** it records the Owner and Teya acceptance of 2026-12-25 and creates no authority beyond it; KHD-75, KHD-76, KHD-77 and KHD-78 are unchanged.

## Owner decision — PP-01-A2-3 WP-3 AC-24 cold-F5 restoration (2026-12-25)

The Owner and Teya approved this bounded resolution of the WP-3 AC-24 restoration inconsistency. The approval source is the Owner/Teya decision supplied for registration on 2026-12-25.

| ID | Decision | Status |
|---|---|---|
| **KHD-80** | **PP-01-A2-3 WP-3 AC-24 — same-document continuity and cold-F5 restoration.** Same-document transitions preserve the unsent draft and the recipe's reading position. Cold F5 restores the recipe after successful session-continuity verification and the existing authorization and source checks. The composer starts disengaged and requires explicit re-engagement for recipe context. The unsent draft lives only in the current document and starts empty after cold F5. The reading position starts at the top of the recipe. The frozen seven-field pointer is retained. | **ACCEPTED — Owner and Teya. Bounded normative decision recorded 2026-12-25.** |

### Conflicting provisions and precedence

- Architecture Lock v1.2 §3 PD-07 includes recipe and intent in same-tab restoration after revalidation. §7.5 lists intent alongside the owner, conversation, exact recipe tuple, asset generation and captured time in the F5 restoration provisions. [Architecture Lock v1.2](architecture/PP-01-A2_Architecture_Lock_v1.2.md#75-restoration)
- Scope Lock v1.0 §7.6 A3-WP3-AC-24 and the §10.4 AC-13 crosswalk require rendered draft and reading-position continuity alongside gated restoration. They leave the document-lifetime boundary implicit. A3-WP3-AC-06 requires a versioned pointer, revalidation and fail-closed session continuity. [Scope Lock v1.0](product/PP-01-A2-3_Scope_Lock_v1.0.md#76-acceptance-criteria)
- KHD-80 supersedes PD-07 and §7.5 only insofar as they would restore composer engagement on cold F5. For AC-24 and its §10.4 crosswalk, draft and reading-position continuity applies to transitions within the same document. Cold F5 still requires a valid matching continuity marker in the negotiated `string-v1-continuity` form, the current open verification gate and revalidation of authorization, capability, ownership and source. The frozen texts remain the historical record.

### Rationale and boundaries

- Restoring engagement across a cold reload would require retaining a distinction the pointer cannot represent. The approved decision preserves the existing pointer fields `v`, `owner`, `conversation`, `message_id`, `position`, `asset_generation` and `captured_at`. It keeps unsent draft text and reading position in the live document.
- This is approval of the bounded restoration rule. WP-3 candidate acceptance, independent requalification and the seven release gates remain open. The rest of the Scope Lock and Architecture Lock continue to govern WP-3.
- The documentation-only registration matched all 12 working-tree candidate files byte for byte before and after the edit, against baseline `main` at `e6a1d27d61601f9a687d2fc314921930644dd6dc`. The candidate manifest SHA-256 is `323425f0b08e9bad06b0c76500fbec58515cf65bf8bb2ed90ced936d2c49a15c`.

## Owner decision — PP-01-A2-3 WP-3 Adaptive Workspace UI candidate acceptance (Owner and Teya, 2026-12-25)

The Owner accepted the fingerprinted WP-3 Adaptive Workspace UI candidate, with Teya technical acceptance, on 2026-12-25. The accepted candidate is the uncommitted working tree on `main` @ `e6a1d27d61601f9a687d2fc314921930644dd6dc`. This entry is documentary registration only; no tests, CI, repeated audit, commit, push or production change were performed for it.

| ID | Decision | Status |
|---|---|---|
| **KHD-81** | **PP-01-A2-3 WP-3 Adaptive Workspace UI — Owner and Teya acceptance of the fingerprinted candidate.** (1) The Owner accepts, with Teya technical acceptance, the WP-3 candidate on baseline `main` @ `e6a1d27d61601f9a687d2fc314921930644dd6dc`. (2) **Accepted candidate:** 12 files; UTF-8 manifest with LF endings and a final LF; manifest SHA-256 `323425f0b08e9bad06b0c76500fbec58515cf65bf8bb2ed90ced936d2c49a15c`; paired `ASSET_GENERATION` `c3535305207a9d913ce57d8526efec2e`. The fingerprint matched 12/12 before current-fingerprint requalification (`2026-12-25T18:19` local) and after (`2026-12-25T18:29` local), and before and after the remediation regression. (3) **Acceptance criteria:** A3-WP3-AC-01…AC-25 are **ACCEPTED — PASS**. (4) **Findings:** F1–F6 are **CLOSED**. Original audit: REJECT / runtime NO-GO with F1 Blocker and F2–F6 Major; R1 closed F3 and F5; R2 closed F1, F2, F4 and F6; final current-fingerprint remediation and automated Chromium requalification retained all six closed. (5) **Runtime evidence:** prior-fingerprint runtime qualification on `7b19276950811d62fe4c429ab897bd675c1541a86cdba82445fe747a73be953e` (generation `e5cb8439e7e018157d3bb8ff25ac2b38`) was **FAIL** on AC-05, AC-07, AC-13 and AC-24 and is retained only for behavior unaffected by remediation; current-fingerprint automated Chromium requalification on `323425f0…` (headless Chromium `151.0.7922.34` via Playwright Core `1.62.1`, disposable SQLite, scripted backend) recorded **AC-01–AC-25 PASS**, including live requalification of AC-05, AC-07, AC-13 and AC-24; current-manifest regression: focused pytest 231 passed, full Web+Telegram pytest 4,111 passed / 16 PostgreSQL-only skipped / 107 warnings, Node 556 scenarios including 36 WP-3, scripted Chromium 10/10. (6) **Normative decision applied:** **KHD-80** — same-document draft/reading-position continuity; cold F5 restores the verified recipe at the top with a disengaged composer and empty draft; seven-field pointer retained. (7) **Allowlist exceptions:** two approved bounded generation-only exceptions outside frozen Scope Lock §7.4 — `house_helper/web/static/identity.js` and `house_helper/web/static/storage.js` — each differing from baseline only in the `ASSET_GENERATION` literal. The frozen Scope Lock is not amended. (8) **Limitations and skips:** 16 PostgreSQL-only/opt-in skips in the full suite are not PASS and PostgreSQL was not run locally for this candidate; live no-store/COOP headers prevent BFCache, so live Back/Forward is a cold-document KHD-80 restore while same-document BFCache draft+scroll is verified by scripted Chromium; automated headless Chromium on HTTP localhost and disposable SQLite, not an interactive tab, native iPhone Safari, physical screen-reader, HTTPS, PostgreSQL or a real provider; Teya full report not supplied; the prior runtime FAIL evidence is preserved and not substituted for current-fingerprint requalification. (9) **Boundaries:** acceptance is of the WP-3 candidate only; A2-3 is not complete or released; A2-4 is not started. The candidate is not committed, pushed, CI-run or deployed. Production remains `cd32408e8496c4ba05ff378a110c34257ba6ad84`, schema 0014, migration 0015 unapplied. All seven release gates remain preserved and open. KHD-75, KHD-76, KHD-77, KHD-78, KHD-79 and KHD-80 are unchanged. Subsequent KHD-81 documentary registration changes only `docs/DECISIONS.md`, `docs/STATUS.md` and adds `docs/architecture/PP-01-A2-3_WP-3_Acceptance_Record_2026-12-25.md`; all 12 candidate files remain byte-identical to the accepted hashes. | **ACCEPTED — Owner and Teya accepted 2026-12-25; WP-3 candidate; F1–F6 CLOSED; AC-01–AC-25 PASS; KHD-80 applied; all seven release gates preserved and open; Production unchanged** |

### Accepted findings, exceptions and evidence

- **Accepted findings (F1–F6 CLOSED):** F1 stale Favorite confirmation could delete an edited Favorite — stale confirmation withholds DELETE, requires review through Favorites and fresh confirmation, invalidates on same-UUID edit, reconciles an ambiguous DELETE only against the captured UUID; F2 late consent refusal took over the live composer — stale/superseded bound POST settles to `uncertain`, composer unlocks, no consent takeover, captured key/text/selection preserved, one read-only turn-status GET, no replay; F3 — F5 silently re-engaged a disengaged composer; restoration keeps a disengaged composer ordinary and KHD-80 fixes cold F5 as disengaged; F4 annotation validity/freshness diverged — strict top-level `measures_status === "available"` before fallback, invalid/missing/degraded-with-block discarded, valid canonical + malformed annotation and degraded null blocks preserved, source-glass/profile fencing retained; F5 resume left a confirmed missing recipe active — authoritative missing source is gone on resume/refresh with pointer cleared, non-definitive failure preserves the recipe and pointer; F6 mobile conversation view hid its own return control and verification lost reading position — `drawScreens` captures Reader `scrollTop` before hiding, the 390 return control round-trips and 180 px reading position is preserved.
- **Two approved bounded allowlist exceptions:** `house_helper/web/static/identity.js` and `house_helper/web/static/storage.js` — each changes only the `ASSET_GENERATION` literal from baseline `437cc3806a16c5cf52ceac1b161d1a7f` to `c3535305207a9d913ce57d8526efec2e`; decoder and storage logic are byte-identical to baseline. Neither path is on frozen Scope Lock §7.4. The exceptions do not amend the Scope Lock.
- **Runtime evidence:** sanitized evidence is preserved outside Git at `C:\Users\eliv\Pet_Projects\house_helper-wp3-evidence\2026-12-25` (evidence-manifest SHA-256 `5e62ac4bca872937f6e0080623859213873248d4782ca04832e34e35ee56de1d`, 114 copied files). The durable copy keeps prior-fingerprint runtime qualification (`7b1927…`, FAIL on AC-05/07/13/24, retained for unaffected behavior only), current-fingerprint remediation evidence, Cursor partial live requalification, current-fingerprint automated Chromium requalification (`323425f0…`, AC-01–AC-25 PASS), and audit/R2 verification material distinct. Raw HARs, credentials, session tokens, continuity key material, the disposable database and harness scripts that handle secrets are not in Git.
- **12/12 candidate fingerprint verification:** all 12 accepted files matched the manifest hashes before and after requalification and before and after the remediation regression. The exact accepted SHA-256 hashes are recorded in [`docs/architecture/PP-01-A2-3_WP-3_Acceptance_Record_2026-12-25.md`](architecture/PP-01-A2-3_WP-3_Acceptance_Record_2026-12-25.md).

**Accepted WP-3 candidate hashes (SHA-256, 12/12):**

| File | Accepted SHA-256 |
|---|---|
| `house_helper/web/static/app.css` | `b05116da7ce77653949339fadfb42d69139bf30fb7c74a467b5dbe5101e2c794` |
| `house_helper/web/static/app.js` | `23c64e202c21d197bbfad3d88375db099f3e1820c197d8a79b590bb22c9d8767` |
| `house_helper/web/static/chat-logic.js` | `299c5444d119b79e21958221ce216b26418e57e15ced5c89eadf5fc849f45b77` |
| `house_helper/web/static/identity.js` | `417a533e5bda66e13733db35fa3acaf47da3a4d0513974a6fbf996658360c077` |
| `house_helper/web/static/reader.js` | `5197e3c5781d77b8b54dafa15b70c3c30915ead8b2d68a1f1e69a1bba675537f` |
| `house_helper/web/static/storage.js` | `7a6641603f8c057bd7d1a5ad69fcdf4ef39cd4217b4f5f00406936afcebba252` |
| `house_helper/web/ui.py` | `aa1ae0bc893c7dac09bb32e4ca5831dfb8abe120f81fd1de85e8bc09d1c79e2c` |
| `tests/js/reader_scenarios.js` | `72e4f1b9a4c52d2aedb56c4833b9f7c20d13f35901b0599b94eb581d3708bf95` |
| `tests/js/run_scenarios.js` | `e01a743338b861de2ff8eff4a3febaf8a7e74ad3d78779707a774cf945afcf4f` |
| `tests/test_web_reader_ui.py` | `0ed8baf00784ab81260667f7d72a5a6602d8f83b219e12104a0aac272a1b5d96` |
| `tests/test_web_reader_workspace.py` | `0f1eede485b3af3db9bdfae17bb68ad18308ecb458415f3b36dd672584d4192e` |
| `tests/test_web_ui_assets.py` | `608d7171eb176cb82f8442acc609f83e6667bb7bd7b84a7e8f0bc69addc55de0` |

**Subsequent documentary change:** KHD-81 registration modifies `docs/DECISIONS.md` and `docs/STATUS.md` and adds `docs/architecture/PP-01-A2-3_WP-3_Acceptance_Record_2026-12-25.md`. All 12 candidate files remain byte-identical to the accepted hashes above.

### Why / alternatives / boundaries

- **Acceptance is bounded to the fingerprinted WP-3 candidate:** KHD-81 accepts the WP-3 evidence and candidate only; it does not authorize A2-4, deployment, migration or release. The A2-3 package remains incomplete and unreleased.
- **Evidence classes are kept distinct:** the prior runtime qualification on `7b1927…` is preserved as FAIL and used only for behavior unaffected by remediation; current-fingerprint remediation, automated Chromium requalification on `323425f0…`, scripted tests and rendered browser evidence are recorded separately. Scripted scenarios are not treated as runtime PASS, and skipped tests are not PASS.
- **Documentary-only closure:** this entry records acceptance; it performs no tests, CI, repeated audit, commit or push, and makes no production, deployment or release claim.
- **KHD-81 is an index label for an actual acceptance:** it records the Owner and Teya acceptance of 2026-12-25 and creates no authority beyond it; KHD-75, KHD-76, KHD-77, KHD-78, KHD-79 and KHD-80 are unchanged.

## Owner decision — PP-01-A2-4 release qualification start for Gates 5 and 6 (Owner and Teya, 2026-12-25)

The Owner and Teya authorized the start of **PP-01-A2-4 release qualification** on 2026-12-25 against the accepted candidate `main` @ `b4a2f0e2b79ca3133a057743686dc64e2551a85f`. This is a bounded qualification authorization only. It records no gate PASS, no release, and no KHD-29 deployment authorization.

| ID | Decision | Status |
|---|---|---|
| **KHD-82** | **PP-01-A2-4 — bounded release-qualification authorization for Gates 5 and 6.** (1) The Owner and Teya authorize the start of A2-4 release qualification against accepted candidate `b4a2f0e2b79ca3133a057743686dc64e2551a85f`. (2) Authorized work is limited to **Gate 5** (model-specific context limits, output reservation and provider-error classification for the configured production model settings) and **Gate 6** (execution of the existing KHD-50 Behavioral Evaluation against that candidate). (3) Execution uses isolated fixtures, synthetic data and authorized provider access. Historical evaluation results, including the FIX-01 run `owner-approved-2026-11-25-a` and the FAILED **24 PASS / 6 FAIL** baseline, are preserved and not rewritten. (4) Failures are not waived. Implementation is not modified. (5) Out of scope: production changes, migrations, restarts, flag changes, additional worktrees, manual CI, commit and push. Gates 1–4 and Gate 7 remain separate and open. KHD-50 remains in force; HH-REL-01 and HH-VIS-REL-01 exceptions are not inherited. KHD-81 does not itself authorize A2-4; this decision is the separate A2-4 start authorization for the two named gates only. | **ACCEPTED — Owner and Teya authorized 2026-12-25; A2-4 started for Gates 5 and 6 only; no gate closed by this authorization; Production unchanged; no commit or push** |

### Why / alternatives / boundaries

- **A2-4 requires separate authorization:** Scope Lock §8–§9 require A2-3 acceptance plus separate authorization before A2-4. KHD-81 accepted WP-3 only.
- **Bounded to Gates 5 and 6:** this start does not authorize rollback-artifact qualification, migration/recovery rehearsals, operational-checkout changes, or KHD-29 release.
- **No silent rewrite:** KHD-50, KHD-56, HH-VIS-REL-01-OD-01 and KHD-81 are unchanged. Historical behavioral evidence remains FAILED 24/6 until a new evaluation actually replaces that candidate-specific result.
- **KHD-82 is an index label for an actual authorization:** it records the Owner and Teya authorization of 2026-12-25 and creates no authority beyond it.

## Owner decision — PP-01-A2-4 candidate-specific KHD-50 evaluation of b4a2f0e (Owner, 2026-12-25)

The Owner authorized one candidate-specific KHD-50 Behavioral Evaluation of `main` @ `b4a2f0e2b79ca3133a057743686dc64e2551a85f` on 2026-12-25. This is a bounded requalification authorization only. It records no release and no KHD-29 deployment authorization. The previous Gate 6 **BLOCKED** result under KHD-82 is preserved and is not waived.

| ID | Decision | Status |
|---|---|---|
| **KHD-83** | **PP-01-A2-4 — bounded candidate-specific KHD-50 evaluation of `b4a2f0e`.** (1) The Owner authorizes one KHD-50 Behavioral Evaluation of accepted candidate `b4a2f0e2b79ca3133a057743686dc64e2551a85f`. (2) The historical frozen harness, scenario definitions, evaluation methodology and prior results are preserved, including run `owner-approved-2026-11-25-a` and the FAILED **24 PASS / 6 FAIL** baseline. (3) Only the minimum candidate-pin evaluation-runner change required for requalification is authorized; the frozen manifest and rubric remain unchanged. (4) Execution requires a successful dry-run and frozen-input verification, then one live run using the existing methodology. (5) Failures are not waived. (6) Out of scope: product-code changes, repeated Gate 5 checks, additional worktrees, commit, push and production changes. Gates 1–4 and Gate 7 remain separate and open. KHD-50 remains in force; HH-REL-01 and HH-VIS-REL-01 exceptions are not inherited. | **ACCEPTED — Owner authorized 2026-12-25; one candidate-specific evaluation executed; Gate 6 FAIL (24 PASS / 6 FAIL); Production unchanged; no commit or push** |

### Why / alternatives / boundaries

- **The frozen harness pin blocked Gate 6:** KHD-82 executed the historical harness, which refused candidate `b4a2f0e` because it expected `77e2bfd`. A later candidate-pinned evaluation required new Owner authorization.
- **Preservation over rewrite:** the historical harness directory and prior results were left unchanged. The requalification used a separate candidate-pin runner copy and a new run ID.
- **No silent rewrite:** KHD-50, KHD-56, HH-VIS-REL-01-OD-01, KHD-81 and KHD-82 are unchanged. Historical behavioral evidence remains FAILED 24/6. This candidate-specific run is also FAILED 24/6 and does not clear KHD-50.
- **KHD-83 is an index label for an actual authorization:** it records the Owner authorization of 2026-12-25 and creates no authority beyond it.

## Owner decision - KHD-52 prompt ceiling revision to strictly below 11,400 characters (Owner, 2026-12-26)

The Owner approved the replacement numerical ceiling contemplated by KHD-52 for the shared `KITCHEN_SYSTEM_PROMPT`: **strictly below 11,400 characters**. This records the replacement value only; it does not change product code, prompt text, tests or any release gate by itself.

| ID | Decision | Status |
|---|---|---|
| **KHD-84** | **KHD-52 prompt ceiling revision - strict `< 11,400` characters.** (1) The Owner approves the replacement ceiling for `KITCHEN_SYSTEM_PROMPT` at **strictly below 11,400 characters**, superseding the historical strict `< 10,800` ceiling of KHD-48/KHD-52. (2) The HH-BRAND-01-FIX-02 candidate prompt measures **11,390 characters** (SHA-256 `53bd766f3dfb738e71149ae3bdc73a227592179d2494780048055afc3124616b`); the unchanged 1,831-character `RECIPE_PROTOCOL_PROMPT` (`87f6d864c16fcbf67609f77936589b91c9403edca2551ea0b00f8f6377ca4828`) gives an effective prompt of **13,221 characters** (`2f5c9d3ec6c62323cc30264d8798d48f7a4edb41f4b7036f2f6cd3b6d61d4332`) with structured recipes enabled. (3) The replacement is justified by the FIX-02 quality requirements for intent (F02), exact recipe repetition (E9) and accurate capability descriptions (E11), consistent with KHD-52's Quality First rule. (4) KHD-48's 10,764-character measurement and strict `< 10,800` ceiling remain the historical record; KHD-52's permission is preserved. (5) This decision approves no release, deployment, provider call, implementation change or further prompt expansion. | **ACCEPTED - Owner approved 2026-12-26; replacement ceiling strictly below 11,400 characters; no release or deployment authority** |

### Why / alternatives / boundaries

- **Permission exercised with a concrete value:** KHD-52 permitted a future revision but approved no number; KHD-84 supplies the replacement value and leaves the earlier historical measurement and ceiling intact.
- **Quality First retained:** the FIX-02 prompt adds the F02 intent rule, the E9 repetition-fidelity rule and the E11 capability wording; the measured 11,390-character prompt remains within the approved ceiling with 10 characters of headroom.
- **Documentation only:** this entry records the ceiling approval; it changes no product file and authorizes no commit, push, provider call, deployment or release.

## Owner decision - HH-BRAND-01-FIX-02 technical acceptance (Owner, 2026-12-26)

The Owner recorded **TECHNICAL ACCEPTANCE** of the ten-file HH-BRAND-01-FIX-02 candidate in the working tree on `main` @ `b4a2f0e2b79ca3133a057743686dc64e2551a85f`. The live KHD-50 Behavioral Evaluation of this candidate is **PENDING** and has not been executed. Technical acceptance is not behavioral acceptance and does not clear KHD-50 or authorize release.

| ID | Decision | Status |
|---|---|---|
| **KHD-85** | **HH-BRAND-01-FIX-02 - technical acceptance; live KHD-50 evaluation pending.** (1) The Owner records **TECHNICAL ACCEPTANCE** of the ten-file FIX-02 candidate on `main` @ `b4a2f0e2b79ca3133a057743686dc64e2551a85f`. (2) **Candidate identity:** 10 files; raw working-tree manifest SHA-256 `c4fc8a060da0f0341fd041351ea5227b52b87414f9449e5c4b8d4a9c9a3d4932`; the exact per-file hashes are listed below. All ten candidate files remain byte-identical before and after this documentary update. (3) **Technical verification:** the prior F02 intent closure is preserved; E9 exact recipe replay is verified offline across both OpenAI adapters and the Web/linked-Telegram turn path, including source authorization, reset boundaries and zero unnecessary provider calls (including frozen evaluation samples 21-22); E11 capability descriptions match implemented features; 500 focused offline tests passed with no provider calls. (4) **Pending behavioral gate:** the live KHD-50 Behavioral Evaluation of this candidate has **not been run**. The historical KHD-50 FAILED baseline (24 PASS / 6 FAIL), the KHD-83 Gate 6 FAIL on `b4a2f0e`, and the production release BLOCK are preserved; KHD-50 remains in force. (5) **Prompt ceiling:** KHD-84 records the strict `< 11,400` character ceiling; the candidate prompt measures 11,390 characters (SHA-256 `53bd766f3dfb738e71149ae3bdc73a227592179d2494780048055afc3124616b`). (6) No release, deployment, migration, commit, push, provider call or production change is authorized or claimed. | **TECHNICALLY ACCEPTED - Owner recorded 2026-12-26; live KHD-50 evaluation PENDING; behavioral acceptance not recorded; release BLOCKED; Production unchanged** |

**FIX-02 candidate hashes (SHA-256, 10/10; raw working-tree bytes):**

| File | SHA-256 |
|---|---|
| `house_helper/core/backend.py` | `4c55aff0a33101bfb7448540175b60f68305f5222727ea4aec85820d9733b1c2` |
| `house_helper/core/kitchen_prompt.py` | `063d5bacf04e0b10bcb3174b0f122e24d74a91ac5b2dc1a78991cdf9b343e20f` |
| `house_helper/core/openai_chat.py` | `d96ac2a0fff879a6fc428b78fe9c723bd2443f159b76750746eaf79d2f444988` |
| `house_helper/core/recipe_requests.py` | `dd98ea46f377266bc86cb887c23d1e346a3b3cc8555e6c2e5c61779abd83df6e` |
| `house_helper/persistence/conversations.py` | `ce9a24b324706048e9bb9c9de8ab035ad870fb09173e2a77a75e97ffc4ab34f3` |
| `house_helper/persistence/turns.py` | `2862e0a7f8ecb82826a8c27abe01639623aef60a834f9508ac8841bc538ac264` |
| `house_helper/web/telegram_chat.py` | `045557ed29ad9e3bb7eaf7cda9114ffc8b303a38a0bf50ae3d721badd9de0d47` |
| `house_helper/web/turn_runner.py` | `a8dbd40713d5329571e4af53f363710a013dc240a32088b6c3bca7cf7d65662a` |
| `tests/test_fix_02.py` | `f101f29a33f6d861fa6ce29b4d430ff1f99be64ab8a9c423ba51d42d7ce21974` |
| `tests/test_kitchen_prompt.py` | `8290eaf730650b1f753fb831536f4a5ece813fecadefab32702f062f6504e1f6` |

### Why / alternatives / boundaries

- **Technical and behavioral acceptance remain separate:** technical acceptance records the ten-file implementation and offline verification only. The live KHD-50 Behavioral Evaluation is still pending and remains the mandatory behavioral gate.
- **Exact candidate identity:** the manifest hashes working-tree bytes; `house_helper/core/backend.py` and `house_helper/web/telegram_chat.py` are CRLF in this working tree and the other eight candidate files are LF. The manifest matches the prior WP-3 convention.
- **No silent rewrite:** KHD-50, KHD-83, KHD-81 and KHD-84 are preserved; the historical FAILED baseline, Gate 6 result and release block are unchanged.
- **Documentation-only closure:** this entry records technical acceptance; it performs no provider call, implementation change, commit, push, deployment or release.


## Change discipline

Add a new decision (date, rationale, alternatives and approval source) only after an actual decision. For a change to an earlier decision, reference its ID and record the replacement instead of silently rewriting history. Link full Stage 2A/2B originals when recovered.
