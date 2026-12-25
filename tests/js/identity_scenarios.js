"use strict";
/*
 * PP-01-A2-3 WP-2 Client Identity Foundation: exact identity scenarios.
 *
 * Module-level checks of the canonical identity grammar, guards, decoders and continuity
 * gate, and end-to-end checks of the controller's continuity-form transport, exact state,
 * gate/cleanup lifecycle and rejection of unconfirmed older-server responses.
 */
const assert = require("node:assert/strict");
const H = require("./harness.js");
const Identity = require("../../house_helper/web/static/identity.js");
const Storage = require("../../house_helper/web/static/storage.js");

// --- shared PP-01-A2-3 WP-2 test helpers (kept out of the shared harness) ---------------------
// A canonical marker and a different canonical marker (the last base64url character stays a
// multiple of 4, so both are canonical); the applied confirmation of every continuity-form
// response; /auth/me with the marker; the signed-in continuity routes in exact shapes.
const MARKERS = {
  A: "c1.k1.AQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyA",
  B: "c1.k1.BQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyA",
};
const WP2_CONTINUITY_TOKEN = "string-v1-continuity";

function exactJson(status, body, headers = {}) {
  return H.json(status, body, { "X-HH-Identity-Format-Applied": WP2_CONTINUITY_TOKEN, ...headers });
}
function exactEmpty(status = 204) {
  return { kind: "empty", status, headers: { "X-HH-Identity-Format-Applied": WP2_CONTINUITY_TOKEN } };
}
function meWithMarker(marker = MARKERS.A, seconds = 86400, userId = H.USER_A) {
  return H.json(200, {
    user_id: userId,
    session_expires_at: new Date(H.START + seconds * 1000).toISOString().replace("Z", "+00:00"),
    session_continuity: marker,
  });
}
function exactHistoryBody(id, messages, { hasMore = false, nextBefore = null } = {}) {
  return exactJson(200, {
    conversation_id: id,
    messages,
    has_more: hasMore,
    next_before: hasMore ? nextBefore ?? messages[0].id : null,
  });
}
function exactProfileResponse() {
  return exactJson(200, {
    display_name: "Елена",
    text_size: "normal",
    measures: H.profileMeasures(),
    login_methods: [H.loginMethod("telegram")],
  });
}
function continuitySignedIn(env, marker = MARKERS.A, conversations = [], histories = {}) {
  env.net.route("GET", "/auth/me", meWithMarker(marker));
  env.net.route("GET", "/api/conversations", exactJson(200, { conversations, has_more: false }));
  for (const c of conversations) {
    env.net.route(
      "GET",
      new RegExp("/api/conversations/" + c.id + "/messages(\\?|$)"),
      histories[c.id] || exactHistoryBody(c.id, [])
    );
  }
  env.net.route("GET", "/api/favorites", exactJson(200, { favorites: [] }));
  env.net.route("GET", "/api/shopping-lists", exactJson(200, { lists: [] }));
  env.net.route("GET", "/api/profile", exactProfileResponse());
  return env;
}
const wp2Helpers = {
  MARKERS,
  CONTINUITY_TOKEN: WP2_CONTINUITY_TOKEN,
  exactJson,
  exactEmpty,
  meWithMarker,
  exactHistoryBody,
  exactProfileResponse,
  continuitySignedIn,
};
Object.defineProperty(module.exports, "__helpers", { value: wp2Helpers, enumerable: false });
Object.assign(H, wp2Helpers);


const MARKER_A = H.MARKERS.A;
const MARKER_B = H.MARKERS.B;
const TOKEN = H.CONTINUITY_TOKEN;
const FORMAT = "X-HH-Identity-Format";
const APPLIED = "X-HH-Identity-Format-Applied";
const EXPECTED = "X-Expected-User";
const CONT_H = "X-HH-Session-Continuity";

function uuidLike(hexDigit = "1") {
  return hexDigit.repeat(8) + "-" + hexDigit.repeat(4) + "-4" + hexDigit.repeat(3) + "-8" + hexDigit.repeat(3) + "-" + hexDigit.repeat(12);
}
const FAV = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1";
const LIST = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb1";
const ITEM = "cccccccc-cccc-4ccc-8ccc-ccccccccccc1";

function exactMessage(id, role, text, extra = {}) {
  return {
    id,
    role,
    text,
    created_at: H.iso(1),
    status: "completed",
    ...extra,
  };
}
function exactHistory(id, messages, options = {}) {
  return {
    conversation_id: id,
    messages,
    has_more: options.hasMore === true,
    next_before: options.hasMore ? (options.nextBefore ?? messages[0].id) : null,
  };
}
function guardDefined(record) {
  return record && typeof record === "object" && !Array.isArray(record);
}

async function flush() {
  await H.flush();
}

// --- module-level: canonical identities, markers, guards ------------------------------------

exports.u17_identity_domains_and_bigint_order = async () => {
  const valid = [
    ["M", "1"], ["M", "9007199254740993"], ["M", "9223372036854775807"],
    ["F", "4611686018427387904"], ["R", "999999999999999999"], ["S", "9007199254740991"],
    ["B", "0"], ["B", "9007199254740991"],
  ];
  for (const [domain, value] of valid) {
    assert.equal(Identity.isCanonical(value, domain), true, domain + " " + value);
  }
  const invalid = [
    ["M", "0"], ["M", "01"], ["M", "9223372036854775808"], ["M", 123], ["M", "+1"],
    ["M", " 1"], ["M", "1\n"], ["M", "1e0"], ["M", "1.0"], ["M", "١"], ["M", null],
    ["F", "4611686018427387905"], ["R", "1000000000000000000"],
    ["S", "9007199254740992"], ["B", "9007199254740992"], ["B", "-1"], ["X", "1"],
  ];
  for (const [domain, value] of invalid) {
    assert.equal(Identity.isCanonical(value, domain), false, domain + " " + JSON.stringify(value));
  }
  // Ordering is decimal length, then ASCII lexical order: never Number.
  assert.equal(Identity.compare("9007199254740993", "9007199254740992"), 1);
  assert.equal(Identity.compare("1000000000000000000", "999999999999999999"), 1);
  assert.equal(Identity.compare("42", "42"), 0);
  assert.equal(Identity.compare("9", "10"), -1);
  assert.equal(Identity.compare("01", "1"), null);
  // Temporary BigInt successor/predecessor, immediately back as canonical strings.
  assert.equal(Identity.successor("9007199254740993", "M"), "9007199254740994");
  assert.equal(Identity.successor("9223372036854775807", "M"), null);
  assert.equal(Identity.successor("01", "M"), null);
  assert.equal(Identity.predecessor("9007199254740993"), "9007199254740992");
  assert.equal(Identity.predecessor("1"), "0");
  assert.equal(Identity.predecessor("0"), "0");
  assert.equal(Identity.predecessor("-1"), null);
  assert.equal(Identity.ascendingDistinct(["1", "9007199254740993", "9223372036854775807"]), true);
  assert.equal(Identity.ascendingDistinct(["2", "1"]), false);
  assert.equal(Identity.ascendingDistinct(["1", "1"]), false);
};

