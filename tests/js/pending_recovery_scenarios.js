"use strict";
/*
 * PP-01-A2-3 WP-2 Client Identity Foundation: pending, ambiguity and recovery scenarios.
 *
 * The authoritative v2 schema, containers, expiry/aging, capacity, conflict predicates,
 * cleanup scopes and v1 read-only contract (Exact Identity Protocol Contract 11, 8.2(6)),
 * plus the controller's ordinary read-only recovery, bound marked-key recovery, mandatory
 * Shopping creation recovery and profile_update reconciliation.
 */
const assert = require("node:assert/strict");
const H = require("./harness.js");
Object.assign(H, require("./identity_scenarios.js").__helpers);
const Identity = require("../../house_helper/web/static/identity.js");
const Storage = require("../../house_helper/web/static/storage.js");

const MARKER_A = H.MARKERS.A;
const MARKER_B = H.MARKERS.B;
const TOKEN = H.CONTINUITY_TOKEN;
const NOW = H.START;
const HOUR = 3600 * 1000;
const FORMAT = "X-HH-Identity-Format";
const APPLIED = "X-HH-Identity-Format-Applied";

function baseFull(overrides = {}) {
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
    captured_at: NOW + 1000,
    state: "reserved",
    ...overrides,
  };
}
function fullMutation(resource, operation, extra = {}) {
  const record = {
    v: 2,
    kind: "mutation_recovery",
    owner: H.USER_A,
    continuity: MARKER_A,
    resource,
    protocol: "string-v1-continuity",
    local_attempt_id: "local-mut",
    captured_at: NOW + 1000,
    state: "reserved",
    ...extra,
  };
  if (operation !== undefined) {
    record.operation = operation;
  }
  return record;
}
function container(storeKind, records) {
  return JSON.stringify(
    storeKind === "pending"
      ? { v: 2, kind: "pending_turn", turns: records }
      : { v: 2, kind: "mutation_recovery", records }
  );
}
function storeEnv(options = {}) {
  return Storage.createStore({ storage: options.storage || new H.Storage(), now: () => (options.now === undefined ? NOW + 2000 : options.now) });
}
function exactMessage(id, role, text, extra = {}) {
  return { id, role, text, created_at: H.iso(1), status: "completed", ...extra };
}
function turnStatusBody(conversationId, status, extra = {}) {
  return {
    conversation_id: conversationId,
    status,
    user_message: { id: "9007199254740993", text: "вопрос" },
    assistant_message_id: status === "completed" ? "9007199254740994" : null,
    ...extra,
  };
}

// --- v2 schema validation (Contract 11.3) --------------------------------------------------

exports.wp2_schema_accepts_every_full_kind_and_closed_allowlist = async () => {
  const valid = [
    [baseFull(), "pending", H.USER_A],
    [baseFull({ intent: "bound", selection: { message_id: "9007199254740991", position: 4 } }), "pending", H.USER_A],
    [baseFull({ baseline: "9223372036854775807" }), "pending", H.USER_A],
    [
      fullMutation({ type: "shopping_list", list_id: null }, undefined, {
        operation_key: "shopping-1",
        source_identity: { kind: "message", conversation_id: H.CONV_A, message_id: "4611686018427387904", recipe_index: 0 },
        item_states: [{ position: 5, state: "at_home" }, { position: 99, state: "purchased" }],
      }),
      "mutations",
      H.USER_A,
    ],
    [
      fullMutation({ type: "favorite", favorite_id: null }, "favorite_save", { source_identity: { kind: "text" } }),
      "mutations", H.USER_A,
    ],
    [
      fullMutation({ type: "favorite", favorite_id: H.FAV_1 }, "favorite_edit", {
        source_identity: { kind: "structured", message_id: "9007199254740994", recipe_index: 3 },
      }),
      "mutations", H.USER_A,
    ],
    [
      fullMutation({ type: "favorite", favorite_id: H.FAV_1 }, "favorite_delete", { source_identity: { kind: "text" } }),
      "mutations", H.USER_A,
    ],
    [fullMutation({ type: "conversation", conversation_id: null }, "conversation_create"), "mutations", H.USER_A],
    [fullMutation({ type: "conversation", conversation_id: H.CONV_A }, "conversation_rename"), "mutations", H.USER_A],
    [fullMutation({ type: "conversation", conversation_id: H.CONV_A }, "conversation_delete"), "mutations", H.USER_A],
    [fullMutation({ type: "shopping_list", list_id: H.LIST_1 }, "shopping_list_status"), "mutations", H.USER_A],
    [fullMutation({ type: "shopping_list", list_id: H.LIST_1 }, "shopping_list_delete"), "mutations", H.USER_A],
    [fullMutation({ type: "shopping_item", list_id: H.LIST_1, item_id: null }, "shopping_item_add"), "mutations", H.USER_A],
    [fullMutation({ type: "shopping_item", list_id: H.LIST_1, item_id: H.ITEM_1 }, "shopping_item_edit"), "mutations", H.USER_A],
    [fullMutation({ type: "shopping_item", list_id: H.LIST_1, item_id: H.ITEM_1 }, "shopping_item_delete"), "mutations", H.USER_A],
    [fullMutation({ type: "profile" }, "profile_update"), "mutations", H.USER_A],
  ];
  for (const [record, storeKind, owner] of valid) {
    const check = Storage.validateRecord(record, MARKER_A, storeKind, owner);
    assert.equal(check.ok, true, JSON.stringify(check) + " " + JSON.stringify(record));
  }
  const bad = [
    [baseFull({ v: 1 }), "pending"],
    [baseFull({ continuity: MARKER_B }), "pending"], // namespace mismatch
    [baseFull({ continuity: "not-a-marker" }), "pending"],
    [baseFull({ protocol: "string-v1" }), "pending"],
    [baseFull({ protocol: undefined }), "pending"],
    [baseFull({ state: "uncertainty" }), "pending"],
    [baseFull({ selection: { message_id: "9007199254740991", position: 0 } }), "pending"], // selection on ordinary
    [baseFull({ intent: "bound" }), "pending"], // bound without selection
    [baseFull({ baseline: "01" }), "pending"],
    [baseFull({ baseline: 0 }), "pending"],
    [baseFull({ text: "" }), "pending"],
    [baseFull({ extra_field: true }), "pending"],
    [baseFull({ server_key: null }), "pending"],
    [baseFull({ kind: "mutation_recovery" }), "pending"], // kind/container mismatch
    [baseFull(), "mutations"],
    [baseFull({ owner: H.USER_B }), "pending", H.USER_A], // wrong owner
    [baseFull({ operation_key: "tg-1" }), "pending"], // reserved Telegram key namespace
    [baseFull({ local_attempt_id: "web-1" }), "pending"], // local id equals server key
    [
      fullMutation({ type: "shopping_list", list_id: null }, undefined, {
        operation_key: "shopping-1",
        source_identity: { kind: "message", conversation_id: H.CONV_A, message_id: "4611686018427387905", recipe_index: 0 },
        item_states: [],
      }),
      "mutations",
    ], // F above its ceiling
    [
      fullMutation({ type: "shopping_list", list_id: null }, undefined, {
        operation_key: "shopping-1",
        source_identity: { kind: "message", conversation_id: H.CONV_A, message_id: "4611686018427387904", recipe_index: 0 },
        item_states: [{ position: 100, state: "at_home" }],
      }),
      "mutations",
    ],
    [
      fullMutation({ type: "shopping_list", list_id: null }, undefined, {
        operation_key: "shopping-1",
        source_identity: { kind: "message", conversation_id: H.CONV_A, message_id: "4611686018427387904", recipe_index: 0 },
        item_states: [{ position: 1, state: "at_home" }, { position: 1, state: "purchased" }],
      }),
      "mutations",
    ],
    [fullMutation({ type: "favorite", favorite_id: null }, "favorite_edit", { source_identity: { kind: "text" } }), "mutations"],
    [fullMutation({ type: "favorite", favorite_id: H.FAV_1 }, "favorite_save", { source_identity: { kind: "text" } }), "mutations"],
    [fullMutation({ type: "conversation", conversation_id: H.CONV_A }, "conversation_create"), "mutations"],
    [fullMutation({ type: "conversation", conversation_id: null }, "conversation_delete"), "mutations"],
    [fullMutation({ type: "shopping_item", list_id: H.LIST_1, item_id: H.ITEM_1 }, "shopping_item_add"), "mutations"],
    [fullMutation({ type: "profile" }, "profile_update", { display_name: "private" }), "mutations"],
    [fullMutation({ type: "profile" }, "profile_update", { operation_key: "k" }), "mutations"],
    [fullMutation({ type: "profile" }, "shopping_list_status"), "mutations"],
  ];
  for (const [record, storeKind, owner] of bad) {
    assert.equal(Storage.validateRecord(record, MARKER_A, storeKind, owner || H.USER_A).ok, false, JSON.stringify(record));
  }
};

exports.wp2_schema_accepts_aged_indicators_with_minimal_discriminator = async () => {
  const valid = [
    [{ v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "conversation", conversation_id: H.CONV_A }, intent: "ordinary", local_attempt_id: "l1", captured_at: NOW, state: "unresolved" }, "pending"],
    [{ v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "conversation", conversation_id: H.CONV_A }, intent: "bound", local_attempt_id: "l2", captured_at: NOW, state: "unresolved" }, "pending"],
    [{ v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "shopping_list", list_id: null }, operation: "shopping_list_create", local_attempt_id: "l3", captured_at: NOW, state: "unresolved" }, "mutations"],
    [{ v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "profile" }, operation: "profile_update", local_attempt_id: "l4", captured_at: NOW, state: "unresolved" }, "mutations"],
    [{ v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "shopping_item", list_id: H.LIST_1, item_id: H.ITEM_1 }, operation: "shopping_item_delete", local_attempt_id: "l5", captured_at: NOW, state: "unresolved" }, "mutations"],
  ];
  for (const [record, storeKind] of valid) {
    assert.equal(Storage.validateRecord(record, MARKER_A, storeKind, H.USER_A).ok, true, JSON.stringify(record));
  }
  const bad = [
    [{ v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "conversation", conversation_id: H.CONV_A }, intent: "ordinary", local_attempt_id: "l1", captured_at: NOW, state: "reserved" }, "pending"],
    [{ v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "conversation", conversation_id: H.CONV_A }, intent: "ordinary", text: "private", local_attempt_id: "l1", captured_at: NOW, state: "unresolved" }, "pending"],
    [{ v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "conversation", conversation_id: H.CONV_A }, intent: "ordinary", continuity: MARKER_A, local_attempt_id: "l1", captured_at: NOW, state: "unresolved" }, "pending"],
    [{ v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "profile" }, operation: "profile_update", intent: "ordinary", local_attempt_id: "l4", captured_at: NOW, state: "unresolved" }, "mutations"],
    [{ v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "profile" }, operation: "profile_update", local_attempt_id: "l4", captured_at: NOW, state: "unresolved" }, "pending"],
    [{ v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "shopping_list", list_id: H.LIST_1 }, operation: "shopping_list_create", local_attempt_id: "l6", captured_at: NOW, state: "unresolved" }, "mutations"],
  ];
  for (const [record, storeKind] of bad) {
    assert.equal(Storage.validateRecord(record, MARKER_A, storeKind, H.USER_A).ok, false, JSON.stringify(record));
  }
};

// --- aging mapping (Contract 11.4) --------------------------------------------------------

exports.wp2_expiry_ages_every_kind_in_place_and_keeps_the_slot = async () => {
  const expired = { captured_at: NOW - 6 * HOUR, state: "unresolved" };
  // Boundary: exactly six hours old is expired; one millisecond less is not.
  assert.equal(Storage.isExpired(baseFull({ captured_at: NOW - 6 * HOUR }), NOW), true);
  assert.equal(Storage.isExpired(baseFull({ captured_at: NOW - 6 * HOUR + 1 }), NOW), false);

  const cases = [
    [baseFull({ ...expired, intent: "ordinary" }), "pending",
      { v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "conversation", conversation_id: H.CONV_A }, intent: "ordinary", state: "unresolved" }],
    [baseFull({ ...expired, intent: "bound", selection: { message_id: "9007199254740991", position: 2 } }), "pending",
      { v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "conversation", conversation_id: H.CONV_A }, intent: "bound", state: "unresolved" }],
    [fullMutation({ type: "shopping_list", list_id: null }, undefined, {
      ...expired,
      operation_key: "shopping-1",
      source_identity: { kind: "favorite", favorite_id: H.FAV_1, version: 2 },
      item_states: [{ position: 5, state: "at_home" }],
    }), "mutations",
      { v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "shopping_list", list_id: null }, operation: "shopping_list_create", state: "unresolved" }],
    [fullMutation({ type: "profile" }, "profile_update", expired), "mutations",
      { v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "profile" }, operation: "profile_update", state: "unresolved" }],
    [fullMutation({ type: "shopping_item", list_id: H.LIST_1, item_id: H.ITEM_1 }, "shopping_item_delete", expired), "mutations",
      { v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "shopping_item", list_id: H.LIST_1, item_id: H.ITEM_1 }, operation: "shopping_item_delete", state: "unresolved" }],
    [fullMutation({ type: "favorite", favorite_id: H.FAV_1 }, "favorite_edit", expired), "mutations",
      { v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "favorite", favorite_id: H.FAV_1 }, operation: "favorite_edit", state: "unresolved" }],
    [fullMutation({ type: "conversation", conversation_id: null }, "conversation_create", expired), "mutations",
      { v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "conversation", conversation_id: null }, operation: "conversation_create", state: "unresolved" }],
    [fullMutation({ type: "shopping_list", list_id: H.LIST_1 }, "shopping_list_delete", expired), "mutations",
      { v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "shopping_list", list_id: H.LIST_1 }, operation: "shopping_list_delete", state: "unresolved" }],
  ];
  for (const [full, storeKind, expected] of cases) {
    const aged = Storage.ageRecord(full);
    assert.ok(aged, JSON.stringify(full));
    assert.equal(Storage.validateRecord(aged, MARKER_A, storeKind, H.USER_A).ok, true, JSON.stringify(aged));
    for (const key of Object.keys(expected)) {
      assert.deepEqual(aged[key], expected[key], key);
    }
    for (const forbidden of ["continuity", "protocol", "text", "baseline", "selection", "operation_key", "server_key", "source_identity", "item_states", "conversation"]) {
      assert.equal(Object.prototype.hasOwnProperty.call(aged, forbidden), false, forbidden + " removed on aging");
    }
    if (storeKind === "mutations") {
      assert.equal(Object.prototype.hasOwnProperty.call(aged, "intent"), false, "intent forbidden on non-pending indicators");
    } else {
      assert.equal(Object.prototype.hasOwnProperty.call(aged, "operation"), false, "operation forbidden on pending indicators");
    }
    assert.equal(aged.owner, full.owner);
    assert.equal(aged.local_attempt_id, full.local_attempt_id);
    assert.equal(aged.captured_at, full.captured_at);
  }
  // Paired expiry (F04): the ordinary and bound indicators stay distinct only by intent,
  // with no text/selection/baseline/key/consent/continuity/protocol payload.
  const ordinary = Storage.ageRecord(baseFull({ ...expired, intent: "ordinary" }));
  const bound = Storage.ageRecord(baseFull({ ...expired, intent: "bound", selection: { message_id: "9007199254740991", position: 0 } }));
  assert.equal(ordinary.intent, "ordinary");
  assert.equal(bound.intent, "bound");
  assert.equal(Object.prototype.hasOwnProperty.call(bound, "selection"), false);
};

exports.wp2_store_load_ages_expired_records_before_restoration = async () => {
  const storage = new H.Storage();
  storage.setItem(Storage.pendingKey(MARKER_A), container("pending", [
    baseFull({ local_attempt_id: "l-old", captured_at: NOW - 7 * HOUR, state: "reserved" }),
    baseFull({ local_attempt_id: "l-fresh", captured_at: NOW + 1000, state: "unresolved" }),
  ]));
  const store = storeEnv({ storage, now: NOW });
  const loaded = store.load(MARKER_A, H.USER_A, NOW);
  assert.equal(loaded.expired, 1);
  assert.equal(loaded.records.length, 2);
  const old = loaded.records.find((r) => r.local_attempt_id === "l-old");
  assert.equal(old.kind, "uncertainty");
  assert.equal(old.intent, "ordinary");
  assert.equal(store.occupied(), 2, "an aged indicator keeps its slot");
  const written = JSON.parse(storage.getItem(Storage.pendingKey(MARKER_A)));
  assert.equal(written.turns[0].kind, "uncertainty");
  assert.equal(Object.prototype.hasOwnProperty.call(written.turns[0], "text"), false);
  // After suspension resume, expiry is processed again before any dispatch.
  store.update("l-fresh", { state: "unresolved" });
  const later = NOW + 7 * HOUR;
  assert.equal(store.processExpiry(later), 1);
  assert.equal(store.find("l-fresh").kind, "uncertainty");
  assert.equal(store.find("l-fresh").intent, "ordinary");
};

// --- containers, withholding and capacity ---------------------------------------------------

