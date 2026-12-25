/*
 * House Helper — PP-01-A2-3 WP-2 Client Identity Foundation: the exact identity
 * protocol of the client, without a DOM.
 *
 * This module holds the closed exact protocol of the Exact Identity Protocol Contract
 * v1.0 (Sections 2-12) on the client side:
 *
 *  - the canonical string identity domains M, R, S, B and F (no Number, no parseInt,
 *    no numeric comparison; temporary BigInt only for an exact successor/predecessor);
 *  - the closed header/guard grammar for the preserved `string-v1` form and the distinct
 *    `string-v1-continuity` form (applied confirmation, JSON root guard, `s2~` delete
 *    guard, exactly one `X-HH-Session-Continuity` marker);
 *  - the field-aware exact decoders of every covered route's DTO (history page, turn
 *    response, turn-status, recipe read, Favorites, Shopping, profile, errors), which
 *    reject malformed or inconsistent shapes before any state is applied;
 *  - the read-only order/equality/pagination rules (Section 9) and the exact successor
 *    used by completed-result retrieval (Section 10.5);
 *  - the session-continuity verification gate of Contract Section 8.2 and 12.5
 *    (sessionGeneration, verificationSeq, confirmedSeq, open gate, batch release of
 *    held private results, superseded verification responses, temporary failures,
 *    markerless/unavailable responses, stale `409`/`503` outcomes and cleanup scope).
 *
 * Nothing here touches a DOM, storage, the network, cookies or the clock: callers give
 * it values and a storage/cleanup callback receives only the authorized scope. The page
 * loads this file before chat-logic.js; Node requires it from the scenarios.
 */