exports.u17_identity_markers_headers_and_guards = async () => {
  assert.equal(Identity.isMarker(MARKER_A), true);
  assert.equal(Identity.isMarker(MARKER_B), true);
  // Noncanonical trailing base64url bits and grammar variants are refused.
  assert.equal(Identity.isMarker("c1.k1.AQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyB"), false);
  assert.equal(Identity.isMarker("c1.K1.AQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyA"), false);
  assert.equal(Identity.isMarker("c2.k1.AQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyA"), false);
  assert.equal(Identity.isMarker(" c1.k1.AQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyA"), false);
  assert.equal(Identity.isMarker(MARKER_A + "A"), false);

  const h = Identity.requestHeaders(TOKEN, { expectedUser: "u", marker: MARKER_A });
  assert.deepEqual(h, { [FORMAT]: TOKEN, [EXPECTED]: "u", [CONT_H]: MARKER_A });
  assert.deepEqual(Identity.requestHeaders("string-v1", { expectedUser: "u", marker: MARKER_A }), {
    [FORMAT]: "string-v1",
    [EXPECTED]: "u",
  });
  assert.deepEqual(Identity.requestHeaders(null, {}), {});

  const original = { text: "x", recipe_index: 0 };
  const guarded = Identity.withJsonGuard(original, TOKEN);
  assert.deepEqual(guarded, { identity_format: TOKEN, text: "x", recipe_index: 0 });
  assert.deepEqual(original, { text: "x", recipe_index: 0 }, "caller body is not mutated");
  assert.equal(Identity.deletePath("/api/conversations/" + uuidLike(), TOKEN), "/api/conversations/s2~" + uuidLike());
  assert.equal(Identity.deletePath("/api/favorites/" + FAV, TOKEN), "/api/favorites/s2~" + FAV);
  assert.equal(Identity.deletePath("/api/shopping-lists/" + LIST, TOKEN), "/api/shopping-lists/s2~" + LIST);
  assert.equal(Identity.deletePath("/api/shopping-lists/" + LIST, "string-v1"), "/api/shopping-lists/s1~" + LIST);
  // Shopping item DELETE guards the outer list UUID only; the item UUID is unchanged.
  assert.equal(
    Identity.shoppingItemDeletePath("/api/shopping-lists/" + LIST + "/items/" + ITEM, TOKEN),
    "/api/shopping-lists/s2~" + LIST + "/items/" + ITEM
  );
  const fakeHeaders = { get: (name) => (name === APPLIED ? TOKEN : null) };
  assert.equal(Identity.appliedMatches(fakeHeaders, TOKEN), true);
  assert.equal(Identity.appliedMatches(fakeHeaders, "string-v1"), false);
  assert.equal(Identity.appliedMatches({ get: () => null }, TOKEN), false);
};

exports.u17_identity_history_decoder_order_and_malformed = async () => {
  const cid = uuidLike().toLowerCase();
  const body = exactHistory(cid, [
    exactMessage("9007199254740993", "user", "a", {
      attachments: [{ id: FAV, url: "/api/attachments/" + FAV, content_type: "image/png", size: 10 }],
    }),
    exactMessage("9007199254740994", "assistant", "b", { recipes: [{ position: 1, title: "Борщ" }] }),
  ]);
  const decoded = Identity.decodeHistoryPage(body, cid, null);
  assert.ok(decoded);
  assert.deepEqual(decoded.messages.map((m) => m.id), ["9007199254740993", "9007199254740994"]);
  assert.equal(decoded.nextBefore, null);

  const paged = exactHistory(cid, [exactMessage("41", "user", "a"), exactMessage("42", "assistant", "b")], {
    hasMore: true,
    nextBefore: "41",
  });
  assert.ok(Identity.decodeHistoryPage(paged, cid, "43"));
  assert.equal(Identity.decodeHistoryPage(paged, cid, "42"), null, "an id at or above the cursor is rejected");
  assert.equal(Identity.decodeHistoryPage(paged, cid, "41"), null);

  const reject = (mutate) => {
    const copy = JSON.parse(JSON.stringify(body));
    mutate(copy);
    return Identity.decodeHistoryPage(copy, cid, null);
  };
  assert.equal(reject((b) => { b.messages.reverse(); }), null, "reversed page");
  assert.equal(reject((b) => { b.messages[1].id = b.messages[0].id; }), null, "duplicate id");
  assert.equal(reject((b) => { b.next_before = "1"; }), null, "cursor without has_more");
  assert.equal(reject((b) => { b.has_more = true; b.next_before = "9007199254740994"; }), null, "cursor is not the oldest");
  assert.equal(reject((b) => { b.messages[0].id = "09007199254740993"; }), null, "leading zero");
  assert.equal(reject((b) => { b.messages[0].id = 9007199254740993; }), null, "numeric identity");
  assert.equal(reject((b) => { b.messages[0].role = "system"; }), null, "wrong role");
  assert.equal(reject((b) => { b.messages[0].attachments[0].url = "/api/attachments/" + LIST; }), null, "attachment mismatch");
  assert.equal(reject((b) => { b.messages[1].recipes.push({ position: 1, title: "Again" }); }), null, "duplicate recipe slot");
  assert.equal(reject((b) => { b.messages[1].recipes[0].position = 5; }), null, "recipe position out of range");
  assert.equal(reject((b) => { b.messages[1].recipes[0].position = "1"; }), null, "string recipe position");
  assert.equal(reject((b) => { b.extra = 1; }), null, "unknown field");
  assert.equal(reject((b) => { b.conversation_id = uuidLike("2"); }), null, "wrong conversation");
};

exports.u17_identity_turn_and_turn_status_decoders = async () => {
  const cid = uuidLike().toLowerCase();
  const turn = {
    conversation_id: cid,
    user_message: exactMessage("9007199254740993", "user", "q"),
    assistant_message: exactMessage("9007199254740994", "assistant", "a", { recipes: [{ position: 0, title: "Борщ" }] }),
    truncated: false,
    replayed: false,
  };
  const hdr = (replayed) => ({ get: (n) => (n === "Idempotent-Replayed" ? replayed : null) });
  assert.ok(Identity.decodeTurnResponse(201, turn, hdr(null), cid));
  assert.ok(Identity.decodeTurnResponse(200, { ...turn, replayed: true }, hdr("true"), cid));
  assert.equal(Identity.decodeTurnResponse(200, turn, hdr(null), cid), null, "200 must be a replay");
  assert.equal(Identity.decodeTurnResponse(201, { ...turn, replayed: true }, hdr("true"), cid), null, "201 must not replay");
  assert.equal(Identity.decodeTurnResponse(200, { ...turn, replayed: true }, hdr(null), cid), null, "missing replay header");

  const badTurn = (mutate) => {
    const copy = JSON.parse(JSON.stringify(turn));
    mutate(copy);
    return Identity.decodeTurnResponse(201, copy, hdr(null), cid);
  };
  assert.equal(badTurn((b) => { b.assistant_message.id = "9007199254740992"; }), null, "assistant before user");
  assert.equal(badTurn((b) => { b.assistant_message.attachments = []; }), null, "assistant attachment substituted");
  assert.equal(badTurn((b) => { b.user_message.role = "assistant"; }), null, "wrong role");
  assert.equal(badTurn((b) => { b.assistant_message.recipes.push({ position: 0, title: "x" }); }), null, "duplicate recipe slot");

  const status = {
    conversation_id: cid,
    status: "completed",
    user_message: { id: "9007199254740993", text: "q" },
    assistant_message_id: "9007199254740994",
  };
  assert.ok(Identity.decodeTurnStatus(status));
  assert.ok(Identity.decodeTurnStatus({ ...status, status: "processing", assistant_message_id: null }));
  assert.ok(Identity.decodeTurnStatus({ ...status, status: "failed", assistant_message_id: null, error_code: "provider_error" }));
  assert.equal(Identity.decodeTurnStatus({ ...status, assistant_message_id: null }), null, "completed requires non-null M");
  assert.equal(Identity.decodeTurnStatus({ ...status, error_code: "provider_error" }), null, "completed has no error_code");
  assert.equal(Identity.decodeTurnStatus({ ...status, status: "failed", assistant_message_id: null, error_code: 3 }), null);
  assert.equal(Identity.decodeTurnStatus({ ...status, status: "failed", assistant_message_id: "5" }), null);
  assert.equal(Identity.decodeTurnStatus({ ...status, assistant_message_id: "09007199254740994" }), null);
  assert.equal(Identity.decodeTurnStatus({ ...status, extra: true }), null);
};