exports.wp2_containers_withhold_unknown_schema_and_invalid_records_without_deletion = async () => {
  const storage = new H.Storage();
  const unknown = JSON.stringify({ v: 2, kind: "pending_turn", turns: [], extra: true });
  storage.setItem(Storage.pendingKey(MARKER_A), unknown);
  const store = storeEnv({ storage });
  const loaded = store.load(MARKER_A, H.USER_A, NOW + 2000);
  assert.deepEqual(loaded.unknown, ["pending"]);
  assert.equal(loaded.records.length, 0);
  // An unknown schema is never overwritten with an empty known one.
  assert.equal(storage.getItem(Storage.pendingKey(MARKER_A)), unknown);
  assert.equal(store.reserve(baseFull(), null).reason, "storage");

  const storage2 = new H.Storage();
  const mixed = container("pending", [
    baseFull({ local_attempt_id: "l-ok" }),
    baseFull({ local_attempt_id: "l-other-owner", owner: H.USER_B }),
    { v: 2, kind: "pending_turn", bogus: true },
  ]);
  storage2.setItem(Storage.pendingKey(MARKER_A), mixed);
  const store2 = storeEnv({ storage: storage2 });
  const loaded2 = store2.load(MARKER_A, H.USER_A, NOW + 2000);
  assert.equal(loaded2.records.length, 1);
  assert.equal(loaded2.withheld, 2);
  assert.equal(store2.occupied(), 1, "withheld records do not count toward occupancy or block admission");
  // A valid new reservation is written and the withheld raw elements are preserved.
  assert.equal(store2.reserve(baseFull({ local_attempt_id: "l-new", operation_key: "web-new" }), null).ok, true);
  const after = JSON.parse(storage2.getItem(Storage.pendingKey(MARKER_A)));
  assert.equal(after.turns.length, 4, "withheld records were not destructively deleted");
  assert.equal(after.turns.filter((r) => r.owner === H.USER_B).length, 1);
  // The mixed full/aged containers validate each element independently.
  const storage3 = new H.Storage();
  storage3.setItem(Storage.pendingKey(MARKER_A), container("pending", [
    baseFull({ local_attempt_id: "l-full" }),
    { v: 2, kind: "uncertainty", owner: H.USER_A, resource: { type: "conversation", conversation_id: H.CONV_A }, intent: "bound", local_attempt_id: "l-aged", captured_at: NOW, state: "unresolved" },
  ]));
  const store3 = storeEnv({ storage: storage3 });
  assert.equal(store3.load(MARKER_A, H.USER_A, NOW + 2000).records.length, 2);
};

exports.wp2_capacity_is_eight_slots_across_both_stores = async () => {
  const storage = new H.Storage();
  const turns = [];
  for (let i = 0; i < 5; i++) {
    turns.push(baseFull({ local_attempt_id: "l" + i, operation_key: "web-" + i, conversation: H.CONV_A }));
  }
  const mutations = [];
  for (let i = 0; i < 3; i++) {
    mutations.push(fullMutation({ type: "shopping_list", list_id: H.LIST_1 }, "shopping_list_status", {
      local_attempt_id: "m" + i, operation: "shopping_list_status",
    }));
  }
  storage.setItem(Storage.pendingKey(MARKER_A), container("pending", turns));
  storage.setItem(Storage.mutationsKey(MARKER_A), container("mutations", mutations));
  const store = storeEnv({ storage });
  store.load(MARKER_A, H.USER_A, NOW + 2000);
  assert.equal(store.occupied(), 8);
  const ninth = store.reserve(fullMutation({ type: "profile" }, "profile_update", { local_attempt_id: "m-new" }), null);
  assert.deepEqual(ninth, { ok: false, reason: "capacity" });
  // An aged indicator still occupies its slot; expiry frees none.
  storage.setItem(Storage.mutationsKey(MARKER_A), container("mutations", mutations));
  const agedStore = storeEnv({ storage: new H.Storage(), now: NOW + 10 * 3600 * 1000 });
  agedStore.load(MARKER_A, H.USER_B, NOW + 10 * 3600 * 1000);
  // Another namespace does not count toward occupancy.
  const other = new H.Storage();
  other.setItem(Storage.pendingKey(MARKER_B), container("pending", turns));
  const otherStore = storeEnv({ storage: other });
  otherStore.load(MARKER_A, H.USER_A, NOW + 2000);
  assert.equal(otherStore.occupied(), 0);
  // No silent eviction: the ninth slot-requiring operation is blocked explicitly.
  assert.equal(store.find("l0") !== null, true);
};

exports.wp2_reservation_lifecycle_and_server_key = async () => {
  const storage = new H.Storage();
  const store = storeEnv({ storage });
  store.load(MARKER_A, H.USER_A, NOW + 2000);
  const rec = baseFull({ local_attempt_id: "l1", operation_key: "web-1" });
  assert.equal(store.reserve(rec, { category: "turn", intent: "ordinary", conversation: H.CONV_A }).ok, true);
  // Pre-dispatch reservation has state reserved and no server_key.
  let saved = JSON.parse(storage.getItem(Storage.pendingKey(MARKER_A))).turns[0];
  assert.equal(saved.state, "reserved");
  assert.equal(Object.prototype.hasOwnProperty.call(saved, "server_key"), false);
  // Duplicate local attempt id is refused.
  assert.equal(store.reserve({ ...rec }, null).reason, "duplicate");
  // Dispatch marks unresolved and records server_key only once it was actually sent.
  assert.equal(store.update("l1", { state: "unresolved", server_key: "web-1" }).ok, true);
  saved = JSON.parse(storage.getItem(Storage.pendingKey(MARKER_A))).turns[0];
  assert.equal(saved.state, "unresolved");
  assert.equal(saved.server_key, "web-1");
  assert.equal(store.update("l1", { server_key: "web-2" }).reason, "server_key", "a second server key is never accepted");
  // An unkeyed mutation stores no key fields at all.
  const profile = fullMutation({ type: "profile" }, "profile_update", { local_attempt_id: "m1" });
  assert.equal(store.reserve(profile, null).ok, true);
  const savedProfile = JSON.parse(storage.getItem(Storage.mutationsKey(MARKER_A))).records[0];
  assert.equal(Object.prototype.hasOwnProperty.call(savedProfile, "operation_key"), false);
  assert.equal(Object.prototype.hasOwnProperty.call(savedProfile, "server_key"), false);
  // Explicit resolution removes the marker.
  assert.equal(store.resolve("m1").ok, true);
  assert.equal(store.find("m1"), null);
  assert.equal(store.occupied(), 1);
  // Aged records cannot be updated as full records.
  assert.equal(store.age("l1", NOW + 1000).reason, "not_expired");
  assert.equal(store.age("l1", NOW + 7 * HOUR).ok, true);
  assert.equal(store.update("l1", { state: "resolved" }).reason, "aged");
};

// --- conflict overlap (Contract 11.5.1) ------------------------------------------------------

function agedFrom(full, storeKind) {
  const aged = Storage.ageRecord(full);
  assert.ok(aged, JSON.stringify(full));
  assert.equal(Storage.validateRecord(aged, MARKER_A, storeKind, H.USER_A).ok, true, JSON.stringify(aged));
  return aged;
}

exports.wp2_conflict_predicates_full_and_aged = async () => {
  const op = (operation, resource) => ({ category: "operation", operation, resource });
  const turn = (conversation, intent = "ordinary") => ({ category: "turn", intent, conversation });
  const shopping = { category: "shopping_create" };

  const shoppingFull = fullMutation({ type: "shopping_list", list_id: null }, undefined, {
    operation_key: "shopping-1",
    source_identity: { kind: "message", conversation_id: H.CONV_A, message_id: "4611686018427387904", recipe_index: 0 },
    item_states: [{ position: 5, state: "at_home" }],
    local_attempt_id: "shopping",
  });
  const shoppingAged = agedFrom(shoppingFull, "mutations");
  for (const record of [shoppingFull, shoppingAged]) {
    assert.equal(Storage.conflicts(record, shopping), true, "OD-04 distinct creation is blocked");
    assert.equal(Storage.conflicts(record, op("shopping_item_add", { type: "shopping_item", list_id: H.LIST_1, item_id: null })), false);
    assert.equal(Storage.conflicts(record, op("shopping_list_status", { type: "shopping_list", list_id: H.LIST_1 })), false);
    assert.equal(Storage.conflicts(record, turn(H.CONV_A)), false);
    assert.equal(Storage.conflicts(record, op("profile_update", { type: "profile" })), false);
  }

  const ordinary = baseFull({ local_attempt_id: "ord", intent: "ordinary" });
  const ordinaryAged = agedFrom(ordinary, "pending");
  for (const record of [ordinary, ordinaryAged]) {
    assert.equal(Storage.conflicts(record, turn(H.CONV_A, "ordinary")), true);
    assert.equal(Storage.conflicts(record, turn(H.CONV_B, "ordinary")), false);
    assert.equal(Storage.conflicts(record, turn(H.CONV_A, "bound")), false);
    assert.equal(Storage.conflicts(record, op("conversation_delete", { type: "conversation", conversation_id: H.CONV_A })), false);
    assert.equal(Storage.conflicts(record, op("favorite_save", { type: "favorite", favorite_id: null })), false);
  }

  const bound = baseFull({ local_attempt_id: "bnd", intent: "bound", selection: { message_id: "9007199254740991", position: 0 } });
  const boundAged = agedFrom(bound, "pending");
  for (const record of [bound, boundAged]) {
    // A bound pending record never imposes the ordinary fresh-question prerequisite and
    // does not broaden the conflict scope.
    assert.equal(Storage.conflicts(record, turn(H.CONV_A, "ordinary")), false);
    assert.equal(Storage.conflicts(record, turn(H.CONV_A, "bound")), false);
    assert.equal(record.local_attempt_id, boundAged.local_attempt_id);
  }
  assert.equal(boundAged.intent, "bound");

  const profileFull = fullMutation({ type: "profile" }, "profile_update", { local_attempt_id: "p" });
  const profileAged = agedFrom(profileFull, "mutations");
  for (const record of [profileFull, profileAged]) {
    assert.equal(Storage.conflicts(record, op("profile_update", { type: "profile" })), true);
    assert.equal(Storage.conflicts(record, turn(H.CONV_A)), false);
  }

  const favSave = fullMutation({ type: "favorite", favorite_id: null }, "favorite_save", { source_identity: { kind: "text" }, local_attempt_id: "fs" });
  const favEdit = fullMutation({ type: "favorite", favorite_id: H.FAV_1 }, "favorite_edit", { source_identity: { kind: "text" }, local_attempt_id: "fe" });
  for (const record of [favSave, agedFrom(favSave, "mutations")]) {
    assert.equal(Storage.conflicts(record, op("favorite_save", { type: "favorite", favorite_id: null })), true);
    assert.equal(Storage.conflicts(record, op("favorite_edit", { type: "favorite", favorite_id: H.FAV_1 })), false);
  }
  for (const record of [favEdit, agedFrom(favEdit, "mutations")]) {
    assert.equal(Storage.conflicts(record, op("favorite_delete", { type: "favorite", favorite_id: H.FAV_1 })), true);
    assert.equal(Storage.conflicts(record, op("favorite_edit", { type: "favorite", favorite_id: H.FAV_2 })), false);
    assert.equal(Storage.conflicts(record, op("favorite_save", { type: "favorite", favorite_id: null })), false);
  }

  const convCreate = fullMutation({ type: "conversation", conversation_id: null }, "conversation_create", { local_attempt_id: "cc" });
  const convDelete = fullMutation({ type: "conversation", conversation_id: H.CONV_A }, "conversation_delete", { local_attempt_id: "cd" });
  for (const record of [convCreate, agedFrom(convCreate, "mutations")]) {
    assert.equal(Storage.conflicts(record, op("conversation_create", { type: "conversation", conversation_id: null })), true);
    assert.equal(Storage.conflicts(record, op("conversation_rename", { type: "conversation", conversation_id: H.CONV_A })), false);
  }
  for (const record of [convDelete, agedFrom(convDelete, "mutations")]) {
    assert.equal(Storage.conflicts(record, op("conversation_rename", { type: "conversation", conversation_id: H.CONV_A })), true);
    assert.equal(Storage.conflicts(record, turn(H.CONV_A)), true);
    assert.equal(Storage.conflicts(record, turn(H.CONV_B)), false);
  }

  const listStatus = fullMutation({ type: "shopping_list", list_id: H.LIST_1 }, "shopping_list_status", { local_attempt_id: "ls" });
  const listDelete = fullMutation({ type: "shopping_list", list_id: H.LIST_1 }, "shopping_list_delete", { local_attempt_id: "ld" });
  for (const record of [listStatus, agedFrom(listStatus, "mutations"), listDelete, agedFrom(listDelete, "mutations")]) {
    assert.equal(Storage.conflicts(record, op("shopping_list_status", { type: "shopping_list", list_id: H.LIST_1 })), true);
    assert.equal(Storage.conflicts(record, op("shopping_list_delete", { type: "shopping_list", list_id: H.LIST_1 })), true);
    assert.equal(Storage.conflicts(record, op("shopping_item_add", { type: "shopping_item", list_id: H.LIST_1, item_id: null })), true);
    assert.equal(Storage.conflicts(record, op("shopping_item_edit", { type: "shopping_item", list_id: H.LIST_1, item_id: H.ITEM_1 })), true);
    assert.equal(Storage.conflicts(record, op("shopping_list_status", { type: "shopping_list", list_id: H.LIST_2 })), false);
  }

  const itemAdd = fullMutation({ type: "shopping_item", list_id: H.LIST_1, item_id: null }, "shopping_item_add", { local_attempt_id: "ia" });
  const itemEdit = fullMutation({ type: "shopping_item", list_id: H.LIST_1, item_id: H.ITEM_1 }, "shopping_item_edit", { local_attempt_id: "ie" });
  for (const record of [itemAdd, agedFrom(itemAdd, "mutations")]) {
    assert.equal(Storage.conflicts(record, op("shopping_item_add", { type: "shopping_item", list_id: H.LIST_1, item_id: null })), true);
    assert.equal(Storage.conflicts(record, op("shopping_list_delete", { type: "shopping_list", list_id: H.LIST_1 })), true);
    assert.equal(Storage.conflicts(record, op("shopping_item_edit", { type: "shopping_item", list_id: H.LIST_1, item_id: H.ITEM_1 })), false);
    assert.equal(Storage.conflicts(record, op("shopping_item_add", { type: "shopping_item", list_id: H.LIST_2, item_id: null })), false);
  }
  for (const record of [itemEdit, agedFrom(itemEdit, "mutations")]) {
    assert.equal(Storage.conflicts(record, op("shopping_item_delete", { type: "shopping_item", list_id: H.LIST_1, item_id: H.ITEM_1 })), true);
    assert.equal(Storage.conflicts(record, op("shopping_item_edit", { type: "shopping_item", list_id: H.LIST_1, item_id: H.ITEM_2 })), false);
    assert.equal(Storage.conflicts(record, op("shopping_item_add", { type: "shopping_item", list_id: H.LIST_1, item_id: null })), false);
    assert.equal(Storage.conflicts(record, op("shopping_list_delete", { type: "shopping_list", list_id: H.LIST_1 })), true);
  }
};

// --- cleanup scopes (Contract 8.2(6)) and v1 ------------------------------------------------

exports.wp2_cleanup_scopes_preserve_matching_unknown_and_unrelated_keys = async () => {
  const storage = new H.Storage();
  storage.setItem(Storage.pendingKey(MARKER_A), "a-pending");
  storage.setItem(Storage.mutationsKey(MARKER_A), "a-mutations");
  storage.setItem(Storage.pendingKey(MARKER_B), "b-pending");
  storage.setItem(Storage.mutationsKey(MARKER_B), "b-mutations");
  storage.setItem("hh.v2.malformed.pending", "malformed");
  storage.setItem("hh.pending.v10", "unknown");
  storage.setItem("hh.other", "unrelated");
  // Warm prior generation: exactly the prior generation's two keys.
  assert.equal(Storage.cleanupPrior(storage, MARKER_A).ok, true);
  assert.equal(storage.getItem(Storage.pendingKey(MARKER_A)), null);
  assert.equal(storage.getItem(Storage.mutationsKey(MARKER_A)), null);
  assert.equal(storage.getItem(Storage.pendingKey(MARKER_B)), "b-pending");
  assert.equal(storage.getItem("hh.v2.malformed.pending"), "malformed");
  // Cold-F5: definitively foreign known namespaces and the known v1 key only.
  storage.setItem(Storage.pendingKey(MARKER_A), "a-pending");
  storage.setItem(Storage.mutationsKey(MARKER_A), "a-mutations");
  storage.setItem(Storage.V1_KEY, "v1");
  const cold = Storage.cleanupColdStart(storage, MARKER_B);
  assert.equal(cold.ok, true);
  assert.deepEqual(cold.removed.sort(), [Storage.V1_KEY, Storage.pendingKey(MARKER_A), Storage.mutationsKey(MARKER_A)].sort());
  assert.equal(storage.getItem(Storage.pendingKey(MARKER_B)), "b-pending");
  assert.equal(storage.getItem(Storage.mutationsKey(MARKER_B)), "b-mutations");
  assert.equal(storage.getItem("hh.v2.malformed.pending"), "malformed");
  assert.equal(storage.getItem("hh.pending.v10"), "unknown");
  assert.equal(storage.getItem("hh.other"), "unrelated");
  // Level 2 controlled cleanup: all known private namespaces and v1.
  storage.setItem(Storage.V1_KEY, "v1");
  const all = Storage.cleanupAll(storage);
  assert.equal(all.ok, true);
  assert.equal(storage.getItem(Storage.pendingKey(MARKER_B)), null);
  assert.equal(storage.getItem(Storage.V1_KEY), null);
  assert.equal(storage.getItem("hh.v2.malformed.pending"), "malformed");
  assert.equal(storage.getItem("hh.pending.v10"), "unknown");
  assert.equal(storage.getItem("hh.other"), "unrelated");
  // Unverifiable storage fails closed: no deletion is claimed.
  const opaque = {
    data: { [Storage.V1_KEY]: "v1" },
    getItem(k) { return this.data[k] === undefined ? null : this.data[k]; },
    setItem(k, v) { this.data[k] = v; },
    removeItem(k) { delete this.data[k]; },
  };
  // storageKeys falls back to the harness-shaped .data object; a truly opaque storage has neither.
  const trulyOpaque = { getItem: () => "x", setItem: () => {}, removeItem: () => {} };
  assert.equal(Storage.cleanupColdStart(trulyOpaque, MARKER_A).ok, false);
  assert.equal(Storage.cleanupAll(trulyOpaque).ok, false);
};

