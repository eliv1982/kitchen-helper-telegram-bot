"use strict";
/*
 * PP-01-A2-3 WP-3 Adaptive Workspace UI: Reader scenarios.
 *
 * Logic-level scenarios for the Reader module (navigation, restoration pointer,
 * contextual composer intent and bindability, consent tuple rule, source glass and the
 * freshness fence) and for the controller integration (Recipe Read with measures=1,
 * navigation, restoration, bound send with recipe- keys and consent corrections,
 * freshness/profile outcomes, ephemeral source glass, Reader-disabled degradation and
 * captured-target Favorites removal). The DOM scenarios are exposed non-enumerably for
 * tests/test_web_reader_ui.py; tests/test_web_ui_logic.py runs the enumerable ones.
 */
const assert = require("node:assert/strict");
const H = require("./harness.js");
Object.assign(H, require("./identity_scenarios.js").__helpers);
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const Reader = require("../../house_helper/web/static/reader.js");
const Identity = require("../../house_helper/web/static/identity.js");
const { parseShell } = require("./fake_dom.js");

const STATIC = path.join(__dirname, "..", "..", "house_helper", "web", "static");
const SOURCES = {
  identity: fs.readFileSync(path.join(STATIC, "identity.js"), "utf8"),
  storage: fs.readFileSync(path.join(STATIC, "storage.js"), "utf8"),
  reader: fs.readFileSync(path.join(STATIC, "reader.js"), "utf8"),
  logic: fs.readFileSync(path.join(STATIC, "chat-logic.js"), "utf8"),
  app: fs.readFileSync(path.join(STATIC, "app.js"), "utf8"),
};

const CONV_A = H.CONV_A;
const CONV_B = H.CONV_B;
const FAV_1 = H.FAV_1;
const FAV_2 = H.FAV_2;
const LIST_1 = H.LIST_1;
const MARKER_A = H.MARKERS.A;
const MARKER_B = H.MARKERS.B;
const FORMAT = "X-HH-Identity-Format";

let corrSeq = 0;
function corr() {
  corrSeq++;
  return "hh-" + corrSeq.toString(16).padStart(16, "0");
}

function exactError(status, code, extra = {}) {
  const body = {
    detail: code,
    message: H.Logic.CODE_MESSAGES[code] || "Ошибка.",
    retryable: extra.retryable === true,
    correlation_id: corr(),
    ...extra,
  };
  return H.exactJson(status, body);
}

function exactMsg(id, role, text, extra = {}) {
  return { id: String(id), role, text, created_at: H.iso(1), status: "completed", ...extra };
}

function recipeMeasuresBlock({
  conversationId = CONV_A,
  messageId = "2",
  position = 0,
  target = { glass_ml: 250, teaspoon_ml: 5, tablespoon_ml: 15 },
  sourceGlassMl = null,
  sourceGlassRequired = false,
  stepsSourceGlassRequired = false,
  ingredients = [],
  steps = [],
  status = "complete",
} = {}) {
  return {
    schema_version: 2,
    recipe_identity: {
      conversation_id: conversationId,
      message_id: String(messageId),
      position,
    },
    target,
    source_glass_ml: sourceGlassMl,
    source_glass_required: sourceGlassRequired,
    steps_source_glass_required: stepsSourceGlassRequired,
    ingredients,
    steps,
    provenance: { status },
    analysis: { status },
  };
}

function recipeReadBody({
  conversationId = CONV_A,
  messageId = "2",
  position = 0,
  title = "Борщ",
  servings = "4 порции",
  ingredients = [{ name: "свекла", amount: "2 шт." }, { name: "мясо", amount: "500 г" }],
  steps = ["Сварите бульон."],
  measuresStatus = "available",
  measures = null,
  sourceGlassMl = null,
  sourceGlassRequired = false,
} = {}) {
  const body = {
    message_id: String(messageId),
    position,
    title,
    servings,
    ingredients,
    steps,
  };
  if (measuresStatus === "available") {
    body.measures =
      measures ||
      recipeMeasuresBlock({
        conversationId,
        messageId,
        position,
        sourceGlassMl,
        sourceGlassRequired,
      });
    body.measures_status = "available";
  } else {
    body.measures = null;
    body.measures_status = measuresStatus;
  }
  return body;
}

function recipeResponse(options = {}) {
  return H.exactJson(200, recipeReadBody(options));
}

function exactTurnResponse(conversationId, {
  userId = "10",
  assistantId = "11",
  userText = "Как сварить?",
  assistantText = "Сварите бульон.",
  recipes = [],
  replayed = false,
} = {}) {
  const assistant = exactMsg(assistantId, "assistant", assistantText);
  if (recipes.length) assistant.recipes = recipes;
  const body = {
    conversation_id: conversationId,
    user_message: exactMsg(userId, "user", userText),
    assistant_message: assistant,
    truncated: false,
    replayed,
  };
  return H.exactJson(replayed ? 200 : 201, body, replayed ? { "Idempotent-Replayed": "true" } : {});
}

function exactFavoriteSummary(id, messageId, title, recipeIndex, version = 1, createdAt = H.iso(1)) {
  return {
    id,
    title,
    message_id: String(messageId),
    created_at: createdAt,
    kind: "structured",
    recipe_index: recipeIndex,
    version,
  };
}

function exactFavoriteDetail(summary, text = "Борщ: свекла, мясо.") {
  return H.exactJson(200, {
    ...summary,
    text,
    updated_at: H.iso(2),
    notes: null,
    servings: "4 порции",
    ingredients: [{ name: "свекла", amount: "2 шт." }],
    steps: ["Сварите бульон."],
    measures: null,
  });
}

function exactFavoriteList(favorites) {
  return H.exactJson(200, { favorites });
}

function signedInRoutes(env, conversations, histories, marker = MARKER_A) {
  env.net.route("GET", "/auth/me", H.meWithMarker(marker));
  env.net.route("GET", "/api/conversations", H.exactJson(200, { conversations, has_more: false }));
  for (const conversation of conversations) {
    env.net.route(
      "GET",
      new RegExp("/api/conversations/" + conversation.id + "/messages(\\?|$)"),
      histories[conversation.id] || H.exactHistoryBody(conversation.id, [])
    );
  }
  return env;
}

function recipePath(conversationId, messageId, position) {
  return "/api/conversations/" + conversationId + "/messages/" + messageId + "/recipes/" + position;
}

function routeRecipe(env, { conversationId = CONV_A, messageId = "2", position = 0 }, ...responses) {
  if (responses.length === 0) {
    responses = [recipeResponse({ conversationId, messageId, position })];
  }
  return env.net.route("GET", new RegExp(recipePath(conversationId, messageId, position) + "(\\?|$)"), ...responses);
}

function makeReaderEnv(options = {}) {
  const timers = new H.Timers();
  const net = new H.Net();
  const storage = options.storage || new H.Storage();
  const controller = H.Logic.createController({
    fetch: net.fetch,
    storage: options.noStorage ? null : storage,
    crypto: H.fakeCrypto(),
    setTimeout: timers.setTimeout,
    clearTimeout: timers.clearTimeout,
    now: () => timers.now,
    AbortController,
    maxLength: options.maxLength,
    structuredRecipes: options.structuredRecipes === true,
    readerEnabled: options.readerEnabled !== false,
    legacyClient: false,
    assetGeneration: Object.prototype.hasOwnProperty.call(options, "assetGeneration")
      ? options.assetGeneration
      : H.Logic.ASSET_GENERATION,
    onChange: () => {},
    announce: () => {},
  });
  const env = {
    ctl: controller,
    net,
    timers,
    storage,
    view: () => controller.getView(),
    async settle() {
      await controller.idle();
      await H.flush();
      await controller.idle();
      await H.flush();
    },
  };
  net.route("GET", "/api/favorites", options.favorites || exactFavoriteList([]));
  net.route("GET", "/api/shopping-lists", H.exactJson(200, { lists: [] }));
  net.route("GET", "/api/profile", options.profile || H.exactProfileResponse());
  return env;
}

async function bootReader(env, conversations, histories, marker) {
  signedInRoutes(env, conversations, histories, marker);
  await env.ctl.start();
  await env.settle();
  return env;
}

const baseConversation = () => H.conversation(CONV_A, 0, "Диалог");
const recipeThread = () => [
  exactMsg("1", "user", "Приготовь борщ"),
  exactMsg("2", "assistant", "Борщ: свекла, мясо.", { recipes: [{ position: 0, title: "Борщ" }] }),
];

function deferred() {
  let resolve;
  const promise = new Promise((r) => {
    resolve = r;
  });
  return { promise, resolve };
}

// ============================================================================================
// Module-level Reader rules
// ============================================================================================

exports.wp3_reader_module_navigation_bounded_and_consecutive_duplicates_only = async () => {
  const state = Reader.createState();
  const A = Reader.tupleOf(CONV_A, "2", 0, "Борщ");
  const B = Reader.tupleOf(CONV_A, "3", 1, "Уха");
  const C = Reader.tupleOf(CONV_A, "4", 0, "Каша");
  Reader.pushNavigation(state, A);
  Reader.pushNavigation(state, A); // consecutive duplicate suppressed
  assert.equal(state.nav.length, 1);
  Reader.pushNavigation(state, B);
  Reader.pushNavigation(state, A); // deliberate nonconsecutive return is a new entry
  assert.equal(state.nav.length, 3);
  assert.equal(state.nav[2].messageId, "2");
  // Forward truncation: back to B, then a different recipe drops the forward A entry.
  assert.equal(Reader.goBack(state).messageId, "3");
  assert.equal(Reader.goForward(state).messageId, "2");
  assert.equal(Reader.goBack(state).messageId, "3");
  Reader.pushNavigation(state, C);
  assert.deepEqual(
    state.nav.map((entry) => entry.messageId),
    ["2", "3", "4"]
  );
  assert.equal(state.navIndex, 2);
  // Bounded at 20: pushing 21 keeps the newest 20.
  for (let i = 0; i < 25; i++) {
    Reader.pushNavigation(state, Reader.tupleOf(CONV_A, String(100 + i), 0, "Рецепт " + i));
  }
  assert.equal(state.nav.length, Reader.MAX_NAV_ENTRIES);
  assert.equal(state.nav.length, 20);
  assert.equal(state.nav[19].messageId, "124");
  assert.equal(state.nav[0].messageId, "105");
};

exports.wp3_reader_module_pointer_versioned_closed_allowlist_and_scope = async () => {
  const storage = new H.Storage();
  const state = Reader.createState();
  const tuple = Reader.tupleOf(CONV_A, "2", 0, "Борщ");
  const pointer = Reader.pointerFrom(tuple, H.USER_A, Reader.ASSET_GENERATION, H.START);
  assert.deepEqual(Object.keys(pointer).sort(), [
    "asset_generation",
    "captured_at",
    "conversation",
    "message_id",
    "owner",
    "position",
    "v",
  ]);
  // No content, annotations, navigation, source glass or consent may be in the pointer.
  for (const forbidden of ["title", "canonical", "measures", "nav", "sourceGlass", "source_glass_ml", "consent"]) {
    assert.equal(Object.prototype.hasOwnProperty.call(pointer, forbidden), false, forbidden);
  }
  const context = {
    owner: H.USER_A,
    assetGeneration: Reader.ASSET_GENERATION,
    now: H.START + 1000,
    identity: Identity,
    maxAgeMs: Reader.POINTER_MAX_AGE_MS,
  };
  assert.equal(Reader.writePointer(storage, MARKER_A, pointer), true);
  const key = Reader.pointerKey(MARKER_A);
  assert.equal(key.startsWith("hh.reader.v1."), true);
  assert.equal(storage.getItem(Reader.pointerKey(MARKER_B)), null, "continuity-scoped key");
  const found = Reader.readPointer(storage, MARKER_A, context);
  assert.equal(found.state, "ok");
  assert.equal(found.tuple.conversationId, CONV_A);
  assert.equal(found.tuple.messageId, "2");
  // Wrong owner, wrong marker key, wrong asset, expiry, malformed and extra fields fail closed.
  assert.equal(Reader.readPointer(storage, MARKER_A, { ...context, owner: H.USER_B }).state, "invalid");
  assert.equal(Reader.readPointer(storage, MARKER_B, context).state, "absent");
  assert.equal(Reader.readPointer(storage, MARKER_A, { ...context, assetGeneration: "0".repeat(32) }).state, "invalid");
  assert.equal(Reader.readPointer(storage, MARKER_A, { ...context, now: H.START + Reader.POINTER_MAX_AGE_MS + 1000 }).state, "invalid");
  assert.equal(Reader.readPointer(storage, MARKER_A, { ...context, now: H.START - 120000 }).state, "invalid");
  assert.equal(Reader.validatePointer({ ...pointer, v: 2 }, context).ok, false);
  assert.equal(Reader.validatePointer({ ...pointer, extra: true }, context).ok, false);
  storage.setItem(key, "{not json");
  assert.equal(Reader.readPointer(storage, MARKER_A, context).state, "invalid");
  assert.equal(Reader.clearPointer(storage, MARKER_A), true);
  assert.equal(Reader.readPointer(storage, MARKER_A, context).state, "absent");
};