exports.u17_identity_recipe_favorite_shopping_profile_error_decoders = async () => {
  const cid = uuidLike().toLowerCase();
  const recipe = {
    message_id: "999999999999999999",
    position: 0,
    title: "Борщ",
    servings: "4 порции",
    ingredients: [{ name: "свёкла", amount: "2 шт." }],
    steps: ["Варить."],
  };
  assert.ok(Identity.decodeRecipeRead(recipe, cid, "999999999999999999", 0, false));
  assert.equal(Identity.decodeRecipeRead({ ...recipe, measures: null }, cid, "999999999999999999", 0, false), null);
  assert.equal(Identity.decodeRecipeRead(recipe, cid, "999999999999999999", 0, true), null, "opt-in requires measure members");
  const failed = { ...recipe, measures: null, measures_status: "composition_failed" };
  assert.ok(Identity.decodeRecipeRead(failed, cid, "999999999999999999", 0, true));
  assert.equal(
    Identity.decodeRecipeRead({ ...failed, measures_status: "available" }, cid, "999999999999999999", 0, true),
    null
  );

  const fav = {
    id: FAV,
    title: "Борщ",
    message_id: "9007199254740994",
    created_at: H.iso(1),
    kind: "structured",
    recipe_index: 0,
    version: 1,
  };
  assert.ok(Identity.decodeFavorite({ ...fav, created: true }));
  assert.equal(Identity.decodeFavorite({ ...fav, message_id: 9007199254740994 }), null, "read message is a string M");
  assert.equal(Identity.decodeFavorite({ ...fav, kind: "text" }), null, "text kind has recipe_index -1");
  assert.equal(Identity.decodeFavorite({ ...fav, kind: "text", recipe_index: -1 }).kind, "text");
  assert.equal(Identity.decodeFavorite({ ...fav, version: "1" }), null, "string version");
  assert.equal(Identity.decodeFavorite({ ...fav, version: 2147483648 }), null);
  assert.ok(Identity.decodeFavorite({ ...fav, version: 2147483647 }));

  const sourceMessage = { kind: "message", message_id: "4611686018427387904", recipe_index: 0 };
  assert.ok(Identity.decodeShoppingSource(sourceMessage));
  assert.equal(Identity.decodeShoppingSource({ ...sourceMessage, message_id: "4611686018427387905" }), null);
  assert.equal(Identity.decodeShoppingSource({ ...sourceMessage, favorite_id: FAV }), null, "mixed source");
  assert.ok(Identity.decodeShoppingSource({ kind: "favorite", favorite_id: FAV, version: 1 }));
  assert.equal(Identity.decodeShoppingSource({ kind: "favorite", favorite_id: FAV, version: 2147483648 }), null);

  const detail = {
    id: LIST,
    title: "Список",
    status: "active",
    source: { kind: "message", message_id: "4611686018427387904", recipe_index: 0 },
    created_at: H.iso(1),
    updated_at: H.iso(2),
    items: [
      { id: ITEM, position: 0, name: "свёкла", amount: null, state: "unchecked", created_at: H.iso(1), updated_at: H.iso(2) },
      { id: ITEM, position: 5, name: "соль", amount: "1 ст. л.", state: "at_home", created_at: H.iso(1), updated_at: H.iso(2) },
    ],
  };
  // Duplicate item UUIDs are allowed by the contract (positions differ); positions must be unique.
  assert.ok(Identity.decodeShoppingDetail({ ...detail, created: true }, true));
  assert.equal(Identity.decodeShoppingDetail(detail, true), null, "create envelope requires created");
  assert.equal(Identity.decodeShoppingDetail({ ...detail, counts: {} }, true), null, "detail has no counts");
  assert.equal(Identity.decodeShoppingDetail({ ...detail, items: [detail.items[0], { ...detail.items[1], position: 0 }] }, true), null);
  assert.equal(Identity.decodeShoppingDetail({ ...detail, items: [{ ...detail.items[0], position: -1 }] }, true), null);
  assert.ok(Identity.decodeShoppingSummary({
    id: LIST, title: "Список", status: "active", created_at: H.iso(1), updated_at: H.iso(2),
    counts: { total: 1, unchecked: 1, at_home: 0, purchased: 0 },
  }));

  assert.ok(Identity.decodeProfile({
    display_name: "Елена",
    text_size: "normal",
    measures: {
      glass_ml: { override: null, effective: 250, default: 250, min: 50, max: 1000 },
      teaspoon_ml: { override: null, effective: 5, default: 5, min: 1, max: 20 },
      tablespoon_ml: { override: null, effective: 15, default: 15, min: 5, max: 50 },
    },
    login_methods: [{ provider: "telegram", address: null, status: "active" }],
  }));
  assert.equal(Identity.decodeProfile({ display_name: "Елена", text_size: "normal", measures: {}, login_methods: [] }), null);

  assert.ok(Identity.decodeErrorIdentity({ detail: "invalid_request", user_message_id: "9007199254740994", reset_boundary: "0" }));
  assert.equal(Identity.decodeErrorIdentity({ detail: "invalid_request", user_message_id: 4 }), null);
  assert.equal(Identity.decodeErrorIdentity({ detail: "invalid_request", reset_boundary: "01" }), null);
  assert.ok(Identity.decodeErrorIdentity({ detail: "session_continuity_mismatch", retryable: false }));
  assert.equal(
    Identity.decodeErrorIdentity({ detail: "session_continuity_mismatch", retryable: false, retry_after_seconds: 5 }),
    null
  );
  assert.equal(Identity.decodeErrorIdentity({ detail: "continuity_unavailable", retryable: false }), null);
  assert.ok(Identity.decodeErrorIdentity({ detail: "continuity_unavailable", retryable: true }));
};

// --- controller: negotiation, exact state and applied confirmation ---------------------------

exports.u17_client_negotiates_continuity_form_after_marker = async () => {
  const env = H.continuitySignedIn(
    H.makeEnv(),
    MARKER_A,
    [H.conversation(H.CONV_A, 0)],
    { [H.CONV_A]: H.exactHistoryBody(H.CONV_A, [exactMessage("9007199254740993", "user", "привет")]) }
  );
  await env.boot();
  const state = env.ctl.continuityState();
  assert.equal(state.active, true);
  assert.equal(state.token, TOKEN);
  assert.equal(state.marker, MARKER_A);
  assert.equal(state.gateOpen, true);
  assert.equal(state.confirmedSeq, state.verificationSeq);
  assert.equal(state.assetMismatch, false);

  // The first /auth/me carries no identity negotiation header; the capability read and every
  // covered request carry the complete continuity form.
  const authRequests = env.net.requests("GET", "/auth/me");
  assert.ok(authRequests.length >= 1);
  assert.equal(authRequests[0].headers[FORMAT.toLowerCase()], undefined);
  const capability = env.net.log.find((r) => r.method === "GET" && r.url === "/api/conversations?limit=1");
  assert.ok(capability, "capability read after the marker");
  assert.equal(capability.headers[FORMAT.toLowerCase()], TOKEN);
  assert.equal(capability.headers[EXPECTED.toLowerCase()], H.USER_A);
  assert.equal(capability.headers[CONT_H.toLowerCase()], MARKER_A);
  const list = env.net.requests("GET", "/api/conversations")[0];
  assert.equal(list.headers[FORMAT.toLowerCase()], TOKEN);
  const history = env.net.requests("GET", new RegExp("/api/conversations/" + H.CONV_A + "/messages"))[0];
  assert.equal(history.headers[CONT_H.toLowerCase()], MARKER_A);
  // No request ever downgraded to string-v1 or legacy after the marker.
  assert.equal(env.net.log.some((r) => r.headers[FORMAT.toLowerCase()] === "string-v1"), false);

  // Exact state holds the message id as a string, never a Number.
  const item = env.view().thread.items.find((entry) => entry.type === "message");
  assert.equal(item.id, "9007199254740993");
  assert.equal(typeof item.id, "string");
};