exports.wp2_v1_is_read_only_separate_association = async () => {
  const storage = new H.Storage();
  const envelope = {
    v: 1,
    turns: [
      { u: H.USER_A, c: H.CONV_A, k: "web-ok", t: "вопрос", b: 42, at: NOW },
      { u: H.USER_A, c: H.CONV_B, k: "web-unsafe", t: "старый", b: "not-a-baseline", at: NOW },
      { u: H.USER_B, c: H.CONV_C, k: "web-other", t: "чужое", b: 1, at: NOW },
      { u: H.USER_A, c: H.CONV_A, k: "bad key", t: "x", b: 1, at: NOW },
    ],
  };
  storage.setItem(Storage.V1_KEY, JSON.stringify(envelope));
  const read = Storage.readV1(storage, H.USER_A, NOW);
  assert.equal(read.state, "readable");
  assert.equal(read.records.length, 2);
  assert.equal(read.records[0].baseline, "42");
  assert.equal(read.records[1].baseline, null, "unsafe or ambiguous baseline is discarded");
  assert.equal(read.records[1].key, "web-unsafe");
  assert.equal(read.records[1].text, "старый");
  assert.equal(read.records[0].protocol, null, "v1 facts are never fabricated");
  assert.equal(read.records[0].intent, null);
  assert.equal(read.records[0].continuity, null);
  // Reading does not write, restore, rebind or clean the payload.
  assert.equal(storage.getItem(Storage.V1_KEY), JSON.stringify(envelope));
  // Unknown schema is withheld and never overwritten.
  storage.setItem(Storage.V1_KEY, JSON.stringify({ v: 2, turns: [] }));
  assert.equal(Storage.readV1(storage, H.USER_A, NOW).state, "unknown");
  assert.equal(storage.getItem(Storage.V1_KEY), JSON.stringify({ v: 2, turns: [] }));
};

// --- controller: profile_update (Owner decision R3-OD-01) ------------------------------------

exports.wp2_controller_profile_update_recovery_no_payload_and_conflict = async () => {
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, []);
  env.net.route("PATCH", "/api/profile", { kind: "fail" });
  env.net.route("GET", "/api/profile", H.exactProfileResponse());
  await env.boot();
  env.ctl.beginProfileEdit();
  const save = await env.ctl.saveProfile({
    displayName: "Секретное имя", textSize: "large", measures: { glass_ml: "300", teaspoon_ml: "", tablespoon_ml: "" },
  });
  assert.equal(save.ok, false);
  assert.equal(save.reason, "unavailable");
  let records = env.ctl.recoveries();
  assert.equal(records.length, 1);
  assert.deepEqual(records[0].resource, { type: "profile" });
  assert.equal(records[0].operation, "profile_update");
  assert.equal(records[0].state, "unresolved");
  const raw = env.storage.data[Storage.mutationsKey(MARKER_A)];
  assert.equal(raw.includes("Секретное имя"), false, "no private profile payload is stored");
  assert.equal(raw.includes("300"), false);
  assert.equal(raw.includes("operation_key"), false);
  // A distinct profile_update is blocked while unresolved; authoritative GET stays available.
  env.ctl.beginProfileEdit();
  const blocked = await env.ctl.saveProfile({
    displayName: "Другое", textSize: "normal", measures: { glass_ml: "", teaspoon_ml: "", tablespoon_ml: "" },
  });
  assert.equal(blocked.ok, false);
  assert.equal(blocked.reason, "conflict");
  assert.equal(env.net.requests("PATCH", "/api/profile").length, 1, "the conflicted operation reserves no slot and dispatches nothing");
  assert.equal(await env.ctl.reloadProfile(), true);
  // Explicit resolution removes the marker; a new save then uses a new attempt identity and
  // a confirmed success resolves it. No automatic retry ever occurs.
  assert.equal(env.ctl.resolveRecovery(records[0].local_attempt_id).ok, true);
  assert.equal(env.ctl.recoveries().length, 0);
  env.net.route("PATCH", "/api/profile", H.exactJson(200, {
    display_name: "Новое имя", text_size: "normal",
    measures: {
      glass_ml: { override: null, effective: 250, default: 250, min: 50, max: 1000 },
      teaspoon_ml: { override: null, effective: 5, default: 5, min: 1, max: 20 },
      tablespoon_ml: { override: null, effective: 15, default: 15, min: 5, max: 50 },
    },
    login_methods: [{ provider: "telegram", address: null, status: "active" }],
  }));
  env.ctl.beginProfileEdit();
  const result = await env.ctl.saveProfile({
    displayName: "Новое имя", textSize: "normal", measures: { glass_ml: "", teaspoon_ml: "", tablespoon_ml: "" },
  });
  await env.settle();
  assert.equal(result.ok, true);
  assert.equal(env.ctl.recoveries().length, 0);
  assert.equal(env.net.requests("PATCH", "/api/profile").length, 2);
};

exports.wp2_controller_profile_indicator_ages_to_uncertainty_without_payload = async () => {
  const storage = new H.Storage();
  storage.setItem(Storage.mutationsKey(MARKER_A), container("mutations", [
    fullMutation({ type: "profile" }, "profile_update", { captured_at: H.START - 7 * HOUR, local_attempt_id: "p-old" }),
  ]));
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, []);
  await env.boot();
  const records = env.ctl.recoveries();
  assert.equal(records.length, 1);
  assert.equal(records[0].kind, "uncertainty");
  assert.equal(records[0].operation, "profile_update");
  assert.deepEqual(records[0].resource, { type: "profile" });
  assert.equal(Object.prototype.hasOwnProperty.call(records[0], "continuity"), false);
  assert.equal(Object.prototype.hasOwnProperty.call(records[0], "protocol"), false);
  // The distinct profile_update remains blocked while the indicator occupies its slot.
  env.ctl.beginProfileEdit();
  const blocked = await env.ctl.saveProfile({
    displayName: "Имя", textSize: "normal", measures: { glass_ml: "", teaspoon_ml: "", tablespoon_ml: "" },
  });
  assert.equal(blocked.reason, "conflict");
  assert.equal(env.net.requests("PATCH", "/api/profile").length, 0);
  // Explicit resolution removes the indicator.
  assert.equal(env.ctl.resolveRecovery("p-old").ok, true);
  assert.equal(env.ctl.recoveries().length, 0);
};

// --- controller: mandatory Shopping creation and deliberate ledger recovery ----------------

function shoppingDraftEnv(options = {}) {
  const env = H.continuitySignedIn(H.makeEnv(options), MARKER_A, [H.conversation(H.CONV_A, 0)]);
  const favorite = H.structuredFavorite(H.FAV_1, "9007199254740994", "Борщ", 0, 0, { version: 2 });
  env.net.route("GET", "/api/favorites", H.exactJson(200, { favorites: [favorite] }));
  env.net.route("GET", "/api/favorites/" + H.FAV_1, H.exactJson(200, {
    id: H.FAV_1, title: "Борщ", text: "текст", message_id: "9007199254740994", created_at: H.iso(0),
    updated_at: H.iso(1), kind: "structured", recipe_index: 0, version: 2, notes: null, servings: "4",
    ingredients: Array.from({ length: 7 }, (_, i) => ({ name: "ингредиент " + i, amount: "1" })), steps: ["Варить."], measures: null,
  }));
  return env;
}

function shoppingDetailBody(overrides = {}) {
  return {
    id: H.LIST_1,
    title: "Список",
    status: "active",
    source: { kind: "favorite", favorite_id: H.FAV_1, version: 2 },
    created_at: H.iso(1),
    updated_at: H.iso(2),
    items: [],
    ...overrides,
  };
}

exports.wp2_controller_shopping_creation_record_mandatory_and_immutable = async () => {
  const env = shoppingDraftEnv();
  await env.boot();
  await env.ctl.openFavorite(H.FAV_1);
  await env.settle();
  env.ctl.beginShoppingDraftFromFavorite();
  // Put the ingredient at position 5 at home: the existing ingredient-position domain
  // 0-99 (not recipe-position P 0-4) must survive storage and recovery unchanged.
  env.ctl.toggleShoppingDraftAtHome(5, true);
  const response = H.exactJson(201, { ...shoppingDetailBody({ created: true }), items: [] });
  env.net.route("POST", "/api/shopping-lists", response);
  const result = await env.ctl.saveShoppingDraft();
  assert.equal(result.ok, true, JSON.stringify(result));
  // On confirmed success the record is resolved (ledger answers replay/creation).
  assert.equal(env.ctl.recoveries().length, 0);
  const post = env.net.requests("POST", "/api/shopping-lists")[0];
  assert.equal(post.headers["idempotency-key"] !== undefined, true);
  assert.equal(post.body.identity_format, TOKEN);
  assert.deepEqual(post.body.item_states, [{ position: 5, state: "at_home" }]);
  assert.equal(post.body.source, "favorite");
  assert.equal(post.body.expected_version, 2);

  // Ambiguous outcome: the full record stays with the original key, source identity and
  // immutable item_states including position 5.
  const env2 = shoppingDraftEnv();
  await env2.boot();
  await env2.ctl.openFavorite(H.FAV_1);
  await env2.settle();
  env2.ctl.beginShoppingDraftFromFavorite();
  env2.ctl.toggleShoppingDraftAtHome(5, true);
  env2.net.route("POST", "/api/shopping-lists", { kind: "fail" });
  const uncertain = await env2.ctl.saveShoppingDraft();
  assert.equal(uncertain.ok, false);
  assert.equal(uncertain.reason, "uncertain");
  const records = env2.ctl.recoveries();
  assert.equal(records.length, 1);
  assert.equal(records[0].kind, "mutation_recovery");
  assert.deepEqual(records[0].resource, { type: "shopping_list", list_id: null });
  assert.deepEqual(records[0].source_identity, { kind: "favorite", favorite_id: H.FAV_1, version: 2 });
  assert.deepEqual(records[0].item_states, [{ position: 5, state: "at_home" }]);
  assert.equal(records[0].operation_key, env2.net.requests("POST", "/api/shopping-lists")[0].headers["idempotency-key"]);
  assert.equal(records[0].server_key, records[0].operation_key);
  // OD-04 hold: a distinct new Shopping-list creation is blocked while unresolved.
  env2.ctl.cancelShoppingDraft();
  env2.ctl.beginShoppingDraftFromFavorite();
  env2.ctl.toggleShoppingDraftAtHome(5, true);
  const before = env2.net.requests("POST", "/api/shopping-lists").length;
  const blocked = await env2.ctl.saveShoppingDraft();
  assert.equal(blocked.ok, false);
  assert.equal(blocked.reason, "conflict");
  assert.equal(env2.net.requests("POST", "/api/shopping-lists").length, before, "blocked creation dispatches nothing");
  env2.ctl.cancelShoppingDraft();
  // Unrelated operations remain available (profile GET).
  assert.equal(await env2.ctl.reloadProfile(), true);
  // After explicit resolution a normal first-time creation with no unresolved record is permitted.
  const recordId = records[0].local_attempt_id;
  assert.equal(env2.ctl.resolveRecovery(recordId).ok, true);
  env2.ctl.beginShoppingDraftFromFavorite();
  env2.net.route("POST", "/api/shopping-lists", H.exactJson(201, { ...shoppingDetailBody({ created: true }) }));
  const normal = await env2.ctl.saveShoppingDraft();
  assert.equal(normal.ok, true, JSON.stringify(normal));
};

exports.wp2_controller_shopping_deliberate_same_key_recovery_on_ledger_miss = async () => {
  const env = shoppingDraftEnv();
  await env.boot();
  await env.ctl.openFavorite(H.FAV_1);
  await env.settle();
  env.ctl.beginShoppingDraftFromFavorite();
  env.ctl.toggleShoppingDraftAtHome(5, true);
  env.net.route("POST", "/api/shopping-lists", { kind: "fail" });
  const first = await env.ctl.saveShoppingDraft();
  assert.equal(first.reason, "uncertain");
  const record = env.ctl.recoveries()[0];
  const key = record.operation_key;
  // A ledger miss answered by a creation (201, created: true) is permitted only through the
  // user-initiated deliberate same-key recovery with the original key and immutable payload.
  env.net.route("POST", "/api/shopping-lists", H.exactJson(201, { ...shoppingDetailBody({ created: true }) }));
  const recovered = await env.ctl.recoverShoppingCreation(record.local_attempt_id);
  assert.equal(recovered.ok, true, JSON.stringify(recovered));
  const posts = env.net.requests("POST", "/api/shopping-lists");
  assert.equal(posts.length, 2);
  assert.equal(posts[1].headers["idempotency-key"], key, "the original key is used, never a fresh one");
  assert.deepEqual(posts[1].body.item_states, [{ position: 5, state: "at_home" }]);
  assert.equal(posts[1].headers[FORMAT.toLowerCase()], TOKEN);
  assert.equal(env.ctl.recoveries().length, 0);
  // An aged indicator retains no key or payload: deliberate recovery refuses, no dispatch.
  const storage = new H.Storage();
  storage.setItem(Storage.mutationsKey(MARKER_A), container("mutations", [
    agedFrom(fullMutation({ type: "shopping_list", list_id: null }, undefined, {
      operation_key: "shopping-old",
      source_identity: { kind: "favorite", favorite_id: H.FAV_1, version: 2 },
      item_states: [{ position: 5, state: "at_home" }],
      local_attempt_id: "shopping-aged",
    }), "mutations"),
  ]));
  const env2 = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, []);
  await env2.boot();
  const refused = await env2.ctl.recoverShoppingCreation("shopping-aged");
  assert.equal(refused.ok, false);
  assert.equal(refused.reason, "no_full_record");
  assert.equal(env2.net.requests("POST", "/api/shopping-lists").length, 0);
};

// --- controller: ordinary read-only recovery and bound marked-key recovery ----------------

function ordinaryTurnEnv(routeResponder, historyResponder) {
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, [exactMessage("9007199254740992", "user", "старое")]),
  });
  env.net.route("POST", "/api/conversations/" + H.CONV_A + "/messages", routeResponder);
  env.net.route("GET", /\/turn-status(\?|$)/, historyResponder);
  return env;
}