exports.wp3_reader_module_consent_pre_reset_equality_and_post_reset_validation = async () => {
  // Pre-reset is recipe.message_id <= reset_boundary, the equality included.
  assert.equal(Reader.isPreReset("64", "64", Identity), true);
  assert.equal(Reader.isPreReset("63", "64", Identity), true);
  assert.equal(Reader.isPreReset("65", "64", Identity), false);
  assert.equal(Reader.isPreReset("9007199254740993", "9007199254740992", Identity), false);
  assert.equal(Reader.isPreReset("01", "1", Identity), null);
  const tuple = Reader.tupleOf(CONV_A, "64", 1, "Борщ");
  const consent = { message_id: "64", position: 1, reset_boundary: "64" };
  assert.equal(Reader.consentMatches(consent, tuple, "64", Identity), true);
  // A post-reset recipe with a supplied consent still validates the exact tuple and boundary.
  const postTuple = Reader.tupleOf(CONV_A, "90", 1, "Борщ");
  assert.equal(Reader.isPreReset("90", "64", Identity), false);
  assert.equal(Reader.consentMatches({ ...consent, message_id: "90" }, postTuple, "64", Identity), true);
  assert.equal(Reader.consentMatches({ ...consent, message_id: "90" }, postTuple, "70", Identity), false, "stale boundary refused");
  assert.equal(Reader.consentMatches({ ...consent, message_id: "91" }, postTuple, "64", Identity), false, "tuple mismatch refused");
  assert.equal(Reader.consentMatches({ ...consent, position: 2 }, postTuple, "64", Identity), false);
  assert.equal(Reader.consentMatches({ ...consent, reset_boundary: "064" }, postTuple, "64", Identity), false);
  assert.equal(Reader.consentMatches({ message_id: "90", position: 1, reset_boundary: "64", extra: 1 }, postTuple, "64", Identity), false);
};

exports.wp3_reader_module_source_glass_and_bindable_boundary = async () => {
  assert.deepEqual(Reader.normalizeGlass("300"), { ok: true, value: 300 });
  assert.deepEqual(Reader.normalizeGlass(50), { ok: true, value: 50 });
  assert.deepEqual(Reader.normalizeGlass(1000), { ok: true, value: 1000 });
  assert.deepEqual(Reader.normalizeGlass(null), { ok: true, value: null });
  for (const bad of ["49", "1001", "0", "-1", "250.5", "abc", ""]) {
    assert.equal(Reader.normalizeGlass(bad).ok, false, bad);
  }
  // No default: a fresh state has no chosen source glass.
  assert.equal(Reader.createState().sourceGlass, null);
  const readableButNotBindable = Reader.tupleOf(CONV_A, "9007199254740992", 0, "Большой");
  assert.equal(Reader.validTuple(readableButNotBindable, Identity), true);
  assert.deepEqual(Reader.bindable(readableButNotBindable, Identity), { ok: false, reason: "unrepresentable" });
  const bindable = Reader.tupleOf(CONV_A, "9007199254740991", 0, "Граница");
  assert.deepEqual(Reader.bindable(bindable, Identity), { ok: true, reason: null });
  const state = Reader.createState();
  const check = Reader.selectIntent(state, readableButNotBindable, Identity);
  assert.equal(check.ok, false);
  assert.equal(state.engaged, false);
  assert.equal(state.boundary, "unrepresentable");
};

// ============================================================================================
// Controller: opening, canonical first, navigation
// ============================================================================================

exports.wp3_reader_opens_canonical_and_measures_without_any_write = async () => {
  const env = makeReaderEnv();
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  routeRecipe(env, { messageId: "2", position: 0 });

  const result = await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();

  assert.equal(result.ok, true);
  const view = env.view();
  assert.equal(view.reader.enabled, true);
  assert.equal(view.reader.open, true);
  assert.equal(view.reader.visible, true);
  assert.equal(view.reader.status, "ready");
  assert.equal(view.reader.canonical.title, "Борщ");
  assert.deepEqual(view.reader.canonical.ingredients, [
    { name: "свекла", amount: "2 шт." },
    { name: "мясо", amount: "500 г" },
  ]);
  assert.equal(view.reader.annotationsStatus, "available");
  assert.notEqual(view.reader.measures, null);
  assert.equal(view.reader.sourceGlass, null, "no source glass is assumed by default");
  const reads = env.net.requests("GET", recipePath(CONV_A, "2", 0));
  assert.equal(reads.length, 1);
  assert.match(reads[0].url, /\?measures=1$/);
  assert.equal(reads[0].headers[FORMAT.toLowerCase()], H.CONTINUITY_TOKEN);
  // Opening a recipe is read-only: no POST, PATCH or DELETE anywhere.
  assert.equal(env.net.log.filter((r) => r.method !== "GET").length, 0);
  // The composer intent is now the exact opened tuple (future intent only).
  assert.equal(view.reader.intent.present, true);
  assert.equal(view.reader.intent.engaged, true);
  assert.equal(view.composer.context.present, true);
  assert.equal(view.composer.context.engaged, true);
  assert.ok(view.composer.context.label.includes("Борщ"));
  // Closing and navigation controls never write either.
  await env.ctl.closeReader();
  await env.settle();
  assert.equal(env.view().reader.open, false);
  assert.equal(env.view().reader.visible, false);
  assert.equal(env.net.log.filter((r) => r.method !== "GET").length, 0);
};

exports.wp3_reader_navigation_forward_truncation_revalidation_and_unavailable = async () => {
  const env = makeReaderEnv();
  const thread = [
    exactMsg("1", "user", "Приготовь"),
    exactMsg("2", "assistant", "Борщ", { recipes: [{ position: 0, title: "Борщ" }] }),
    exactMsg("3", "assistant", "Уха", { recipes: [{ position: 1, title: "Уха" }] }),
  ];
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, thread) });
  routeRecipe(env, { messageId: "2", position: 0 }, recipeResponse({ messageId: "2", position: 0, title: "Борщ" }));
  routeRecipe(env, { messageId: "3", position: 1 }, recipeResponse({ messageId: "3", position: 1, title: "Уха" }));

  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  await env.ctl.openReader(CONV_A, "3", 1, "Уха");
  await env.settle();
  let view = env.view();
  assert.equal(view.reader.nav.count, 2);
  assert.equal(view.reader.nav.canBack, true);
  assert.equal(view.reader.title, "Уха");

  // Back revalidates with a fresh GET Recipe Read; the unavailable entry is not substituted.
  routeRecipe(env, { messageId: "2", position: 0 }, exactError(404, "recipe_not_found"));
  await env.ctl.readerBack();
  await env.settle();
  view = env.view();
  assert.equal(view.reader.tuple.messageId, "2");
  assert.equal(view.reader.status, "gone");
  assert.equal(view.reader.canonical, null);
  assert.equal(view.reader.nav.count, 2, "the entry stays in the bounded history");
  assert.equal(view.reader.nav.index, 0);

  // A deliberate nonconsecutive return creates a new entry; forward entries are truncated.
  await env.ctl.openReader(CONV_A, "3", 1, "Уха");
  await env.settle();
  view = env.view();
  assert.equal(view.reader.nav.count, 2, "the forward entry was truncated and the return re-added");
  assert.equal(view.reader.nav.index, 1);
  assert.equal(view.reader.tuple.position, 1);
  // A deliberate nonconsecutive return to the earlier recipe is a new valid entry.
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  view = env.view();
  assert.equal(view.reader.nav.count, 3);
  assert.equal(view.reader.nav.entries[2].current, true);
  assert.equal(view.reader.nav.index, 2);
  assert.equal(view.reader.tuple.position, 0);
  // All navigation is read-only.
  assert.equal(env.net.log.filter((r) => r.method !== "GET").length, 0);
};

// ============================================================================================
// Controller: bound composer, recipe- key and consent
// ============================================================================================

exports.wp3_reader_bound_composer_exact_tuple_recipe_key_and_disengage = async () => {
  const env = makeReaderEnv();
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  routeRecipe(env, { messageId: "2", position: 0 });
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  env.net.route(
    "POST",
    "/api/conversations/" + CONV_A + "/messages",
    exactTurnResponse(CONV_A, { userId: "10", assistantId: "11", userText: "Как сварить?" })
  );
  const result = await env.ctl.send("  Как сварить?  ");
  await env.settle();
  assert.equal(result.ok, true);
  const posts = env.net.requests("POST", "/api/conversations/" + CONV_A + "/messages");
  assert.equal(posts.length, 1);
  const key = posts[0].headers["idempotency-key"];
  assert.equal(key.startsWith("recipe-"), true);
  // The body carries the exact captured tuple and no owner.
  assert.deepEqual(posts[0].body.recipe, { message_id: "2", position: 0 });
  assert.equal(posts[0].body.consent, undefined);
  assert.equal(JSON.stringify(posts[0].body).includes("principal"), false);
  assert.equal(Object.prototype.hasOwnProperty.call(posts[0].body, "owner"), false);
  // The pending bound turn is marked bound with the immutable selection.
  const state = env.ctl._state();
  assert.equal(state.reader.open, true, "the conversation does not close the Reader");

  // Disengage: the composer is ordinary (distinct message, no recipe reference, web- key).
  env.ctl.disengageReaderIntent();
  await env.settle();
  assert.equal(env.view().composer.context.engaged, false);
  assert.equal(env.view().composer.context.action, "reengage");
  env.net.route(
    "POST",
    "/api/conversations/" + CONV_A + "/messages",
    exactTurnResponse(CONV_A, { userId: "12", assistantId: "13", userText: "Обычный вопрос" })
  );
  const ordinary = await env.ctl.send("Обычный вопрос");
  await env.settle();
  assert.equal(ordinary.ok, true);
  const allPosts = env.net.requests("POST", "/api/conversations/" + CONV_A + "/messages");
  assert.equal(allPosts.length, 2);
  assert.equal(allPosts[1].body.recipe, undefined);
  assert.equal(allPosts[1].headers["idempotency-key"].startsWith("web-"), true);

  // Re-engage restores the future intent.
  const re = env.ctl.reengageReaderIntent();
  assert.equal(re.ok, true);
  assert.equal(env.view().composer.context.engaged, true);

  // Another conversation closes the Reader and clears source glass/intent.
  routeRecipe(env, { conversationId: CONV_B, messageId: "2", position: 0 });
  await env.ctl.selectConversation(CONV_B);
  await env.settle();
  assert.equal(env.view().reader.open, false);
  assert.equal(env.view().composer.context.present, false);
};

exports.wp3_reader_consent_same_key_correction_and_no_silent_refresh = async () => {
  const env = makeReaderEnv();
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  routeRecipe(env, { messageId: "2", position: 0 });
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();

  // First dispatch: definitive pre-acceptance refusal with the boundary (equality is pre-reset).
  env.net.route(
    "POST",
    "/api/conversations/" + CONV_A + "/messages",
    exactError(409, "recipe_consent_required", { reset_boundary: "2" })
  );
  const first = await env.ctl.send("Как сварить?");
  await env.settle();
  assert.equal(first.ok, true);
  let view = env.view();
  assert.equal(view.composer.consent !== null, true);
  assert.equal(view.composer.consent.stale, false);
  assert.match(view.composer.consent.text, /подтвердите/i);
  assert.equal(view.composer.locked, true, "the composer waits for the explicit consent");
  let posts = env.net.requests("POST", "/api/conversations/" + CONV_A + "/messages");
  assert.equal(posts.length, 1);
  const key = posts[0].headers["idempotency-key"];
  assert.equal(key.startsWith("recipe-"), true);
  assert.equal(env.net.requests("POST", "/api/conversations/" + CONV_A + "/messages").length, 1, "no automatic resend");
  // The composer refuses another question while the consent prompt is open.
  assert.equal((await env.ctl.send("Другой вопрос")).reason, "consent_pending");

  // Confirm: same key, same text, exact tuple and boundary. Server says stale with a new boundary.
  env.net.route(
    "POST",
    "/api/conversations/" + CONV_A + "/messages",
    exactError(409, "recipe_consent_stale", { reset_boundary: "3" })
  );
  const confirmed = await env.ctl.confirmReaderConsent();
  await env.settle();
  assert.equal(confirmed.ok, true);
  posts = env.net.requests("POST", "/api/conversations/" + CONV_A + "/messages");
  assert.equal(posts.length, 2);
  assert.equal(posts[1].headers["idempotency-key"], key, "same marked key after a definitive pre-acceptance refusal");
  assert.equal(posts[1].body.text, "Как сварить?");
  assert.deepEqual(posts[1].body.recipe, { message_id: "2", position: 0 });
  assert.deepEqual(posts[1].body.consent, { message_id: "2", position: 0, reset_boundary: "2" });
  assert.equal(posts[1].body.identity_format, H.CONTINUITY_TOKEN);
  // A stale consent is refused and never silently refreshed: the prompt asks again with the new boundary.
  view = env.view();
  assert.equal(view.composer.consent.stale, true);
  assert.match(view.composer.consent.text, /изменился/i);
  assert.equal(env.net.requests("POST", "/api/conversations/" + CONV_A + "/messages").length, 2, "no automatic refresh");

  // Confirm with the current boundary: same key again, accepted.
  env.net.route(
    "POST",
    "/api/conversations/" + CONV_A + "/messages",
    exactTurnResponse(CONV_A, { userId: "10", assistantId: "11", userText: "Как сварить?" })
  );
  const accepted = await env.ctl.confirmReaderConsent();
  await env.settle();
  assert.equal(accepted.ok, true);
  posts = env.net.requests("POST", "/api/conversations/" + CONV_A + "/messages");
  assert.equal(posts.length, 3);
  assert.equal(posts[2].headers["idempotency-key"], key);
  assert.deepEqual(posts[2].body.consent, { message_id: "2", position: 0, reset_boundary: "3" });
  assert.equal(env.view().composer.consent, null);
  assert.equal(env.net.requests("POST", "/api/conversations/" + CONV_A + "/messages").length, 3, "accepted terminal turn is not resent");

  // Cancel returns the question text and sends nothing.
  env.ctl.disengageReaderIntent();
  env.ctl.reengageReaderIntent();
  env.net.route(
    "POST",
    "/api/conversations/" + CONV_A + "/messages",
    exactError(409, "recipe_consent_required", { reset_boundary: "3" })
  );
  await env.ctl.send("Отменить вопрос");
  await env.settle();
  assert.notEqual(env.view().composer.consent, null);
  const before = env.net.log.length;
  const returned = env.ctl.cancelReaderConsent();
  assert.equal(returned, "Отменить вопрос");
  assert.equal(env.view().composer.consent, null);
  assert.equal(env.net.log.length, before, "cancelling sends nothing");
  // A distinct ordinary submission after the cancellation uses a fresh ordinary identity,
  // never the recipe key and never a silent bound-to-ordinary conversion.
  env.ctl.disengageReaderIntent();
  env.net.route(
    "POST",
    "/api/conversations/" + CONV_A + "/messages",
    exactTurnResponse(CONV_A, { userId: "30", assistantId: "31", userText: "Обычный вопрос" })
  );
  await env.ctl.send("Обычный вопрос");
  await env.settle();
  const ordinaryPosts = env.net.requests("POST", "/api/conversations/" + CONV_A + "/messages");
  const last = ordinaryPosts[ordinaryPosts.length - 1];
  assert.equal(last.headers["idempotency-key"].startsWith("web-"), true);
  assert.notEqual(last.headers["idempotency-key"], key);
  assert.equal(last.body.recipe, undefined);
};