exports.u17_client_markerless_bootstrap_fails_closed_without_downgrade = async () => {
  const storage = new H.Storage();
  storage.setItem(Storage.V1_KEY, JSON.stringify({
    v: 1,
    turns: [{ u: H.USER_A, c: H.CONV_A, k: "web-v1", t: "старый вопрос", b: 1, at: H.START }],
  }));
  const env = H.makeEnv({ legacyClient: false, storage }).signedIn([H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.historyBody(H.CONV_A, [H.message(1, "user", "привет")]),
  });
  const view = await env.boot();
  assert.equal(view.screen, "unavailable", "markerless bootstrap fails closed");
  assert.equal(view.thread.items.length, 0);
  assert.equal(view.list.items.length, 0);
  assert.equal(env.ctl.continuityState().active, false);
  // No covered route was called, no unguarded write/mutation was sent, no downgrade.
  assert.equal(env.net.log.length, 1, "only the /auth/me question");
  assert.equal(env.net.log[0].url, "/auth/me");
  assert.equal(env.net.log.some((r) => r.method === "POST"), false);
  assert.equal(env.net.log.some((r) => r.headers[FORMAT.toLowerCase()] !== undefined), false);
  // The v1 record was not read, restored or dispatched, and nothing was cleaned/deleted.
  assert.equal(env.ctl._state().pending[H.CONV_A], undefined);
  assert.equal(env.net.log.some((r) => r.method === "POST"), false);
  assert.equal(storage.getItem(Storage.V1_KEY) !== null, true);
  // A send attempt on the unavailable page dispatches nothing.
  const sent = await env.ctl.send("новый вопрос");
  assert.equal(sent.ok, false);
  assert.equal(env.net.log.some((r) => r.method === "POST"), false);
};

exports.u17_client_exact_history_keeps_string_ids_and_strict_pages = async () => {
  const pageOne = H.exactHistoryBody(
    H.CONV_A,
    [exactMessage("9007199254740993", "user", "старое"), exactMessage("9007199254740994", "assistant", "ответ")],
    { hasMore: true, nextBefore: "9007199254740993" }
  );
  const pageTwo = H.exactHistoryBody(H.CONV_A, [exactMessage("9007199254740992", "user", "ещё старее")]);
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)], { [H.CONV_A]: pageOne });
  env.net.route("GET", new RegExp("/api/conversations/" + H.CONV_A + "/messages\\?limit=50&before="), pageTwo);
  await env.boot();
  let ids = env.view().thread.items.filter((entry) => entry.type === "message").map((entry) => entry.id);
  assert.deepEqual(ids, ["9007199254740993", "9007199254740994"]);
  assert.ok(ids.every((id) => typeof id === "string"));
  await env.ctl.loadOlder();
  await env.settle();
  const older = env.net.requests("GET", new RegExp("/api/conversations/" + H.CONV_A + "/messages\\?limit=50&before="))[0];
  assert.equal(older.url, "/api/conversations/" + H.CONV_A + "/messages?limit=50&before=9007199254740993");
  ids = env.view().thread.items.filter((entry) => entry.type === "message").map((entry) => entry.id);
  assert.deepEqual(ids, ["9007199254740992", "9007199254740993", "9007199254740994"]);
  assert.equal(env.ctl._state().threads[H.CONV_A].nextBefore, null);
};

exports.u17_client_rejects_malformed_history_before_state_application = async () => {
  const badPages = [
    exactHistory(H.CONV_A, [exactMessage("9007199254740994", "user", "q"), exactMessage("9007199254740993", "assistant", "a")]),
    exactHistory(H.CONV_A, [
      exactMessage("9007199254740993", "assistant", "a", { recipes: [{ position: 0, title: "x" }, { position: 0, title: "y" }] }),
    ]),
    { ...exactHistory(H.CONV_A, [exactMessage("9007199254740993", "user", "q")]), has_more: true, next_before: "1" },
  ];
  for (const bad of badPages) {
    const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)], {
      [H.CONV_A]: H.exactJson(200, bad),
    });
    await env.boot();
    const thread = env.ctl._state().threads[H.CONV_A];
    assert.ok(thread, "thread exists");
    assert.equal(thread.status, "error");
    assert.equal(thread.messages.length, 0, "no message of a malformed page is merged");
    assert.equal(thread.nextBefore, null);
  }
};