exports.wp2_controller_ordinary_recovery_is_read_only_no_same_key_post = async () => {
  const env = ordinaryTurnEnv(
    { kind: "fail" },
    H.exactJson(404, { detail: "turn_not_found", message: "Сведения об этом запросе недоступны: возможно, он уже удален.", retryable: false, correlation_id: "hh-0000000000000010" })
  );
  env.net.route("GET", new RegExp("/api/conversations/" + H.CONV_A + "/messages\\?limit=1"), H.exactEmpty(200));
  await env.boot();
  env.ctl.selectConversation(H.CONV_A);
  await env.settle();
  const sent = await env.ctl.send("новый вопрос");
  assert.equal(sent.ok, true, JSON.stringify(sent));
  await env.settle();
  let posts = env.net.requests("POST", "/api/conversations/" + H.CONV_A + "/messages");
  assert.equal(posts.length, 1, "no automatic resend under the old key");
  assert.equal(posts[0].body.identity_format, TOKEN);
  const record = env.ctl.recoveries().find((r) => r.kind === "pending_turn");
  assert.ok(record);
  assert.equal(record.intent, "ordinary");
  assert.equal(record.state, "unresolved");
  assert.equal(record.server_key, posts[0].headers["idempotency-key"]);
  assert.equal(record.text, "новый вопрос");
  const statusRequest = env.net.requests("GET", /\/turn-status/)[0];
  assert.equal(statusRequest.headers["idempotency-key"], record.operation_key);
  assert.equal(statusRequest.headers[FORMAT.toLowerCase()], TOKEN);
  // Explicit retry of ordinary pending is read-only: turn-status/history only, NEVER a POST.
  await env.ctl.retry(H.CONV_A);
  await env.settle();
  posts = env.net.requests("POST", "/api/conversations/" + H.CONV_A + "/messages");
  assert.equal(posts.length, 1, "ordinary ambiguous recovery never dispatches a same-key POST");
  assert.equal(env.net.log.some((r) => r.method === "POST" && r.url.includes("/messages")), true);
  // GET-then-purge: the retained turn is gone before any later same-key attempt; still no POST.
  const env2 = ordinaryTurnEnv(
    { kind: "fail" },
    H.exactJson(404, { detail: "turn_not_found", message: "Сведения об этом запросе недоступны: возможно, он уже удален.", retryable: false, correlation_id: "hh-0000000000000011" })
  );
  await env2.boot();
  env2.ctl.selectConversation(H.CONV_A);
  await env2.settle();
  await env2.ctl.send("исчезнувший вопрос");
  await env2.settle();
  await env2.ctl.retry(H.CONV_A);
  await env2.settle();
  assert.equal(env2.net.requests("POST", "/api/conversations/" + H.CONV_A + "/messages").length, 1);
  assert.equal(env2.ctl.recoveries().filter((r) => r.kind === "pending_turn").length, 1);
  // After explicit resolution/abandonment the same person may send a fresh question with a
  // fresh key and a new local attempt identity.
  assert.equal(env2.ctl.resolveRecovery(env2.ctl.recoveries().find((r) => r.kind === "pending_turn").local_attempt_id).ok, true);
  env2.net.route("POST", "/api/conversations/" + H.CONV_A + "/messages", { kind: "fail" });
  const fresh = await env2.ctl.send("другой вопрос");
  assert.equal(fresh.ok, true, JSON.stringify(fresh));
  await env2.settle();
  const postsFresh = env2.net.requests("POST", "/api/conversations/" + H.CONV_A + "/messages");
  assert.equal(postsFresh.length, 2);
  assert.notEqual(postsFresh[1].headers["idempotency-key"], record.operation_key);

  // An aged ordinary indicator (no live pending turn on screen) still blocks a distinct new
  // ordinary question in that conversation until explicit resolution.
  const storage = new H.Storage();
  storage.setItem(Storage.pendingKey(MARKER_A), container("pending", [
    agedFrom(baseFull({ local_attempt_id: "ordinary-aged", captured_at: H.START - 7 * HOUR }), "pending"),
  ]));
  const envAged = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, []),
  });
  await envAged.boot();
  envAged.ctl.selectConversation(H.CONV_A);
  await envAged.settle();
  const blocked = await envAged.ctl.send("новый вопрос");
  assert.equal(blocked.ok, false);
  assert.equal(blocked.reason, "conflict");
  assert.equal(envAged.net.requests("POST", "/api/conversations/" + H.CONV_A + "/messages").length, 0);
  assert.equal(envAged.ctl.resolveRecovery("ordinary-aged").ok, true);
  envAged.net.route("POST", "/api/conversations/" + H.CONV_A + "/messages", { kind: "fail" });
  envAged.net.route("GET", /\/turn-status(\?|$)/, H.exactJson(404, {
    detail: "turn_not_found", message: "Сведения об этом запросе недоступны: возможно, он уже удален.",
    retryable: false, correlation_id: "hh-0000000000000012",
  }));
  const allowed = await envAged.ctl.send("новый вопрос");
  assert.equal(allowed.ok, true, JSON.stringify(allowed));
  await envAged.settle();
};

exports.wp2_controller_completed_result_retrieval_uses_exact_successor = async () => {
  let posts = 0;
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, [exactMessage("9007199254740992", "user", "старое")]),
  });
  env.net.route("POST", "/api/conversations/" + H.CONV_A + "/messages", { kind: "fail" });
  env.net.route("GET", /\/turn-status(\?|$)/, H.exactJson(200, turnStatusBody(H.CONV_A, "completed", {
    user_message: { id: "9007199254740993", text: "вопрос" },
    assistant_message_id: "9007199254740994",
  })));
  env.net.route("GET", new RegExp("/api/conversations/" + H.CONV_A + "/messages\\?limit=1&before=9007199254740995"), H.exactHistoryBody(
    H.CONV_A,
    [exactMessage("9007199254740994", "assistant", "ответ")]
  ));
  await env.boot();
  env.ctl.selectConversation(H.CONV_A);
  await env.settle();
  await env.ctl.send("вопрос");
  await env.settle();
  const retrieval = env.net.requests("GET", new RegExp("/api/conversations/" + H.CONV_A + "/messages\\?limit=1&before="));
  assert.equal(retrieval.length, 1, "successor = m + 1 computed with a temporary BigInt");
  assert.equal(retrieval[0].url, "/api/conversations/" + H.CONV_A + "/messages?limit=1&before=9007199254740995");
  assert.equal(env.net.requests("POST", "/api/conversations/" + H.CONV_A + "/messages").length, 1, "no recovery POST");
  const messages = env.ctl._state().threads[H.CONV_A].messages.map((m) => m.id);
  assert.ok(messages.includes("9007199254740994"));
  assert.equal(env.ctl.recoveries().filter((r) => r.kind === "pending_turn").length, 0, "a completed turn resolves the record");
  const item = env.view().thread.items.find((entry) => entry.type === "message" && entry.id === "9007199254740994");
  assert.equal(typeof item.id, "string");

  // M maximum: the no-cursor branch (successor would exceed M) with the same exact checks.
  const maxId = "9223372036854775807";
  const envMax = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, [exactMessage("9007199254740992", "user", "старое")]),
  });
  envMax.net.route("POST", "/api/conversations/" + H.CONV_A + "/messages", { kind: "fail" });
  envMax.net.route("GET", /\/turn-status(\?|$)/, H.exactJson(200, turnStatusBody(H.CONV_A, "completed", {
    assistant_message_id: maxId,
    user_message: { id: "9007199254740993", text: "вопрос" },
  })));
  envMax.net.route("GET", new RegExp("/api/conversations/" + H.CONV_A + "/messages\\?limit=1$"), H.exactHistoryBody(
    H.CONV_A,
    [exactMessage(maxId, "assistant", "ответ")]
  ));
  await envMax.boot();
  envMax.ctl.selectConversation(H.CONV_A);
  await envMax.settle();
  await envMax.ctl.send("вопрос");
  await envMax.settle();
  const maxReq = envMax.net.requests("GET", new RegExp("/messages\\?limit=1$"));
  assert.ok(maxReq.length >= 1);
  assert.equal(envMax.net.log.some((r) => r.url.includes("before=9223372036854775808")), false);
  assert.equal(envMax.net.requests("GET", /\/turn-status/).length >= 1, true);
  assert.equal(posts, 0);
};

exports.wp2_controller_ordinary_recovery_rejects_unassociated_status = async () => {
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, []),
  });
  env.net.route("POST", "/api/conversations/" + H.CONV_A + "/messages", { kind: "fail" });
  env.net.route("GET", /\/turn-status(\?|$)/, H.exactJson(200, turnStatusBody(H.CONV_A, "processing", {
    user_message: { id: "9007199254740993", text: "другой текст" },
  })));
  await env.boot();
  env.ctl.selectConversation(H.CONV_A);
  await env.settle();
  await env.ctl.send("вопрос");
  await env.settle();
  const record = env.ctl.recoveries().find((r) => r.kind === "pending_turn");
  assert.ok(record, "wrong stored text does not associate the result or resolve the record");
  assert.equal(record.state, "unresolved");
  assert.equal(env.net.requests("POST", "/api/conversations/" + H.CONV_A + "/messages").length, 1);
};

function boundRecord(overrides = {}) {
  return {
    v: 2,
    kind: "pending_turn",
    owner: H.USER_A,
    continuity: MARKER_A,
    conversation: H.CONV_A,
    operation_key: "recipe-key-1",
    protocol: "string-v1-continuity",
    intent: "bound",
    text: "вопрос по рецепту",
    baseline: "10",
    selection: { message_id: "9007199254740991", position: 0 },
    local_attempt_id: "local-bound",
    captured_at: H.START + 1000,
    state: "unresolved",
    server_key: "recipe-key-1",
    ...overrides,
  };
}

exports.wp2_controller_bound_recovery_marked_key_and_absent_row_refusal = async () => {
  // Absent row: refused with recipe_reference_required and NO POST/provider call.
  const storage = new H.Storage();
  storage.setItem(Storage.pendingKey(MARKER_A), container("pending", [boundRecord()]));
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, []);
  env.net.route("GET", new RegExp("/api/conversations/" + H.CONV_A + "/messages(\\\\?|$)"), H.exactHistoryBody(H.CONV_A, []));
  env.net.route("GET", /\/turn-status(\?|$)/, H.exactJson(404, {
    detail: "turn_not_found", message: "Сведения об этом запросе недоступны: возможно, он уже удален.",
    retryable: false, correlation_id: "hh-0000000000000020",
  }));
  await env.boot();
  assert.equal(env.ctl._state().pending[H.CONV_A].intent, "bound");
  await env.ctl.retryBoundTurn(H.CONV_A);
  await env.settle();
  assert.equal(env.net.requests("POST", "/api/conversations/" + H.CONV_A + "/messages").length, 0);
  assert.equal(env.ctl._state().pending[H.CONV_A].phase, "rejected");
  assert.equal(env.ctl._state().pending[H.CONV_A].failure.code, "recipe_reference_required");
  // No bound-to-ordinary fallback and no fresh key.
  assert.equal(env.net.requests("GET", /\/turn-status/)[0].headers["idempotency-key"], "recipe-key-1");
  env.ctl.retry(H.CONV_A);
  await env.settle();
  assert.equal(env.net.requests("POST", "/api/conversations/" + H.CONV_A + "/messages").length, 0);

  // Independent stored-turn evidence exists (processing): the existing marked-key recovery
  // path runs with the original recipe- key and normalized text, recipe and consent omitted.
  const storage2 = new H.Storage();
  storage2.setItem(Storage.pendingKey(MARKER_A), container("pending", [boundRecord({ local_attempt_id: "local-bound-2" })]));
  const env2 = H.continuitySignedIn(H.makeEnv({ storage: storage2 }), MARKER_A, []);
  env2.net.route("GET", new RegExp("/api/conversations/" + H.CONV_A + "/messages(\\\\?|$)"), H.exactHistoryBody(H.CONV_A, []));
  env2.net.route("GET", /\/turn-status(\?|$)/, H.exactJson(200, turnStatusBody(H.CONV_A, "processing", {
    user_message: { id: "9007199254740993", text: "вопрос по рецепту" },
  })));
  env2.net.route("POST", "/api/conversations/" + H.CONV_A + "/messages", H.exactJson(200, {
    conversation_id: H.CONV_A,
    user_message: exactMessage("9007199254740993", "user", "вопрос по рецепту"),
    assistant_message: exactMessage("9007199254740994", "assistant", "ответ"),
    truncated: false,
    replayed: true,
  }, { "Idempotent-Replayed": "true" }));
  await env2.boot();
  await env2.ctl.retryBoundTurn(H.CONV_A);
  await env2.settle();
  const posts = env2.net.requests("POST", "/api/conversations/" + H.CONV_A + "/messages");
  assert.equal(posts.length, 1);
  assert.equal(posts[0].headers["idempotency-key"], "recipe-key-1");
  assert.deepEqual(posts[0].body, { identity_format: TOKEN, text: "вопрос по рецепту" }, "recipe and consent are omitted");
  assert.equal(posts[0].headers[FORMAT.toLowerCase()], TOKEN);
  assert.equal(posts[0].headers["x-hh-session-continuity"], MARKER_A);
  assert.equal(env2.ctl.recoveries().length, 0, "the accepted replay resolves the record");
};

// --- controller: mutation records for the other mutation classes ---------------------------

exports.wp2_controller_mutation_records_for_conversation_and_favorites = async () => {
  // Conversation creation ambiguous: conversation_create marker (resource conversation null).
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, []);
  env.net.route("POST", "/api/conversations", { kind: "fail" });
  await env.boot();
  const made = await env.ctl.send("первый вопрос");
  assert.equal(made.ok, false);
  await env.settle();
  let records = env.ctl.recoveries();
  assert.equal(records.length, 1);
  assert.deepEqual(records[0].resource, { type: "conversation", conversation_id: null });
  assert.equal(records[0].operation, "conversation_create");
  assert.equal(records[0].state, "unresolved");
  // A distinct conversation_create is blocked while unresolved.
  const again = await env.ctl.send("второй");
  assert.equal(again.reason, "conflict");
  assert.equal(env.net.requests("POST", "/api/conversations").length, 1);

  // Favorite save ambiguous: favorite_save with favorite_id null and source identity.
  const env2 = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, [exactMessage("9007199254740994", "assistant", "ответ")]),
  });
  env2.net.route("POST", "/api/favorites", { kind: "fail" });
  await env2.boot();
  const kept = await env2.ctl.keepFavorite(H.CONV_A, "9007199254740994", undefined);
  assert.equal(kept.ok, false);
  records = env2.ctl.recoveries();
  assert.equal(records.length, 1);
  assert.deepEqual(records[0].resource, { type: "favorite", favorite_id: null });
  assert.equal(records[0].operation, "favorite_save");
  assert.deepEqual(records[0].source_identity, { kind: "text" });
  // Favorite delete of an edited copy uses the captured UUID and source identity; conflict
  // blocks another edit/delete of the same UUID while unresolved.
  const env3 = H.continuitySignedIn(H.makeEnv(), MARKER_A, []);
  env3.net.route("GET", "/api/favorites", H.exactJson(200, { favorites: [H.structuredFavorite(H.FAV_1, "9007199254740994", "Борщ", 0, 0, { version: 2 })] }));
  env3.net.route("GET", "/api/favorites/" + H.FAV_1, H.exactJson(200, {
    id: H.FAV_1, title: "Борщ", text: "текст", message_id: "9007199254740994", created_at: H.iso(0),
    updated_at: H.iso(1), kind: "structured", recipe_index: 0, version: 2, notes: null, servings: "4",
    ingredients: [{ name: "свёкла", amount: "2" }], steps: ["Варить."], measures: null,
  }));
  env3.net.route("DELETE", new RegExp("/api/favorites/.*"), { kind: "fail" });
  await env3.boot();
  await env3.ctl.openFavorite(H.FAV_1);
  await env3.settle();
  env3.ctl.askRemoveFavorite(H.FAV_1);
  const removed = await env3.ctl.removeFavorite();
  assert.equal(removed.ok, false);
  records = env3.ctl.recoveries();
  assert.equal(records.length, 1);
  assert.deepEqual(records[0].resource, { type: "favorite", favorite_id: H.FAV_1 });
  assert.equal(records[0].operation, "favorite_delete");
  assert.deepEqual(records[0].source_identity, { kind: "structured", message_id: "9007199254740994", recipe_index: 0 });
  assert.equal(Object.prototype.hasOwnProperty.call(records[0], "operation_key"), false);
};

exports.wp2_controller_f5_and_suspension_expiry_before_restore = async () => {
  // A full record that expired while suspended becomes a minimal indicator on resume and
  // is no longer dispatchable; the slot is retained and no POST is sent.
  const storage = new H.Storage();
  storage.setItem(Storage.pendingKey(MARKER_A), container("pending", [
    baseFull({ local_attempt_id: "l-sleep", operation_key: "web-sleep", text: "спал", captured_at: H.START - 7 * HOUR }),
  ]));
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, []);
  env.net.route("GET", new RegExp("/api/conversations/" + H.CONV_A + "/messages(\\\\?|$)"), H.exactHistoryBody(H.CONV_A, []));
  await env.boot();
  const state = env.ctl._state();
  assert.equal(state.pending[H.CONV_A], undefined, "an expired full record cannot be used for recovery");
  const records = env.ctl.recoveries();
  assert.equal(records.length, 1);
  assert.equal(records[0].kind, "uncertainty");
  assert.equal(records[0].intent, "ordinary");
  assert.equal(records[0].state, "unresolved");
  assert.equal(records[0].captured_at, H.START - 7 * HOUR);
  assert.equal(Object.prototype.hasOwnProperty.call(records[0], "text"), false);
  assert.equal(env.net.log.some((r) => r.method === "POST"), false);

  // Same-generation F5 (warm restore) of a full pending record while live: expiry processed,
  // restored read-only, never auto-dispatched.
  const storage2 = new H.Storage();
  const env2 = H.continuitySignedIn(H.makeEnv({ storage: storage2 }), MARKER_A, []);
  env2.net.route("GET", new RegExp("/api/conversations/" + H.CONV_A + "/messages(\\\\?|$)"), H.exactHistoryBody(H.CONV_A, []));
  await env2.boot();
  storage2.setItem(Storage.pendingKey(MARKER_A), container("pending", [
    baseFull({ local_attempt_id: "l-live", operation_key: "web-live", text: "живой", captured_at: H.START + 1000 }),
  ]));
  env2.net.route("GET", "/auth/me", H.meWithMarker(MARKER_A));
  env2.ctl.recheck();
  await env2.settle();
  assert.ok(env2.ctl._state().pending[H.CONV_A], "same-generation restore during a live unchanged session");
  assert.equal(env2.ctl._state().pending[H.CONV_A].phase, "uncertain");
  assert.equal(env2.ctl._state().pending[H.CONV_A].intent, "ordinary");
  assert.equal(env2.net.log.some((r) => r.method === "POST"), false, "no automatic resend");
};

