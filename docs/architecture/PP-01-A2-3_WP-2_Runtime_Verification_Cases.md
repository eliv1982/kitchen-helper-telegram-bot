# PP-01-A2-3 WP-2 — Runtime Verification Cases (Outstanding Evidence)

> **Status: NOT RUN / OUTSTANDING.** These cases are prepared for the runtime agent (actual
> legacy/rollback artifacts, disposable database copy, proxy and a real browser). Nothing in
> this file is a PASS claim. The scripted WP-2 scenarios in `tests/js/` cover the client logic
> only with scripted older-server responses; they do not substitute for actual-artifact or
> browser evidence. All seven release gates remain open.

## Scope

1. **Mixed-version / rollback artifact matrix** (Contract §3.12.2/§12.3; AC-16, U17-AC-14, U17-AC-22):
   for each of the 15 closed mutation classes, evidence on actual artifacts for:
   - older **legacy** artifact: rejects / does not mutate before side effect (strict body or
     legacy UUID), response unconfirmed (no `X-HH-Identity-Format-Applied: string-v1-continuity`);
   - older **`string-v1` exact** artifact: covered routes reject `string-v1-continuity` at
     negotiation with `400 unsupported_identity_format` before route/expected-user/body/path
     guard/side effect and with no applied confirmation; **profile-route exception:** older
     legacy and older `string-v1` exact `GET /api/profile` may return an unconfirmed `200`,
     and `PATCH /api/profile` rejects the unknown `identity_format` root member with
     `400 invalid_request` before any profile change (unconfirmed);
   - old `string-v1` client / new continuity-capable backend unchanged;
   - new client / old backend withholds state, fails closed, writes no continuity record,
     no downgrade to `string-v1`/legacy, treats unconfirmed writes as ambiguous;
   - backend change after the capability read for **each** class rejects before side effects
     with unconfirmed response and no replay/downgrade;
   - same-class `string-v1` behaviour/catalogue preserved;
   - Level 2 emergency rollback: controlled cleanup of known private namespaces (all valid
     `hh.v2.<marker>.pending`/`.mutations` and `hh.pending.v1`) before incompatible legacy UI
     use; malformed/unknown/unrelated keys preserved; cleanup failure fails closed/unqualified.

2. **Browser class-5 attachment evidence** (Contract §3.12.1; AC-13/16/24, U17-AC-21):
   - network capture shows image requests to `/api/attachments/{attachment_id}` carry only the
     existing credential `Cookie`, no `X-HH-Identity-Format`, `X-HH-Session-Continuity`,
     `X-Expected-User` or `Identity-Format-Applied` header;
   - two-account / expired / unknown / malformed attachment ID cases all return the same
     `404 attachment_not_found` and render no image;
   - session replacement (new login/new marker), logout, account switch, auth loss and any
     fail-closed transition (`409 session_continuity_mismatch`, `503 continuity_unavailable`,
     markerless/malformed `/auth/me`) remove rendered attachment/message/thread DOM and a
     late image `load`/`error` callback of a prior-generation image is ignored;
   - attachment responses retain `Cache-Control: no-store` and `Referrer-Policy: no-referrer`;
     credential cookie attributes unchanged (name, `HttpOnly`, `Secure`/`__Host-` when HTTPS,
     `SameSite=Lax`, path `/`, no Domain); no new cookie;
   - old `string-v1`, new continuity, legacy and rollback artifacts behave identically for
     this excluded route.

## Prerequisites

- Disposable copy only (never production; never the native PostgreSQL 5432 instance).
- Actual artifact binaries/images for: baseline legacy artifact, baseline `string-v1`-only
  exact artifact, current continuity-capable artifact, selected rollback artifact.
- A real browser with network/DOM capture (CDP or equivalent), two test accounts from the
  disposable fixture, and a proxy capable of forwarding `X-HH-Session-Continuity` unchanged
  and redacting it from access logs.

## Reproducible cases

### A. Artifact matrix — one case per class (15 classes)

Classes (Contract §3.12.2 numbering): 1 conversation create; 2 conversation title; 3
conversation delete; 4 ordinary turn submission; 5 bound turn submission; 6 Favorite save;
7 Favorite edit; 8 Favorite delete; 9 Shopping-list create; 10 Shopping-list status; 11
Shopping-list delete; 12 Shopping-item add; 13 Shopping-item edit; 14 Shopping-item delete;
15 profile update.