exports.u17_client_guards_json_and_bodyless_deletes = async () => {
  const detail = {
    id: LIST,
    title: "Список",
    status: "active",
    source: { kind: "message", message_id: "4611686018427387904", recipe_index: 0 },
    created_at: H.iso(1),
    updated_at: H.iso(2),
    items: [{ id: ITEM, position: 0, name: "соль", amount: null, state: "unchecked", created_at: H.iso(1), updated_at: H.iso(2) }],
  };
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, [exactMessage("9007199254740994", "assistant", "a", {
      recipes: [{ position: 0, title: "Борщ" }],
    })]),
  });
  env.net.route("GET", "/api/shopping-lists/" + LIST, H.exactJson(200, detail));
  env.net.route("PATCH", "/api/profile", H.exactJson(200, H.exactProfileResponse().body));
  env.net.route("POST", "/api/favorites", H.exactJson(201, {
    id: FAV, title: "Борщ", message_id: "9007199254740994", created_at: H.iso(1),
    kind: "structured", recipe_index: 0, version: 1, created: true,
  }));
  env.net.route("DELETE", new RegExp("/api/favorites/.*"), H.exactJson(404, {
    detail: "favorite_not_found", message: "Этого рецепта нет в избранном.", retryable: false, correlation_id: "hh-0000000000000031",
  }));
  env.net.route("DELETE", new RegExp("/api/shopping-lists/.*"), H.exactJson(404, {
    detail: "shopping_list_item_not_found", message: "Этого пункта нет в списке покупок.", retryable: false, correlation_id: "hh-0000000000000032",
  }));
  env.net.route("DELETE", new RegExp("/api/conversations/.*"), H.exactJson(404, {
    detail: "conversation_not_found", message: "Диалог не найден.", retryable: false, correlation_id: "hh-0000000000000033",
  }));
  await env.boot();

  // Profile PATCH carries the root guard; the server removes it, never stores it.
  const saved = await env.ctl.saveProfile({ displayName: "Елена", textSize: "large", measures: { glass_ml: "", teaspoon_ml: "", tablespoon_ml: "" } });
  assert.equal(saved.ok, true, JSON.stringify(saved));
  const patch = env.net.requests("PATCH", "/api/profile")[0];
  assert.equal(patch.body.identity_format, TOKEN);
  assert.equal(patch.headers[FORMAT.toLowerCase()], TOKEN);
  assert.equal(patch.headers[CONT_H.toLowerCase()], MARKER_A);

  // Favorite save: JSON root guard.
  const kept = await env.ctl.keepFavorite(H.CONV_A, "9007199254740994", 0);
  assert.equal(kept.ok, true, JSON.stringify(kept));
  const favPost = env.net.requests("POST", "/api/favorites")[0];
  assert.equal(favPost.body.identity_format, TOKEN);
  assert.equal(favPost.body.message_id, "9007199254740994");

  // Favorite DELETE: guarded outer UUID.
  env.net.route("GET", "/api/favorites/" + FAV, H.exactJson(200, {
    id: FAV, title: "Борщ", text: "текст", message_id: "9007199254740994", created_at: H.iso(1),
    updated_at: H.iso(2), kind: "structured", recipe_index: 0, version: 1, notes: null,
    servings: "4", ingredients: [{ name: "свёкла", amount: "2" }], steps: ["Варить."], measures: null,
  }));
  await env.ctl.openFavorite(FAV);
  await env.settle();
  env.ctl.askRemoveFavorite(FAV);
  const removed = await env.ctl.removeFavorite();
  assert.equal(removed.ok, true, JSON.stringify(removed));
  const favDelete = env.net.requests("DELETE", /^\/api\/favorites\//)[0];
  assert.equal(favDelete.url, "/api/favorites/s2~" + FAV);

  // Conversation DELETE: guarded outer UUID.
  env.ctl.askDeleteConversation(H.CONV_A);
  const deleted = await env.ctl.deleteConversation();
  assert.equal(deleted.ok, true, JSON.stringify(deleted));
  const convDelete = env.net.requests("DELETE", /^\/api\/conversations\//)[0];
  assert.equal(convDelete.url, "/api/conversations/s2~" + H.CONV_A);

  // Shopping item DELETE: only the outer list UUID is guarded; the item UUID stays unchanged.
  await env.ctl.openShoppingList(LIST);
  await env.settle();
  env.ctl.askDeleteShoppingItem(ITEM);
  const itemDeleted = await env.ctl.deleteShoppingItem();
  assert.equal(itemDeleted.ok, true, JSON.stringify(itemDeleted));
  const itemDelete = env.net.requests("DELETE", /^\/api\/shopping-lists\//)[0];
  assert.equal(itemDelete.url, "/api/shopping-lists/s2~" + LIST + "/items/" + ITEM);
};

exports.u17_client_rejects_unconfirmed_responses = async () => {
  // A read without applied confirmation is rejected as unconfirmed.
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)]);
  env.net.route("GET", "/api/profile", H.profileBody()); // legacy 200: no applied header
  await env.boot();
  assert.equal(env.ctl._state().profile.status, "error");
  assert.equal(env.ctl._state().profile.loaded, false);

  // A write without applied confirmation stays ambiguous: not a confirmed refusal or success.
  const env2 = H.continuitySignedIn(H.makeEnv(), MARKER_A, []);
  env2.net.route("PATCH", "/api/profile", H.apiError(400, "invalid_request"));
  await env2.boot();
  env2.ctl.beginProfileEdit();
  const result = await env2.ctl.saveProfile({
    displayName: "Новое имя", textSize: "normal", measures: { glass_ml: "", teaspoon_ml: "", tablespoon_ml: "" },
  });
  assert.equal(result.ok, false);
  assert.notEqual(result.reason, "rejected");
  assert.equal(result.reason, "unavailable");
  const recoveries = env2.ctl.recoveries();
  assert.equal(recoveries.length, 1);
  assert.equal(recoveries[0].kind, "mutation_recovery");
  assert.equal(recoveries[0].operation, "profile_update");
  assert.equal(recoveries[0].state, "unresolved");
  // No downgrade request was sent.
  assert.equal(env2.net.log.some((r) => r.headers[FORMAT.toLowerCase()] === "string-v1"), false);
};

exports.u17_client_capability_failure_fails_closed_without_downgrade = async () => {
  const storage = new H.Storage();
  storage.setItem(Storage.pendingKey(MARKER_A), JSON.stringify({ v: 2, kind: "pending_turn", turns: [] }));
  storage.setItem(Storage.pendingKey(MARKER_B), JSON.stringify({ v: 2, kind: "pending_turn", turns: [] }));
  storage.setItem(Storage.V1_KEY, JSON.stringify({ v: 1, turns: [] }));
  storage.setItem("hh.foreign", "keep");
  const env = H.makeEnv({ storage });
  env.net.route("GET", "/auth/me", H.meWithMarker(MARKER_A));
  env.net.route("GET", "/api/conversations", H.apiError(400, "unsupported_identity_format"));
  await env.boot();
  const state = env.ctl.continuityState();
  assert.equal(state.unavailable, true);
  assert.equal(state.gateOpen, false);
  // Only the /auth/me and the capability probe were sent on covered routes: no list read
  // was replayed as string-v1 or legacy.
  assert.equal(env.net.requests("GET", "/api/conversations").length, 1);
  assert.equal(env.net.log.some((r) => r.headers[FORMAT.toLowerCase()] === "string-v1"), false);
  assert.equal(env.net.log.some((r) => r.method === "GET" && r.url.startsWith("/api/profile")), false);
  // Authorized cold-start cleanup removed only the foreign known namespace and the v1 key.
  assert.equal(storage.getItem(Storage.pendingKey(MARKER_A)) !== null, true);
  assert.equal(storage.getItem(Storage.pendingKey(MARKER_B)), null);
  assert.equal(storage.getItem(Storage.V1_KEY), null);
  assert.equal(storage.getItem("hh.foreign"), "keep");
};

// --- controller: gate lifecycle, cleanup scope and races -------------------------------------

function validPendingRecord(overrides = {}) {
  return {
    v: 2,
    kind: "pending_turn",
    owner: H.USER_A,
    continuity: MARKER_A,
    conversation: H.CONV_A,
    operation_key: "web-1",
    protocol: "string-v1-continuity",
    intent: "ordinary",
    text: "вопрос",
    baseline: "0",
    local_attempt_id: "local-1",
    captured_at: H.START,
    state: "unresolved",
    ...overrides,
  };
}

function namedStore(records = []) {
  return JSON.stringify({ v: 2, kind: "pending_turn", turns: records });
}