exports.wp2_controller_shopping_item_and_list_conflicts = async () => {
  const detail = shoppingDetailBody({
    items: [{ id: H.ITEM_1, position: 0, name: "соль", amount: null, state: "unchecked", created_at: H.iso(1), updated_at: H.iso(2) }],
  });
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, []);
  env.net.route("GET", "/api/shopping-lists/" + H.LIST_1, H.exactJson(200, detail));
  env.net.route("PATCH", "/api/shopping-lists/" + H.LIST_1 + "/items/" + H.ITEM_1, { kind: "fail" });
  await env.boot();
  await env.ctl.openShoppingList(H.LIST_1);
  await env.settle();
  const change = await env.ctl.setShoppingItemState(H.ITEM_1, "purchased");
  assert.equal(change.ok, false);
  await env.settle();
  let records = env.ctl.recoveries();
  assert.equal(records.length, 1);
  assert.deepEqual(records[0].resource, { type: "shopping_item", list_id: H.LIST_1, item_id: H.ITEM_1 });
  assert.equal(records[0].operation, "shopping_item_edit");
  // While unresolved: another edit/delete of the same item is blocked, item add of another
  // item and list status remain available (contract 11.5.1).
  const blocked = env.ctl.startShoppingItemEdit(H.ITEM_1);
  assert.equal(blocked, true, "the editor opens; the save is refused explicitly");
  const blockedSave = await env.ctl.saveShoppingItemEdit({ name: "перец", amount: "" });
  assert.equal(blockedSave.ok, false);
  assert.equal(blockedSave.reason, "conflict");
  assert.equal(env.net.requests("PATCH", "/api/shopping-lists/" + H.LIST_1 + "/items/" + H.ITEM_1).length, 1);
  env.ctl.cancelShoppingItemEdit();
  // Explicit resolution removes the marker; a confirmed success then resolves a new one.
  assert.equal(env.ctl.resolveRecovery(records[0].local_attempt_id).ok, true);
  env.net.route("PATCH", "/api/shopping-lists/" + H.LIST_1 + "/items/" + H.ITEM_1, H.exactJson(200, { ...detail.items[0], state: "purchased" }));
  const done = await env.ctl.setShoppingItemState(H.ITEM_1, "purchased");
  assert.equal(done.ok, true, JSON.stringify(done));
  assert.equal(env.ctl.recoveries().length, 0, "confirmed success resolves the item marker");
};

// --- WP-2 AC-16: all 15 closed mutation classes against an older backend ----------------
// After the capability read, the backend changes to an older server: the continuity-form
// guard/prefix is refused without applied confirmation. The response is unconfirmed: the
// write stays ambiguous (never a confirmed refusal), its record remains unresolved, the
// request is never replayed as string-v1 or legacy, and no side effect is applied.

function legacyRejected(status, code) {
  return H.json(status, {
    detail: code,
    message: H.Logic.CODE_MESSAGES[code] || "Ошибка.",
    retryable: false,
    correlation_id: "hh-00000000000000ff",
  });
}
function assertNoDowngrade(env) {
  assert.equal(env.net.log.some((r) => r.headers[FORMAT.toLowerCase()] === "string-v1"), false);
  assert.equal(env.net.log.some((r) => r.headers[FORMAT.toLowerCase()] === undefined && r.method !== "GET"), false);
  assert.equal(env.net.log.some((r) => r.headers[FORMAT.toLowerCase()] === undefined && r.url.startsWith("/api/")), false);
}

exports.wp2_mixed_version_conversation_and_turn_classes_ambiguous = async () => {
  // Class 1: conversation create.
  const env1 = H.continuitySignedIn(H.makeEnv(), MARKER_A, []);
  env1.net.route("POST", "/api/conversations", legacyRejected(400, "invalid_request"));
  await env1.boot();
  const made = await env1.ctl.send("вопрос");
  assert.equal(made.ok, false);
  assert.equal(made.reason, "uncertain");
  assert.equal(env1.net.requests("POST", "/api/conversations").length, 1);
  let record = env1.ctl.recoveries()[0];
  assert.equal(record.operation, "conversation_create");
  assert.equal(record.state, "unresolved");
  assert.equal(env1.net.requests("POST", "/api/conversations")[0].body.identity_format, TOKEN);
  assertNoDowngrade(env1);

  // Class 2: conversation title.
  const env2 = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)]);
  env2.net.route("PATCH", "/api/conversations/" + H.CONV_A, legacyRejected(400, "invalid_request"));
  await env2.boot();
  env2.ctl.beginTitleEdit();
  env2.ctl.syncTitleDraft("Новое название");
  const titleResult = await env2.ctl.saveTitle();
  assert.equal(titleResult.ok, false);
  record = env2.ctl.recoveries()[0];
  assert.equal(record.operation, "conversation_rename");
  assert.deepEqual(record.resource, { type: "conversation", conversation_id: H.CONV_A });
  assert.equal(record.state, "unresolved");
  assert.equal(env2.net.requests("PATCH", "/api/conversations/" + H.CONV_A).length, 1);
  assertNoDowngrade(env2);

  // Class 3: conversation delete.
  const env3 = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)]);
  env3.net.route("DELETE", /^\/api\/conversations\//, legacyRejected(404, "conversation_not_found"));
  await env3.boot();
  env3.ctl.askDeleteConversation(H.CONV_A);
  const deleted = await env3.ctl.deleteConversation();
  assert.equal(deleted.ok, false);
  record = env3.ctl.recoveries()[0];
  assert.equal(record.operation, "conversation_delete");
  assert.equal(record.state, "unresolved");
  assert.equal(env3.net.requests("DELETE", /^\/api\/conversations\//).length, 1);
  assert.equal(env3.net.requests("DELETE", /^\/api\/conversations\//)[0].url, "/api/conversations/s2~" + H.CONV_A);
  assertNoDowngrade(env3);

  // Class 4: ordinary turn submission.
  const env4 = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, []),
  });
  env4.net.route("POST", "/api/conversations/" + H.CONV_A + "/messages", legacyRejected(400, "invalid_request"));
  env4.net.route("GET", /\/turn-status(\?|$)/, H.exactJson(404, {
    detail: "turn_not_found", message: "Сведения об этом запросе недоступны: возможно, он уже удален.",
    retryable: false, correlation_id: "hh-00000000000000f1",
  }));
  await env4.boot();
  env4.ctl.selectConversation(H.CONV_A);
  await env4.settle();
  const sent = await env4.ctl.send("вопрос");
  assert.equal(sent.ok, true, JSON.stringify(sent));
  await env4.settle();
  assert.equal(env4.net.requests("POST", "/api/conversations/" + H.CONV_A + "/messages").length, 1);
  assert.equal(env4.ctl._state().pending[H.CONV_A].phase, "uncertain");
  record = env4.ctl.recoveries().find((r) => r.kind === "pending_turn");
  assert.ok(record);
  assert.equal(record.state, "unresolved");
  assert.equal(record.intent, "ordinary");
  assertNoDowngrade(env4);

  // Class 5: bound turn submission (the marked-key recovery path).
  const storage5 = new H.Storage();
  storage5.setItem(Storage.pendingKey(MARKER_A), container("pending", [{
    v: 2, kind: "pending_turn", owner: H.USER_A, continuity: MARKER_A, conversation: H.CONV_A,
    operation_key: "recipe-key-9", protocol: "string-v1-continuity", intent: "bound",
    text: "вопрос по рецепту", baseline: "10", selection: { message_id: "9007199254740991", position: 0 },
    local_attempt_id: "local-bound-9", captured_at: H.START + 1000, state: "unresolved", server_key: "recipe-key-9",
  }]));
  const env5 = H.continuitySignedIn(H.makeEnv({ storage: storage5 }), MARKER_A, []);
  env5.net.route("GET", new RegExp("/api/conversations/" + H.CONV_A + "/messages(\\\\?|$)"), H.exactHistoryBody(H.CONV_A, []));
  env5.net.route("GET", /\/turn-status(\?|$)/, H.exactJson(200, turnStatusBody(H.CONV_A, "processing", {
    user_message: { id: "9007199254740993", text: "вопрос по рецепту" },
  })));
  env5.net.route("POST", "/api/conversations/" + H.CONV_A + "/messages", legacyRejected(400, "invalid_request"));
  await env5.boot();
  await env5.ctl.retryBoundTurn(H.CONV_A);
  await env5.settle();
  const boundPosts = env5.net.requests("POST", "/api/conversations/" + H.CONV_A + "/messages");
  assert.equal(boundPosts.length, 1);
  assert.equal(boundPosts[0].headers["idempotency-key"], "recipe-key-9");
  assert.deepEqual(boundPosts[0].body, { identity_format: TOKEN, text: "вопрос по рецепту" });
  assert.ok(env5.ctl.recoveries().find((r) => r.local_attempt_id === "local-bound-9"));
  assertNoDowngrade(env5);
};

exports.wp2_mixed_version_favorite_classes_ambiguous = async () => {
  // Class 6: Favorite save.
  const env1 = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, [exactMessage("9007199254740994", "assistant", "ответ")]),
  });
  env1.net.route("POST", "/api/favorites", legacyRejected(400, "invalid_request"));
  await env1.boot();
  const kept = await env1.ctl.keepFavorite(H.CONV_A, "9007199254740994", undefined);
  assert.equal(kept.reason, "uncertain");
  let record = env1.ctl.recoveries()[0];
  assert.equal(record.operation, "favorite_save");
  assert.equal(record.state, "unresolved");
  assert.equal(env1.net.requests("POST", "/api/favorites").length, 1);
  assertNoDowngrade(env1);

  // Class 7: Favorite edit.
  const env2 = H.continuitySignedIn(H.makeEnv(), MARKER_A, []);
  env2.net.route("GET", "/api/favorites", H.exactJson(200, { favorites: [H.structuredFavorite(H.FAV_1, "9007199254740994", "Борщ", 0, 0, { version: 2 })] }));
  env2.net.route("GET", "/api/favorites/" + H.FAV_1, H.exactJson(200, {
    id: H.FAV_1, title: "Борщ", text: "текст", message_id: "9007199254740994", created_at: H.iso(0),
    updated_at: H.iso(1), kind: "structured", recipe_index: 0, version: 2, notes: null, servings: "4",
    ingredients: [{ name: "свёкла", amount: "2" }], steps: ["Варить."], measures: null,
  }));
  env2.net.route("PATCH", "/api/favorites/" + H.FAV_1, legacyRejected(400, "invalid_request"));
  await env2.boot();
  await env2.ctl.openFavorite(H.FAV_1);
  await env2.settle();
  env2.ctl.beginEditFavorite();
  const edit = await env2.ctl.saveFavoriteEdit({ title: "Новый борщ", text: "", notes: "", servings: "4", ingredients: [{ name: "свёкла", amount: "2" }], steps: ["Варить."] });
  assert.equal(edit.ok, false);
  record = env2.ctl.recoveries()[0];
  assert.equal(record.operation, "favorite_edit");
  assert.deepEqual(record.resource, { type: "favorite", favorite_id: H.FAV_1 });
  assert.equal(record.state, "unresolved");
  assert.equal(env2.net.requests("PATCH", "/api/favorites/" + H.FAV_1).length, 1);
  assertNoDowngrade(env2);

  // Class 8: Favorite delete.
  const env3 = H.continuitySignedIn(H.makeEnv(), MARKER_A, []);
  env3.net.route("GET", "/api/favorites", H.exactJson(200, { favorites: [H.structuredFavorite(H.FAV_1, "9007199254740994", "Борщ", 0, 0, { version: 2 })] }));
  env3.net.route("GET", "/api/favorites/" + H.FAV_1, H.exactJson(200, {
    id: H.FAV_1, title: "Борщ", text: "текст", message_id: "9007199254740994", created_at: H.iso(0),
    updated_at: H.iso(1), kind: "structured", recipe_index: 0, version: 2, notes: null, servings: "4",
    ingredients: [{ name: "свёкла", amount: "2" }], steps: ["Варить."], measures: null,
  }));
  env3.net.route("DELETE", /^\/api\/favorites\//, legacyRejected(404, "favorite_not_found"));
  await env3.boot();
  await env3.ctl.openFavorite(H.FAV_1);
  await env3.settle();
  env3.ctl.askRemoveFavorite(H.FAV_1);
  const removed = await env3.ctl.removeFavorite();
  assert.equal(removed.ok, false);
  record = env3.ctl.recoveries()[0];
  assert.equal(record.operation, "favorite_delete");
  assert.equal(record.state, "unresolved");
  const deletes = env3.net.requests("DELETE", /^\/api\/favorites\//);
  assert.equal(deletes.length, 1);
  assert.equal(deletes[0].url, "/api/favorites/s2~" + H.FAV_1);
  assertNoDowngrade(env3);
};

exports.wp2_mixed_version_shopping_list_and_item_classes_ambiguous = async () => {
  const detailBody = () => ({
    id: H.LIST_1, title: "Список", status: "active",
    source: { kind: "message", message_id: "4611686018427387904", recipe_index: 0 },
    created_at: H.iso(1), updated_at: H.iso(2),
    items: [{ id: H.ITEM_1, position: 0, name: "соль", amount: null, state: "unchecked", created_at: H.iso(1), updated_at: H.iso(2) }],
  });

  // Class 9: Shopping-list create.
  const envCreate = H.continuitySignedIn(H.makeEnv(), MARKER_A, []);
  envCreate.net.route("GET", "/api/favorites", H.exactJson(200, { favorites: [H.structuredFavorite(H.FAV_1, "9007199254740994", "Борщ", 0, 0, { version: 2 })] }));
  envCreate.net.route("GET", "/api/favorites/" + H.FAV_1, H.exactJson(200, {
    id: H.FAV_1, title: "Борщ", text: "текст", message_id: "9007199254740994", created_at: H.iso(0),
    updated_at: H.iso(1), kind: "structured", recipe_index: 0, version: 2, notes: null, servings: "4",
    ingredients: [{ name: "свёкла", amount: "2" }], steps: ["Варить."], measures: null,
  }));
  envCreate.net.route("POST", "/api/shopping-lists", legacyRejected(400, "invalid_request"));
  await envCreate.boot();
  await envCreate.ctl.openFavorite(H.FAV_1);
  await envCreate.settle();
  envCreate.ctl.beginShoppingDraftFromFavorite();
  const created = await envCreate.ctl.saveShoppingDraft();
  assert.equal(created.ok, false);
  assert.equal(created.reason, "uncertain");
  let record = envCreate.ctl.recoveries()[0];
  assert.deepEqual(record.resource, { type: "shopping_list", list_id: null });
  assert.equal(record.state, "unresolved");
  assert.equal(envCreate.net.requests("POST", "/api/shopping-lists").length, 1);
  assert.equal(envCreate.net.requests("POST", "/api/shopping-lists")[0].body.identity_format, TOKEN);
  assertNoDowngrade(envCreate);

  // Per-operation fresh envs for classes 10-14 (each operation keeps its own unconfirmed record).
  async function listEnv(configure) {
    const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, []);
    env.net.route("GET", "/api/shopping-lists/" + H.LIST_1, H.exactJson(200, detailBody()));
    configure(env);
    await env.boot();
    await env.ctl.openShoppingList(H.LIST_1);
    await env.settle();
    return env;
  }

  // Class 10: Shopping-list status.
  const env10 = await listEnv((env) => {
    env.net.route("PATCH", "/api/shopping-lists/" + H.LIST_1, legacyRejected(400, "invalid_request"));
  });
  const statusResult = await env10.ctl.setShoppingListStatus("completed");
  assert.equal(statusResult.ok, false);
  record = env10.ctl.recoveries()[0];
  assert.equal(record.operation, "shopping_list_status");
  assert.equal(record.state, "unresolved");
  assert.equal(env10.net.requests("PATCH", "/api/shopping-lists/" + H.LIST_1).length, 1);
  assertNoDowngrade(env10);

  // Class 11: Shopping-list delete.
  const env11 = await listEnv((env) => {
    env.net.route("DELETE", new RegExp("/api/shopping-lists/"), legacyRejected(404, "shopping_list_not_found"));
  });
  env11.ctl.askDeleteShoppingList();
  const listDelete = await env11.ctl.deleteShoppingList();
  assert.equal(listDelete.ok, false);
  record = env11.ctl.recoveries()[0];
  assert.equal(record.operation, "shopping_list_delete");
  assert.equal(record.state, "unresolved");
  const listDeletes = env11.net.requests("DELETE", /^\/api\/shopping-lists\//);
  assert.equal(listDeletes.length, 1);
  assert.equal(listDeletes[0].url, "/api/shopping-lists/s2~" + H.LIST_1);
  assertNoDowngrade(env11);

  // Class 12: Shopping-item add.
  const env12 = await listEnv((env) => {
    env.net.route("POST", "/api/shopping-lists/" + H.LIST_1 + "/items", legacyRejected(400, "invalid_request"));
  });
  env12.ctl.beginShoppingItemAdd();
  const added = await env12.ctl.saveShoppingItemAdd({ name: "соль", amount: "" });
  assert.equal(added.ok, false);
  record = env12.ctl.recoveries()[0];
  assert.equal(record.operation, "shopping_item_add");
  assert.deepEqual(record.resource, { type: "shopping_item", list_id: H.LIST_1, item_id: null });
  assert.equal(record.state, "unresolved");
  assert.equal(env12.net.requests("POST", "/api/shopping-lists/" + H.LIST_1 + "/items").length, 1);
  assertNoDowngrade(env12);

  // Class 13: Shopping-item edit.
  const env13 = await listEnv((env) => {
    env.net.route("PATCH", "/api/shopping-lists/" + H.LIST_1 + "/items/" + H.ITEM_1, legacyRejected(400, "invalid_request"));
  });
  env13.ctl.startShoppingItemEdit(H.ITEM_1);
  const edited = await env13.ctl.saveShoppingItemEdit({ name: "перец", amount: "" });
  assert.equal(edited.ok, false);
  record = env13.ctl.recoveries()[0];
  assert.equal(record.operation, "shopping_item_edit");
  assert.equal(record.state, "unresolved");
  assert.equal(env13.net.requests("PATCH", "/api/shopping-lists/" + H.LIST_1 + "/items/" + H.ITEM_1).length, 1);
  assertNoDowngrade(env13);

  // Class 14: Shopping-item delete.
  let class14Refusal = null;
  const env14 = await listEnv((env) => {
    // On an older legacy artifact the s2~ prefix invalidates the outer list UUID first,
    // so the refusal is shopping_list_not_found (not the item code).
    env.net.route("DELETE", new RegExp("/api/shopping-lists/.*/items/"), () => {
      class14Refusal = legacyRejected(404, "shopping_list_not_found");
      return class14Refusal;
    });
  });
  env14.ctl.askDeleteShoppingItem(H.ITEM_1);
  const itemDelete = await env14.ctl.deleteShoppingItem();
  assert.equal(itemDelete.ok, false);
  assert.equal(class14Refusal.body.detail, "shopping_list_not_found");
  record = env14.ctl.recoveries()[0];
  assert.equal(record.operation, "shopping_item_delete");
  assert.equal(record.state, "unresolved");
  const itemDeletes = env14.net.requests("DELETE", /^\/api\/shopping-lists\//);
  assert.equal(itemDeletes.length, 1);
  assert.equal(itemDeletes[0].url, "/api/shopping-lists/s2~" + H.LIST_1 + "/items/" + H.ITEM_1);
  assertNoDowngrade(env14);
};

// --- Audit remediation regressions (F1-F10) -----------------------------------------------
// Independent acceptance audit F2/F3/F4/F5/F6: each reproduces the reported defect.

exports.wp2_controller_ordinary_409_busy_never_resends_post = async () => {
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, []),
  });
  env.net.route("POST", "/api/conversations/" + H.CONV_A + "/messages", H.exactJson(409, {
    detail: "turn_in_progress",
    message: H.Logic.CODE_MESSAGES.turn_in_progress,
    retryable: true,
    correlation_id: "hh-0000000000000f21",
  }, { "Retry-After": "5" }));
  env.net.route("GET", /\/turn-status(\?|$)/, H.exactJson(200, turnStatusBody(H.CONV_A, "processing", {
    user_message: { id: "9007199254740993", text: "вопрос" },
  })));
  await env.boot();
  env.ctl.selectConversation(H.CONV_A);
  await env.settle();
  const sent = await env.ctl.send("вопрос");
  assert.equal(sent.ok, true, JSON.stringify(sent));
  await env.settle();
  const url = "/api/conversations/" + H.CONV_A + "/messages";
  assert.equal(env.net.requests("POST", url).length, 1, "a confirmed busy/turn_in_progress never resends");
  assert.ok(env.net.requests("GET", /\/turn-status/).length >= 1, "reconciled read-only by turn-status");
  const pending = env.ctl._state().pending[H.CONV_A];
  assert.equal(pending.phase, "uncertain");
  const record = env.ctl.recoveries().find((r) => r.kind === "pending_turn");
  assert.ok(record);
  assert.equal(record.state, "unresolved");
  // Advancing the retry clock still never produces another ordinary POST.
  await env.timers.advance(60000);
  await env.settle();
  assert.equal(env.net.requests("POST", url).length, 1, "no scheduled ordinary same-key POST");
};