For each class `N` and each artifact pairing:

1. Start the selected artifact/server behind the proxy on a disposable DB copy; sign in a
   seeded test account; confirm `/auth/me` marker delivery for the continuity-capable server.
2. In the browser/network driver, attempt the mutation using the own-token form for that
   artifact (legacy, `string-v1`, or `string-v1-continuity`) with a fresh unique
   `Idempotency-Key` where the route is keyed.
3. Record: HTTP status, `detail`, `message`, `retryable`, `retry_after_seconds` presence,
   `X-HH-Identity-Format-Applied` presence/value, request headers/guards (`identity_format`
   root member, `s1~`/`s2~` prefix), and DB rows before/after (no side effects on refusal).
4. For the "backend change after capability" case: load the current continuity client,
   perform the capability read, then swap/route the server to the older artifact for the
   mutation class; verify refusal before side effects, unconfirmed response, no `string-v1`
   or legacy replay, keep recovery record unresolved, and reconcile only via confirmed
   authoritative reads.
5. For the profile class (15): verify the older-server exception on `GET /api/profile`
   (unconfirmed 200) and `PATCH /api/profile` (`400 invalid_request` on the unknown
   `identity_format` root member before any change); verify the client withholds state,
   keeps the profile_update marker unresolved, and does not retry automatically. Confirm
   authoritative `GET /api/profile` reconciliation remains available.
6. For Level 2 rollback: seed all known private namespaces plus malformed/unknown/unrelated
   keys; install the incompatible legacy frontend; verify controlled cleanup removes exactly
   known private namespaces and preserves the others; verify a cleanup failure blocks
   qualification rather than silently continuing.

Expected results per pairing (exact values from Contract §3.12.2/§4.9/§12.1/§12.3):
legacy request/mutation refusal before side effects with unconfirmed response; older
`string-v1` negotiation `400 unsupported_identity_format` before route/expected/body/path
guard/side effect and no applied confirmation (with the profile exception above); old/client
new/backend unchanged; new-client/old-backend withheld/fail-closed/no downgrade; class-specific
same-class `string-v1` catalogue preserved. Record every result as an artifact-bound result;
do not infer PASS from scripted scenarios.

### B. Browser attachment route cases (class 5)

1. **Header/network capture.** Open a conversation containing a user photo; capture the
   `GET /api/attachments/{id}` request and confirm only `Cookie` is sent (no identity,
   expected-user, continuity or applied headers); confirm no marker/credential appears in
   URLs, access logs, or error responses; confirm `Cache-Control: no-store` and
   `Referrer-Policy: no-referrer`; record cookie attributes.
2. **Owner isolation.** As account B, request account A's attachment ID; request an expired,
   unknown and malformed attachment ID. Each must return the identical
   `404 attachment_not_found` and render no image; no owner disclosure.
3. **Session replacement.** Keep a rendered photo on screen; replace the session (new login
   or key rotation/marker change) and record that rendered message/thread/media DOM is
   removed and any late `load`/`error` event from the old image is suppressed/no-op; no
   prior-generation image remains or is inserted.
4. **Logout / account switch / auth loss.** Repeat with explicit logout, another account
   signing in, and a definite `401`/revoked session; confirm DOM removal and late-callback
   suppression each time.
5. **Fail-closed transitions.** Repeat with a confirmed `409 session_continuity_mismatch`, a
   confirmed `503 continuity_unavailable`, and a markerless/malformed `/auth/me` 200 on a
   continuity-capable server; confirm private state is withheld, rendered attachment DOM is
   removed, and no stale image is shown/inserted; confirm storage namespaces remain inert and
   undeleted (no destructive cleanup authorized by these outcomes).
6. **Mixed artifacts.** Run cases 1, 2 and 3 against old `string-v1`, current continuity and
   rollback artifacts; the excluded attachment route must behave identically (cookie-only
   ownership, same 404, same DOM/late-callback removal, unchanged headers/cookie).

## Evidence to return

- Artifact/image digests and commit/branch identities for each server/client artifact.
- Per-class (15 × pairing) request/response captures and DB before/after snapshots with
  zero-side-effect assertions for refusals.
- Browser network HAR/screenshots/DOM observations for attachment cases 1–6, including
  two-account and expired/unknown/malformed cases and fail-closed transitions.
- Explicit list of any case not run; a skipped/unrun case is **not** PASS. All seven release
  gates remain open until this evidence is reviewed and accepted by the Owner.