exports.wp3_reader_unrepresentable_boundary_is_readable_not_bindable = async () => {
  const env = makeReaderEnv();
  const bigId = "9007199254740992";
  const thread = [
    exactMsg("1", "user", "Приготовь"),
    exactMsg(bigId, "assistant", "Огромный", { recipes: [{ position: 0, title: "Огромный" }] }),
  ];
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, thread) });
  routeRecipe(env, { messageId: bigId, position: 0 }, recipeResponse({ messageId: bigId, position: 0, title: "Огромный" }));
  await env.ctl.openReader(CONV_A, bigId, 0, "Огромный");
  await env.settle();
  const view = env.view();
  assert.equal(view.reader.status, "ready");
  assert.equal(view.reader.canonical.title, "Огромный");
  assert.equal(view.reader.intent.boundary, "unrepresentable");
  assert.equal(view.reader.intent.engaged, false);
  assert.match(view.composer.context.label, /слишком велика|нельзя/i);
  // An ordinary message still goes out as ordinary (reader cannot bind this tuple).
  env.net.route(
    "POST",
    "/api/conversations/" + CONV_A + "/messages",
    exactTurnResponse(CONV_A, { userId: "10", assistantId: "11", userText: "Обычный" })
  );
  await env.ctl.send("Обычный");
  await env.settle();
  const post = env.net.requests("POST", "/api/conversations/" + CONV_A + "/messages")[0];
  assert.equal(post.body.recipe, undefined);
  assert.equal(post.headers["idempotency-key"].startsWith("web-"), true);
};

// ============================================================================================
// Controller: freshness, degradation
// ============================================================================================

exports.wp3_reader_a_b_a_stale_response_and_annotation_gates = async () => {
  const env = makeReaderEnv();
  const thread = [
    exactMsg("1", "user", "Приготовь"),
    exactMsg("2", "assistant", "Борщ", { recipes: [{ position: 0, title: "Борщ" }] }),
    exactMsg("3", "assistant", "Уха", { recipes: [{ position: 1, title: "Уха" }] }),
  ];
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, thread) });
  const slowA = deferred();
  let aCalls = 0;
  routeRecipe(env, { messageId: "2", position: 0 }, async () => {
    aCalls++;
    if (aCalls === 1) {
      await slowA.promise;
      return recipeResponse({ messageId: "2", position: 0, title: "Борщ (старый)" });
    }
    return recipeResponse({ messageId: "2", position: 0, title: "Борщ (новый)" });
  });
  routeRecipe(env, { messageId: "3", position: 1 }, recipeResponse({ messageId: "3", position: 1, title: "Уха" }));

  env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await H.flush();
  await env.ctl.openReader(CONV_A, "3", 1, "Уха");
  await H.flush();
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await H.flush();
  assert.equal(env.view().reader.title, "Борщ (новый)");
  // The slow A response from the first A viewing arrives late and changes nothing.
  slowA.resolve();
  await env.settle();
  assert.equal(env.view().reader.title, "Борщ (новый)");
  assert.equal(env.view().reader.annotationsStatus, "available");
};

exports.wp3_reader_canonical_survives_bad_annotations_and_degradation_is_distinct = async () => {
  // Invalid annotation binding: canonical retained, annotations discarded.
  const env = makeReaderEnv();
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  const wrongBinding = recipeReadBody({
    title: "Борщ",
    measures: recipeMeasuresBlock({ conversationId: CONV_B, messageId: "2", position: 0 }),
  });
  routeRecipe(env, { messageId: "2", position: 0 }, H.exactJson(200, wrongBinding));
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  let view = env.view();
  assert.equal(view.reader.status, "ready");
  assert.equal(view.reader.canonical.title, "Борщ");
  assert.equal(view.reader.measures, null);
  assert.equal(view.reader.annotationsStatus, "invalid");

  // composition_failed: canonical kept, annotations failed explicitly.
  env.net.route("GET", new RegExp(recipePath(CONV_A, "2", 0) + "(\\?|$)"), recipeResponse({ measuresStatus: "composition_failed" }));
  await env.ctl.reloadReader();
  await env.settle();
  view = env.view();
  assert.equal(view.reader.canonical.title, "Борщ");
  assert.equal(view.reader.measures, null);
  assert.equal(view.reader.annotationsStatus, "composition_failed");
  assert.match(view.reader.notice.text, /пересчет|количества/i);
  assert.equal(view.reader.intent.engaged, true, "composition_failed does not deactivate the Reader");

  // reader_disabled: canonical remains accessible, Reader/intent deactivated.
  env.net.route("GET", new RegExp(recipePath(CONV_A, "2", 0) + "(\\?|$)"), recipeResponse({ measuresStatus: "reader_disabled" }));
  await env.ctl.reloadReader();
  await env.settle();
  view = env.view();
  assert.equal(view.reader.canonical.title, "Борщ", "canonical access remains");
  assert.equal(view.reader.deactivated, true);
  assert.equal(view.reader.measures, null);
  assert.equal(view.reader.annotationsStatus, "reader_disabled");
  assert.equal(view.reader.intent.engaged, false);
  assert.equal(view.composer.context.engaged, false);
  assert.equal(view.reader.sourceGlass, null);

  // Hard error is distinct: no canonical substituted, retry offered.
  await env.ctl.closeReader();
  await env.settle();
  env.net.route("GET", new RegExp(recipePath(CONV_A, "2", 0) + "(\\?|$)"), H.json(503, { detail: "service_unavailable", message: "Сервис временно недоступен.", retryable: true, correlation_id: corr() }, { "X-HH-Identity-Format-Applied": H.CONTINUITY_TOKEN }));
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  view = env.view();
  assert.equal(view.reader.status, "error");
  assert.equal(view.reader.canonical, null);
  assert.ok(view.reader.error.text.length > 0);

  // A malformed top-level response (missing measures_status / wrong shape) is discarded:
  // no canonical from it is accepted and no substitution is made.
  await env.ctl.closeReader();
  await env.settle();
  env.net.route(
    "GET",
    new RegExp(recipePath(CONV_A, "2", 0) + "(\\?|$)"),
    H.exactJson(200, {
      message_id: "2",
      position: 0,
      title: "Чужой",
      servings: "1",
      ingredients: [{ name: "x", amount: "1" }],
      steps: [],
    })
  );
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  view = env.view();
  assert.equal(view.reader.status, "error");
  assert.equal(view.reader.canonical, null);
  assert.equal(view.reader.title, "Борщ", "the malformed response never replaces the selected title");
};

exports.wp3_reader_source_glass_ephemeral_recalc_and_cleared = async () => {
  const env = makeReaderEnv();
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  const withGlass = (glass) =>
    recipeResponse({
      messageId: "2",
      position: 0,
      sourceGlassMl: glass,
      measures: recipeMeasuresBlock({
        messageId: "2",
        position: 0,
        sourceGlassMl: glass,
        sourceGlassRequired: glass === null,
      }),
    });
  routeRecipe(env, { messageId: "2", position: 0 }, withGlass(null), withGlass(200), withGlass(300), (req) => {
    const match = /source_glass_ml=(\d+)/.exec(req.url);
    return withGlass(match ? Number(match[1]) : null);
  });
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  let view = env.view();
  assert.equal(view.reader.sourceGlass, null, "no default glass");
  assert.equal(view.reader.measures.sourceGlassRequired, true);
  const getCount = () => env.net.requests("GET", recipePath(CONV_A, "2", 0)).length;
  const before = getCount();
  assert.equal((await env.ctl.setReaderGlass("49")).reason, "invalid");
  assert.equal(getCount(), before, "an invalid volume sends nothing and mutates nothing");
  const chosen = await env.ctl.setReaderGlass("200");
  await env.settle();
  assert.equal(chosen.ok, true);
  view = env.view();
  assert.equal(view.reader.sourceGlass, 200);
  assert.match(env.net.requests("GET", recipePath(CONV_A, "2", 0)).pop().url, /source_glass_ml=200/);
  // The answer's echo is required: a block echoing another capacity is stale, canonical kept.
  const echoedWrong = recipeResponse({
    messageId: "2",
    position: 0,
    measures: recipeMeasuresBlock({ messageId: "2", position: 0, sourceGlassMl: 250, sourceGlassRequired: true }),
  });
  env.net.route("GET", new RegExp(recipePath(CONV_A, "2", 0) + "(\\?|$)"), echoedWrong);
  const mismatch = await env.ctl.setReaderGlass("300");
  await env.settle();
  assert.equal(mismatch.ok, false);
  view = env.view();
  assert.equal(view.reader.canonical.title, "Борщ");
  assert.equal(view.reader.sourceGlass, 200, "the confirmed choice stays");

  // No mutation anywhere: source glass is a presentation-only GET parameter.
  assert.equal(env.net.log.filter((r) => r.method !== "GET").length, 0);

  // Close clears the source glass (and nothing is persisted).
  await env.ctl.closeReader();
  await env.settle();
  assert.equal(env.view().reader.sourceGlass, null);
  for (const key of Object.keys(env.storage.data)) {
    assert.equal(key.includes("glass"), false, key);
  }
};