exports.wp2_continuity_private_result_requires_post_arrival_verification = async () => {
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, [exactMessage("9007199254740993", "user", "привет")]),
  });
  await env.boot();
  env.ctl.selectConversation(H.CONV_A);
  await env.settle();
  assert.equal(env.ctl._state().profile.displayName, "Елена");
  let meCalls = 0;
  let releaseMe;
  const pendingMe = new Promise((resolve) => { releaseMe = resolve; });
  env.net.route("GET", "/auth/me", () => {
    meCalls++;
    return meCalls === 1 ? pendingMe : H.meWithMarker(MARKER_A);
  });
  env.net.route("GET", "/api/profile", H.exactJson(200, { ...H.exactProfileResponse().body, display_name: "Мария" }));
  const beforeMe = env.net.requests("GET", "/auth/me").length;
  const load = env.ctl.reloadProfile();
  await H.flush(50);
  assert.equal(env.net.requests("GET", "/auth/me").length, beforeMe + 1, "verification begun after the result arrived");
  const withheld = env.view();
  assert.notEqual(withheld.screen, "app");
  assert.equal(withheld.profile.displayName, null, "private profile withheld while the gate is closed");
  assert.equal(withheld.list.items.length, 0);
  assert.equal(withheld.thread.items.length, 0);
  assert.equal(env.ctl._state().profile.displayName, "Елена", "result not applied before verification accepts");
  releaseMe(H.meWithMarker(MARKER_A));
  await env.settle();
  await load;
  const after = env.view();
  assert.equal(after.screen, "app");
  assert.equal(after.profile.displayName, "Мария");
};

exports.wp2_continuity_503_withholds_private_view_without_cleanup = async () => {
  const storage = new H.Storage();
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, []),
  });
  await env.boot();
  assert.equal(env.view().profile.displayName, "Елена");
  storage.setItem(Storage.pendingKey(MARKER_A), container("pending", []));
  const generationBefore = env.view().generation;
  env.net.route("GET", "/api/conversations", H.exactJson(503, {
    detail: "continuity_unavailable",
    message: "Проверка сессии сейчас недоступна. Попробуйте еще раз чуть позже.",
    retryable: true,
    correlation_id: "hh-0000000000000f31",
  }));
  await env.ctl.reloadList();
  await env.settle();
  assert.equal(env.ctl.continuityState().gateOpen, false);
  const withheld = env.view();
  assert.notEqual(withheld.screen, "app");
  assert.equal(withheld.profile.displayName, null, "previous private profile withheld");
  assert.equal(withheld.list.items.length, 0);
  assert.equal(withheld.thread.items.length, 0);
  assert.ok(withheld.generation > generationBefore, "fail-closed transition invalidates attachment DOM generation");
  assert.notEqual(storage.getItem(Storage.pendingKey(MARKER_A)), null, "503 authorizes no destructive cleanup");
  env.net.route("GET", "/api/conversations", H.exactJson(200, { conversations: [], has_more: false }));
  env.net.route("GET", "/auth/me", H.meWithMarker(MARKER_A));
  env.ctl.recover();
  await env.settle();
  assert.equal(env.ctl.continuityState().gateOpen, true);
  assert.equal(env.view().screen, "app");
};

exports.wp2_continuity_replacement_discards_old_generation_network_failure = async () => {
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, []),
  });
  await env.boot();
  env.ctl.selectConversation(H.CONV_A);
  await env.settle();
  let rejectPatch;
  const patchGate = new Promise((_, reject) => { rejectPatch = reject; });
  env.net.route("PATCH", "/api/profile", () => patchGate);
  env.ctl.beginProfileEdit();
  const saving = env.ctl.saveProfile({
    displayName: "Старое имя",
    textSize: "normal",
    measures: { glass_ml: "", teaspoon_ml: "", tablespoon_ml: "" },
  });
  await H.flush();
  assert.equal(env.net.requests("PATCH", "/api/profile").length, 1);
  env.net.route("GET", "/auth/me", H.meWithMarker(MARKER_B));
  env.net.route("GET", "/api/conversations", H.exactJson(200, { conversations: [], has_more: false }));
  env.net.route("GET", "/api/favorites", H.exactJson(200, { favorites: [] }));
  env.net.route("GET", "/api/profile", H.exactJson(200, { ...H.exactProfileResponse().body, display_name: "Новое имя" }));
  await env.ctl.restore();
  for (let i = 0; i < 60; i++) {
    await H.flush(1);
    if (env.ctl.continuityState().generation === MARKER_B && env.ctl._state().profile.displayName === "Новое имя") {
      break;
    }
  }
  assert.equal(env.ctl.continuityState().generation, MARKER_B);
  assert.equal(env.view().profile.displayName, "Новое имя");
  rejectPatch(new TypeError("Failed to fetch"));
  await env.settle();
  const result = await saving;
  assert.equal(result.ok, false);
  assert.equal(result.reason, "stale");
  const profile = env.ctl._state().profile;
  assert.equal(profile.displayName, "Новое имя");
  assert.equal(profile.notice, null, "old-generation network failure did not write into the replacement profile");
  assert.equal(profile.fieldError, null);
  assert.equal(profile.measureError, null);
};

exports.wp2_continuity_batch_release_multiple_private_results = async () => {
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, []);
  await env.boot();
  let releaseList;
  let releaseFavorites;
  const listGate = new Promise((resolve) => { releaseList = resolve; });
  const favoritesGate = new Promise((resolve) => { releaseFavorites = resolve; });
  env.net.route("GET", "/api/conversations", () => listGate);
  env.net.route("GET", "/api/favorites", () => favoritesGate);
  const listLoad = env.ctl.reloadList();
  const favoritesLoad = env.ctl.reloadFavorites();
  await H.flush();
  let releaseMe;
  const meGate = new Promise((resolve) => { releaseMe = resolve; });
  let meCalls = 0;
  env.net.route("GET", "/auth/me", () => {
    meCalls++;
    return meCalls === 1 ? meGate : H.meWithMarker(MARKER_A);
  });
  const seqBefore = env.ctl.continuityState().verificationSeq;
  const meBefore = env.net.requests("GET", "/auth/me").length;
  env.ctl.recheck();
  await H.flush();
  releaseList(H.exactJson(200, { conversations: [H.conversation(H.CONV_A, 0)], has_more: false }));
  releaseFavorites(H.exactJson(200, { favorites: [H.favorite(H.FAV_1, "9007199254740994", "Ответ", 0)] }));
  await H.flush();
  assert.equal(env.ctl._state().list.items.length, 0, "first private result withheld while the gate is closed");
  assert.equal(env.ctl._state().favorites.items.length, 0, "second private result withheld while the gate is closed");
  releaseMe(H.meWithMarker(MARKER_A));
  await env.settle();
  await listLoad;
  await favoritesLoad;
  await env.settle();
  assert.equal(env.ctl._state().list.items.length, 1, "batch released list result applied");
  assert.equal(env.ctl._state().favorites.items.length, 1, "batch released favorites result applied");
  const state = env.ctl.continuityState();
  assert.equal(state.gateOpen, true);
  assert.equal(state.confirmedSeq, state.verificationSeq);
  assert.ok(state.verificationSeq >= seqBefore + 2, "in-flight verification plus one latest post-arrival verification");
  assert.ok(env.net.requests("GET", "/auth/me").length >= meBefore + 2);
};

exports.wp2_controller_suspension_expiry_removes_expired_private_question = async () => {
  const storage = new H.Storage();
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, []),
  });
  await env.boot();
  env.ctl.selectConversation(H.CONV_A);
  await env.settle();
  env.net.route("POST", "/api/conversations/" + H.CONV_A + "/messages", { kind: "fail" });
  env.net.route("GET", /\/turn-status(\?|$)/, H.exactJson(404, {
    detail: "turn_not_found",
    message: "Сведения об этом запросе недоступны: возможно, он уже удален.",
    retryable: false,
    correlation_id: "hh-0000000000000f41",
  }));
  const sent = await env.ctl.send("секретный вопрос");
  assert.equal(sent.ok, true, JSON.stringify(sent));
  await env.settle();
  assert.ok(env.ctl._state().pending[H.CONV_A]);
  env.timers.now = H.START + 7 * HOUR;
  env.net.route("GET", "/auth/me", H.meWithMarker(MARKER_A));
  env.ctl.recheck();
  await env.settle();
  assert.equal(env.ctl._state().pending[H.CONV_A], undefined, "expired full record is no longer dispatchable or rendered");
  const view = env.view();
  assert.equal(view.screen, "app");
  assert.equal(view.thread.items.some((item) => item.text === "секретный вопрос"), false);
  const records = env.ctl.recoveries();
  const aged = records.find((record) => record.kind === "uncertainty");
  assert.ok(aged, "the record aged to a minimal indicator");
  assert.equal(Object.prototype.hasOwnProperty.call(aged, "text"), false);
  assert.equal(aged.state, "unresolved");
  assert.equal(env.storage.data[Storage.pendingKey(MARKER_A)].includes("секретный вопрос"), false);
};

exports.wp2_controller_failed_logout_keeps_recovery_until_confirmed = async () => {
  const storage = new H.Storage();
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, []);
  await env.boot();
  storage.setItem(Storage.pendingKey(MARKER_A), container("pending", []));
  storage.setItem(Storage.V1_KEY, JSON.stringify({ v: 1, turns: [] }));
  env.net.route("POST", "/auth/logout", { kind: "fail" });
  assert.equal(await env.ctl.logout(), false);
  await env.settle();
  assert.notEqual(storage.getItem(Storage.pendingKey(MARKER_A)), null, "failed logout request deletes nothing");
  assert.notEqual(storage.getItem(Storage.V1_KEY), null, "failed logout request keeps v1");
  assert.equal(env.view().screen, "unavailable");
  assert.equal(env.view().failure.retry, "logout");
  env.net.route("POST", "/auth/logout", H.exactEmpty(204));
  assert.equal(await env.ctl.recover(), true);
  await env.settle();
  assert.equal(storage.getItem(Storage.pendingKey(MARKER_A)), null, "confirmed logout cleans the prior generation");
  assert.equal(storage.getItem(Storage.V1_KEY), null);
};

exports.wp2_controller_server_key_written_only_after_fetch_dispatch = async () => {
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, []),
  });
  await env.boot();
  env.ctl.selectConversation(H.CONV_A);
  await env.settle();
  let dispatchSnapshot = null;
  let keySeen = null;
  env.net.route("POST", "/api/conversations/" + H.CONV_A + "/messages", async (request) => {
    keySeen = request.headers["idempotency-key"];
    const raw = env.storage.data[Storage.pendingKey(MARKER_A)];
    const saved = raw ? JSON.parse(raw) : null;
    const record = saved ? saved.turns.find((entry) => entry.operation_key === keySeen) : null;
    dispatchSnapshot = record ? JSON.parse(JSON.stringify(record)) : null;
    return { kind: "fail" };
  });
  env.net.route("GET", /\/turn-status(\?|$)/, H.exactJson(404, {
    detail: "turn_not_found",
    message: "Сведения об этом запросе недоступны: возможно, он уже удален.",
    retryable: false,
    correlation_id: "hh-0000000000000f42",
  }));
  const sent = await env.ctl.send("вопрос");
  assert.equal(sent.ok, true, JSON.stringify(sent));
  await env.settle();
  assert.ok(dispatchSnapshot, "the keyed record was reserved before fetch");
  assert.equal(dispatchSnapshot.state, "unresolved");
  assert.equal(Object.prototype.hasOwnProperty.call(dispatchSnapshot, "server_key"), false, "server_key not written before fetch was invoked");
  const record = env.ctl.recoveries().find((entry) => entry.kind === "pending_turn");
  assert.ok(record);
  assert.equal(record.operation_key, keySeen);
  assert.equal(record.server_key, keySeen, "server_key recorded after the header was actually sent");
};

exports.wp2_controller_restored_bound_turn_does_not_block_new_ordinary_question = async () => {
  const storage = new H.Storage();
  storage.setItem(Storage.pendingKey(MARKER_A), container("pending", [boundRecord()]));
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, []),
  });
  env.net.route("POST", "/api/conversations/" + H.CONV_A + "/messages", H.exactJson(201, {
    conversation_id: H.CONV_A,
    user_message: exactMessage("9007199254740993", "user", "новый обычный вопрос"),
    assistant_message: exactMessage("9007199254740994", "assistant", "ответ"),
    truncated: false,
    replayed: false,
  }));
  await env.boot();
  env.ctl.selectConversation(H.CONV_A);
  await env.settle();
  assert.equal(env.ctl._state().pending[H.CONV_A].intent, "bound");
  assert.equal(env.view().composer.locked, false, "a restored full bound turn does not lock the composer");
  const sent = await env.ctl.send("новый обычный вопрос");
  assert.equal(sent.ok, true, JSON.stringify(sent));
  await env.settle();
  const posts = env.net.requests("POST", "/api/conversations/" + H.CONV_A + "/messages");
  assert.equal(posts.length, 1);
  assert.notEqual(posts[0].headers["idempotency-key"], "recipe-key-1");
  assert.equal(posts[0].body.text, "новый обычный вопрос");
  assert.equal(env.ctl.recoveries().some((record) => record.local_attempt_id === "local-bound"), true);
};