exports.u17_gate_cold_f5_restores_matching_and_cleans_foreign = async () => {
  const storage = new H.Storage();
  const fresh = H.START + 1000;
  storage.setItem(Storage.pendingKey(MARKER_A), namedStore([
    validPendingRecord({ local_attempt_id: "local-ok", operation_key: "web-ok", captured_at: fresh }),
    validPendingRecord({ local_attempt_id: "local-old", operation_key: "web-old", text: "старый", captured_at: H.START - 7 * 3600 * 1000 }),
    validPendingRecord({ local_attempt_id: "local-bad", owner: H.USER_B }),
  ]));
  storage.setItem(Storage.mutationsKey(MARKER_A), JSON.stringify({ v: 2, kind: "mutation_recovery", records: [{
    v: 2, kind: "mutation_recovery", owner: H.USER_A, continuity: MARKER_A, resource: { type: "profile" },
    operation: "profile_update", local_attempt_id: "local-profile", protocol: "string-v1-continuity",
    captured_at: fresh, state: "reserved",
  }] }));
  storage.setItem(Storage.pendingKey(MARKER_B), JSON.stringify({ v: 2, kind: "pending_turn", turns: [] }));
  storage.setItem(Storage.V1_KEY, JSON.stringify({ v: 1, turns: [{ u: H.USER_A, c: H.CONV_B, k: "web-v1", t: "legacy", b: 1, at: H.START }] }));
  storage.setItem("hh.v2.not-a-marker.pending", "keep-malformed");
  storage.setItem("hh.other", "unrelated");

  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, []);
  env.net.route("GET", new RegExp("/api/conversations/" + H.CONV_A + "/messages(\\?|$)"), H.exactHistoryBody(H.CONV_A, []));
  // The continuity tests run with the harness clock at H.START by default; the store's
  // expiry compares captured_at + 6h <= now. Keep the fresh records within six hours.
  env.timers.now = fresh;
  await env.boot();
  const state = env.ctl.continuityState();
  assert.equal(state.gateOpen, true);
  assert.equal(state.marker, MARKER_A);
  assert.equal(state.occupied, 3, "matching full pending + aged indicator + profile mutation");
  // Expired full pending converted in place to a minimal indicator with the intent only.
  const records = env.ctl.recoveries();
  const aged = records.find((r) => r.local_attempt_id === "local-old");
  assert.equal(aged.kind, "uncertainty");
  assert.equal(aged.intent, "ordinary");
  assert.equal(Object.prototype.hasOwnProperty.call(aged, "text"), false);
  assert.equal(Object.prototype.hasOwnProperty.call(aged, "operation_key"), false);
  // The ordinary full pending record is restored read-only, never re-sent.
  assert.ok(env.ctl._state().pending[H.CONV_A]);
  assert.equal(env.ctl._state().pending[H.CONV_A].phase, "uncertain");
  assert.equal(env.net.log.some((r) => r.method === "POST"), false);
  // Cold-start cleanup: definitively foreign v2 namespace and hh.pending.v1 removed;
  // matching namespace, malformed and unrelated keys preserved; v1 payload never restored.
  assert.equal(storage.getItem(Storage.pendingKey(MARKER_B)), null);
  assert.equal(storage.getItem(Storage.V1_KEY), null);
  assert.equal(storage.getItem("hh.v2.not-a-marker.pending"), "keep-malformed");
  assert.equal(storage.getItem("hh.other"), "unrelated");
  assert.ok(storage.getItem(Storage.pendingKey(MARKER_A)) !== null);
  assert.equal(state.v1Records.length, 0);
};

exports.u17_gate_markerless_response_withholds_without_cleanup = async () => {
  const storage = new H.Storage();
  storage.setItem(Storage.pendingKey(MARKER_A), namedStore([validPendingRecord()]));
  storage.setItem(Storage.pendingKey(MARKER_B), namedStore([]));
  storage.setItem(Storage.V1_KEY, JSON.stringify({ v: 1, turns: [] }));
  const env = H.makeEnv({ storage, legacyClient: false }).signedIn([]);
  const view = await env.boot();
  assert.equal(view.screen, "unavailable", "markerless bootstrap fails closed");
  assert.equal(view.thread.items.length, 0);
  const state = env.ctl.continuityState();
  assert.equal(state.active, false);
  assert.equal(state.gateOpen, false);
  assert.equal(state.available, false);
  assert.equal(env.net.log.some((r) => r.headers[FORMAT.toLowerCase()] !== undefined), false);
  assert.equal(env.net.log.some((r) => r.method !== "GET" || r.url !== "/auth/me"), false);
  // No destructive cleanup of any namespace or of hh.pending.v1; nothing restored/disclosed.
  assert.ok(storage.getItem(Storage.pendingKey(MARKER_A)) !== null);
  assert.ok(storage.getItem(Storage.pendingKey(MARKER_B)) !== null);
  assert.ok(storage.getItem(Storage.V1_KEY) !== null);
  assert.equal(env.ctl.recoveries().length, 0);
  assert.equal(env.ctl._state().pending[H.CONV_A], undefined);
};

exports.u17_gate_malformed_marker_withholds_without_cleanup = async () => {
  const storage = new H.Storage();
  storage.setItem(Storage.pendingKey(MARKER_A), namedStore([validPendingRecord()]));
  storage.setItem(Storage.V1_KEY, JSON.stringify({ v: 1, turns: [] }));
  const env = H.makeEnv({ storage, legacyClient: false });
  env.net.route("GET", "/auth/me", H.json(200, {
    user_id: H.USER_A,
    session_expires_at: new Date(H.START + 86400000).toISOString(),
    session_continuity: "c1.k1.noncanonical",
  }));
  env.net.route("GET", "/api/conversations", H.listBody([]));
  const view = await env.boot();
  assert.equal(view.screen, "unavailable", "malformed marker bootstrap fails closed");
  assert.equal(view.thread.items.length, 0);
  assert.equal(view.list.items.length, 0);
  const state = env.ctl.continuityState();
  assert.equal(state.active, false);
  assert.equal(state.gateOpen, false);
  assert.equal(state.available, false);
  assert.ok(storage.getItem(Storage.pendingKey(MARKER_A)) !== null);
  assert.ok(storage.getItem(Storage.V1_KEY) !== null);
  assert.equal(env.ctl.recoveries().length, 0);
  assert.equal(env.net.requests("GET", "/api/conversations").length, 0);
};

exports.u17_gate_recheck_markerless_fails_closed_without_cleanup = async () => {
  const storage = new H.Storage();
  storage.setItem(Storage.pendingKey(MARKER_A), namedStore([validPendingRecord({ captured_at: H.START + 1000 })]));
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, []),
  });
  await env.boot();
  assert.equal(env.view().screen, "app");
  env.net.route("GET", "/auth/me", H.me());
  env.ctl.recheck();
  await env.settle();
  const state = env.ctl.continuityState();
  assert.equal(state.gateOpen, false);
  const withheld = env.view();
  assert.notEqual(withheld.screen, "app");
  assert.equal(withheld.profile.displayName, null);
  assert.equal(withheld.list.items.length, 0);
  assert.equal(withheld.thread.items.length, 0);
  assert.notEqual(storage.getItem(Storage.pendingKey(MARKER_A)), null, "markerless recheck authorizes no cleanup");
  assert.equal(storage.getItem(Storage.V1_KEY), null);
  env.net.route("GET", "/auth/me", H.meWithMarker(MARKER_A));
  env.net.route("GET", /\/turn-status(\?|$)/, H.exactJson(404, {
    detail: "turn_not_found",
    message: "Сведения об этом запросе недоступны: возможно, он уже удален.",
    retryable: false,
    correlation_id: "hh-0000000000000039",
  }));
  env.ctl.recover();
  await env.settle();
  assert.equal(env.ctl.continuityState().gateOpen, true);
  assert.equal(env.view().screen, "app");
};

exports.u17_gate_temporary_failure_holds_then_same_marker_resumes = async () => {
  const storage = new H.Storage();
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, []);
  await env.boot();
  storage.setItem(Storage.pendingKey(MARKER_A), namedStore([validPendingRecord({ captured_at: H.START + 1000 })]));
  env.net.route("GET", "/auth/me", { kind: "fail" }, H.meWithMarker(MARKER_A));
  env.ctl.recheck();
  await env.settle();
  assert.equal(env.ctl.continuityState().gateOpen, false);
  assert.equal(env.ctl._state().gate !== null, true, "the page is held back");
  // Temporary failure authorized no cleanup and no restore/application.
  assert.ok(storage.getItem(Storage.pendingKey(MARKER_A)) !== null);
  assert.equal(env.ctl._state().pending[H.CONV_A], undefined);
  // A retry with the same marker resumes: gate open, confirmedSeq == latest seq, expiry
  // processed before restore.
  env.ctl.recover();
  await env.settle();
  const after = env.ctl.continuityState();
  assert.equal(after.gateOpen, true);
  assert.equal(after.confirmedSeq, after.verificationSeq);
  assert.equal(env.ctl._state().gate, null);
  assert.ok(env.ctl._state().pending[H.CONV_A], "the same generation restored its pending record");
};