exports.wp3_reader_pointer_restores_only_after_continuity_and_owner = async () => {
  const storage = new H.Storage();
  const first = makeReaderEnv({ storage });
  await bootReader(first, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  routeRecipe(first, { messageId: "2", position: 0 });
  await first.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await first.settle();
  const pointerKey = Reader.pointerKey(MARKER_A);
  const raw = storage.getItem(pointerKey);
  assert.ok(raw, "a pointer is written for the active recipe");
  const pointer = JSON.parse(raw);
  assert.equal(pointer.v, 1);
  assert.equal(pointer.conversation, CONV_A);
  assert.equal(pointer.message_id, "2");
  assert.equal(pointer.position, 0);
  assert.equal(Object.keys(pointer).length, 7, "closed pointer allowlist, no content or annotations");
  assert.equal("title" in pointer || "canonical" in pointer || "measures" in pointer, false);

  // Cold F5 with the same marker: the pointer restores only after the accepted marker opens the gate.
  const second = makeReaderEnv({ storage });
  routeRecipe(second, { messageId: "2", position: 0 });
  await bootReader(second, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  await second.settle();
  assert.equal(second.view().reader.open, true, "matching pointer restored after continuity");
  assert.equal(second.view().reader.canonical.title, "Борщ");
  assert.equal(second.net.log.filter((r) => r.method !== "GET").length, 0, "restoration writes nothing");

  // Another marker generation never reads that pointer.
  const third = makeReaderEnv({ storage });
  routeRecipe(third, { messageId: "2", position: 0 });
  await bootReader(third, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) }, MARKER_B);
  await third.settle();
  assert.equal(third.view().reader.open, false);

  // Another owner's pointer is not restored.
  const other = new H.Storage();
  other.setItem(
    pointerKey,
    JSON.stringify({ ...pointer, owner: H.USER_B })
  );
  const fourth = makeReaderEnv({ storage: other });
  await bootReader(fourth, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  await fourth.settle();
  assert.equal(fourth.view().reader.open, false);
  assert.ok(other.getItem(pointerKey), "a failed validation does not destructively delete");

  // Closing clears the pointer.
  await second.ctl.closeReader();
  await second.settle();
  assert.equal(storage.getItem(pointerKey), null);
  // Reopening writes it again; an explicit logout clears it immediately (no content kept).
  routeRecipe(second, { messageId: "2", position: 0 });
  await second.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await second.settle();
  assert.ok(storage.getItem(pointerKey));
  second.net.route("POST", "/auth/logout", { kind: "empty", status: 204 });
  await second.ctl.logout();
  await second.settle();
  assert.equal(storage.getItem(pointerKey), null);
};

exports.wp3_reader_freshness_profile_outcomes_and_resume = async () => {
  const env = makeReaderEnv();
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  routeRecipe(env, { messageId: "2", position: 0 });
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  assert.equal(env.view().reader.annotationsStatus, "available");

  // Validated profile save: revision advances, old annotations are rejected and recalculated.
  env.net.route("PATCH", "/api/profile", H.exactJson(200, {
    display_name: "Елена",
    text_size: "normal",
    measures: H.profileMeasures({ glass_ml: 300 }),
    login_methods: [H.loginMethod("telegram")],
  }));
  env.net.route("GET", "/api/profile", H.exactJson(200, {
    display_name: "Елена",
    text_size: "normal",
    measures: H.profileMeasures({ glass_ml: 300 }),
    login_methods: [H.loginMethod("telegram")],
  }));
  routeRecipe(env, { messageId: "2", position: 0 }, recipeResponse({
    messageId: "2", position: 0,
    measures: recipeMeasuresBlock({ messageId: "2", position: 0, target: { glass_ml: 300, teaspoon_ml: 5, tablespoon_ml: 15 } }),
  }));
  env.ctl.beginProfileEdit();
  const saved = await env.ctl.saveProfile({
    displayName: "Елена",
    textSize: "normal",
    measures: { glass_ml: "300", teaspoon_ml: "", tablespoon_ml: "" },
  });
  await env.settle();
  assert.equal(saved.ok, true);
  const recipes = env.net.requests("GET", recipePath(CONV_A, "2", 0));
  assert.equal(recipes.length >= 2, true);
  assert.equal(env.view().reader.annotationsStatus, "available");

  // Definitive pre-write rejection preserves still-valid annotations (no revision advance).
  env.net.route("PATCH", "/api/profile", exactError(400, "invalid_measure"));
  env.ctl.beginProfileEdit();
  const rejected = await env.ctl.saveProfile({
    displayName: "Елена",
    textSize: "normal",
    measures: { glass_ml: "350", teaspoon_ml: "", tablespoon_ml: "" },
  });
  await env.settle();
  assert.equal(rejected.ok, false);
  assert.equal(rejected.reason, "rejected");
  assert.equal(env.net.requests("PATCH", "/api/profile").length, 2, "the server answered the valid draft with a refusal");
  assert.equal(env.view().reader.measures !== null, true, "still-valid annotations preserved");
  assert.equal(env.view().reader.annotationsStatus, "available");

  // Ambiguous save fences annotations until the authoritative read reconciles them.
  env.net.route("PATCH", "/api/profile", H.json(503, { detail: "service_unavailable", message: "Сервис временно недоступен.", retryable: true, correlation_id: corr() }, { "X-HH-Identity-Format-Applied": H.CONTINUITY_TOKEN }));
  let releaseProfile;
  const profileGate = new Promise((resolve) => {
    releaseProfile = resolve;
  });
  env.net.route("GET", "/api/profile", async () => {
    await profileGate;
    return H.exactJson(200, {
      display_name: "Елена",
      text_size: "normal",
      measures: H.profileMeasures({ glass_ml: 300 }),
      login_methods: [H.loginMethod("telegram")],
    });
  });
  routeRecipe(env, { messageId: "2", position: 0 }, recipeResponse({
    messageId: "2", position: 0,
    measures: recipeMeasuresBlock({ messageId: "2", position: 0, target: { glass_ml: 300, teaspoon_ml: 5, tablespoon_ml: 15 } }),
  }));
  env.ctl.beginProfileEdit();
  const ambiguous = await env.ctl.saveProfile({
    displayName: "Елена",
    textSize: "normal",
    measures: { glass_ml: "400", teaspoon_ml: "", tablespoon_ml: "" },
  });
  await H.flush();
  assert.equal(ambiguous.ok, false);
  let view = env.view();
  assert.equal(view.reader.annotationsStatus, "fenced");
  assert.equal(view.reader.measures, null, "potentially stale hints are not presented as confirmed");
  releaseProfile();
  await env.settle();
  view = env.view();
  assert.equal(view.reader.annotationsStatus, "available", "authoritative reconciliation recalculates");
  assert.notEqual(view.reader.measures, null);

  // Resume/background return: bounded revalidation (one profile GET and one recipe GET).
  env.net.route("GET", "/api/profile", H.exactJson(200, {
    display_name: "Елена",
    text_size: "normal",
    measures: H.profileMeasures({ glass_ml: 300 }),
    login_methods: [H.loginMethod("telegram")],
  }));
  routeRecipe(env, { messageId: "2", position: 0 }, recipeResponse({
    messageId: "2", position: 0,
    measures: recipeMeasuresBlock({ messageId: "2", position: 0, target: { glass_ml: 300, teaspoon_ml: 5, tablespoon_ml: 15 } }),
  }));
  const beforeProfile = env.net.requests("GET", "/api/profile").length;
  const beforeRecipe = env.net.requests("GET", recipePath(CONV_A, "2", 0)).length;
  env.ctl.recheck();
  await env.settle();
  assert.equal(env.net.requests("GET", "/api/profile").length, beforeProfile + 1);
  assert.equal(env.net.requests("GET", recipePath(CONV_A, "2", 0)).length, beforeRecipe + 1);
  assert.equal(env.view().reader.annotationsStatus, "available");
};

// ============================================================================================
// Controller: Reader-disabled bound refusal
// ============================================================================================

exports.wp3_reader_bound_admission_disabled_deactivates_intent_and_keeps_chat = async () => {
  const env = makeReaderEnv();
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  routeRecipe(env, { messageId: "2", position: 0 });
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  env.net.route(
    "POST",
    "/api/conversations/" + CONV_A + "/messages",
    exactError(409, "recipe_reader_disabled")
  );
  await env.ctl.send("Как сварить?");
  await env.settle();
  let view = env.view();
  assert.equal(view.reader.deactivated, true);
  assert.equal(view.reader.intent.engaged, false);
  assert.equal(view.reader.canonical.title, "Борщ", "canonical access remains");
  assert.equal(view.composer.context.engaged, false);
  // Ordinary chat still works.
  env.net.route(
    "POST",
    "/api/conversations/" + CONV_A + "/messages",
    exactTurnResponse(CONV_A, { userId: "20", assistantId: "21", userText: "Привет" })
  );
  await env.ctl.send("Привет");
  await env.settle();
  const posts = env.net.requests("POST", "/api/conversations/" + CONV_A + "/messages");
  assert.equal(posts.length, 2);
  assert.equal(posts[1].body.recipe, undefined);
  assert.equal(posts[1].headers["idempotency-key"].startsWith("web-"), true);
};

// ============================================================================================
// Controller: Favorites removal captured target
// ============================================================================================

exports.wp3_reader_favorite_removal_captured_target_and_stale_invalidation = async () => {
  const fav = exactFavoriteSummary(FAV_1, "2", "Борщ", 0, 2);
  const adjacent = exactFavoriteSummary(FAV_2, "2", "Уха", 1, 1);
  const env = makeReaderEnv({ favorites: exactFavoriteList([fav, adjacent]) });
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  env.net.route("GET", "/api/favorites/" + FAV_1, exactFavoriteDetail(fav));
  routeRecipe(env, { messageId: "2", position: 0 });
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  let view = env.view();
  assert.equal(view.reader.savedFavorite.state, "saved");
  assert.equal(view.reader.savedFavorite.id, FAV_1);

  // Ask captures the verified UUID/source/version; nothing is deleted yet.
  assert.equal(env.ctl.askReaderRemoveFavorite(), true);
  await env.settle();
  assert.equal(env.net.requests("DELETE", /.*/).length, 0);
  const captured = env.ctl._state().favorites.removing.captured;
  assert.equal(captured.favoriteId, FAV_1);
  assert.equal(captured.version, 2);
  assert.deepEqual(captured.source, { kind: "structured", message_id: "2", recipe_index: 0 });

  // The saved copy is edited in place (same UUID, version incremented): old confirmation invalidated.
  const edited = exactFavoriteSummary(FAV_1, "2", "Борщ", 0, 3);
  env.net.route("GET", "/api/favorites", exactFavoriteList([edited, adjacent]));
  await env.ctl.reloadFavorites();
  await env.settle();
  const refused = await env.ctl.removeFavorite();
  await env.settle();
  assert.equal(refused.ok, false);
  assert.equal(env.net.requests("DELETE", /.*/).length, 0, "deletion withheld for a changed copy");
  assert.notEqual(env.view().reader.removeNotice, null);
  assert.match(env.view().reader.removeNotice.text, /изменился|подтверждается/i);
  assert.equal(env.net.requests("GET", "/api/favorites/" + FAV_1).length, 0, "the cached change already invalidated it");

  // Fresh confirmation on the current verified copy reads that captured UUID before the
  // DELETE and deletes only the captured UUID.
  env.net.route("GET", "/api/favorites/" + FAV_1, exactFavoriteDetail(edited));
  assert.equal(env.ctl.askReaderRemoveFavorite(), false);
  await env.ctl.openFavorite(FAV_1);
  assert.equal(env.ctl.askRemoveFavorite(FAV_1), true);
  await env.settle();
  env.net.route("DELETE", "/api/favorites/s2~" + FAV_1, exactError(404, "favorite_not_found"));
  const removed = await env.ctl.removeFavorite();
  await env.settle();
  assert.equal(removed.ok, true);
  assert.equal(env.net.requests("GET", "/api/favorites/" + FAV_1).length, 2, "review and preflight read the current version");
  const deletes = env.net.requests("DELETE", /.*/);
  assert.equal(deletes.length, 1);
  assert.equal(deletes[0].url, "/api/favorites/s2~" + FAV_1, "the captured UUID, never the neighboring recipe");
  assert.equal(env.net.requests("DELETE", new RegExp(FAV_2 + "$")).length, 0);
};

exports.wp3_reader_favorite_removal_unknown_outcome_reconciles_only_captured_uuid = async () => {
  const fav = exactFavoriteSummary(FAV_1, "2", "Борщ", 0, 2);
  const env = makeReaderEnv({ favorites: exactFavoriteList([fav]) });
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  routeRecipe(env, { messageId: "2", position: 0 });
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  env.ctl.askReaderRemoveFavorite();
  await env.settle();
  env.net.route("DELETE", "/api/favorites/s2~" + FAV_1, H.json(503, { detail: "service_unavailable", message: "Сервис временно недоступен.", retryable: true, correlation_id: corr() }, { "X-HH-Identity-Format-Applied": H.CONTINUITY_TOKEN }));
  // Preflight verifies the captured copy; the unknown DELETE is then reconciled only
  // against the captured UUID, which answers 404 (gone).
  env.net.route(
    "GET",
    "/api/favorites/" + FAV_1,
    exactFavoriteDetail(fav),
    exactError(404, "favorite_not_found")
  );
  const outcome = await env.ctl.removeFavorite();
  await env.settle();
  assert.equal(outcome.ok, false);
  const gets = env.net.requests("GET", "/api/favorites/" + FAV_1);
  assert.equal(gets.length, 2, "one preflight and one reconciliation, both against the captured UUID");
  assert.equal(env.net.requests("GET", /api\/favorites\/(?!.*aaaa)/).length, 0);
  assert.equal(env.view().favorites.items.length, 0, "gone captured UUID is removed from the list");
  assert.equal(env.view().reader.savedFavorite.state, "none");
};

exports.wp3_reader_flag_off_is_inert_and_ordinary_chat_works = async () => {
  const env = makeReaderEnv({ readerEnabled: false });
  signedInRoutes(
    env,
    [baseConversation()],
    { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) }
  );
  await env.ctl.start();
  await env.settle();
  let view = env.view();
  assert.equal(view.reader.enabled, false);
  assert.equal(view.composer.context.present, false);
  const refused = await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  assert.deepEqual(refused, { ok: false, reason: "disabled" });
  assert.equal(env.net.requests("GET", recipePath(CONV_A, "2", 0)).length, 0);
  // Ordinary chat is unaffected with the Reader switch off.
  env.net.route(
    "POST",
    "/api/conversations/" + CONV_A + "/messages",
    exactTurnResponse(CONV_A, { userId: "10", assistantId: "11", userText: "Привет" })
  );
  await env.ctl.send("Привет");
  await env.settle();
  const post = env.net.requests("POST", "/api/conversations/" + CONV_A + "/messages")[0];
  assert.equal(post.body.recipe, undefined);
  assert.equal(post.headers["idempotency-key"].startsWith("web-"), true);
  env.ctl.closeReader();
  view = env.view();
  assert.equal(view.reader.enabled, false);
};

exports.wp3_reader_source_glass_is_per_recipe_recalculated_on_navigation = async () => {
  const env = makeReaderEnv();
  const thread = [
    exactMsg("1", "user", "Приготовь"),
    exactMsg("2", "assistant", "Борщ", { recipes: [{ position: 0, title: "Борщ" }] }),
    exactMsg("3", "assistant", "Уха", { recipes: [{ position: 1, title: "Уха" }] }),
  ];
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, thread) });
  const responseFor = (messageId, position, title, request) => {
    const match = /source_glass_ml=(\d+)/.exec(request.url);
    const glass = match ? Number(match[1]) : null;
    return recipeResponse({
      messageId,
      position,
      title,
      sourceGlassMl: glass,
      measures: recipeMeasuresBlock({
        messageId,
        position,
        sourceGlassMl: glass,
        sourceGlassRequired: glass === null,
      }),
    });
  };
  env.net.route(
    "GET",
    new RegExp(recipePath(CONV_A, "2", 0) + "(\\?|$)"),
    (request) => responseFor("2", 0, "Борщ", request)
  );
  env.net.route(
    "GET",
    new RegExp(recipePath(CONV_A, "3", 1) + "(\\?|$)"),
    (request) => responseFor("3", 1, "Уха", request)
  );
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  assert.equal((await env.ctl.setReaderGlass("200")).ok, true);
  await env.settle();
  await env.ctl.openReader(CONV_A, "3", 1, "Уха");
  await env.settle();
  assert.equal(env.view().reader.sourceGlass, null, "another recipe starts with no chosen capacity");
  assert.equal((await env.ctl.setReaderGlass("250")).ok, true);
  await env.settle();
  assert.equal(env.view().reader.sourceGlass, 250);
  // Returning recalculates with the capacity confirmed for that recipe.
  await env.ctl.readerBack();
  await env.settle();
  assert.equal(env.view().reader.title, "Борщ");
  assert.equal(env.view().reader.sourceGlass, 200);
  assert.match(env.net.requests("GET", recipePath(CONV_A, "2", 0)).pop().url, /source_glass_ml=200/);
  await env.ctl.readerForward();
  await env.settle();
  assert.equal(env.view().reader.title, "Уха");
  assert.equal(env.view().reader.sourceGlass, 250);
  assert.match(env.net.requests("GET", recipePath(CONV_A, "3", 1)).pop().url, /source_glass_ml=250/);
  assert.equal(env.net.log.filter((r) => r.method !== "GET").length, 0);
};