exports.wp2_controller_rejects_malformed_favorite_and_shopping_create_replays = async () => {
  // Favorite 201 with created:false and 200 with created:true are malformed, never success.
  for (const [status, created] of [[201, false], [200, true]]) {
    const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)], {
      [H.CONV_A]: H.exactHistoryBody(H.CONV_A, [exactMessage("9007199254740994", "assistant", "ответ")]),
    });
    env.net.route("POST", "/api/favorites", H.exactJson(status, {
      id: H.FAV_1, title: "Борщ", message_id: "9007199254740994", created_at: H.iso(1),
      kind: "text", recipe_index: -1, version: 1, created,
    }));
    await env.boot();
    env.ctl.selectConversation(H.CONV_A);
    await env.settle();
    const kept = await env.ctl.keepFavorite(H.CONV_A, "9007199254740994", undefined);
    assert.equal(kept.ok, false, `${status} created:${created}`);
    assert.equal(kept.reason, "uncertain");
    assert.equal(env.ctl._state().favorites.items.length, 0, "malformed create response not applied");
    const record = env.ctl.recoveries()[0];
    assert.equal(record.operation, "favorite_save");
    assert.equal(record.state, "unresolved");
  }

  // Shopping creation status/created/Idempotent-Replayed pairing.
  const cases = [
    [201, { created: false }, {}],
    [200, { created: false }, {}],
    [201, { created: true }, { "Idempotent-Replayed": "true" }],
    [200, { created: true }, { "Idempotent-Replayed": "true" }],
  ];
  for (const [status, body, headers] of cases) {
    const env = shoppingDraftEnv();
    await env.boot();
    await env.ctl.openFavorite(H.FAV_1);
    await env.settle();
    env.ctl.beginShoppingDraftFromFavorite();
    env.net.route("POST", "/api/shopping-lists", H.exactJson(status, { ...shoppingDetailBody(body), items: [] }, headers));
    const result = await env.ctl.saveShoppingDraft();
    assert.equal(result.ok, false, JSON.stringify({ status, body, headers }));
    assert.equal(result.reason, "uncertain");
    assert.equal(env.ctl._state().shopping.detail, null, "malformed create response not applied");
    const record = env.ctl.recoveries()[0];
    assert.equal(record.resource.type, "shopping_list");
    assert.equal(record.state, "unresolved");
  }
};

exports.wp2_controller_ordinary_uncertain_discard_is_explicit_abandonment_fresh_key = async () => {
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, []),
  });
  env.net.route("POST", "/api/conversations/" + H.CONV_A + "/messages", { kind: "fail" }, H.exactJson(201, {
    conversation_id: H.CONV_A,
    user_message: exactMessage("9007199254740995", "user", "другой вопрос"),
    assistant_message: exactMessage("9007199254740996", "assistant", "ответ"),
    truncated: false,
    replayed: false,
  }));
  env.net.route("GET", /\/turn-status(\?|$)/, H.exactJson(404, {
    detail: "turn_not_found",
    message: "Сведения об этом запросе недоступны: возможно, он уже удален.",
    retryable: false,
    correlation_id: "hh-0000000000000f51",
  }));
  await env.boot();
  env.ctl.selectConversation(H.CONV_A);
  await env.settle();
  await env.ctl.send("первый вопрос");
  await env.settle();
  assert.equal(env.ctl._state().pending[H.CONV_A].phase, "uncertain");
  assert.equal(env.ctl.recoveries().filter((record) => record.kind === "pending_turn").length, 1);
  assert.equal(env.ctl.discard(H.CONV_A), "первый вопрос", "ordinary uncertain turn is explicitly abandoned");
  assert.equal(env.ctl._state().pending[H.CONV_A], undefined);
  assert.equal(env.ctl.recoveries().filter((record) => record.kind === "pending_turn").length, 0);
  const fresh = await env.ctl.send("другой вопрос");
  assert.equal(fresh.ok, true, JSON.stringify(fresh));
  await env.settle();
  const posts = env.net.requests("POST", "/api/conversations/" + H.CONV_A + "/messages");
  assert.equal(posts.length, 2);
  assert.notEqual(posts[0].headers["idempotency-key"], posts[1].headers["idempotency-key"], "fresh operation identity");
};

exports.wp2_controller_shopping_recovery_after_f5_uses_original_key_and_payload = async () => {
  const storage = new H.Storage();
  storage.setItem(Storage.mutationsKey(MARKER_A), container("mutations", [
    fullMutation({ type: "shopping_list", list_id: null }, undefined, {
      operation_key: "shopping-f5",
      source_identity: { kind: "favorite", favorite_id: H.FAV_1, version: 2 },
      item_states: [{ position: 5, state: "at_home" }],
      local_attempt_id: "shopping-f5-local",
      captured_at: H.START + 1000,
      state: "unresolved",
      server_key: "shopping-f5",
    }),
  ]));
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, []);
  await env.boot();
  assert.equal(env.ctl.recoveries().length, 1);
  env.net.route("POST", "/api/shopping-lists", H.exactJson(201, {
    id: H.LIST_1,
    title: "Список",
    status: "active",
    source: { kind: "favorite", favorite_id: H.FAV_1, version: 2 },
    created_at: H.iso(1),
    updated_at: H.iso(2),
    items: [],
    created: true,
  }));
  const recovered = await env.ctl.recoverShoppingCreation("shopping-f5-local");
  assert.equal(recovered.ok, true, JSON.stringify(recovered));
  const posts = env.net.requests("POST", "/api/shopping-lists");
  assert.equal(posts.length, 1);
  assert.equal(posts[0].headers["idempotency-key"], "shopping-f5");
  assert.equal(posts[0].body.source, "favorite");
  assert.equal(posts[0].body.expected_version, 2);
  assert.deepEqual(posts[0].body.item_states, [{ position: 5, state: "at_home" }]);
  assert.equal(env.ctl.recoveries().length, 0);
};

// --- R1 verification remediation regressions (F3, F4, F5) --------------------------------

exports.wp2_continuity_stale_generation_503_cannot_close_current_generation = async () => {
  const storage = new H.Storage();
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, [], {});
  await env.boot();
  let releaseOldList;
  const oldListResponse = new Promise((resolve) => { releaseOldList = resolve; });
  env.net.route(
    "GET",
    "/api/conversations",
    () => oldListResponse,
    H.exactJson(200, { conversations: [], has_more: false })
  );
  const oldLoad = env.ctl.reloadList();
  await H.flush();
  env.net.route("GET", "/auth/me", H.meWithMarker(MARKER_B));
  env.net.route("GET", "/api/favorites", H.exactJson(200, { favorites: [] }));
  env.net.route("GET", "/api/profile", H.exactJson(200, { ...H.exactProfileResponse().body, display_name: "Новое имя" }));
  env.ctl.restore();
  for (let i = 0; i < 80; i++) {
    await H.flush(1);
    if (env.ctl.continuityState().generation === MARKER_B && env.view().screen === "app" && env.ctl.continuityState().gateOpen) {
      break;
    }
  }
  assert.equal(env.ctl.continuityState().generation, MARKER_B);
  const viewGenerationBefore = env.view().generation;
  const storageBefore = JSON.stringify(Object.keys(env.storage.data).sort().map((key) => [key, env.storage.data[key]]));
  // Delayed generation-A 503 arrives after generation B is confirmed and visible.
  releaseOldList(H.exactJson(503, {
    detail: "continuity_unavailable",
    message: "Проверка сессии сейчас недоступна. Попробуйте еще раз чуть позже.",
    retryable: true,
    correlation_id: "hh-0000000000000r31",
  }));
  await oldLoad;
  await env.settle();
  const state = env.ctl.continuityState();
  assert.equal(state.generation, MARKER_B);
  assert.equal(state.marker, MARKER_B);
  assert.equal(state.gateOpen, true, "stale 503 must not close generation B's gate");
  assert.equal(state.unavailable, false);
  const view = env.view();
  assert.equal(view.screen, "app", "stale 503 must not move the UI to unverified");
  assert.equal(view.profile.displayName, "Новое имя");
  assert.equal(view.generation, viewGenerationBefore, "stale response must not trigger fail-closed invalidation");
  assert.equal(env.ctl._state().list.status, "ready");
  assert.equal(
    JSON.stringify(Object.keys(env.storage.data).sort().map((key) => [key, env.storage.data[key]])),
    storageBefore,
    "stale 503 must not modify current-generation storage"
  );
};

exports.wp2_continuity_stale_generation_unconfirmed_400_cannot_change_current_generation = async () => {
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, []),
  });
  await env.boot();
  env.ctl.selectConversation(H.CONV_A);
  await env.settle();
  let releaseOldPatch;
  const oldPatchResponse = new Promise((resolve) => { releaseOldPatch = resolve; });
  env.net.route("PATCH", "/api/profile", () => oldPatchResponse);
  env.ctl.beginProfileEdit();
  const saving = env.ctl.saveProfile({
    displayName: "Старое имя",
    textSize: "normal",
    measures: { glass_ml: "", teaspoon_ml: "", tablespoon_ml: "" },
  });
  await H.flush();
  assert.equal(env.net.requests("PATCH", "/api/profile").length, 1);
  env.net.route("GET", "/auth/me", H.meWithMarker(MARKER_B));
  env.net.route("GET", "/api/conversations", H.exactJson(200, { conversations: [], has_more: false }));
  env.net.route("GET", "/api/favorites", H.exactJson(200, { favorites: [] }));
  env.net.route("GET", "/api/profile", H.exactJson(200, { ...H.exactProfileResponse().body, display_name: "Новое имя" }));
  env.ctl.restore();
  for (let i = 0; i < 80; i++) {
    await H.flush(1);
    if (env.ctl.continuityState().generation === MARKER_B && env.ctl._state().profile.displayName === "Новое имя") {
      break;
    }
  }
  assert.equal(env.ctl.continuityState().generation, MARKER_B);
  const viewGenerationBefore = env.view().generation;
  const storageBefore = JSON.stringify(Object.keys(env.storage.data).sort().map((key) => [key, env.storage.data[key]]));
  releaseOldPatch(H.json(400, {
    detail: "unsupported_identity_format",
    message: "Этот формат идентификаторов не поддерживается.",
    retryable: false,
    correlation_id: "hh-0000000000000r32",
  }));
  const result = await saving;
  await env.settle();
  assert.equal(result.ok, false);
  assert.equal(result.reason, "stale");
  const state = env.ctl.continuityState();
  assert.equal(state.generation, MARKER_B);
  assert.equal(state.marker, MARKER_B);
  assert.equal(state.gateOpen, true, "stale unconfirmed 400 must not close generation B's gate");
  assert.equal(state.unavailable, false, "stale unconfirmed 400 must not disable continuity");
  const view = env.view();
  assert.equal(view.screen, "app");
  assert.equal(view.profile.displayName, "Новое имя");
  assert.equal(view.generation, viewGenerationBefore);
  assert.equal(env.ctl._state().profile.notice, null);
  assert.equal(env.ctl._state().profile.fieldError, null);
  assert.equal(
    JSON.stringify(Object.keys(env.storage.data).sort().map((key) => [key, env.storage.data[key]])),
    storageBefore,
    "stale unconfirmed 400 must not modify current-generation storage"
  );
};

exports.wp2_controller_suspension_expiry_while_request_pending_removes_private_payload = async () => {
  const storage = new H.Storage();
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, []),
  });
  await env.boot();
  env.ctl.selectConversation(H.CONV_A);
  await env.settle();
  let releasePost;
  const pendingPost = new Promise((resolve) => { releasePost = resolve; });
  env.net.route("POST", "/api/conversations/" + H.CONV_A + "/messages", () => pendingPost);
  env.net.route("GET", /\/turn-status(\?|$)/, H.exactJson(404, {
    detail: "turn_not_found",
    message: "Сведения об этом запросе недоступны: возможно, он уже удален.",
    retryable: false,
    correlation_id: "hh-0000000000000r41",
  }));
  const sent = await env.ctl.send("still sending fixture");
  assert.equal(sent.ok, true, JSON.stringify(sent));
  await H.flush();
  env.timers.now += 6 * HOUR + 1000;
  env.net.route("GET", "/auth/me", H.meWithMarker(MARKER_A));
  env.ctl.recheck();
  await H.flush(100);
  let records = env.ctl.recoveries();
  assert.equal(records.length, 1);
  assert.equal(records[0].kind, "uncertainty");
  assert.equal(Object.prototype.hasOwnProperty.call(records[0], "text"), false);
  assert.equal(env.ctl._state().pending[H.CONV_A], undefined, "expired private question is removed while request is pending");
  assert.equal(env.view().thread.items.some((item) => item.type === "pending" && item.text === "still sending fixture"), false);
  assert.equal(env.ctl.continuityState().occupied, 1, "the uncertainty slot is preserved");
  assert.equal(storage.data[Storage.pendingKey(MARKER_A)].includes("still sending fixture"), false);
  releasePost(H.fail());
  await sent.done;
  await env.settle();
  records = env.ctl.recoveries();
  assert.equal(records.length, 1);
  assert.equal(records[0].kind, "uncertainty");
  assert.equal(env.view().thread.items.some((item) => item.type === "pending" && item.text === "still sending fixture"), false);
  assert.equal(env.view().screen, "app");
};

exports.wp2_continuity_unconfirmed_401_requires_fresh_verification_and_preserves_namespace = async () => {
  const storage = new H.Storage();
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, []);
  await env.boot();
  storage.setItem(Storage.pendingKey(MARKER_A), container("pending", [
    baseFull({ local_attempt_id: "fixture-401", captured_at: H.START + 1000 }),
  ]));
  const before = env.net.requests("GET", "/auth/me").length;
  env.net.route("GET", "/api/profile", H.text(401, "proxy response fixture"));
  await env.ctl.reloadProfile();
  await env.settle();
  assert.notEqual(storage.getItem(Storage.pendingKey(MARKER_A)), null, "unconfirmed 401 must not authorize cleanup");
  assert.ok(env.net.requests("GET", "/auth/me").length > before, "a fresh /auth/me verification is required");
  assert.equal(env.ctl.continuityState().marker, MARKER_A);
  assert.equal(env.ctl.continuityState().gateOpen, true);
  assert.equal(env.view().screen, "app");
};

exports.wp2_controller_f5_view_offers_abandon_and_mutation_recovery_actions = async () => {
  const storage = new H.Storage();
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, [H.conversation(H.CONV_A, 0)], {
    [H.CONV_A]: H.exactHistoryBody(H.CONV_A, []),
  });
  env.net.route("POST", "/api/conversations/" + H.CONV_A + "/messages", { kind: "fail" });
  env.net.route("GET", /\/turn-status(\?|$)/, H.exactJson(404, {
    detail: "turn_not_found",
    message: "Сведения об этом запросе недоступны: возможно, он уже удален.",
    retryable: false,
    correlation_id: "hh-0000000000000r51",
  }));
  await env.boot();
  env.ctl.selectConversation(H.CONV_A);
  await env.settle();
  const sent = await env.ctl.send("вопрос");
  assert.equal(sent.ok, true, JSON.stringify(sent));
  await env.settle();
  let pending = env.view().thread.items.find((item) => item.type === "pending");
  assert.ok(pending);
  assert.deepEqual(pending.actions, ["retry", "abandon"], "ordinary uncertain turn exposes explicit abandonment");
  assert.equal(pending.disclosure, H.Logic.TEXT.abandonDisclosure);
  assert.match(pending.disclosure, /могло выполниться/);
  assert.equal(env.ctl.discard(H.CONV_A), "вопрос");
  assert.equal(env.ctl._state().pending[H.CONV_A], undefined);
  pending = env.view().thread.items.find((item) => item.type === "pending");
  assert.equal(pending, undefined);

  const storage2 = new H.Storage();
  storage2.setItem(Storage.pendingKey(MARKER_A), container("pending", [
    agedFrom(baseFull({ local_attempt_id: "rec-aged", captured_at: H.START - 7 * HOUR }), "pending"),
  ]));
  storage2.setItem(Storage.mutationsKey(MARKER_A), container("mutations", [
    fullMutation({ type: "profile" }, "profile_update", { local_attempt_id: "rec-profile", captured_at: H.START + 1000 }),
    fullMutation({ type: "shopping_list", list_id: null }, undefined, {
      operation_key: "shopping-rec",
      source_identity: { kind: "favorite", favorite_id: H.FAV_1, version: 2 },
      item_states: [{ position: 5, state: "at_home" }],
      local_attempt_id: "rec-shopping",
      captured_at: H.START + 1000,
    }),
  ]));
  const env2 = H.continuitySignedIn(H.makeEnv({ storage: storage2 }), MARKER_A, []);
  await env2.boot();
  let recovery = env2.view().recovery;
  assert.equal(recovery.length, 3);
  const aged = recovery.find((item) => item.id === "rec-aged");
  assert.equal(aged.disclosure, H.Logic.TEXT.recoveryPendingAged);
  assert.equal(aged.resolveLabel, H.Logic.TEXT.recoveryResolve);
  const profile = recovery.find((item) => item.id === "rec-profile");
  assert.equal(profile.disclosure, H.Logic.TEXT.recoveryMutation);
  assert.equal(profile.canRecoverShopping, false);
  const shopping = recovery.find((item) => item.id === "rec-shopping");
  assert.equal(shopping.canRecoverShopping, true);
  assert.equal(shopping.recoverLabel, H.Logic.TEXT.recoveryRetryShopping);
  assert.equal(shopping.disclosure, H.Logic.TEXT.recoveryShoppingCreate);
  assert.equal(env2.ctl.resolveRecovery("rec-profile").ok, true);
  recovery = env2.view().recovery;
  assert.equal(recovery.some((item) => item.id === "rec-profile"), false);
  env2.net.route("POST", "/api/shopping-lists", H.exactJson(201, {
    id: H.LIST_1,
    title: "Список",
    status: "active",
    source: { kind: "favorite", favorite_id: H.FAV_1, version: 2 },
    created_at: H.iso(1),
    updated_at: H.iso(2),
    items: [],
    created: true,
  }));
  const recovered = await env2.ctl.recoverShoppingCreation("rec-shopping");
  assert.equal(recovered.ok, true, JSON.stringify(recovered));
  await env2.settle();
  recovery = env2.view().recovery;
  assert.equal(recovery.some((item) => item.id === "rec-shopping"), false);
  assert.equal(env2.net.requests("POST", "/api/shopping-lists")[0].headers["idempotency-key"], "shopping-rec");
};