(function (root, factory) {
  "use strict";
  var api = factory();
  if (typeof module === "object" && module !== null && module.exports) {
    module.exports = api;
  } else {
    root.HouseHelperIdentity = api;
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // The paired asset generation constant. ui.py writes the shell's data-asset-generation
  // from the same deterministic digest of the four script files (with their generation
  // lines removed); a mismatched shell/script pair fails before exact mutation.
  var ASSET_GENERATION = "c3535305207a9d913ce57d8526efec2e";

  // --- wire names and tokens (Contract 3.2, 3.12, 4.1, 7.6) ------------------------------

  var FORMAT_HEADER = "X-HH-Identity-Format";
  var APPLIED_HEADER = "X-HH-Identity-Format-Applied";
  var EXPECTED_USER_HEADER = "X-Expected-User";
  var CONTINUITY_HEADER = "X-HH-Session-Continuity";
  var EXACT_TOKEN = "string-v1";
  var CONTINUITY_TOKEN = "string-v1-continuity";
  var GUARD_MEMBER = "identity_format";
  var EXACT_DELETE_PREFIX = "s1~";
  var CONTINUITY_DELETE_PREFIX = "s2~";

  // --- string identity domains (Contract 2.1, 2.2, 6.1, 6.3) ----------------------------

  // Domain -> { min, max, maxDigits, zeroAllowed }.
  var DOMAINS = {
    M: { min: "1", max: "9223372036854775807", maxDigits: 19, zeroAllowed: false },
    R: { min: "1", max: "999999999999999999", maxDigits: 18, zeroAllowed: false },
    S: { min: "1", max: "9007199254740991", maxDigits: 16, zeroAllowed: false },
    B: { min: "0", max: "9007199254740991", maxDigits: 16, zeroAllowed: true },
    F: { min: "1", max: "4611686018427387904", maxDigits: 19, zeroAllowed: false },
  };

  // The local pending baseline is an exact canonical decimal string in 0..M, with M's
  // 19-digit ceiling and zero allowed. It is not one of the five wire code domains.
  var BASELINE_MAX = "9223372036854775807";
  var BASELINE_MAX_DIGITS = 19;

  // Contract 2.1 K: 1-128 printable ASCII, no spaces; the Web route refuses tg-.
  var KEY_RE = /^[!-~]{1,128}$/;
  var KEY_TELEGRAM_PREFIX = "tg-";
  // Contract 2.1 U: the existing UUID domain (written form, either case).
  var UUID_RE = /^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/;
  var CODE_RE = /^[a-z][a-z_]{2,47}$/;
  // Contract 12.4.1 marker grammar: c1.<key_id>.<43 base64url chars>.
  var MARKER_RE = /^c1\.([a-z0-9][a-z0-9_-]{0,15})\.([A-Za-z0-9_-]{43})$/;
  var TIMESTAMP_RE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?(?:Z|[+-]\d{2}:\d{2})$/;
  var PHOTO_URL_RE = /^\/api\/attachments\/([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$/;
  var RECIPE_LIMIT = 5;
  var MAX_ITEM_POSITION = 2147483647;
  var MAX_INGREDIENT_POSITION = 99;
  var SHOPPING_STATES = { unchecked: true, at_home: true, purchased: true };
  var FAVORITE_KINDS = { text: true, structured: true };
  var FAVORITE_INDEXES = true; // -1 or 0..4
  var MESSAGE_STATUSES = { completed: true, in_progress: true, failed: true };
  var TURN_STATUSES = {
    pending: true,
    processing: true,
    committing: true,
    completed: true,
    failed: true,
    cancelled: true,
  };
  var TURN_STATUS_PUBLIC_ERROR = { failed: true, cancelled: true };
  var TITLE_ORIGINS = { manual: true, derived: true, none: true };
  var TEXT_SIZES = { normal: true, large: true };
  var LOGIN_PROVIDERS = { telegram: true, email: true };
  var LOGIN_STATUSES = { active: true, revoked: true };
  var MEASURE_NAMES = ["glass_ml", "teaspoon_ml", "tablespoon_ml"];
  var MEASURE_LIMITS = {
    glass_ml: { min: 50, max: 1000, def: 250 },
    teaspoon_ml: { min: 1, max: 20, def: 5 },
    tablespoon_ml: { min: 5, max: 50, def: 15 },
  };
  var ATTACHMENT_TYPES = { "image/jpeg": true, "image/png": true, "image/webp": true };

  // --- small type helpers ---------------------------------------------------------------

  function isObject(value) {
    return typeof value === "object" && value !== null && !Array.isArray(value);
  }

  function isInteger(value) {
    return typeof value === "number" && isFinite(value) && Math.floor(value) === value;
  }

  function isCount(value) {
    return isInteger(value) && value >= 0;
  }

  function hasOwn(object, key) {
    return Object.prototype.hasOwnProperty.call(object, key);
  }

  // The record's keys must be exactly the allowed set: a field outside the closed
  // registry is a malformed response (Contract 3.1), never silently ignored.
  function exactKeys(object, allowed) {
    if (!isObject(object)) {
      return false;
    }
    var keys = Object.keys(object);
    for (var i = 0; i < keys.length; i++) {
      if (allowed[keys[i]] !== true) {
        return false;
      }
    }
    return true;
  }

  function keySet(names) {
    var set = {};
    for (var i = 0; i < names.length; i++) {
      set[names[i]] = true;
    }
    return set;
  }

  // --- canonical decimal strings --------------------------------------------------------

  // Full match only: no leading zero (except "0" where the domain allows it), no sign, no
  // whitespace, no exponent/fraction, no Unicode digits, no JSON number or boolean.
  // `domain` is "M" | "R" | "S" | "B" | "F" | "BASELINE".
  function isCanonical(value, domain) {
    if (typeof value !== "string") {
      return false;
    }
    var max = domain === "BASELINE" ? BASELINE_MAX : DOMAINS[domain] && DOMAINS[domain].max;
    var maxDigits = domain === "BASELINE" ? BASELINE_MAX_DIGITS : DOMAINS[domain] && DOMAINS[domain].maxDigits;
    var zeroAllowed = domain === "BASELINE" ? true : DOMAINS[domain] && DOMAINS[domain].zeroAllowed;
    if (!max || value.length === 0 || value.length > maxDigits) {
      return false;
    }
    if (value === "0") {
      return zeroAllowed === true;
    }
    if (!/^[1-9][0-9]*$/.test(value)) {
      return false;
    }
    // Same width: ASCII lexical order is numeric order for equal-length canonical digits.
    return value.length < max.length || (value.length === max.length && value <= max);
  }

  function isWriteValue(value, domain) {
    return isCanonical(value, domain) && !(value === "0" && domain !== "B" && domain !== "BASELINE");
  }

  // Contract 9.2: compare canonical decimals first by decimal length, then by ASCII
  // lexical order. Returns -1, 0 or 1; non-canonical values compare as null.
  function compare(left, right) {
    if (!isNonNegativeDecimal(left) || !isNonNegativeDecimal(right)) {
      return null;
    }
    if (left === right) {
      return 0;
    }
    if (left.length !== right.length) {
      return left.length < right.length ? -1 : 1;
    }
    return left < right ? -1 : 1;
  }

  function isNonNegativeDecimal(value) {
    return typeof value === "string" && (value === "0" || /^[1-9][0-9]*$/.test(value));
  }

  // Exact successor/predecessor with a temporary BigInt only (Contract 6.6, 9.3, 10.5).
  // The result is immediately converted back to a canonical decimal string and checked
  // against the domain (or the baseline ceiling for "BASELINE").
  function successor(value, domain) {
    var name = domain || "M";
    if (!isCanonical(value, name)) {
      return null;
    }
    var next = (BigInt(value) + BigInt(1)).toString();
    return isCanonical(next, name) ? next : null;
  }

  // Exact predecessor as a nonnegative canonical decimal ("0" when value is "0").
  function predecessor(value) {
    if (!isNonNegativeDecimal(value)) {
      return null;
    }
    if (value === "0") {
      return "0";
    }
    var previous = (BigInt(value) - BigInt(1)).toString();
    return isNonNegativeDecimal(previous) ? previous : null;
  }

  // Is exact message id `id` strictly below the exclusive cursor `cursor`?
  function below(id, cursor) {
    if (!isCanonical(id, "M") || !isCanonical(cursor, "M")) {
      return false;
    }
    return compare(id, cursor) < 0;
  }

  // Within the same page: ascending distinct exact M ids (Contract 9.3 rule 1).
  function ascendingDistinct(ids) {
    for (var i = 0; i < ids.length; i++) {
      if (!isCanonical(ids[i], "M")) {
        return false;
      }
      if (i > 0 && compare(ids[i - 1], ids[i]) >= 0) {
        return false;
      }
    }
    return true;
  }

  // --- the continuity marker (Contract 12.4.1) ------------------------------------------

  // The marker is c1.<key_id>.<43-character canonical base64url MAC>. Canonical means the
  // unused trailing bits of the 43rd character are zero (its index is a multiple of 4).
  function isMarker(value) {
    if (typeof value !== "string") {
      return false;
    }
    var match = MARKER_RE.exec(value);
    if (match === null) {
      return false;
    }
    var last = match[2].charAt(42);
    var index = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_".indexOf(last);
    return index >= 0 && index % 4 === 0;
  }

  // --- keys -----------------------------------------------------------------------------

  function isKey(value) {
    return typeof value === "string" && KEY_RE.test(value) && value.indexOf(KEY_TELEGRAM_PREFIX) !== 0;
  }

  function isUuid(value) {
    return typeof value === "string" && UUID_RE.test(value);
  }

  function isTimeText(value) {
    return typeof value === "string" && TIMESTAMP_RE.test(value);
  }

  // --- negotiation and transport helpers (Contract 4, 7) ---------------------------------

  // The headers a covered request carries in the selected exact form. Legacy carries
  // nothing. For `string-v1-continuity` exactly one marker header is added.
  function requestHeaders(token, context) {
    var headers = {};
    if (token !== EXACT_TOKEN && token !== CONTINUITY_TOKEN) {
      return headers;
    }
    headers[FORMAT_HEADER] = token;
    if (context && typeof context.expectedUser === "string") {
      headers[EXPECTED_USER_HEADER] = context.expectedUser;
    }
    if (token === CONTINUITY_TOKEN) {
      headers[CONTINUITY_HEADER] = context && typeof context.marker === "string" ? context.marker : "";
    }
    return headers;
  }

  // The JSON write root guard of Contract 7.1. Returns a new object with the guard member
  // added as its sole first member; the caller's object is not mutated. Guards are never
  // persisted, forwarded or echoed.
  function withJsonGuard(body, token) {
    if (token !== EXACT_TOKEN && token !== CONTINUITY_TOKEN) {
      return body;
    }
    var guarded = {};
    guarded[GUARD_MEMBER] = token;
    if (isObject(body)) {
      var keys = Object.keys(body);
      for (var i = 0; i < keys.length; i++) {
        if (keys[i] !== GUARD_MEMBER) {
          guarded[keys[i]] = body[keys[i]];
        }
      }
    }
    return guarded;
  }

  // The bodyless-DELETE outer-resource guard of Contract 7.2. Only the literal selected
  // prefix is added; the Shopping item UUID is unchanged (item !== outer).
  function deletePath(path, token) {
    if (token !== EXACT_TOKEN && token !== CONTINUITY_TOKEN) {
      return path;
    }
    var prefix = token === CONTINUITY_TOKEN ? CONTINUITY_DELETE_PREFIX : EXACT_DELETE_PREFIX;
    return path.replace(/\/(conversations|favorites|shopping-lists)\/([^/?]+)/, function (whole, kind, id) {
      return "/" + kind + "/" + prefix + id;
    });
  }

  // Shopping item DELETE: only the outer list UUID is guarded.
  function shoppingItemDeletePath(path, token) {
    if (token !== EXACT_TOKEN && token !== CONTINUITY_TOKEN) {
      return path;
    }
    var prefix = token === CONTINUITY_TOKEN ? CONTINUITY_DELETE_PREFIX : EXACT_DELETE_PREFIX;
    return path.replace(
      /^(.*\/shopping-lists\/)([^/?]+)(\/items\/[^/?]+)$/,
      function (whole, head, listId, tail) {
        return head + prefix + listId + tail;
      }
    );
  }

  // Does the response confirm the selected form? Applied header exactly the token.
  function appliedMatches(headers, token) {
    if (!headers || typeof headers.get !== "function") {
      return false;
    }
    return headers.get(APPLIED_HEADER) === token;
  }

  // Contract 4.5, 5.2-5.3: the two continuity-protocol refusal codes. They are handled by
  // the continuity UI paths (fresh /auth/me, generic unavailable), never rendered as new
  // words and never treated as success or proof of refusal.
  var SESSION_CONTINUITY_MISMATCH = "session_continuity_mismatch";
  var CONTINUITY_UNAVAILABLE = "continuity_unavailable";

  // --- field-aware exact decoders -------------------------------------------------------

  function decodeConversation(item) {
    if (
      !exactKeys(item, keySet([
        "id", "title", "title_origin", "can_reset_title", "created_at", "updated_at", "last_message_at",
      ]))
    ) {
      return null;
    }
    if (!isUuid(item.id)) {
      return null;
    }
    if (item.title !== null && typeof item.title !== "string") {
      return null;
    }
    if (typeof item.title_origin !== "string" || TITLE_ORIGINS[item.title_origin] !== true) {
      return null;
    }
    if (typeof item.can_reset_title !== "boolean") {
      return null;
    }
    if (!isTimeText(item.created_at) || !isTimeText(item.updated_at)) {
      return null;
    }
    if (item.last_message_at !== null && !isTimeText(item.last_message_at)) {
      return null;
    }
    return {
      id: item.id.toLowerCase(),
      title: item.title,
      titleOrigin: item.title_origin,
      canReset: item.can_reset_title,
      createdAt: item.created_at,
      updatedAt: item.updated_at,
      lastMessageAt: item.last_message_at,
    };
  }

  function decodeConversationList(body) {
    if (!exactKeys(body, keySet(["conversations", "has_more"]))) {
      return null;
    }
    if (!Array.isArray(body.conversations) || typeof body.has_more !== "boolean") {
      return null;
    }
    var items = [];
    for (var i = 0; i < body.conversations.length; i++) {
      var item = decodeConversation(body.conversations[i]);
      if (item === null) {
        return null;
      }
      items.push(item);
    }
    return { items: items, hasMore: body.has_more };
  }

  // One attachment of a history or turn message: {id, url, content_type, size}; the url
  // is the same-origin /api/attachments/{id} form and its embedded UUID equals id.
  function decodeAttachment(entry) {
    if (!exactKeys(entry, keySet(["id", "url", "content_type", "size"]))) {
      return null;
    }
    if (!isUuid(entry.id) || typeof entry.url !== "string") {
      return null;
    }
    var match = PHOTO_URL_RE.exec(entry.url);
    if (match === null || match[1] !== entry.id.toLowerCase()) {
      return null;
    }
    if (typeof entry.content_type !== "string" || ATTACHMENT_TYPES[entry.content_type] !== true) {
      return null;
    }
    if (!isCount(entry.size)) {
      return null;
    }
    return { id: entry.id.toLowerCase(), url: entry.url, contentType: entry.content_type, size: entry.size };
  }

  function decodeAttachments(value) {
    if (value === undefined) {
      return [];
    }
    if (!Array.isArray(value) || value.length < 1) {
      return null;
    }
    var list = [];
    for (var i = 0; i < value.length; i++) {
      var entry = decodeAttachment(value[i]);
      if (entry === null) {
        return null;
      }
      list.push(entry);
    }
    return list;
  }

  // Recipes under a message: unique JSON integer positions 0-4 with a non-empty title.
  // A malformed or duplicate slot rejects the whole page/turn (never dropped silently).
  function decodeRecipes(value) {
    if (value === undefined) {
      return [];
    }
    if (!Array.isArray(value)) {
      return null;
    }
    var seen = {};
    var items = [];
    for (var i = 0; i < value.length; i++) {
      var entry = value[i];
      if (!exactKeys(entry, keySet(["position", "title"]))) {
        return null;
      }
      if (!isInteger(entry.position) || entry.position < 0 || entry.position >= RECIPE_LIMIT) {
        return null;
      }
      if (seen[entry.position] === true) {
        return null;
      }
      if (typeof entry.title !== "string" || entry.title === "") {
        return null;
      }
      seen[entry.position] = true;
      items.push({ position: entry.position, title: entry.title });
    }
    return items;
  }

  function decodeMessage(item, roleExpected) {
    if (
      !exactKeys(item, keySet([
        "id", "role", "text", "created_at", "status", "idempotency_key", "error_code", "attachments", "recipes",
      ]))
    ) {
      return null;
    }
    if (!isCanonical(item.id, "M")) {
      return null;
    }
    if (item.role !== "user" && item.role !== "assistant") {
      return null;
    }
    if (roleExpected !== undefined && item.role !== roleExpected) {
      return null;
    }
    if (typeof item.text !== "string") {
      return null;
    }
    if (!isTimeText(item.created_at)) {
      return null;
    }
    if (typeof item.status !== "string" || MESSAGE_STATUSES[item.status] !== true) {
      return null;
    }
    var key = null;
    if (item.idempotency_key !== undefined) {
      if (!isKey(item.idempotency_key)) {
        return null;
      }
      key = item.idempotency_key;
    }
    var errorCode = null;
    if (item.error_code !== undefined) {
      if (typeof item.error_code !== "string" || !CODE_RE.test(item.error_code)) {
        return null;
      }
      errorCode = item.error_code;
    }
    var attachments = decodeAttachments(item.attachments);
    if (attachments === null) {
      return null;
    }
    if (item.role === "user" && item.recipes !== undefined) {
      return null; // recipes belong to the assistant answer only
    }
    var recipes = decodeRecipes(item.recipes);
    if (recipes === null) {
      return null;
    }
    return {
      id: item.id,
      role: item.role,
      text: item.text,
      createdAtText: item.created_at,
      status: item.status,
      key: key,
      errorCode: errorCode,
      attachments: attachments,
      recipes: recipes,
    };
  }

  // Exact history page (Contract 3.4, 9.3, 9.3.1). `expectedBefore` is the exclusive
  // cursor sent with the request (null on the newest page). Any violation rejects the
  // whole page before anything is merged, keyed or rendered.
  function decodeHistoryPage(body, conversationId, expectedBefore) {
    if (!exactKeys(body, keySet(["conversation_id", "messages", "has_more", "next_before"]))) {
      return null;
    }
    if (typeof body.conversation_id !== "string" || body.conversation_id.toLowerCase() !== String(conversationId).toLowerCase()) {
      return null;
    }
    if (!Array.isArray(body.messages) || typeof body.has_more !== "boolean") {
      return null;
    }
    if (!hasOwn(body, "next_before")) {
      return null;
    }
    if (body.has_more) {
      if (!isCanonical(body.next_before, "M")) {
        return null;
      }
    } else if (body.next_before !== null) {
      return null;
    }
    var messages = [];
    var ids = [];
    for (var i = 0; i < body.messages.length; i++) {
      var message = decodeMessage(body.messages[i]);
      if (message === null) {
        return null;
      }
      messages.push(message);
      ids.push(message.id);
    }
    if (!ascendingDistinct(ids)) {
      return null;
    }
    if (expectedBefore !== undefined && expectedBefore !== null) {
      if (!isCanonical(expectedBefore, "M")) {
        return null;
      }
      for (var j = 0; j < ids.length; j++) {
        if (!below(ids[j], expectedBefore)) {
          return null;
        }
      }
    }
    if (body.has_more) {
      if (messages.length === 0 || body.next_before !== messages[0].id) {
        return null;
      }
    }
    return {
      messages: messages,
      hasMore: body.has_more,
      nextBefore: body.next_before,
    };
  }

  // Exact turn response (Contract 3.6, 9.3.1): 201 new or 200 replay, consistent body
  // `replayed`, `Idempotent-Replayed: true` on the 200 pairing, ordered ids, roles and
  // no substituted assistant attachment.
  function decodeTurnResponse(status, body, headers, conversationId) {
    if (status !== 200 && status !== 201) {
      return null;
    }
    if (!exactKeys(body, keySet(["conversation_id", "user_message", "assistant_message", "truncated", "replayed"]))) {
      return null;
    }
    if (typeof body.conversation_id !== "string" || body.conversation_id.toLowerCase() !== String(conversationId).toLowerCase()) {
      return null;
    }
    if (typeof body.truncated !== "boolean" || typeof body.replayed !== "boolean") {
      return null;
    }
    var replayedHeader = headers && typeof headers.get === "function" ? headers.get("Idempotent-Replayed") : null;
    if (status === 201) {
      if (body.replayed !== false || replayedHeader !== null) {
        return null;
      }
    } else if (body.replayed !== true || replayedHeader !== "true") {
      return null;
    }
    var user = decodeMessage(body.user_message, "user");
    var assistant = decodeMessage(body.assistant_message, "assistant");
    if (user === null || assistant === null) {
      return null;
    }
    if (hasOwn(body.assistant_message, "attachments")) {
      return null; // the POST DTO attaches photos only to user_message
    }
    if (compare(user.id, assistant.id) >= 0) {
      return null;
    }
    return {
      user: user,
      assistant: assistant,
      truncated: body.truncated,
      replayed: body.replayed,
    };
  }

  // Exact-only turn-status (Contract 3.7, 10.3-10.4). `completed` always carries a non-null
  // assistant M; `error_code` is omitted unless failed/cancelled; no answer/key/expiry echo.
  function decodeTurnStatus(body) {
    if (
      !exactKeys(body, keySet([
        "conversation_id", "status", "user_message", "assistant_message_id", "error_code",
      ]))
    ) {
      return null;
    }
    if (!isUuid(body.conversation_id)) {
      return null;
    }
    if (typeof body.status !== "string" || TURN_STATUSES[body.status] !== true) {
      return null;
    }
    if (!exactKeys(body.user_message, keySet(["id", "text"]))) {
      return null;
    }
    if (!isCanonical(body.user_message.id, "M") || typeof body.user_message.text !== "string") {
      return null;
    }
    if (!hasOwn(body, "assistant_message_id")) {
      return null;
    }
    if (body.status === "completed") {
      if (!isCanonical(body.assistant_message_id, "M")) {
        return null;
      }
      if (body.error_code !== undefined) {
        return null;
      }
    } else if (body.assistant_message_id !== null) {
      return null;
    }
    if (body.error_code !== undefined) {
      if (TURN_STATUS_PUBLIC_ERROR[body.status] !== true) {
        return null;
      }
      if (typeof body.error_code !== "string" || !CODE_RE.test(body.error_code)) {
        return null;
      }
    }
    return {
      conversationId: body.conversation_id.toLowerCase(),
      status: body.status,
      userMessage: { id: body.user_message.id, text: body.user_message.text },
      assistantMessageId: body.assistant_message_id,
      errorCode: body.error_code === undefined ? null : body.error_code,
    };
  }

  // Exact Recipe Read (Contract 3.5). The canonical recipe is six fields; measure members
  // are present only with `measures=1`. The measure block is passed through to the existing
  // measures normalizer with recipe_identity.message_id adapted to an R string.
  function decodeRecipeRead(body, conversationId, messageId, position, measuresOptIn) {
    if (
      !exactKeys(body, keySet([
        "message_id", "position", "title", "servings", "ingredients", "steps", "measures", "measures_status",
      ]))
    ) {
      return null;
    }
    if (!isCanonical(body.message_id, "R") || body.message_id !== messageId) {
      return null;
    }
    if (!isInteger(body.position) || body.position !== position) {
      return null;
    }
    if (typeof body.title !== "string" || body.title === "") {
      return null;
    }
    if (body.servings !== null && body.servings !== undefined && typeof body.servings !== "string") {
      return null;
    }
    if (!Array.isArray(body.ingredients) || body.ingredients.length < 1) {
      return null;
    }
    var ingredients = [];
    for (var i = 0; i < body.ingredients.length; i++) {
      var ingredient = body.ingredients[i];
      if (!exactKeys(ingredient, keySet(["name", "amount"]))) {
        return null;
      }
      if (typeof ingredient.name !== "string" || ingredient.name === "") {
        return null;
      }
      if (typeof ingredient.amount !== "string" || ingredient.amount === "") {
        return null;
      }
      ingredients.push({ name: ingredient.name, amount: ingredient.amount });
    }
    if (!Array.isArray(body.steps)) {
      return null;
    }
    for (var s = 0; s < body.steps.length; s++) {
      if (typeof body.steps[s] !== "string") {
        return null;
      }
    }
    if (measuresOptIn !== true) {
      if (hasOwn(body, "measures") || hasOwn(body, "measures_status")) {
        return null;
      }
      return {
        messageId: body.message_id,
        position: body.position,
        title: body.title,
        servings: typeof body.servings === "string" ? body.servings : "",
        ingredients: ingredients,
        steps: body.steps.slice(),
        measures: undefined,
        measuresStatus: undefined,
      };
    }
    if (!hasOwn(body, "measures") || !hasOwn(body, "measures_status")) {
      return null;
    }
    var status = body.measures_status;
    if (status !== "available" && status !== "composition_failed" && status !== "reader_disabled") {
      return null;
    }
    if (status === "available") {
      if (!isObject(body.measures)) {
        return null;
      }
      var identity = body.measures.recipe_identity;
      if (identity !== undefined) {
        if (!isObject(identity) || !isCanonical(identity.message_id, "R")) {
          return null;
        }
      }
    } else if (body.measures !== null) {
      return null;
    }
    return {
      messageId: body.message_id,
      position: body.position,
      title: body.title,
      servings: typeof body.servings === "string" ? body.servings : "",
      ingredients: ingredients,
      steps: body.steps.slice(),
      measures: body.measures,
      measuresStatus: status,
    };
  }

  // Exact Favorite summary/detail (Contract 3.8). `message_id` is an M canonical string
  // (the stored source, never the write-time F); `recipe_index` is numeric -1 or P 0-4;
  // `version` is a numeric returned version 1..2147483647; `created` appears on create.
  function decodeFavorite(item) {
    if (
      !exactKeys(item, keySet([
        "id", "title", "message_id", "created_at", "kind", "recipe_index", "version",
      ])) && !exactKeys(item, keySet([
        "id", "title", "message_id", "created_at", "kind", "recipe_index", "version", "created",
      ]))
    ) {
      return null;
    }
    if (!isUuid(item.id) || typeof item.title !== "string" || item.title === "") {
      return null;
    }
    if (!isCanonical(item.message_id, "M")) {
      return null;
    }
    if (!isTimeText(item.created_at)) {
      return null;
    }
    if (typeof item.kind !== "string" || FAVORITE_KINDS[item.kind] !== true) {
      return null;
    }
    if (typeof item.recipe_index !== "number" || !isInteger(item.recipe_index)) {
      return null;
    }
    if (item.kind === "text") {
      if (item.recipe_index !== -1) {
        return null;
      }
    } else if (item.recipe_index < 0 || item.recipe_index >= RECIPE_LIMIT) {
      return null;
    }
    if (!isInteger(item.version) || item.version < 1 || item.version > 2147483647) {
      return null;
    }
    if (item.created !== undefined && typeof item.created !== "boolean") {
      return null;
    }
    var result = {
      id: item.id.toLowerCase(),
      title: item.title,
      messageId: item.message_id,
      createdAtText: item.created_at,
      kind: item.kind,
      recipeIndex: item.recipe_index,
      version: item.version,
    };
    if (item.created !== undefined) {
      result.created = item.created;
    }
    return result;
  }

  function decodeFavoriteList(body) {
    if (!exactKeys(body, keySet(["favorites"])) || !Array.isArray(body.favorites)) {
      return null;
    }
    var items = [];
    for (var i = 0; i < body.favorites.length; i++) {
      var item = decodeFavorite(body.favorites[i]);
      if (item === null) {
        return null;
      }
      items.push(item);
    }
    return items;
  }

  // Exact Favorite detail: summary fields plus text, updated_at, notes, servings,
  // ingredients, steps and measures. `id` must equal the requested UUID.
  function decodeFavoriteDetail(body, id) {
    var base = null;
    var summaryKeys = keySet(["id", "title", "message_id", "created_at", "kind", "recipe_index", "version"]);
    if (isObject(body)) {
      base = {};
      var name;
      for (name in summaryKeys) {
        if (hasOwn(summaryKeys, name) && hasOwn(body, name)) {
          base[name] = body[name];
        }
      }
    }
    var summary = decodeFavorite(base);
    if (summary === null || summary.id !== String(id).toLowerCase()) {
      return null;
    }
    if (
      !exactKeys(body, keySet([
        "id", "title", "message_id", "created_at", "kind", "recipe_index", "version",
        "text", "updated_at", "notes", "servings", "ingredients", "steps", "measures",
      ]))
    ) {
      return null;
    }
    if (typeof body.text !== "string" || body.text === "") {
      return null;
    }
    if (!isTimeText(body.updated_at)) {
      return null;
    }
    if (body.notes !== null && typeof body.notes !== "string") {
      return null;
    }
    if (body.kind === "structured") {
      if (body.servings !== null && typeof body.servings !== "string") {
        return null;
      }
      if (!Array.isArray(body.ingredients)) {
        return null;
      }
      for (var i = 0; i < body.ingredients.length; i++) {
        var entry = body.ingredients[i];
        if (!exactKeys(entry, keySet(["name", "amount"]))) {
          return null;
        }
        if (typeof entry.name !== "string" || typeof entry.amount !== "string") {
          return null;
        }
      }
      if (!Array.isArray(body.steps)) {
        return null;
      }
      for (var s = 0; s < body.steps.length; s++) {
        if (typeof body.steps[s] !== "string") {
          return null;
        }
      }
    } else {
      if (body.servings !== null || body.ingredients !== null || body.steps !== null) {
        return null;
      }
    }
    if (body.measures !== null && body.measures !== undefined && !isObject(body.measures)) {
      return null;
    }
    return {
      summary: summary,
      text: body.text,
      updatedAtText: body.updated_at,
      notes: body.notes === null ? "" : body.notes,
      servings: body.servings,
      ingredients: body.ingredients,
      steps: body.steps,
      measures: body.measures === undefined ? null : body.measures,
      rawVersion: body.version,
    };
  }

  // Exact Shopping source identity (Contract 3.9): exactly one closed variant, no mixed
  // source fields. `message_id` is an F string; `version` is numeric V.
  function decodeShoppingSource(source) {
    if (!isObject(source) || typeof source.kind !== "string") {
      return null;
    }
    if (source.kind === "message") {
      if (!exactKeys(source, keySet(["kind", "message_id", "recipe_index"]))) {
        return null;
      }
      if (!isCanonical(source.message_id, "F")) {
        return null;
      }
      if (!isInteger(source.recipe_index) || source.recipe_index < 0 || source.recipe_index >= RECIPE_LIMIT) {
        return null;
      }
      return {
        kind: "message",
        conversationId: null,
        messageId: source.message_id,
        recipeIndex: source.recipe_index,
      };
    }
    if (source.kind === "favorite") {
      if (!exactKeys(source, keySet(["kind", "favorite_id", "version"]))) {
        return null;
      }
      if (!isUuid(source.favorite_id)) {
        return null;
      }
      if (!isInteger(source.version) || source.version < 1 || source.version > 2147483647) {
        return null;
      }
      return {
        kind: "favorite",
        favoriteId: source.favorite_id.toLowerCase(),
        version: source.version,
      };
    }
    return null;
  }

  function decodeShoppingItem(item) {
    if (
      !exactKeys(item, keySet([
        "id", "position", "name", "amount", "state", "created_at", "updated_at",
      ]))
    ) {
      return null;
    }
    if (!isUuid(item.id)) {
      return null;
    }
    if (!isInteger(item.position) || item.position < 0 || item.position > MAX_ITEM_POSITION) {
      return null;
    }
    if (typeof item.name !== "string" || item.name === "") {
      return null;
    }
    if (item.amount !== null && (typeof item.amount !== "string" || item.amount === "")) {
      return null;
    }
    if (typeof item.state !== "string" || SHOPPING_STATES[item.state] !== true) {
      return null;
    }
    if (!isTimeText(item.created_at) || !isTimeText(item.updated_at)) {
      return null;
    }
    return {
      id: item.id.toLowerCase(),
      position: item.position,
      name: item.name,
      amount: item.amount,
      state: item.state,
      createdAtText: item.created_at,
      updatedAtText: item.updated_at,
    };
  }

  // Exact Shopping detail (Contract 3.9): no counts; source always present and exact.
  // `created` may appear only on a create/replay envelope.
  function decodeShoppingDetail(body, allowCreated) {
    var allowed = [
      "id", "title", "status", "source", "created_at", "updated_at", "items",
    ];
    if (allowCreated) {
      allowed.push("created");
    }
    if (!exactKeys(body, keySet(allowed))) {
      return null;
    }
    if (allowCreated && (!hasOwn(body, "created") || typeof body.created !== "boolean")) {
      return null;
    }
    if (!isUuid(body.id) || typeof body.title !== "string" || body.title === "") {
      return null;
    }
    if (body.status !== "active" && body.status !== "completed") {
      return null;
    }
    if (!hasOwn(body, "source")) {
      return null;
    }
    var source = decodeShoppingSource(body.source);
    if (source === null) {
      return null;
    }
    if (!isTimeText(body.created_at) || !isTimeText(body.updated_at)) {
      return null;
    }
    if (!Array.isArray(body.items)) {
      return null;
    }
    var items = [];
    var seen = {};
    for (var i = 0; i < body.items.length; i++) {
      var item = decodeShoppingItem(body.items[i]);
      if (item === null || seen[item.position] === true) {
        return null;
      }
      seen[item.position] = true;
      items.push(item);
    }
    if (body.created !== undefined && typeof body.created !== "boolean") {
      return null;
    }
    return {
      id: body.id.toLowerCase(),
      title: body.title,
      status: body.status,
      source: source,
      createdAtText: body.created_at,
      updatedAtText: body.updated_at,
      items: items,
      created: body.created === true,
    };
  }

  function decodeShoppingSummary(item) {
    if (
      !exactKeys(item, keySet([
        "id", "title", "status", "created_at", "updated_at", "counts",
      ]))
    ) {
      return null;
    }
    if (!isUuid(item.id) || typeof item.title !== "string" || item.title === "") {
      return null;
    }
    if (item.status !== "active" && item.status !== "completed") {
      return null;
    }
    if (!isTimeText(item.created_at) || !isTimeText(item.updated_at)) {
      return null;
    }
    if (!exactKeys(item.counts, keySet(["total", "unchecked", "at_home", "purchased"]))) {
      return null;
    }
    var counts = item.counts;
    if (!isCount(counts.total) || !isCount(counts.unchecked) || !isCount(counts.at_home) || !isCount(counts.purchased)) {
      return null;
    }
    if (counts.unchecked + counts.at_home + counts.purchased !== counts.total) {
      return null;
    }
    return {
      id: item.id.toLowerCase(),
      title: item.title,
      status: item.status,
      createdAtText: item.created_at,
      updatedAtText: item.updated_at,
      counts: {
        total: counts.total,
        unchecked: counts.unchecked,
        at_home: counts.at_home,
        purchased: counts.purchased,
      },
    };
  }

  function decodeShoppingList(body) {
    if (!exactKeys(body, keySet(["lists"])) || !Array.isArray(body.lists)) {
      return null;
    }
    var lists = [];
    for (var i = 0; i < body.lists.length; i++) {
      var summary = decodeShoppingSummary(body.lists[i]);
      if (summary === null) {
        return null;
      }
      lists.push(summary);
    }
    return lists;
  }

  // Exact profile (Contract 3.12 route 22/23): unchanged shape, validated against the
  // same closed tables the legacy normalizer uses.
  function decodeProfile(body) {
    if (!exactKeys(body, keySet(["display_name", "text_size", "measures", "login_methods"]))) {
      return null;
    }
    if (body.display_name !== null && typeof body.display_name !== "string") {
      return null;
    }
    if (typeof body.text_size !== "string" || TEXT_SIZES[body.text_size] !== true) {
      return null;
    }
    if (!exactKeys(body.measures, keySet(MEASURE_NAMES))) {
      return null;
    }
    for (var i = 0; i < MEASURE_NAMES.length; i++) {
      var name = MEASURE_NAMES[i];
      var setting = body.measures[name];
      var limit = MEASURE_LIMITS[name];
      if (!exactKeys(setting, keySet(["override", "effective", "default", "min", "max"]))) {
        return null;
      }
      if (setting.override !== null && !isInteger(setting.override)) {
        return null;
      }
      if (!isInteger(setting.effective) || !isInteger(setting.default) || !isInteger(setting.min) || !isInteger(setting.max)) {
        return null;
      }
      if (setting.default !== limit.def || setting.min !== limit.min || setting.max !== limit.max) {
        return null;
      }
      if (setting.override !== null && (setting.override < limit.min || setting.override > limit.max)) {
        return null;
      }
      var effective = setting.override === null ? setting.default : setting.override;
      if (setting.effective !== effective) {
        return null;
      }
    }
    if (!Array.isArray(body.login_methods)) {
      return null;
    }
    for (var m = 0; m < body.login_methods.length; m++) {
      var method = body.login_methods[m];
      if (!exactKeys(method, keySet(["provider", "address", "status"]))) {
        return null;
      }
      if (!LOGIN_PROVIDERS[method.provider] || !LOGIN_STATUSES[method.status]) {
        return null;
      }
      if (method.address !== null && typeof method.address !== "string") {
        return null;
      }
    }
    return body;
  }

  // Exact error body identity fields (Contract 5.2-5.3): `user_message_id` is M and
  // `reset_boundary` is B; a malformed identity field rejects the error body. Ordinary
  // fields (`detail`, `message`, `retryable`, `correlation_id`, `retry_after_seconds`)
  // keep their existing shapes. The continuity codes never carry retry fields,
  // `user_message_id` or `reset_boundary`.
  function decodeErrorIdentity(body) {
    if (!isObject(body)) {
      return null;
    }
    var result = { userMessageId: null, resetBoundary: null };
    if (hasOwn(body, "user_message_id")) {
      if (!isCanonical(body.user_message_id, "M")) {
        return null;
      }
      result.userMessageId = body.user_message_id;
    }
    if (hasOwn(body, "reset_boundary")) {
      if (!isCanonical(body.reset_boundary, "B")) {
        return null;
      }
      result.resetBoundary = body.reset_boundary;
    }
    if (body.detail === SESSION_CONTINUITY_MISMATCH || body.detail === CONTINUITY_UNAVAILABLE) {
      if (hasOwn(body, "retry_after_seconds") || hasOwn(body, "user_message_id") || hasOwn(body, "reset_boundary")) {
        return null;
      }
      if (body.detail === CONTINUITY_UNAVAILABLE ? body.retryable !== true : body.retryable !== false) {
        return null;
      }
    }
    return result;
  }

  // --- session-continuity verification gate (Contract 8.2, 12.5) ------------------------

  // The memory-only gate of Contract 8.2. It holds no storage; callers perform the
  // cleanup scope the gate authorizes (Contract 8.2(6): warm prior-generation namespace,
  // explicit logout/account-switch rules, or cold-F5 foreign known namespaces + the known
  // v1 key). The gate never invents a generation, never infers from user_id/expiry, and a
  // superseded verification response decides nothing.
  //
  // Outcomes of `settle(seq, outcome)`:
  //   { type: "superseded" }                       the response was not the greatest begun
  //   { type: "ok", ...: }                         accepted valid 200 with a marker
  //       .change = "cold" | "same" | "replaced"   what the accepted marker means
  //       .cleanup = null | { scope: "prior" } | { scope: "cold", foreign: true, knownV1: true }
  //       .release = [held private results now eligible (same generation only)]
  //   { type: "auth" }                             definite 401; cleanup prior generation
  //       .cleanup = null | { scope: "prior" }
  //   { type: "temporary" }                        network/timeout/5xx/malformed greatest:
  //                                                gate closed, withhold, no cleanup
  //   { type: "unavailable" }                      valid 200 with missing/malformed marker:
  //                                                gate closed, continuity disabled, no cleanup
  //   { type: "stale_guard", kind: "mismatch"|"unavailable" }
  //                                                409/503: close gate, withhold, no cleanup
  function createGate() {
    var verificationSeq = 0;
    var confirmedSeq = 0;
    var generation = null;
    var priorGeneration = null; // last in-memory confirmed generation (warm change detection)
    var gateOpen = false;
    var available = true; // false after a markerless/malformed 200 (continuity form disabled)
    var held = []; // private results withheld pending a verification begun after arrival
    var lastLateSeq = 0;

    function state() {
      return {
        verificationSeq: verificationSeq,
        confirmedSeq: confirmedSeq,
        generation: generation,
        gateOpen: gateOpen,
        available: available,
      };
    }

    function open() {
      return gateOpen && available && generation !== null && confirmedSeq === verificationSeq;
    }

    function beginVerification() {
      verificationSeq++;
      gateOpen = false;
      lastLateSeq = verificationSeq;
      return verificationSeq;
    }

    // Record that a private result arrived now. Every private result is released only by
    // the latest accepted verification begun AFTER its arrival (Contract 8.2(4)): the
    // arrival remembers the greatest verification sequence begun at that moment, and a
    // verification accepts release only when its seq is strictly greater.
    function noteArrival() {
      return { arrivalSeq: verificationSeq };
    }

    function hold(result) {
      held.push(result);
      return result;
    }

    function heldCount() {
      return held.length;
    }

    function takeHeld() {
      var items = held;
      held = [];
      return items;
    }

    function discardHeld() {
      var items = held;
      held = [];
      for (var i = 0; i < items.length; i++) {
        if (items[i] && items[i].onRelease) {
          // Resolves the withheld caller as stale: the response is never applied.
          items[i].onRelease();
        }
      }
    }

    function releaseFor(seq) {
      // Batch release: every eligible private result that arrived before the accepted
      // verification `seq` began. The result's arrivalSeq is the greatest verificationSeq
      // begun when it arrived, so `seq > arrivalSeq` means `seq` began after arrival.
      var released = [];
      var kept = [];
      for (var i = 0; i < held.length; i++) {
        var item = held[i];
        if (item && item.generation === generation && seq > item.arrivalSeq) {
          released.push(item);
        } else if (item && item.generation !== generation) {
          // Old-generation results are stale: discarded, never applied or resent.
          if (item.onRelease) {
            item.onRelease();
          }
        } else {
          kept.push(item);
        }
      }
      held = kept;
      return released;
    }

    function settle(seq, outcome) {
      if (seq !== verificationSeq) {
        // A superseded verification response decides nothing: it never confirms/changes
        // generation, advances confirmedSeq, opens the gate, authorizes cleanup, releases
        // held responses or sets a gate.
        return { type: "superseded" };
      }
      if (!outcome || typeof outcome !== "object") {
        gateOpen = false;
        return { type: "temporary" };
      }
      if (outcome.type === "auth") {
        gateOpen = false;
        available = true;
        var priorOnAuth = generation;
        generation = null;
        confirmedSeq = 0;
        discardHeld();
        return {
          type: "auth",
          cleanup: priorOnAuth !== null ? { scope: "prior", generation: priorOnAuth } : null,
        };
      }
      if (outcome.type === "temporary") {
        gateOpen = false;
        return { type: "temporary" };
      }
      if (outcome.type === "unavailable") {
        // A valid 200 with missing or malformed marker (markerless older backend): gate
        // closed, continuity form disabled, no destructive cleanup, no fabrication.
        gateOpen = false;
        available = false;
        return { type: "unavailable" };
      }
      if (outcome.type !== "ok" || !isMarker(outcome.marker)) {
        gateOpen = false;
        return { type: "temporary" };
      }
      // The greatest begun verification completed with a valid marker.
      if (generation === null) {
        var cold = priorGeneration === null;
        var previous = priorGeneration;
        generation = outcome.marker;
        priorGeneration = outcome.marker;
        confirmedSeq = seq;
        available = true;
        gateOpen = true;
        if (cold) {
          return {
            type: "ok",
            change: "cold",
            generation: generation,
            seq: seq,
            cleanup: { scope: "cold", foreign: true, knownV1: true },
            restore: true,
            release: [],
          };
        }
        // Returning after a known generation was dropped: a different marker is a warm
        // replacement of that generation; the same marker is its restoration.
        if (previous !== generation) {
          discardHeld(); // prior in-flight results invalidated
          return {
            type: "ok",
            change: "replaced",
            generation: generation,
            seq: seq,
            cleanup: { scope: "prior", generation: previous },
            restore: false,
            release: [],
          };
        }
        gateOpen = true;
        available = true;
        releaseFor(seq).forEach(function (item) {
          if (item.onRelease) {
            item.onRelease();
          }
        });
        return { type: "ok", change: "same", generation: generation, seq: seq, cleanup: null, restore: false, release: [] };
      }
      if (outcome.marker === generation) {
        confirmedSeq = seq;
        gateOpen = true;
        available = true;
        var released = releaseFor(seq);
        for (var i = 0; i < released.length; i++) {
          if (released[i].onRelease) {
            released[i].onRelease();
          }
        }
        return {
          type: "ok",
          change: "same",
          generation: generation,
          seq: seq,
          cleanup: null,
          restore: false,
          released: released,
        };
      }
      // Definite replacement: clean exactly the affected prior confirmed generation.
      var affected = generation;
      generation = outcome.marker;
      priorGeneration = outcome.marker;
      confirmedSeq = seq;
      gateOpen = true;
      available = true;
      discardHeld(); // prior in-flight results invalidated, never restored/attributed
      return {
        type: "ok",
        change: "replaced",
        generation: generation,
        previousGeneration: affected,
        seq: seq,
        cleanup: { scope: "prior", generation: affected },
        restore: false,
        release: [],
      };
    }

    // 409 session_continuity_mismatch / 503 continuity_unavailable on a continuity-form
    // request: generation-stale/unavailable evidence only. Close the gate, withhold, no
    // cleanup; a fresh verification is started by the caller (never from 409 alone).
    function noteGuardRefusal(kind) {
      gateOpen = false;
      return { type: "stale_guard", kind: kind };
    }

    // Explicit logout / account switch: invalidate state; cleanup scope is the confirmed
    // logout/account-switch rule of Contract 8.2(6)(c), performed by the caller.
    function noteLogout() {
      var affected = generation;
      generation = null;
      priorGeneration = priorGeneration; // account switch: no restoration by UUID alone
      confirmedSeq = 0;
      gateOpen = false;
      discardHeld();
      return affected;
    }

    // Warm definitive auth loss outside /auth/me (e.g., a 401 from a read): cleanup the
    // prior confirmed generation (Contract 8.2(6)(b)).
    function noteAuthLost() {
      var affected = generation;
      generation = null;
      confirmedSeq = 0;
      gateOpen = false;
      discardHeld();
      return affected;
    }

    function canDispatch() {
      if (!open()) {
        return { ok: false, verificationSeq: verificationSeq, confirmedSeq: confirmedSeq, generation: generation };
      }
      return { ok: true, capturedSeq: confirmedSeq, generation: generation };
    }

    // Response application check: gate open at the current generation and confirmation,
    // the captured operation identity still belongs to it, and the result was released by
    // a verification begun strictly after its arrival.
    function canApply(captured, arrival) {
      if (!open()) {
        return false;
      }
      if (!captured || captured.generation !== generation || captured.capturedSeq > confirmedSeq) {
        return false;
      }
      if (!arrival || typeof arrival.arrivalSeq !== "number") {
        return false;
      }
      return confirmedSeq > arrival.arrivalSeq;
    }

    return {
      state: state,
      isOpen: open,
      beginVerification: beginVerification,
      settle: settle,
      noteArrival: noteArrival,
      hold: hold,
      heldCount: heldCount,
      takeHeld: takeHeld,
      noteGuardRefusal: noteGuardRefusal,
      noteLogout: noteLogout,
      noteAuthLost: noteAuthLost,
      canDispatch: canDispatch,
      canApply: canApply,
      lastLateSeq: function () {
        return lastLateSeq;
      },
    };
  }

  return {
    ASSET_GENERATION: ASSET_GENERATION,
    FORMAT_HEADER: FORMAT_HEADER,
    APPLIED_HEADER: APPLIED_HEADER,
    EXPECTED_USER_HEADER: EXPECTED_USER_HEADER,
    CONTINUITY_HEADER: CONTINUITY_HEADER,
    EXACT_TOKEN: EXACT_TOKEN,
    CONTINUITY_TOKEN: CONTINUITY_TOKEN,
    GUARD_MEMBER: GUARD_MEMBER,
    EXACT_DELETE_PREFIX: EXACT_DELETE_PREFIX,
    CONTINUITY_DELETE_PREFIX: CONTINUITY_DELETE_PREFIX,
    SESSION_CONTINUITY_MISMATCH: SESSION_CONTINUITY_MISMATCH,
    CONTINUITY_UNAVAILABLE: CONTINUITY_UNAVAILABLE,
    DOMAINS: DOMAINS,
    isCanonical: isCanonical,
    isWriteValue: isWriteValue,
    compare: compare,
    successor: successor,
    predecessor: predecessor,
    below: below,
    ascendingDistinct: ascendingDistinct,
    isMarker: isMarker,
    isKey: isKey,
    isUuid: isUuid,
    requestHeaders: requestHeaders,
    withJsonGuard: withJsonGuard,
    deletePath: deletePath,
    shoppingItemDeletePath: shoppingItemDeletePath,
    appliedMatches: appliedMatches,
    decodeConversation: decodeConversation,
    decodeConversationList: decodeConversationList,
    decodeAttachment: decodeAttachment,
    decodeRecipes: decodeRecipes,
    decodeMessage: decodeMessage,
    decodeHistoryPage: decodeHistoryPage,
    decodeTurnResponse: decodeTurnResponse,
    decodeTurnStatus: decodeTurnStatus,
    decodeRecipeRead: decodeRecipeRead,
    decodeFavorite: decodeFavorite,
    decodeFavoriteList: decodeFavoriteList,
    decodeFavoriteDetail: decodeFavoriteDetail,
    decodeShoppingSource: decodeShoppingSource,
    decodeShoppingItem: decodeShoppingItem,
    decodeShoppingDetail: decodeShoppingDetail,
    decodeShoppingSummary: decodeShoppingSummary,
    decodeShoppingList: decodeShoppingList,
    decodeProfile: decodeProfile,
    decodeErrorIdentity: decodeErrorIdentity,
    createGate: createGate,
  };
});