exports.wp3_reader_favorite_unknown_delete_reconciles_edited_copy_and_reconfirms = async () => {
  const fav = exactFavoriteSummary(FAV_1, "2", "Борщ", 0, 2);
  const edited = exactFavoriteSummary(FAV_1, "2", "Борщ", 0, 3);
  const env = makeReaderEnv({ favorites: exactFavoriteList([fav]) });
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  routeRecipe(env, { messageId: "2", position: 0 });
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  assert.equal(env.ctl.askReaderRemoveFavorite(), true);
  await env.settle();
  env.net.route("DELETE", "/api/favorites/s2~" + FAV_1, exactError(503, "service_unavailable", { retryable: true }));
  // The captured UUID still exists, but the saved copy was edited meanwhile: preflight verifies
  // the version, the unknown DELETE is reconciled, and reconciliation sees the edited copy.
  env.net.route(
    "GET",
    "/api/favorites/" + FAV_1,
    exactFavoriteDetail(fav),
    exactFavoriteDetail(edited),
    exactFavoriteDetail(edited)
  );
  const first = await env.ctl.removeFavorite();
  await env.settle();
  assert.equal(first.ok, false);
  assert.equal(env.ctl._state().favorites.removing, null, "the old confirmation is invalidated");
  assert.notEqual(env.view().reader.removeNotice, null);
  assert.match(env.view().reader.removeNotice.text, /изменился|подтверждается/i);
  assert.equal(env.view().reader.savedFavorite.version, 3);
  assert.equal(env.net.requests("DELETE", /.*/).length, 1, "nothing is re-resolved or silently re-deleted");
  // Fresh confirmation on the current verified copy is still withheld while the earlier
  // unknown DELETE remains an unresolved recovery marker (the WP-2 conflict predicate).
  assert.equal(env.ctl.askReaderRemoveFavorite(), false);
  await env.ctl.openFavorite(FAV_1);
  assert.equal(env.ctl.askRemoveFavorite(FAV_1), true);
  await env.settle();
  const blocked = await env.ctl.removeFavorite();
  await env.settle();
  assert.equal(blocked.ok, false);
  assert.equal(blocked.reason, "conflict");
  assert.equal(env.net.requests("DELETE", /.*/).length, 1, "no second DELETE while the first is unresolved");
  // The person explicitly closes the mark, then the fresh confirmation deletes the captured UUID only.
  const marks = env.ctl.recoveries();
  assert.equal(marks.length, 1);
  assert.equal(env.ctl.resolveRecovery(marks[0].local_attempt_id).ok, true);
  env.net.route("DELETE", "/api/favorites/s2~" + FAV_1, exactError(404, "favorite_not_found"));
  const second = await env.ctl.removeFavorite();
  await env.settle();
  assert.equal(second.ok, true);
  const deletes = env.net.requests("DELETE", /.*/);
  assert.equal(deletes.length, 2);
  assert.equal(deletes[1].url, "/api/favorites/s2~" + FAV_1);
};

exports.wp3_reader_measures_annotations_are_supplementary_to_canonical = async () => {
  const env = makeReaderEnv();
  const thread = [
    exactMsg("1", "user", "Приготовь"),
    exactMsg("2", "assistant", "Вода", { recipes: [{ position: 0, title: "Вода" }] }),
  ];
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, thread) });
  const converted = {
    position: 0,
    source: "1 стакан 200 мл",
    source_kind: "household",
    target_unit: "glass",
    status: "nominal_household",
    reason: "converted",
    exact: { numerator: 4, denominator: 5 },
    rounded: null,
    identical: false,
    presentation: "exact",
  };
  const block = H.stepBlock(3, [], { ingredients: [converted] });
  delete block.favorite_version;
  block.recipe_identity = { conversation_id: CONV_A, message_id: "2", position: 0 };
  routeRecipe(
    env,
    { messageId: "2", position: 0 },
    recipeResponse({
      messageId: "2",
      position: 0,
      title: "Вода",
      ingredients: [{ name: "вода", amount: "1 стакан" }],
      measures: block,
    })
  );
  await env.ctl.openReader(CONV_A, "2", 0, "Вода");
  await env.settle();
  const view = env.view();
  assert.equal(view.reader.annotationsStatus, "available");
  assert.equal(view.reader.canonical.ingredients[0].amount, "1 стакан", "the canonical amount stays primary");
  assert.deepEqual(view.reader.measures.ingredients[0].exact, { numerator: 4, denominator: 5 });
  assert.equal(view.reader.measures.ingredients[0].presentation, "exact");
  assert.deepEqual(view.reader.measures.target, { glass_ml: 250, teaspoon_ml: 5, tablespoon_ml: 15 });
  assert.equal("favoriteVersion" in view.reader.measures, false);
};

exports.wp3_reader_pending_turn_does_not_close_or_navigate_the_reader = async () => {
  const env = makeReaderEnv();
  const thread = [
    exactMsg("1", "user", "Приготовь"),
    exactMsg("2", "assistant", "Борщ", { recipes: [{ position: 0, title: "Борщ" }] }),
    exactMsg("3", "assistant", "Уха", { recipes: [{ position: 1, title: "Уха" }] }),
  ];
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, thread) });
  routeRecipe(env, { messageId: "2", position: 0 });
  routeRecipe(env, { messageId: "3", position: 1 }, recipeResponse({ messageId: "3", position: 1, title: "Уха" }));
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  const pending = deferred();
  env.net.route(
    "POST",
    "/api/conversations/" + CONV_A + "/messages",
    async () => {
      await pending.promise;
      return exactTurnResponse(CONV_A, { userId: "10", assistantId: "11", userText: "Как сварить?" });
    }
  );
  const sentResult = await env.ctl.send("Как сварить?");
  assert.equal(sentResult.ok, true);
  await H.flush();
  // While the bound answer is pending the conversation and Reader stay independent:
  // opening another recipe does not change the dispatched immutable binding.
  await env.ctl.openReader(CONV_A, "3", 1, "Уха");
  await H.flush();
  let view = env.view();
  assert.equal(view.reader.open, true);
  assert.equal(view.reader.visible, true);
  assert.equal(view.reader.title, "Уха");
  assert.equal(view.composer.locked, true, "the pending turn locks the one composer");
  const state = env.ctl._state();
  assert.deepEqual(state.pending[CONV_A].selection, { message_id: "2", position: 0 });
  assert.equal(state.pending[CONV_A].intent, "bound");
  assert.deepEqual(env.net.requests("POST", "/api/conversations/" + CONV_A + "/messages")[0].body.recipe, {
    message_id: "2",
    position: 0,
  });
  pending.resolve();
  await env.settle();
  view = env.view();
  assert.equal(view.composer.locked, false);
  assert.equal(view.reader.open, true, "the reply does not force navigation away from the Reader");
  assert.equal(view.reader.title, "Уха");
  const last = view.thread.items.filter((entry) => entry.type === "message" && entry.role === "assistant").pop();
  assert.equal(last.text, "Сварите бульон.");
};

exports.wp3_reader_source_glass_clears_on_disable_and_auth_loss = async () => {
  const env = makeReaderEnv();
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  const withGlass = (glass) =>
    recipeResponse({
      messageId: "2",
      position: 0,
      sourceGlassMl: glass,
      measures: recipeMeasuresBlock({
        messageId: "2",
        position: 0,
        sourceGlassMl: glass,
        sourceGlassRequired: glass === null,
      }),
    });
  env.net.route(
    "GET",
    new RegExp(recipePath(CONV_A, "2", 0) + "(\\?|$)"),
    (request) => {
      const match = /source_glass_ml=(\d+)/.exec(request.url);
      return withGlass(match ? Number(match[1]) : null);
    }
  );
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  assert.equal((await env.ctl.setReaderGlass("200")).ok, true);
  await env.settle();
  assert.equal(env.view().reader.sourceGlass, 200);
  // Confirmed reader_disabled clears the ephemeral source glass and deactivates the intent.
  env.net.route("GET", new RegExp(recipePath(CONV_A, "2", 0) + "(\\?|$)"), recipeResponse({ measuresStatus: "reader_disabled" }));
  await env.ctl.reloadReader();
  await env.settle();
  assert.equal(env.view().reader.sourceGlass, null);
  assert.equal(env.view().reader.deactivated, true);
  // Authentication loss resets all Reader memory; nothing of it is stored.
  env.net.route("GET", "/auth/me", H.notAuthenticated());
  env.ctl.recheck();
  await env.settle();
  assert.equal(env.view().screen, "login");
  assert.equal(env.ctl._state().reader.open, false);
  assert.equal(env.ctl._state().reader.sourceGlass, null);
  for (const storageKey of Object.keys(env.storage.data)) {
    assert.equal(storageKey.includes("glass"), false, storageKey);
  }
};

exports.wp3_reader_favorite_removal_withholds_when_captured_copy_is_replaced = async () => {
  const fav = exactFavoriteSummary(FAV_1, "2", "Борщ", 0, 1);
  const replacement = exactFavoriteSummary(FAV_2, "2", "Борщ", 0, 1);
  const env = makeReaderEnv({ favorites: exactFavoriteList([fav]) });
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  routeRecipe(env, { messageId: "2", position: 0 });
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  assert.equal(env.ctl.askReaderRemoveFavorite(), true);
  await env.settle();
  // The list now holds a different Favorite UUID for the same recipe: the captured copy
  // cannot be verified, so deletion is withheld and no other favorite is re-resolved.
  env.net.route("GET", "/api/favorites", exactFavoriteList([replacement]));
  await env.ctl.reloadFavorites();
  await env.settle();
  const refused = await env.ctl.removeFavorite();
  await env.settle();
  assert.equal(refused.ok, false);
  assert.equal(env.net.requests("DELETE", /.*/).length, 0);
  assert.notEqual(env.view().reader.removeNotice, null);
  assert.match(env.view().reader.removeNotice.text, /проверить|изменился|подтверждается/i);
};

// ============================================================================================
// WP-3 audit remediation regressions (reproduce and fence each audited failure)
// ============================================================================================

exports.wp3_reader_favorite_removal_preflight_verifies_captured_uuid_and_current_version = async () => {
  const initial = exactFavoriteSummary(FAV_1, "2", "Борщ", 0, 2);
  const changed = exactFavoriteSummary(FAV_1, "2", "Мой борщ", 0, 3);
  const adjacent = exactFavoriteSummary(FAV_2, "2", "Уха", 1, 1);
  const env = makeReaderEnv({ favorites: exactFavoriteList([initial, adjacent]) });
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  const turnURL = "/api/conversations/" + CONV_A + "/messages";
  routeRecipe(env, { messageId: "2", position: 0 });
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  assert.equal(env.ctl.askReaderRemoveFavorite(), true);
  await env.settle();
  // The server copy changes to version 3 while the page still caches version 2:
  // no list or detail refresh happens before the second click.
  env.net.route("GET", "/api/favorites/" + FAV_1, exactFavoriteDetail(changed));
  env.net.route("DELETE", "/api/favorites/s2~" + FAV_1, exactError(404, "favorite_not_found"));
  const refused = await env.ctl.removeFavorite();
  await env.settle();
  assert.equal(refused.ok, false);
  assert.equal(refused.reason, "changed");
  const firstOrder = env.net.log.filter((r) => r.url === "/api/favorites/" + FAV_1 || r.method === "DELETE");
  assert.deepEqual(firstOrder.map((r) => r.method), ["GET"], "fresh read of the captured UUID, no DELETE");
  assert.equal(env.view().reader.canonical.title, "Борщ", "Reader still shows the original");
  assert.equal(env.view().reader.savedFavorite.version, 3);
  assert.equal(env.view().reader.savedFavorite.reviewRequired, true);
  assert.match(env.view().reader.removeNotice.text, /изменился|подтверждается/i);
  assert.equal(env.ctl._state().favorites.removing, null, "old confirmation invalidated");

  // Neither another Reader click nor reopening the Reader reviews the saved copy.
  assert.equal(env.ctl.askReaderRemoveFavorite(), false);
  env.ctl.closeReader();
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  assert.equal(env.ctl.askReaderRemoveFavorite(), false);
  assert.equal(env.ctl.askRemoveFavorite(FAV_1), false);
  assert.equal((await env.ctl.removeFavorite()).ok, false);
  assert.equal(env.net.requests("DELETE", /.*/).length, 0);

  await env.ctl.openFavorite(FAV_1);
  assert.equal(env.view().section, "favorites");
  assert.equal(env.view().favorites.current.title, "Мой борщ");
  assert.equal(env.view().favorites.current.version, 3);
  assert.equal(env.ctl.askRemoveFavorite(FAV_1), true);
  assert.equal(env.net.requests("DELETE", /.*/).length, 0, "review and asking are read-only");
  // Leaving the reviewed card with a confirmation cannot authorize deletion from Reader.
  env.ctl.showSection("chats");
  assert.equal((await env.ctl.removeFavorite()).reason, "review_required");
  assert.equal(env.net.requests("DELETE", /.*/).length, 0);
  await env.ctl.openFavorite(FAV_1);
  assert.equal(env.ctl.askRemoveFavorite(FAV_1), true);
  const removed = await env.ctl.removeFavorite();
  await env.settle();
  assert.equal(removed.ok, true);
  assert.equal(env.net.requests("GET", "/api/favorites/" + FAV_1).length, 4);
  const deletes = env.net.requests("DELETE", /.*/);
  assert.equal(deletes.length, 1);
  assert.equal(deletes[0].url, "/api/favorites/s2~" + FAV_1);
  assert.equal(env.net.requests("DELETE", new RegExp(FAV_2 + "$")).length, 0);
  assert.equal(env.net.requests("POST", turnURL).length, 0);
};