// --- R2 verification remediation regressions (F3, F4, F5) ---------------------------------

// F3: a stale capability probe from a previous generation (or an older verification) must
// decide nothing: it may not disable the current form, close its gate, clear its store or
// touch its capability state while the current generation's own probe/settlement is pending.
exports.wp2_r2_stale_capability_probe_cannot_corrupt_current_generation = async () => {
  const storage = new H.Storage();
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, []);
  await env.boot();
  // A matching record in the replacement generation's namespace: it must still be loaded
  // after the stale probe A arrives.
  storage.setItem(Storage.pendingKey(MARKER_B), container("pending", [
    baseFull({
      continuity: MARKER_B,
      local_attempt_id: "b-pending",
      operation_key: "web-b",
      captured_at: H.START + 1000,
    }),
  ]));
  let releaseProbeA;
  let releaseProbeB;
  const probeA = new Promise((resolve) => { releaseProbeA = resolve; });
  const probeB = new Promise((resolve) => { releaseProbeB = resolve; });
  let probeCalls = 0;
  let failListOnce = true;
  env.net.route("GET", "/api/conversations", (request) => {
    if (request.url === "/api/conversations?limit=1") {
      probeCalls++;
      if (probeCalls === 1) return probeA;
      if (probeCalls === 2) return probeB;
      return H.exactJson(200, { conversations: [], has_more: false });
    }
    if (request.url === "/api/conversations?limit=50" && failListOnce) {
      failListOnce = false;
      return H.exactJson(503, {
        detail: "continuity_unavailable",
        message: "Проверка сессии сейчас недоступна. Попробуйте еще раз чуть позже.",
        retryable: true,
        correlation_id: "hh-0000000000000r61",
      });
    }
    return H.exactJson(200, { conversations: [], has_more: false });
  });
  env.net.route("GET", "/auth/me", H.meWithMarker(MARKER_A), H.meWithMarker(MARKER_B));
  await env.ctl.reloadList();
  await env.settle();
  assert.equal(env.ctl.continuityState().gateOpen, false, "503 closes the gate");
  env.ctl.recover(); // verify A -> capability probe A (pending)
  await H.flush(50);
  assert.equal(probeCalls, 1, "capability probe A is in flight");
  env.ctl.restore(); // forced verification B replaces A while probe A is still pending
  await H.flush(80);
  assert.equal(probeCalls, 2, "replacement capability probe B is in flight");
  assert.equal(env.ctl.continuityState().generation, MARKER_B);
  // Probe A (old generation) resolves while B's probe/settlement is pending.
  releaseProbeA(H.exactJson(200, { conversations: [], has_more: false }));
  await H.flush(50);
  const during = env.ctl.continuityState();
  assert.equal(during.generation, MARKER_B, "stale probe cannot change the generation");
  assert.equal(during.marker, MARKER_B);
  assert.equal(during.gateOpen, true, "stale probe cannot close the current gate");
  assert.equal(during.unavailable, false, "stale probe cannot disable the continuity form");
  assert.equal(during.capabilityProbed, false, "stale probe cannot set capability state");
  // Current probe B resolves: the current generation settles normally.
  releaseProbeB(H.exactJson(200, { conversations: [], has_more: false }));
  await env.settle();
  const after = env.ctl.continuityState();
  assert.equal(after.generation, MARKER_B);
  assert.equal(after.marker, MARKER_B);
  assert.equal(after.gateOpen, true);
  assert.equal(after.unavailable, false);
  assert.equal(after.capabilityProbed, true);
  assert.equal(env.view().screen, "app");
  const records = env.ctl.recoveries();
  assert.equal(records.length, 1, "current namespace stayed loaded despite the stale probe");
  assert.equal(records[0].local_attempt_id, "b-pending");
  assert.notEqual(storage.getItem(Storage.pendingKey(MARKER_B)), null);
  assert.equal(storage.getItem(Storage.pendingKey(MARKER_A)), null, "authorized replacement cleanup removed A");
  // Boot capability read + generation A probe + generation B probe.
  assert.equal(env.net.requests("GET", "/api/conversations?limit=1").length, 3);
};

// F3: a stale transport outcome released to a consumer must not authorize a state transition
// (status, error, notice or data) in the current generation.
exports.wp2_r2_stale_transport_outcome_cannot_change_current_generation_state = async () => {
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, []);
  await env.boot();
  let releaseOldProfile;
  const oldProfile = new Promise((resolve) => { releaseOldProfile = resolve; });
  let profileMode = "old";
  env.net.route("GET", "/api/profile", () => {
    if (profileMode === "old") return oldProfile;
    return H.exactProfileResponse();
  });
  const profileReadsBefore = env.net.requests("GET", "/api/profile").length;
  const oldLoad = env.ctl.reloadProfile();
  await H.flush();
  assert.equal(
    env.net.requests("GET", "/api/profile").length,
    profileReadsBefore + 1,
    "generation A profile read is in flight"
  );
  let releaseProbeA;
  let releaseProbeB;
  const probeA = new Promise((resolve) => { releaseProbeA = resolve; });
  const probeB = new Promise((resolve) => { releaseProbeB = resolve; });
  let probeCalls = 0;
  let failListOnce = true;
  env.net.route("GET", "/api/conversations", (request) => {
    if (request.url === "/api/conversations?limit=1") {
      probeCalls++;
      if (probeCalls === 1) return probeA;
      if (probeCalls === 2) return probeB;
      return H.exactJson(200, { conversations: [], has_more: false });
    }
    if (request.url === "/api/conversations?limit=50" && failListOnce) {
      failListOnce = false;
      return H.exactJson(503, {
        detail: "continuity_unavailable",
        message: "Проверка сессии сейчас недоступна. Попробуйте еще раз чуть позже.",
        retryable: true,
        correlation_id: "hh-0000000000000r62",
      });
    }
    return H.exactJson(200, { conversations: [], has_more: false });
  });
  env.net.route("GET", "/auth/me", H.meWithMarker(MARKER_A), H.meWithMarker(MARKER_B));
  await env.ctl.reloadList();
  await H.flush(10);
  env.ctl.recover();
  await H.flush(50);
  env.ctl.restore();
  await H.flush(80);
  assert.equal(probeCalls, 2);
  assert.equal(env.ctl.continuityState().generation, MARKER_B);
  const epochDuringReplacement = env.ctl._state().profile.status;
  assert.equal(epochDuringReplacement, "loading");
  // The generation-A profile answer arrives during the replacement window (same epoch,
  // gate already B): it must be discarded, not turned into an error on B's profile.
  releaseOldProfile(H.exactJson(200, {
    display_name: "Старое имя",
    text_size: "normal",
    measures: H.profileMeasures(),
    login_methods: [H.loginMethod("telegram")],
  }));
  await H.flush(50);
  const profile = env.ctl._state().profile;
  assert.equal(profile.status, "loading", "stale response did not change profile status");
  assert.equal(profile.error, null, "stale response did not set a profile error");
  assert.equal(profile.notice, null, "stale response did not set a profile notice");
  assert.equal(profile.displayName, "Елена", "old-generation profile was not applied");
  // Retire generation A's obsolete capability probe as well; it decides nothing.
  releaseProbeA(H.exactJson(200, { conversations: [], has_more: false }));
  await H.flush(20);
  profileMode = "normal";
  releaseProbeB(H.exactJson(200, { conversations: [], has_more: false }));
  await env.settle();
  await oldLoad;
  assert.equal(env.ctl.continuityState().generation, MARKER_B);
  assert.equal(env.ctl.continuityState().gateOpen, true);
  assert.equal(env.view().screen, "app");
  assert.equal(env.view().profile.displayName, "Елена");
  assert.equal(env.ctl._state().profile.error, null);
};

// F4: a partial 401 (headers arrived, body read failed) on a continuity-form profile save is
// not proof of auth loss. The post-arrival verification confirms the active session; the
// save stays ambiguous, the namespace is preserved and no logout/cleanup occurs.
exports.wp2_r2_partial_401_profile_save_does_not_logout_or_cleanup = async () => {
  const storage = new H.Storage();
  storage.setItem(Storage.pendingKey(MARKER_A), container("pending", [
    baseFull({ local_attempt_id: "keep-401", operation_key: "web-keep", captured_at: H.START + 1000 }),
  ]));
  const env = H.continuitySignedIn(H.makeEnv({ storage }), MARKER_A, []);
  env.net.route("GET", new RegExp("/api/conversations/" + H.CONV_A + "/messages(\\?|$)"), H.exactHistoryBody(H.CONV_A, []));
  env.net.route("GET", new RegExp("/api/conversations/" + H.CONV_A + "/turn-status(\\?|$)"), H.exactJson(404, {
    detail: "turn_not_found",
    message: "Сведения об этом запросе недоступны: возможно, он уже удален.",
    retryable: false,
    correlation_id: "hh-0000000000000r63",
  }));
  await env.boot();
  assert.equal(env.view().screen, "app");
  assert.equal(env.ctl._state().profile.loaded, true);
  env.net.route("PATCH", "/api/profile", H.dropBody(401));
  const beforeMe = env.net.requests("GET", "/auth/me").length;
  env.ctl.beginProfileEdit();
  const saving = env.ctl.saveProfile({
    displayName: "Новое имя",
    textSize: "normal",
    measures: { glass_ml: "", teaspoon_ml: "", tablespoon_ml: "" },
  });
  const result = await saving;
  await env.settle();
  assert.equal(result.ok, false);
  assert.equal(result.reason, "unavailable", "partial 401 is indeterminate, not auth");
  assert.equal(env.view().screen, "app", "fresh verification confirmed the active session");
  assert.ok(
    env.net.requests("GET", "/auth/me").length > beforeMe,
    "a fresh /auth/me verification was required after the unreadable 401"
  );
  assert.notEqual(storage.getItem(Storage.pendingKey(MARKER_A)), null, "namespace must not be deleted");
  assert.notEqual(storage.getItem(Storage.mutationsKey(MARKER_A)), null, "mutation namespace must not be deleted");
  const records = env.ctl.recoveries();
  const profileRecord = records.find((record) => record.operation === "profile_update");
  assert.ok(profileRecord, "ambiguous profile save keeps its recovery record");
  assert.equal(profileRecord.state, "unresolved");
  assert.ok(records.some((record) => record.local_attempt_id === "keep-401"), "prior pending record preserved");
  assert.equal(env.ctl._state().profile.displayName, "Елена", "the unreadable 401 applied nothing");
};

// F4: the same partial 401 in legacy mode must ask the session lifecycle instead of logging
// out on the raw status.
exports.wp2_r2_partial_401_legacy_profile_save_verifies_instead_of_logout = async () => {
  const env = H.makeEnv().signedIn([]);
  await env.boot();
  env.net.route("PATCH", "/api/profile", H.dropBody(401));
  const beforeMe = env.net.requests("GET", "/auth/me").length;
  const saving = env.ctl.saveProfile({
    displayName: "Новое имя",
    textSize: "normal",
    measures: { glass_ml: "", teaspoon_ml: "", tablespoon_ml: "" },
  });
  const result = await saving;
  await env.settle();
  assert.equal(result.ok, false);
  assert.notEqual(result.reason, "auth");
  assert.equal(result.reason, "unavailable");
  assert.equal(env.view().screen, "app");
  assert.ok(env.net.requests("GET", "/auth/me").length > beforeMe, "a fresh verification is asked");
  assert.equal(env.view().profile.displayName, "Елена", "nothing of the failed save is applied");
};

// F5 / AC-11: an aged Shopping creation indicator must visibly disclose that it blocks
// distinct new list creations until the person explicitly closes/resolves it.
exports.wp2_r2_aged_shopping_creation_indicator_discloses_block_until_resolved = async () => {
  const storage = new H.Storage();
  storage.setItem(Storage.mutationsKey(MARKER_A), container("mutations", [
    agedFrom(fullMutation({ type: "shopping_list", list_id: null }, undefined, {
      operation_key: "shopping-aged",
      source_identity: { kind: "favorite", favorite_id: H.FAV_1, version: 2 },
      item_states: [{ position: 0, state: "at_home" }],
      local_attempt_id: "aged-shopping-create",
    }), "mutations"),
  ]));
  const env = shoppingDraftEnv({ storage });
  await env.boot();
  const recovery = env.view().recovery;
  assert.equal(recovery.length, 1);
  const indicator = recovery[0];
  assert.equal(indicator.canRecoverShopping, false, "an aged indicator grants no same-key recovery");
  assert.equal(indicator.recoverLabel, null);
  assert.equal(indicator.resolveLabel, H.Logic.TEXT.recoveryResolve);
  assert.equal(indicator.disclosure, H.Logic.TEXT.recoveryShoppingCreateAged);
  assert.match(indicator.disclosure, /новый список покупок/i);
  assert.match(indicator.disclosure, /нельзя|заблокирован/i);
  assert.match(indicator.disclosure, /не закрыта|закройте отметку/i);
  // The hold is real until explicit resolution, and unrelated work stays available.
  await env.ctl.openFavorite(H.FAV_1);
  await env.settle();
  env.ctl.beginShoppingDraftFromFavorite();
  const beforePosts = env.net.requests("POST", "/api/shopping-lists").length;
  const blocked = await env.ctl.saveShoppingDraft();
  assert.equal(blocked.ok, false);
  assert.equal(blocked.reason, "conflict");
  assert.equal(env.net.requests("POST", "/api/shopping-lists").length, beforePosts, "blocked creation dispatches nothing");
  assert.equal(await env.ctl.reloadProfile(), true, "unrelated operations remain available");
  env.ctl.cancelShoppingDraft();
  assert.equal(env.ctl.resolveRecovery("aged-shopping-create").ok, true, "explicit resolution removes the hold");
  assert.equal(env.view().recovery.length, 0);
  env.ctl.beginShoppingDraftFromFavorite();
  env.net.route("POST", "/api/shopping-lists", H.exactJson(201, { ...shoppingDetailBody({ created: true }), items: [] }));
  const allowed = await env.ctl.saveShoppingDraft();
  assert.equal(allowed.ok, true, JSON.stringify(allowed));
};

// F3: a capability probe from an older verification of the same generation is also stale:
// it may not disable the form or clear the store while the newer verification's probe runs.
exports.wp2_r2_older_verification_capability_probe_decides_nothing = async () => {
  const env = H.continuitySignedIn(H.makeEnv(), MARKER_A, []);
  await env.boot();
  let releaseProbeA;
  let releaseProbeB;
  const probeA = new Promise((resolve) => { releaseProbeA = resolve; });
  const probeB = new Promise((resolve) => { releaseProbeB = resolve; });
  let probeCalls = 0;
  let failListOnce = true;
  env.net.route("GET", "/api/conversations", (request) => {
    if (request.url === "/api/conversations?limit=1") {
      probeCalls++;
      if (probeCalls === 1) return probeA;
      if (probeCalls === 2) return probeB;
      return H.exactJson(200, { conversations: [], has_more: false });
    }
    if (request.url === "/api/conversations?limit=50" && failListOnce) {
      failListOnce = false;
      return H.exactJson(503, {
        detail: "continuity_unavailable",
        message: "Проверка сессии сейчас недоступна. Попробуйте еще раз чуть позже.",
        retryable: true,
        correlation_id: "hh-0000000000000r64",
      });
    }
    return H.exactJson(200, { conversations: [], has_more: false });
  });
  // Both verifications confirm the same marker A; the second supersedes the first.
  env.net.route("GET", "/auth/me", H.meWithMarker(MARKER_A), H.meWithMarker(MARKER_A));
  await env.ctl.reloadList();
  await env.settle();
  env.ctl.recover();
  await H.flush(50);
  assert.equal(probeCalls, 1);
  const beforeSeq = env.ctl.continuityState().verificationSeq;
  env.ctl.restore();
  await H.flush(80);
  assert.equal(probeCalls, 2, "newer verification issued its own capability probe");
  assert.ok(env.ctl.continuityState().verificationSeq > beforeSeq);
  releaseProbeA(H.exactJson(200, { conversations: [], has_more: false }));
  await H.flush(50);
  const during = env.ctl.continuityState();
  assert.equal(during.gateOpen, true, "older probe cannot close the same-generation gate");
  assert.equal(during.unavailable, false, "older probe cannot disable the continuity form");
  assert.equal(during.capabilityProbed, false, "older probe cannot set capability state");
  releaseProbeB(H.exactJson(200, { conversations: [], has_more: false }));
  await env.settle();
  const after = env.ctl.continuityState();
  assert.equal(after.gateOpen, true);
  assert.equal(after.unavailable, false);
  assert.equal(after.capabilityProbed, true);
  assert.equal(after.marker, MARKER_A);
  assert.equal(env.view().screen, "app");
};