exports.u17_gate_superseded_verification_decides_nothing = async () => {
  const storage = new H.Storage();
  storage.setItem(Storage.pendingKey(MARKER_A), namedStore([validPendingRecord({ captured_at: H.START + 1000 })]));
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, []);
  env.net.route("GET", new RegExp("/api/conversations/" + H.CONV_A + "/messages(\\?|$)"), H.exactHistoryBody(H.CONV_A, []));
  await env.boot();
  let releaseFirst;
  let releaseSecond;
  const first = new Promise((resolve) => { releaseFirst = resolve; });
  const second = new Promise((resolve) => { releaseSecond = resolve; });
  let calls = 0;
  env.net.route("GET", "/auth/me", async () => {
    calls++;
    if (calls === 1) return first;
    return second;
  });
  env.ctl.recheck();
  await H.flush();
  env.ctl.restore(); // force: a newer verification supersedes the first
  await H.flush();
  releaseSecond(H.meWithMarker(MARKER_B));
  await H.flush(50);
  assert.equal(env.ctl.continuityState().generation, MARKER_B);
  assert.equal(storage.getItem(Storage.pendingKey(MARKER_A)), null, "definite replacement cleaned the prior generation");
  releaseFirst(H.meWithMarker(MARKER_A));
  await env.settle();
  // The superseded response decides nothing: it does not switch back or advance the gate.
  assert.equal(env.ctl.continuityState().generation, MARKER_B);
  assert.equal(env.ctl.continuityState().gateOpen, true);
  assert.equal(env.ctl.recoveries().length, 0);
};

exports.u17_gate_409_mismatch_is_stale_evidence_without_cleanup = async () => {
  const storage = new H.Storage();
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, []);
  await env.boot();
  storage.setItem(Storage.pendingKey(MARKER_A), namedStore([validPendingRecord({ captured_at: H.START + 1000 })]));
  // The next /auth/me (started by the 409 handling) stays pending: no definite verification yet.
  let releaseMe;
  const pendingMe = new Promise((resolve) => { releaseMe = resolve; });
  env.net.route("GET", "/auth/me", () => pendingMe);
  env.net.route("GET", "/api/conversations", H.exactJson(409, {
    detail: "session_continuity_mismatch",
    message: "Сессия изменилась. Обновите страницу.",
    retryable: false,
    correlation_id: "hh-0000000000000001",
  }));
  await env.ctl.reloadList();
  await H.flush(50);
  const state = env.ctl.continuityState();
  assert.equal(state.gateOpen, false, "the gate closes on stale guard evidence");
  assert.equal(storage.getItem(Storage.pendingKey(MARKER_A)) !== null, true, "409 alone authorizes no cleanup");
  assert.ok(env.net.requests("GET", "/auth/me").length >= 2, "a fresh /auth/me verification was started");
  assert.equal(env.ctl._state().list.status, "error", "the stale response is not applied");
  releaseMe(H.meWithMarker(MARKER_A));
  await env.settle();
};

exports.u17_gate_503_unavailable_withholds_without_cleanup = async () => {
  const storage = new H.Storage();
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, []);
  env.net.route("GET", new RegExp("/api/conversations/" + H.CONV_A + "/messages(\\?|$)"), H.exactHistoryBody(H.CONV_A, []));
  await env.boot();
  storage.setItem(Storage.pendingKey(MARKER_A), namedStore([validPendingRecord({ captured_at: H.START + 1000 })]));
  env.net.route("GET", "/api/conversations", H.exactJson(503, {
    detail: "continuity_unavailable",
    message: "Проверка сессии сейчас недоступна. Попробуйте еще раз чуть позже.",
    retryable: true,
    correlation_id: "hh-0000000000000002",
  }));
  await env.ctl.reloadList();
  await env.settle();
  assert.equal(env.ctl.continuityState().gateOpen, false);
  assert.equal(env.ctl._state().list.status, "error");
  assert.ok(storage.getItem(Storage.pendingKey(MARKER_A)) !== null);
  // A fresh verification with a valid marker may resume the same generation.
  env.net.route("GET", "/auth/me", H.meWithMarker(MARKER_A));
  env.net.route("GET", "/api/conversations", H.exactJson(200, { conversations: [], has_more: false }));
  env.ctl.recover();
  await env.settle();
  assert.equal(env.ctl.continuityState().gateOpen, true);
};

exports.u17_gate_batch_release_of_held_private_results = async () => {
  const storage = new H.Storage();
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, [H.conversation(H.CONV_A, 0)]);
  await env.boot();
  // A list read is dispatched while the gate is open, then a verification begins before its
  // response arrives. The response must be withheld, not applied.
  let releaseList;
  const listResponse = new Promise((resolve) => { releaseList = resolve; });
  env.net.route("GET", "/api/conversations", () => listResponse);
  const load = env.ctl.reloadList();
  await H.flush();
  let releaseMe;
  const meResponse = new Promise((resolve) => { releaseMe = resolve; });
  let meCalls = 0;
  env.net.route("GET", "/auth/me", () => {
    meCalls++;
    if (meCalls === 1) return meResponse;
    return H.meWithMarker(MARKER_A);
  });
  env.ctl.recheck();
  await H.flush();
  // The private result arrives while the verification is in flight (gate closed).
  releaseList(H.exactJson(200, {
    conversations: [H.conversation(H.CONV_A, 0), H.conversation(H.CONV_B, 1)],
    has_more: false,
  }));
  await H.flush();
  assert.equal(env.ctl._state().list.items.length, 1, "the result is withheld while the gate is closed");
  // The verification that began before the result arrived cannot release it: it accepts,
  // and the client makes one latest verification begun after arrival.
  releaseMe(H.meWithMarker(MARKER_A));
  await env.settle();
  await load;
  await env.settle();
  assert.equal(env.ctl._state().list.items.length, 2, "the batch-release verification released the held result");
  const state = env.ctl.continuityState();
  assert.equal(state.gateOpen, true);
  assert.equal(state.confirmedSeq, state.verificationSeq);
  assert.ok(state.verificationSeq >= 3, "initial + superseded-before-arrival + later batch release");
};

exports.u17_gate_superseded_outstanding_does_not_hold_gate = async () => {
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, []);
  await env.boot();
  let releaseOld;
  const oldResponse = new Promise((resolve) => { releaseOld = resolve; });
  let calls = 0;
  env.net.route("GET", "/auth/me", () => {
    calls++;
    if (calls === 1) return oldResponse;
    return H.meWithMarker(MARKER_A);
  });
  env.ctl.recheck();
  await H.flush();
  env.ctl.restore(); // a newer verification supersedes the outstanding one
  await H.flush(50);
  const state = env.ctl.continuityState();
  assert.equal(state.gateOpen, true, "the superseded outstanding verification does not hold the gate");
  const confirmed = state.confirmedSeq;
  // The late older response decides nothing (a different marker would otherwise replace).
  releaseOld(H.meWithMarker(MARKER_B));
  await env.settle();
  assert.equal(env.ctl.continuityState().generation, MARKER_A);
  assert.equal(env.ctl.continuityState().confirmedSeq, confirmed);
};