exports.wp3_reader_favorite_removal_withholds_on_unverified_current_copy = async () => {
  for (const response of [
    exactError(503, "service_unavailable", { retryable: true }),
    { kind: "fail" },
  ]) {
    const fav = exactFavoriteSummary(FAV_1, "2", "Борщ", 0, 2);
    const env = makeReaderEnv({ favorites: exactFavoriteList([fav]) });
    await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
    routeRecipe(env, { messageId: "2", position: 0 });
    await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
    await env.settle();
    assert.equal(env.ctl.askReaderRemoveFavorite(), true);
    await env.settle();
    env.net.route("GET", "/api/favorites/" + FAV_1, response);
    env.net.route("DELETE", "/api/favorites/s2~" + FAV_1, exactError(404, "favorite_not_found"));
    const outcome = await env.ctl.removeFavorite();
    await env.settle();
    assert.equal(outcome.ok, false);
    assert.equal(outcome.reason, "unverified");
    assert.equal(env.net.requests("GET", "/api/favorites/" + FAV_1).length, 1, "verification was attempted");
    assert.equal(env.net.requests("DELETE", /.*/).length, 0, "deletion withheld on uncertainty");
    assert.equal(env.ctl._state().favorites.removing, null);
    assert.match(env.view().reader.removeNotice.text, /проверить|отложено/i);
  }
};

exports.wp3_reader_late_consent_refusal_does_not_take_over_closed_reader = async () => {
  const env = makeReaderEnv();
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  const turnURL = "/api/conversations/" + CONV_A + "/messages";
  routeRecipe(env, { messageId: "2", position: 0 });
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  const pending = deferred();
  env.net.route("POST", turnURL, () => pending.promise);
  const started = await env.ctl.send("Как сварить?");
  await H.flush();
  env.ctl.closeReader();
  await H.flush();
  assert.equal(env.view().reader.open, false);
  pending.resolve(exactError(409, "recipe_consent_required", { reset_boundary: "2" }));
  await started.done;
  await env.settle();
  let view = env.view();
  assert.equal(view.composer.consent, null, "a late refusal does not take over the closed Reader's composer");
  assert.equal(view.composer.locked, false);
  assert.equal(view.reader.open, false);
  const stored = env.ctl._state().reader.consent;
  assert.ok(stored, "the captured question and recipe association is preserved");
  assert.equal(stored.text, "Как сварить?");
  assert.equal(stored.tuple.conversationId, CONV_A);
  assert.equal(stored.tuple.messageId, "2");
  assert.equal(stored.tuple.position, 0);
  assert.equal(stored.tuple.title, "Борщ");
  assert.equal(stored.resetBoundary, "2");
  // An ordinary question now works with an ordinary identity, not the captured recipe key.
  env.net.route(
    "POST",
    turnURL,
    exactTurnResponse(CONV_A, { userId: "20", assistantId: "21", userText: "Другая тема" })
  );
  const ordinary = await env.ctl.send("Другая тема");
  await env.settle();
  assert.equal(ordinary.ok, true);
  const posts = env.net.requests("POST", turnURL);
  assert.equal(posts.length, 2);
  assert.equal(posts[1].body.recipe, undefined);
  assert.equal(posts[1].body.consent, undefined);
  assert.equal(posts[1].headers["idempotency-key"].startsWith("web-"), true);
  assert.equal(posts[1].headers["idempotency-key"].startsWith("recipe-"), false);
};

exports.wp3_reader_consent_prompt_keeps_captured_recipe_and_question = async () => {
  const env = makeReaderEnv();
  const thread = [
    exactMsg("1", "user", "Приготовь"),
    exactMsg("2", "assistant", "Борщ", { recipes: [{ position: 0, title: "Борщ" }] }),
    exactMsg("3", "assistant", "Уха", { recipes: [{ position: 1, title: "Уха" }] }),
  ];
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, thread) });
  const turnURL = "/api/conversations/" + CONV_A + "/messages";
  routeRecipe(env, { messageId: "2", position: 0 }, recipeResponse({ messageId: "2", position: 0, title: "Борщ" }));
  routeRecipe(env, { messageId: "3", position: 1 }, recipeResponse({ messageId: "3", position: 1, title: "Уха" }));
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  const pending = deferred();
  env.net.route("POST", turnURL, () => pending.promise);
  const started = await env.ctl.send("Как сварить?");
  await H.flush();
  pending.resolve(exactError(409, "recipe_consent_required", { reset_boundary: "2" }));
  await started.done;
  await env.settle();
  let view = env.view();
  assert.notEqual(view.composer.consent, null);
  assert.equal(view.composer.consent.recipeTitle, "Борщ");
  assert.equal(view.composer.consent.question, "Как сварить?");
  assert.equal(view.composer.locked, true);

  // Navigating to another recipe hides that captured prompt instead of showing it under
  // the different visible recipe, while the captured association is preserved.
  await env.ctl.openReader(CONV_A, "3", 1, "Уха");
  await env.settle();
  view = env.view();
  assert.equal(view.reader.title, "Уха");
  assert.equal(view.composer.consent, null, "no prompt under a different visible recipe");
  assert.equal(view.composer.locked, false);
  const stored = env.ctl._state().reader.consent;
  assert.ok(stored, "the captured question and recipe association is preserved");
  assert.equal(stored.text, "Как сварить?");
  assert.equal(stored.tuple.title, "Борщ");
  assert.equal(stored.tuple.messageId, "2");

  // Returning to the captured recipe shows the prompt with its captured title, question and tuple.
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  view = env.view();
  assert.notEqual(view.composer.consent, null);
  assert.equal(view.composer.consent.recipeTitle, "Борщ");
  assert.equal(view.composer.consent.question, "Как сварить?");
  assert.equal(view.composer.locked, true);
  env.net.route(
    "POST",
    turnURL,
    exactTurnResponse(CONV_A, { userId: "20", assistantId: "21", userText: "Как сварить?" })
  );
  const confirmed = await env.ctl.confirmReaderConsent();
  await env.settle();
  assert.equal(confirmed.ok, true);
  const posts = env.net.requests("POST", turnURL);
  assert.equal(posts.length, 2);
  assert.equal(posts[1].headers["idempotency-key"], posts[0].headers["idempotency-key"]);
  assert.equal(posts[1].body.text, "Как сварить?");
  assert.deepEqual(posts[1].body.recipe, { message_id: "2", position: 0 });
  assert.deepEqual(posts[1].body.consent, { message_id: "2", position: 0, reset_boundary: "2" });
};

exports.wp3_reader_late_consent_after_navigation_leaves_read_only_recovery = async () => {
  const env = makeReaderEnv();
  const turnURL = "/api/conversations/" + CONV_A + "/messages";
  const statusURL = "/api/conversations/" + CONV_A + "/turn-status";
  const thread = recipeThread().concat(
    exactMsg("3", "assistant", "Уха", { recipes: [{ position: 1, title: "Уха" }] })
  );
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, thread) });
  routeRecipe(env, { messageId: "2", position: 0 });
  routeRecipe(env, { messageId: "3", position: 1 }, recipeResponse({ messageId: "3", position: 1, title: "Уха" }));
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  const refusal = deferred();
  env.net.route("POST", turnURL, () => refusal.promise);
  env.net.route("GET", statusURL, exactError(404, "turn_not_found"));
  const sent = await env.ctl.send("Как сварить?");
  assert.equal(sent.ok, true);
  await H.flush();
  const key = env.net.requests("POST", turnURL)[0].headers["idempotency-key"];
  const before = env.ctl.continuityState().verificationSeq;

  await env.ctl.openReader(CONV_A, "3", 1, "Уха");
  assert.ok(env.ctl.continuityState().verificationSeq > before, "the new recipe read verified the session again");
  refusal.resolve(exactError(409, "recipe_consent_required", { reset_boundary: "3" }));
  await sent.done;
  await env.settle();
  const view = env.view();
  assert.equal(view.reader.title, "Уха");
  assert.equal(view.composer.consent, null);
  assert.equal(view.composer.locked, false);
  const turn = env.ctl._state().pending[CONV_A];
  assert.equal(turn.phase, "uncertain");
  assert.equal(turn.key, key);
  assert.equal(turn.text, "Как сварить?");
  assert.equal(turn.recipeTitle, "Борщ");
  assert.deepEqual(turn.selection, { message_id: "2", position: 0 });
  assert.equal(env.ctl.recoveries().length, 1);
  assert.equal(env.net.requests("GET", statusURL).length, 1);
  assert.equal(env.net.requests("GET", statusURL)[0].headers["idempotency-key"], key);
  assert.equal(env.net.requests("POST", turnURL).length, 1, "a missing status authorizes no replay");

  env.ctl.disengageReaderIntent();
  env.net.route("POST", turnURL, exactTurnResponse(CONV_A, { userId: "20", assistantId: "21", userText: "Другая тема" }));
  assert.equal((await env.ctl.send("Другая тема")).ok, true);
  await env.settle();
  const posts = env.net.requests("POST", turnURL);
  assert.equal(posts.length, 2);
  assert.equal(posts[1].body.recipe, undefined);
  assert.equal(posts[1].body.consent, undefined);
  assert.match(posts[1].headers["idempotency-key"], /^web-/);
  assert.equal(env.ctl.recoveries().length, 1, "the previous bound turn stays recoverable");
};