exports.u17_gate_replacement_cleans_prior_and_drops_old_state = async () => {
  const storage = new H.Storage();
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, [H.conversation(H.CONV_A, 0)]);
  await env.boot();
  storage.setItem(Storage.pendingKey(MARKER_A), namedStore([validPendingRecord({ captured_at: H.START + 1000 })]));
  env.net.route("GET", "/auth/me", H.meWithMarker(MARKER_B));
  env.net.route("GET", "/api/conversations", H.exactJson(200, { conversations: [], has_more: false }));
  env.net.route("GET", "/api/favorites", H.exactJson(200, { favorites: [] }));
  env.net.route("GET", "/api/profile", H.exactProfileResponse());
  env.ctl.recheck();
  await env.settle();
  const state = env.ctl.continuityState();
  assert.equal(state.marker, MARKER_B);
  assert.equal(state.gateOpen, true);
  assert.equal(storage.getItem(Storage.pendingKey(MARKER_A)), null);
  assert.equal(env.ctl._state().pending[H.CONV_A], undefined, "new generation starts empty; no old restore");
};

exports.u17_gate_logout_and_auth_loss_cleanup = async () => {
  const storage = new H.Storage();
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, []);
  env.net.route("POST", "/auth/logout", H.exactEmpty(204));
  await env.boot();
  storage.setItem(Storage.pendingKey(MARKER_A), namedStore([validPendingRecord({ captured_at: H.START + 1000 })]));
  storage.setItem(Storage.mutationsKey(MARKER_A), JSON.stringify({ v: 2, kind: "mutation_recovery", records: [] }));
  storage.setItem(Storage.V1_KEY, JSON.stringify({ v: 1, turns: [] }));
  await env.ctl.logout();
  await env.settle();
  assert.equal(storage.getItem(Storage.pendingKey(MARKER_A)), null);
  assert.equal(storage.getItem(Storage.mutationsKey(MARKER_A)), null);
  assert.equal(storage.getItem(Storage.V1_KEY), null);
  assert.equal(env.ctl.continuityState().active, false);

  const storage2 = new H.Storage();
  const env2 = H.continuitySignedIn(H.makeEnv({ storage: storage2 }), MARKER_A, []);
  await env2.boot();
  storage2.setItem(Storage.pendingKey(MARKER_A), namedStore([validPendingRecord({ captured_at: H.START + 1000 })]));
  // An unconfirmed 401 on a covered route requires a fresh /auth/me; the definite 401
  // from that accepted verification is what authorizes cleanup (Contract 8.2(6)(b)).
  env2.net.route("GET", "/auth/me", H.notAuthenticated());
  env2.net.route("GET", "/api/favorites", H.json(401, { detail: "not_authenticated" }));
  await env2.ctl.reloadFavorites();
  await env2.settle();
  assert.equal(storage2.getItem(Storage.pendingKey(MARKER_A)), null, "definite auth loss cleaned the prior generation");
  assert.equal(env2.view().screen, "login");
};

exports.u17_gate_storage_unavailable_fails_closed = async () => {
  const env = H.continuitySignedIn(H.makeEnv({ noStorage: true }), MARKER_A, []);
  await env.boot();
  const state = env.ctl.continuityState();
  assert.equal(state.storageUnavailable, true);
  assert.equal(state.gateOpen, true);
  // Reads still work, but a slot-requiring mutation is refused before dispatch.
  env.ctl.beginProfileEdit();
  const before = env.net.requests("PATCH", "/api/profile").length;
  const result = await env.ctl.saveProfile({
    displayName: "Новое", textSize: "normal", measures: { glass_ml: "", teaspoon_ml: "", tablespoon_ml: "" },
  });
  assert.equal(result.ok, false);
  assert.equal(result.reason, "storage");
  assert.equal(env.net.requests("PATCH", "/api/profile").length, before);
  assert.equal(env.ctl.recoveries().length, 0);
};

exports.u17_v1_read_only_association_never_dispatched = async () => {
  const storage = new H.Storage();
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, []);
  await env.boot();
  // Same-generation warm recheck: v1 has no continuity correlation and stays read-only.
  storage.setItem(Storage.V1_KEY, JSON.stringify({ v: 1, turns: [{
    u: H.USER_A, c: H.CONV_A, k: "web-v1", t: "старый вопрос", b: "unsafe-baseline", at: H.START,
  }] }));
  env.net.route("GET", "/auth/me", H.meWithMarker(MARKER_A));
  env.ctl.recheck();
  await env.settle();
  const state = env.ctl.continuityState();
  assert.equal(state.v1State, "readable");
  assert.equal(state.v1Records.length, 1);
  assert.equal(state.v1Records[0].baseline, null, "unsafe baseline is discarded while key and text remain");
  assert.equal(state.v1Records[0].text, "старый вопрос");
  assert.equal(env.ctl._state().pending[H.CONV_A], undefined, "v1 is never restored into dispatchable state");
  assert.ok(storage.getItem(Storage.V1_KEY) !== null, "v1 is read without writing, restoring or rebinding");
  // The ordinary v1 record is not in v2 storage and cannot be retried as a same-key POST.
  assert.equal(env.net.log.some((r) => r.method === "POST"), false);
};

exports.u17_mixed_version_older_legacy_write_is_ambiguous_not_refused = async () => {
  // After the capability read, the backend is replaced by an older legacy server: the JSON
  // write's guard is rejected with 400 invalid_request and NO applied confirmation. The
  // client must not treat that as a confirmed refusal, must keep the record unresolved and
  // must never replay the request as string-v1 or legacy.
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, []);
  env.net.route("PATCH", "/api/profile", H.apiError(400, "invalid_request"));
  await env.boot();
  env.ctl.beginProfileEdit();
  const result = await env.ctl.saveProfile({
    displayName: "Имя", textSize: "normal", measures: { glass_ml: "", teaspoon_ml: "", tablespoon_ml: "" },
  });
  assert.equal(result.ok, false);
  assert.equal(result.reason, "unavailable");
  const patch = env.net.requests("PATCH", "/api/profile");
  assert.equal(patch.length, 1, "no automatic replay or downgrade");
  assert.equal(patch[0].body.identity_format, TOKEN);
  assert.equal(patch[0].headers[FORMAT.toLowerCase()], TOKEN);
  const state = env.ctl.continuityState();
  assert.equal(state.recoveries.length, 1);
  assert.equal(state.recoveries[0].operation, "profile_update");
  assert.equal(state.recoveries[0].state, "unresolved");
  // The authoritative GET remains available for reconciliation.
  env.net.route("GET", "/api/profile", H.exactProfileResponse());
  assert.equal(await env.ctl.reloadProfile(), true);
  await env.settle();
  assert.equal(env.ctl._state().profile.status, "ready");
};

exports.u17_mixed_version_older_profile_get_unconfirmed_rejected = async () => {
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, []);
  // Older legacy/exact profile GET ignores identity headers and answers unconfirmed 200.
  env.net.route("GET", "/api/profile", H.profileBody());
  await env.boot();
  assert.equal(env.ctl._state().profile.status, "error");
  assert.equal(env.ctl._state().profile.loaded, false);
};

exports.u17_mixed_version_older_exact_negotiation_refusal_no_downgrade = async () => {
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)]);
  await env.boot();
  // Mid-session backend change: covered route answers unsupported_identity_format at
  // negotiation with no applied confirmation.
  env.net.route("GET", "/api/conversations", H.apiError(400, "unsupported_identity_format"));
  await env.ctl.reloadList();
  await env.settle();
  assert.equal(env.ctl.continuityState().unavailable, true);
  assert.equal(env.ctl._state().list.status, "error");
  const before = env.net.log.length;
  // Further covered work is withheld fail-closed: no request, no string-v1 fallback.
  env.ctl.reloadList();
  await env.settle();
  await env.ctl.reloadFavorites();
  await env.settle();
  assert.equal(env.net.log.length, before);
  assert.equal(env.net.log.some((r) => r.headers[FORMAT.toLowerCase()] === "string-v1"), false);
};