exports.wp3_reader_restoration_keeps_disengaged_composer_ordinary = async () => {
  const storage = new H.Storage();
  const first = makeReaderEnv({ storage });
  await bootReader(first, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  routeRecipe(first, { messageId: "2", position: 0 });
  await first.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await first.settle();
  assert.equal(first.view().composer.context.engaged, true);
  assert.equal(first.ctl.disengageReaderIntent(), true);
  assert.equal(first.view().composer.context.engaged, false);
  const raw = storage.getItem(Reader.pointerKey(MARKER_A));
  assert.equal(Object.keys(JSON.parse(raw)).length, 7, "the frozen pointer schema is unchanged");

  const resumed = makeReaderEnv({ storage });
  routeRecipe(resumed, { messageId: "2", position: 0 });
  await bootReader(resumed, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  await resumed.settle();
  let view = resumed.view();
  assert.equal(view.reader.open, true, "the reading context is restored");
  assert.equal(view.reader.canonical.title, "Борщ");
  assert.equal(view.reader.intent.engaged, false, "restoration does not silently engage the composer");
  assert.equal(view.composer.context.engaged, false);
  assert.equal(resumed.ctl._state().reader.engaged, false);

  // The next ordinary question stays ordinary (no recipe reference, no recipe- key).
  const turnURL = "/api/conversations/" + CONV_A + "/messages";
  resumed.net.route(
    "POST",
    turnURL,
    exactTurnResponse(CONV_A, { userId: "20", assistantId: "21", userText: "Обычный вопрос" })
  );
  const ordinary = await resumed.ctl.send("Обычный вопрос");
  await resumed.settle();
  assert.equal(ordinary.ok, true);
  const post = resumed.net.requests("POST", turnURL)[0];
  assert.equal(post.body.recipe, undefined);
  assert.equal(post.body.consent, undefined);
  assert.equal(post.headers["idempotency-key"].startsWith("web-"), true);
  assert.equal(post.headers["idempotency-key"].startsWith("recipe-"), false);
  // Explicit re-engagement after restoration still binds the future question.
  assert.equal(resumed.ctl.reengageReaderIntent().ok, true);
  assert.equal(resumed.view().composer.context.engaged, true);
};

exports.wp3_reader_canonical_survives_malformed_annotation_identity = async () => {
  const env = makeReaderEnv();
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  const body = recipeReadBody({ measuresStatus: "available" });
  body.measures.recipe_identity.message_id = 2; // a numeric ID inside the annotation block
  routeRecipe(env, {}, H.exactJson(200, body));
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  const view = env.view();
  assert.equal(view.reader.status, "ready", "canonical validity is independent of annotation validity");
  assert.equal(view.reader.canonical.title, "Борщ");
  assert.deepEqual(view.reader.canonical.ingredients, [
    { name: "свекла", amount: "2 шт." },
    { name: "мясо", amount: "500 г" },
  ]);
  assert.equal(view.reader.measures, null);
  assert.equal(view.reader.annotationsStatus, "invalid");
  assert.equal(view.composer.context.engaged, true);
};

exports.wp3_reader_rejects_invalid_top_level_measures_status_before_fallback = async () => {
  for (const [status, present] of [
    ["unsupported", true],
    [42, true],
    [null, true],
    [null, false],
    ["composition_failed", true],
    ["reader_disabled", true],
  ]) {
    const env = makeReaderEnv();
    await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
    const body = recipeReadBody({ measuresStatus: "available" });
    if (present) {
      body.measures_status = status;
    } else {
      delete body.measures_status;
    }
    // Both degradation statuses still have a non-null block here, which the wire contract rejects.
    routeRecipe(env, {}, H.exactJson(200, body));
    const outcome = await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
    const view = env.view();
    assert.equal(outcome.ok, false, String(status));
    assert.equal(view.reader.status, "error");
    assert.equal(view.reader.canonical, null);
    assert.equal(view.reader.measures, null);
  }
};

exports.wp3_reader_annotations_require_confirmed_profile_target_echo = async () => {
  const env = makeReaderEnv();
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  assert.equal(env.view().profile.measures.glass_ml.effective, 250);
  routeRecipe(
    env,
    {},
    recipeResponse({
      measures: recipeMeasuresBlock({
        target: { glass_ml: 333, teaspoon_ml: 5, tablespoon_ml: 15 },
      }),
    })
  );
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  let view = env.view();
  assert.equal(view.reader.status, "ready");
  assert.equal(view.reader.canonical.title, "Борщ");
  assert.equal(view.reader.measures, null, "an annotation block echoing another target is not accepted");
  assert.equal(view.reader.annotationsStatus, "stale");
  assert.notEqual(view.reader.annotationsError, null);

  // Positive control: the block echoing the confirmed target is accepted.
  routeRecipe(
    env,
    {},
    recipeResponse({
      measures: recipeMeasuresBlock({
        target: { glass_ml: 250, teaspoon_ml: 5, tablespoon_ml: 15 },
      }),
    })
  );
  await env.ctl.reloadReader();
  await env.settle();
  view = env.view();
  assert.equal(view.reader.annotationsStatus, "available");
  assert.deepEqual(view.reader.measures.target, { glass_ml: 250, teaspoon_ml: 5, tablespoon_ml: 15 });
};

exports.wp3_reader_profile_fence_blocks_source_glass_and_late_annotations = async () => {
  const env = makeReaderEnv();
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  routeRecipe(env, {});
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  assert.equal(env.view().reader.annotationsStatus, "available");

  // Ambiguous profile save: annotations fenced until an authoritative profile read.
  env.net.route(
    "PATCH",
    "/api/profile",
    H.json(
      503,
      { detail: "service_unavailable", message: "Сервис временно недоступен.", retryable: true, correlation_id: corr() },
      { "X-HH-Identity-Format-Applied": H.CONTINUITY_TOKEN }
    )
  );
  const failedProfile = deferred();
  env.net.route("GET", "/api/profile", () => failedProfile.promise);
  env.ctl.beginProfileEdit();
  const ambiguous = await env.ctl.saveProfile({
    displayName: "Елена",
    textSize: "normal",
    measures: { glass_ml: "300", teaspoon_ml: "", tablespoon_ml: "" },
  });
  await H.flush();
  assert.equal(ambiguous.ok, false);
  let view = env.view();
  assert.equal(view.reader.annotationsStatus, "fenced");
  assert.equal(view.reader.measures, null);
  assert.equal(view.profile.status, "loading");

  // A new source-glass read while fenced does not republish annotations.
  routeRecipe(
    env,
    {},
    recipeResponse({
      sourceGlassMl: 200,
      measures: recipeMeasuresBlock({ sourceGlassMl: 200, sourceGlassRequired: false }),
    })
  );
  const glass = await env.ctl.setReaderGlass("200");
  await H.flush();
  assert.equal(glass.ok, false);
  assert.equal(glass.reason, "fenced");
  view = env.view();
  assert.equal(view.reader.annotationsStatus, "fenced");
  assert.equal(view.reader.measures, null);
  assert.equal(view.reader.sourceGlass, null, "the unconfirmed source glass is not published while fenced");

  // A failed reconciliation read keeps the fence rather than releasing stale hints, and the
  // fence outlives closing and reopening the Reader until that authoritative read happens.
  failedProfile.resolve(exactError(503, "service_unavailable"));
  await env.settle();
  view = env.view();
  assert.equal(view.reader.annotationsStatus, "fenced");
  assert.equal(view.reader.measures, null);
  env.ctl.closeReader();
  await env.settle();
  routeRecipe(env, {});
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  view = env.view();
  assert.equal(view.reader.annotationsStatus, "fenced");
  assert.equal(view.reader.measures, null);

  // An authoritative read of the confirmed profile reconciles and recalculates.
  env.net.route(
    "GET",
    "/api/profile",
    H.exactJson(200, {
      display_name: "Елена",
      text_size: "normal",
      measures: H.profileMeasures({ glass_ml: 300 }),
      login_methods: [H.loginMethod("telegram")],
    })
  );
  routeRecipe(
    env,
    {},
    recipeResponse({
      measures: recipeMeasuresBlock({ target: { glass_ml: 300, teaspoon_ml: 5, tablespoon_ml: 15 } }),
    })
  );
  await env.ctl.retryReaderMeasures();
  await env.settle();
  view = env.view();
  assert.equal(view.reader.annotationsStatus, "available");
  assert.notEqual(view.reader.measures, null);
  assert.equal(view.reader.measures.target.glass_ml, 300);
};

exports.wp3_reader_late_annotations_do_not_republish_while_profile_fenced = async () => {
  const env = makeReaderEnv();
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  routeRecipe(env, {});
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  const lateRead = deferred();
  routeRecipe(env, {}, () => lateRead.promise);
  const refresh = env.ctl.retryReaderMeasures();
  await H.flush();
  env.net.route(
    "PATCH",
    "/api/profile",
    H.json(
      503,
      { detail: "service_unavailable", message: "Сервис временно недоступен.", retryable: true, correlation_id: corr() },
      { "X-HH-Identity-Format-Applied": H.CONTINUITY_TOKEN }
    )
  );
  const failedProfile = deferred();
  env.net.route("GET", "/api/profile", () => failedProfile.promise);
  env.ctl.beginProfileEdit();
  await env.ctl.saveProfile({
    displayName: "Елена",
    textSize: "normal",
    measures: { glass_ml: "300", teaspoon_ml: "", tablespoon_ml: "" },
  });
  await H.flush();
  assert.equal(env.view().reader.annotationsStatus, "fenced");
  lateRead.resolve(recipeResponse());
  await refresh;
  await H.flush();
  let view = env.view();
  assert.equal(view.reader.annotationsStatus, "fenced", "a late read cannot republish while fenced");
  assert.equal(view.reader.measures, null);
  failedProfile.resolve(exactError(503, "service_unavailable"));
  await env.settle();
  view = env.view();
  assert.notEqual(view.profile.status, "ready", "the reconciliation read did not confirm a profile");
  assert.equal(view.reader.annotationsStatus, "fenced");
  assert.equal(view.reader.measures, null);
};

exports.wp3_reader_missing_recipe_is_authoritative_on_initial_read_refresh_and_resume = async () => {
  // Initial open: gone discards canonical and stops offering the missing recipe's intent.
  const initial = makeReaderEnv();
  await bootReader(initial, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  routeRecipe(initial, {}, exactError(404, "recipe_not_found"));
  await initial.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await initial.settle();
  let view = initial.view();
  assert.equal(view.reader.status, "gone");
  assert.equal(view.reader.canonical, null);
  assert.equal(view.reader.measures, null);
  assert.equal(view.composer.context.engaged, false);

  // Resume (recheck) after a successful open: the authoritative 404 applies the same way.
  const env = makeReaderEnv();
  await bootReader(env, [baseConversation()], { [CONV_A]: H.exactHistoryBody(CONV_A, recipeThread()) });
  routeRecipe(env, {}, recipeResponse(), exactError(404, "recipe_not_found"));
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  assert.equal(env.view().reader.status, "ready");
  assert.equal(env.view().composer.context.engaged, true);
  env.ctl.recheck();
  await env.settle();
  view = env.view();
  assert.equal(view.reader.status, "gone");
  assert.equal(view.reader.canonical, null);
  assert.equal(view.reader.measures, null);
  assert.equal(view.reader.annotationsStatus, "none");
  assert.equal(view.reader.intent.engaged, false);
  assert.equal(view.composer.context.engaged, false);
  assert.equal(env.net.requests("GET", recipePath(CONV_A, "2", 0)).length, 2);
  assert.equal(env.storage.getItem(Reader.pointerKey(MARKER_A)), null, "the pointer to the missing recipe is cleared");

  // Explicit refresh after a fresh successful read: the same gone outcome.
  routeRecipe(env, {}, recipeResponse());
  await env.ctl.openReader(CONV_A, "2", 0, "Борщ");
  await env.settle();
  assert.equal(env.view().reader.status, "ready");
  routeRecipe(env, {}, exactError(404, "recipe_not_found"));
  const refreshed = await env.ctl.reloadReader();
  await env.settle();
  view = env.view();
  assert.equal(refreshed.ok, false);
  assert.equal(view.reader.status, "gone");
  assert.equal(view.reader.canonical, null);
  assert.equal(view.reader.measures, null);
  assert.equal(view.composer.context.engaged, false);
};

// ============================================================================================
// DOM scenarios for tests/test_web_reader_ui.py (non-enumerable for the logic runner)
// ============================================================================================

const dom = {
  shells: {},
  scenarios: {},
};

function domScenario(name, fn) {
  assert.equal(Object.prototype.hasOwnProperty.call(dom.scenarios, name), false, "duplicate " + name);
  dom.scenarios[name] = fn;
}

function domSetShell(html, plainHtml) {
  dom.shells.reader = html;
  dom.shells.plain = plainHtml || html;
}

async function domSettle() {
  for (let round = 0; round < 8; round++) {
    await H.flush(30);
  }
}

function domDeferred() {
  let resolve;
  const promise = new Promise((done) => {
    resolve = done;
  });
  return { promise, resolve };
}

async function domOpen(options = {}) {
  const shell = options.shell || dom.shells.reader;
  assert.ok(shell, "the Reader DOM shell was not provided");
  const timers = new H.Timers();
  const net = new H.Net();
  const storage = options.storage || new H.Storage();
  const doc = parseShell(shell);
  doc.body.attrs.set("data-recipe-reader", "1");
  doc.body.attrs.set("data-structured-recipes", options.structured === false ? "0" : "1");
  const change = [];
  const windowListeners = {};
  class PageDate extends Date {
    constructor(...args) {
      super(...(args.length ? args : [timers.now]));
    }
    static now() {
      return timers.now;
    }
  }
  const sandbox = {
    Date: PageDate,
    document: doc,
    AbortController,
    console,
    sessionStorage: options.noStorage ? null : storage,
    crypto: H.fakeCrypto(),
    fetch: net.fetch,
    setTimeout: timers.setTimeout,
    clearTimeout: timers.clearTimeout,
    setInterval: timers.setInterval,
    clearInterval: timers.clearInterval,
    matchMedia: () => ({
      matches: options.narrow === true,
      addEventListener: (type, fn) => change.push(fn),
    }),
    addEventListener: (type, fn) => (windowListeners[type] = [...(windowListeners[type] || []), fn]),
  };
  sandbox.window = sandbox;
  sandbox.self = sandbox;

  const conversation = H.conversation(CONV_A, 0, "Диалог");
  net.route("GET", "/api/favorites", options.favoritesResponse || exactFavoriteList(options.favorites || []));
  net.route("GET", "/api/shopping-lists", H.exactJson(200, { lists: [] }));
  net.route("GET", "/api/profile", options.profile || H.exactProfileResponse());
  net.route("GET", "/auth/me", H.meWithMarker(options.marker || MARKER_A));
  net.route("GET", "/api/conversations", H.exactJson(200, { conversations: [conversation], has_more: false }));
  const thread =
    options.thread || [
      exactMsg("1", "user", "Приготовь"),
      exactMsg("2", "assistant", "Борщ", { recipes: [{ position: 0, title: "Борщ" }] }),
      exactMsg("3", "assistant", "Уха", { recipes: [{ position: 1, title: "Уха" }] }),
    ];
  net.route(
    "GET",
    new RegExp("/api/conversations/" + CONV_A + "/messages(\\?|$)"),
    H.exactHistoryBody(CONV_A, thread)
  );
  const envLike = { net };
  routeRecipe(envLike, { messageId: "2", position: 0 }, options.recipe2 || recipeResponse({ messageId: "2", position: 0, title: "Борщ" }));
  routeRecipe(envLike, { messageId: "3", position: 1 }, options.recipe3 || recipeResponse({ messageId: "3", position: 1, title: "Уха" }));
  if (options.routes) {
    options.routes({ net, timers, storage, doc });
  }
  const context = vm.createContext(sandbox);
  vm.runInContext(SOURCES.identity, context, { filename: "identity.js" });
  vm.runInContext(SOURCES.storage, context, { filename: "storage.js" });
  vm.runInContext(SOURCES.reader, context, { filename: "reader.js" });
  vm.runInContext(SOURCES.logic, context, { filename: "chat-logic.js" });
  vm.runInContext(SOURCES.app, context, { filename: "app.js" });
  await domSettle();
  const page = {
    doc,
    net,
    storage,
    window: sandbox,
    el: (id) => {
      const found = doc.getElementById(id);
      assert.ok(found, "no element #" + id);
      return found;
    },
    visible: (id) => !page.el(id).hidden,
    buttons: (label, root) => (root || doc.root).buttons(label),
    settle: domSettle,
    narrowChanged: () => change.forEach((fn) => fn({})),
    fireWindow: (type, event = {}) => (windowListeners[type] || []).forEach((fn) => fn({ type, ...event })),
    wants: () => page.net.requests("POST", /.*/).length + page.net.requests("PATCH", /.*/).length + page.net.requests("DELETE", /.*/).length,
  };
  return page;
}

domScenario("wp3_dom_reader_renders_canonical_keeps_draft_focus_and_reading_position", async () => {
  const page = await domOpen({ structured: true });
  assert.equal(page.visible("screen-app"), true);
  const openButtons = page.buttons(Reader.TEXT.openAction);
  assert.equal(openButtons.length, 2, "one Reader control per stored recipe");

  page.el("composer-input").value = "Мой черновик";
  openButtons[0].click();
  await page.settle();
  assert.equal(page.visible("reader"), true);
  assert.equal(page.el("reader").hidden, false);
  assert.equal(page.doc.activeElement, page.el("reader-title"), "the Reader title receives focus");
  const text = page.el("reader-body").textContent;
  assert.ok(text.includes("свекла — 2 шт."), "canonical quantities are primary");
  assert.ok(text.includes("мясо — 500 г"));
  assert.equal(page.el("composer-input").value, "Мой черновик", "the draft is preserved");
  assert.equal(page.el("composer-context").hidden, false);
  assert.ok(page.el("composer-context-label").textContent.includes("Борщ"));
  assert.equal(page.wants(), 0, "opening the Reader writes nothing");

  // Reading position survives a redraw of the same recipe (conversation toggle).
  page.el("reader-body").scrollTop = 120;
  page.el("reader-chat-toggle").click();
  await page.settle();
  assert.equal(page.el("reader-chat-toggle").getAttribute("aria-expanded"), "true");
  assert.equal(page.el("reader-body").scrollTop, 120, "reading position is kept for the same recipe");
  page.el("reader-chat-toggle").click();
  await page.settle();

  // The Reader offers Shopping from the exact stored recipe (read-only action until chosen).
  assert.ok(page.el("reader-body").buttons(Reader.TEXT.shoppingAction).length >= 1);

  // Navigation controls revalidate and move between the bounded entries.
  page.buttons(Reader.TEXT.openAction)[1].click();
  await page.settle();
  assert.equal(page.el("reader-title").textContent, "Уха");
  assert.equal(page.el("reader-nav").hidden, false);
  assert.equal(page.el("reader-nav").byTag("button").length, 2);
  assert.equal(page.el("reader-back").hidden, false);
  assert.equal(page.el("reader-forward").hidden, true);
  page.el("reader-back").click();
  await page.settle();
  assert.equal(page.el("reader-title").textContent, "Борщ");
  assert.equal(page.el("reader-forward").hidden, false);
  page.el("reader-forward").click();
  await page.settle();
  assert.equal(page.el("reader-title").textContent, "Уха");
  assert.equal(page.wants(), 0, "navigation controls write nothing");
});

domScenario("wp3_dom_cold_f5_restores_the_reader_pointer_after_continuity", async () => {
  const storage = new H.Storage();
  const first = await domOpen({ structured: true, storage });
  first.buttons(Reader.TEXT.openAction)[0].click();
  await first.settle();
  assert.equal(first.visible("reader"), true);
  assert.ok(storage.getItem(Reader.pointerKey(MARKER_A)), "the versioned pointer is in session storage");
  // A fresh page (F5) with the same session storage and continuity marker restores the
  // recipe only after the accepted marker opens the gate; it writes nothing.
  const second = await domOpen({ structured: true, storage });
  await second.settle();
  assert.equal(second.visible("reader"), true);
  assert.equal(second.el("reader-title").textContent, "Борщ");
  assert.ok(second.el("reader-body").textContent.includes("свекла — 2 шт."));
  assert.equal(second.wants(), 0, "restoration writes nothing");
});

domScenario("wp3_dom_closing_the_reader_returns_focus_to_the_conversation_title", async () => {
  const page = await domOpen({ structured: true });
  page.el("composer-input").value = "Мой черновик";
  page.buttons(Reader.TEXT.openAction)[0].click();
  await page.settle();
  page.el("reader-close").click();
  await page.settle();
  assert.equal(page.visible("reader"), false);
  assert.equal(page.doc.activeElement, page.el("chat-title"));
  assert.equal(page.el("composer-input").value, "Мой черновик");
});

domScenario("wp3_dom_mobile_reader_is_an_explicit_transition_not_an_auto_switch", async () => {
  const page = await domOpen({ narrow: true, structured: true });
  assert.equal(page.el("screen-app").className, "app");
  page.buttons(Reader.TEXT.openAction)[0].click();
  await page.settle();
  assert.equal(page.visible("reader"), true);
  assert.ok(page.el("screen-app").className.includes("reader-open"));
  assert.ok(page.el("screen-app").className.includes("reader-chat-hidden"));
  // A width change alone never switches the view (the state is untouched).
  const before = page.el("screen-app").className;
  page.narrowChanged();
  await page.settle();
  assert.equal(page.el("screen-app").className, before);
  // Showing the conversation is the person's explicit action; the visible conversation
  // carries its own return control because mobile CSS hides the Reader and its toggle.
  assert.equal(page.visible("reader-return"), false, "no return control while the conversation is hidden");
  page.el("reader-chat-toggle").click();
  await page.settle();
  assert.ok(page.el("screen-app").className.includes("reader-chat-visible"));
  assert.equal(page.visible("reader-return"), true, "the conversation has a visible way back to the recipe");
  page.el("reader-return").click();
  await page.settle();
  assert.ok(page.el("screen-app").className.includes("reader-chat-hidden"));
  assert.equal(page.visible("reader-return"), false);
  assert.equal(page.el("reader-title").textContent, "Борщ");
  assert.equal(page.wants(), 0);
});

domScenario("wp3_dom_reading_position_survives_same_session_verification_not_session_replacement", async () => {
  const page = await domOpen({ structured: true, narrow: false });
  page.buttons(Reader.TEXT.openAction)[0].click();
  await page.settle();
  assert.equal(page.visible("reader"), true);
  page.el("reader-body").scrollTop = 140;

  // Same-session verification: the app is held back, then the same page returns.
  const sameGate = domDeferred();
  page.net.route("GET", "/auth/me", async () => {
    await sameGate.promise;
    return H.meWithMarker(MARKER_A);
  });
  page.fireWindow("online");
  await H.flush(40);
  assert.equal(page.visible("reader"), false, "the held-back app hides the Reader");
  assert.equal(page.el("reader-body").textContent, "", "no private content stays visible while held back");
  sameGate.resolve();
  for (let round = 0; round < 4; round++) {
    await page.settle();
  }
  assert.equal(page.visible("reader"), true);
  assert.ok(page.el("reader-body").textContent.includes("свекла — 2 шт."));
  assert.equal(page.el("reader-body").scrollTop, 140, "same-document verification keeps the reading position");

  // Session replacement: another account answers the verification. No private Reader
  // state or held reading position may be carried over.
  const switchGate = domDeferred();
  page.net.route("GET", "/auth/me", async () => {
    await switchGate.promise;
    return H.meWithMarker(MARKER_B, 86400, H.USER_B);
  });
  page.fireWindow("online");
  await H.flush(40);
  assert.equal(page.visible("reader"), false);
  switchGate.resolve();
  for (let round = 0; round < 4; round++) {
    await page.settle();
  }
  assert.equal(page.visible("reader"), false, "the previous account's Reader is not restored");
  assert.equal(page.el("reader-body").textContent, "");
  assert.equal(page.visible("screen-app"), true);
  assert.equal(page.wants(), 0);
  // Even reopening the same recipe starts from the top, never the prior account's scroll.
  const reopened = page.buttons(Reader.TEXT.openAction);
  if (reopened.length > 0) {
    reopened[0].click();
    await page.settle();
    assert.equal(page.el("reader-body").scrollTop, 0);
  }
});

domScenario("wp3_dom_consent_prompt_is_explicit_and_source_glass_is_ephemeral", async () => {
  const withGlass = (glass, required) =>
    recipeResponse({
      messageId: "2",
      position: 0,
      sourceGlassMl: glass,
      measures: recipeMeasuresBlock({
        messageId: "2",
        position: 0,
        sourceGlassMl: glass,
        sourceGlassRequired: required,
      }),
    });
  const page = await domOpen({
    structured: true,
    recipe2: withGlass(null, true),
    routes: ({ net }) => {
      net.route(
        "GET",
        new RegExp(recipePath(CONV_A, "2", 0) + "(\\?|$)"),
        (request) => (/source_glass_ml=200/.test(request.url) ? withGlass(200, false) : withGlass(null, true))
      );
      net.route(
        "POST",
        "/api/conversations/" + CONV_A + "/messages",
        exactError(409, "recipe_consent_required", { reset_boundary: "2" }),
        exactTurnResponse(CONV_A, { userId: "10", assistantId: "11", userText: "Как сварить?" })
      );
    },
  });
  page.buttons(Reader.TEXT.openAction)[0].click();
  await page.settle();
  const body = () => page.el("reader-body");

  // Source glass: optional, no default; choosing is a read-only GET with the echo checked.
  const radios = body()
    .byTag("input")
    .filter((input) => input.getAttribute("type") === "radio");
  assert.ok(radios.length >= 2, "the source-glass question is offered without a default");
  assert.equal(radios.every((radio) => radio.checked === false), true, "no capacity is chosen by default");
  radios[0].checked = true;
  radios[0].fire("change");
  await page.settle();
  assert.match(page.net.requests("GET", recipePath(CONV_A, "2", 0)).pop().url, /source_glass_ml=200/);
  assert.equal(page.wants(), 0, "source glass is presentation only and never mutates");

  // Bound composer send: the consent challenge is shown; confirm sends the same marked key with consent.
  page.el("composer-input").value = "Как сварить?";
  page.el("composer-input").fire("input");
  page.el("send").click();
  await page.settle();
  assert.equal(page.el("composer-consent").hidden, false);
  assert.match(page.el("composer-consent-text").textContent, /подтвердите/i);
  assert.equal(page.el("composer-consent-recipe").hidden, false);
  assert.ok(page.el("composer-consent-recipe").textContent.includes("Борщ"), "the captured recipe is named");
  assert.equal(page.el("composer-consent-question").hidden, false);
  assert.ok(page.el("composer-consent-question").textContent.includes("Как сварить?"), "the captured question is named");
  assert.equal(page.el("composer-input").readOnly, true, "the composer waits for the explicit consent");
  page.el("composer-consent-confirm").click();
  await page.settle();
  assert.equal(page.el("composer-consent").hidden, true);
  assert.equal(page.el("composer-consent-recipe").hidden, true);
  assert.equal(page.el("composer-consent-question").hidden, true);
  const posts = page.net.requests("POST", "/api/conversations/" + CONV_A + "/messages");
  assert.equal(posts.length, 2);
  assert.equal(posts[1].headers["idempotency-key"], posts[0].headers["idempotency-key"]);
  assert.deepEqual(posts[1].body.recipe, { message_id: "2", position: 0 });
  assert.deepEqual(posts[1].body.consent, { message_id: "2", position: 0, reset_boundary: "2" });
  assert.ok(page.el("messages").textContent.includes("Сварите бульон."));
});

domScenario("wp3_dom_generation_off_reader_on_access_and_favorite_removal", async () => {
  const fav = exactFavoriteSummary(FAV_1, "2", "Борщ", 0, 1);
  const adjacent = exactFavoriteSummary(FAV_2, "2", "Уха", 1, 1);
  const page = await domOpen({
    shell: dom.shells.plain,
    structured: false,
    favorites: [fav, adjacent],
    routes: ({ net }) => {
      net.route("GET", "/api/favorites/" + FAV_1, exactFavoriteDetail(fav));
      net.route("DELETE", "/api/favorites/s2~" + FAV_1, exactError(404, "favorite_not_found"));
    },
  });
  // Generation (structured Save) is OFF; Reader is ON and still opens stored recipes.
  assert.equal(page.buttons("Сохранить «Борщ»").length, 0);
  const openButtons = page.buttons(Reader.TEXT.openAction);
  assert.equal(openButtons.length, 2);
  openButtons[0].click();
  await page.settle();
  assert.equal(page.visible("reader"), true);
  assert.ok(page.el("reader-body").textContent.includes("свекла — 2 шт."));
  const body = () => page.el("reader-body");
  // Saved favorite controls are bound to the captured recipe and confirm before deleting.
  assert.ok(body().textContent.includes(Reader.TEXT.favoriteSavedLabel));
  body().buttons(Reader.TEXT.favoriteRemove)[0].click();
  await page.settle();
  assert.ok(body().textContent.includes(Reader.TEXT.favoriteRemoveAsk));
  body().buttons(Reader.TEXT.favoriteRemoveKeep)[0].click();
  await page.settle();
  assert.equal(page.net.requests("DELETE", /.*/).length, 0, "the safe answer deletes nothing");
  body().buttons(Reader.TEXT.favoriteRemove)[0].click();
  await page.settle();
  body().buttons(Reader.TEXT.favoriteRemoveConfirm)[0].click();
  await page.settle();
  const deletes = page.net.requests("DELETE", /.*/);
  assert.equal(deletes.length, 1);
  assert.equal(deletes[0].url, "/api/favorites/s2~" + FAV_1);
  assert.equal(page.net.requests("DELETE", new RegExp(FAV_2 + "$")).length, 0);
  assert.equal(page.net.requests("GET", "/api/favorites/" + FAV_1).length, 1, "the captured copy was verified before DELETE");
});

domScenario("wp3_dom_edited_favorite_removal_requires_review_in_favorites", async () => {
  const original = exactFavoriteSummary(FAV_1, "2", "Борщ", 0, 2);
  const edited = exactFavoriteDetail(exactFavoriteSummary(FAV_1, "2", "Мой борщ", 0, 3));
  edited.body.ingredients[0].amount = "3 шт.";
  const page = await domOpen({
    structured: true,
    favorites: [original],
    routes: ({ net }) => {
      net.route("GET", "/api/favorites/" + FAV_1, edited);
      net.route("DELETE", "/api/favorites/s2~" + FAV_1, exactError(404, "favorite_not_found"));
    },
  });
  const reader = page.el("reader-body");
  page.buttons(Reader.TEXT.openAction)[0].click();
  await page.settle();
  reader.buttons(Reader.TEXT.favoriteRemove)[0].click();
  await page.settle();
  reader.buttons(Reader.TEXT.favoriteRemoveConfirm)[0].click();
  await page.settle();
  assert.equal(page.net.requests("DELETE", /.*/).length, 0);
  assert.equal(reader.buttons(Reader.TEXT.favoriteRemove).length, 0);
  assert.equal(reader.buttons(Reader.TEXT.favoriteRemoveConfirm).length, 0);
  assert.ok(reader.textContent.includes("свекла — 2 шт."));
  assert.equal(reader.buttons(Reader.TEXT.shoppingAction).length, 1);

  reader.buttons(Reader.TEXT.favoriteOpen)[0].click();
  await page.settle();
  const favorite = page.el("recipe-body");
  assert.equal(page.visible("recipe"), true);
  assert.equal(page.el("recipe-title").textContent, "Мой борщ");
  assert.ok(favorite.textContent.includes("свекла — 3 шт."));
  favorite.buttons(H.Logic.TEXT.removeAction)[0].click();
  await page.settle();
  assert.equal(page.net.requests("DELETE", /.*/).length, 0);
  favorite.buttons(H.Logic.TEXT.removeConfirm)[0].click();
  await page.settle();
  assert.deepEqual(page.net.requests("DELETE", /.*/).map((request) => request.url), ["/api/favorites/s2~" + FAV_1]);
});

Object.defineProperty(module.exports, "__dom", {
  value: { scenarios: dom.scenarios, setShell: domSetShell },
  enumerable: false,
});
Object.defineProperty(module.exports, "__helpers", {
  value: {
    makeReaderEnv,
    bootReader,
    recipeResponse,
    recipeReadBody,
    recipeMeasuresBlock,
    exactError,
    exactTurnResponse,
    exactFavoriteSummary,
    exactFavoriteDetail,
    exactFavoriteList,
    signedInRoutes,
    routeRecipe,
    recipePath,
    exactMsg,
    CORR: corr,
  },
  enumerable: false,
});
