/*
 * House Helper — PP-01-A2-3 WP-2 Client Identity Foundation: the pending and
 * ambiguity storage lifecycle (Exact Identity Protocol Contract Section 11, Section 8.2(6)).
 *
 * The authoritative v2 schema is single (Contract 11.2-11.6):
 *
 *   hh.v2.<marker>.pending    {v:2, kind:"pending_turn", turns:[...]}
 *   hh.v2.<marker>.mutations  {v:2, kind:"mutation_recovery", records:[...]}
 *
 * Each element is a complete self-contained record with its own v:2 and kind:
 * pending_turn / mutation_recovery (full) or uncertainty (aged). The store is
 * continuity-scoped (the marker namespace), same-tab, owner-scoped, 8 slots total across
 * both containers, 6 hours full -> minimal indicator in place (the slot is retained).
 *
 * The legacy hh.pending.v1 format is a separate read-only association contract: this
 * module reads it without writing, restoring or rebinding it, except for the conclusive
 * cold-F5 removal of the known key authorized by Contract 8.2(6)(e).
 *
 * Cleanup authorization and scope are exactly Contract 8.2(6): the caller decides which
 * authorized cleanup applies (warm prior generation, definite auth loss, confirmed
 * logout/account switch, Level 2 controlled rollback, or cold-F5 cold start); this module
 * performs only the named scope and never deletes unknown/malformed/unrelated keys.
 */
(function (root, factory) {
  "use strict";
  var identity = root.HouseHelperIdentity;
  if (!identity && typeof require === "function" && typeof module === "object" && module.exports) {
    identity = require("./identity.js");
  }
  var api = factory(identity);
  if (typeof module === "object" && module !== null && module.exports) {
    module.exports = api;
  } else {
    root.HouseHelperStorage = api;
  }
})(typeof self !== "undefined" ? self : this, function (Identity) {
  "use strict";

  var ASSET_GENERATION = "437cc3806a16c5cf52ceac1b161d1a7f";

  var V1_KEY = "hh.pending.v1";
  var V2_PREFIX = "hh.v2.";
  var PENDING_SUFFIX = ".pending";
  var MUTATIONS_SUFFIX = ".mutations";
  var MAX_SLOTS = 8;
  var MAX_AGE_MS = 6 * 60 * 60 * 1000;
  var PROTOCOL = "string-v1-continuity";
  var MAX_TEXT_UNITS = 4000;
  var MAX_INGREDIENT_POSITION = 99;
  var MAX_ITEM_POSITION = 2147483647;
  var SHOPPING_STATES = { unchecked: true, at_home: true, purchased: true };
  var OPERATIONS = {
    favorite_save: true,
    favorite_edit: true,
    favorite_delete: true,
    conversation_create: true,
    conversation_rename: true,
    conversation_delete: true,
    shopping_list_status: true,
    shopping_list_delete: true,
    shopping_list_create: true,
    shopping_item_add: true,
    shopping_item_edit: true,
    shopping_item_delete: true,
    profile_update: true,
  };
  var MUTATION_OPERATIONS = {
    favorite_save: true,
    favorite_edit: true,
    favorite_delete: true,
    conversation_create: true,
    conversation_rename: true,
    conversation_delete: true,
    shopping_list_status: true,
    shopping_list_delete: true,
    shopping_item_add: true,
    shopping_item_edit: true,
    shopping_item_delete: true,
    profile_update: true,
  };

  function isObject(value) {
    return typeof value === "object" && value !== null && !Array.isArray(value);
  }

  function isInteger(value) {
    return typeof value === "number" && isFinite(value) && Math.floor(value) === value;
  }

  function hasOwn(object, key) {
    return Object.prototype.hasOwnProperty.call(object, key);
  }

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

  function isUuid(value) {
    return Identity && Identity.isUuid(value);
  }

  function isCanonical(value, domain) {
    return Identity && Identity.isCanonical(value, domain);
  }

  function isKey(value) {
    return Identity && Identity.isKey(value);
  }

  function isMarker(value) {
    return Identity && Identity.isMarker(value);
  }

  // --- namespace keys -------------------------------------------------------------------

  function pendingKey(marker) {
    return V2_PREFIX + marker + PENDING_SUFFIX;
  }

  function mutationsKey(marker) {
    return V2_PREFIX + marker + MUTATIONS_SUFFIX;
  }

  // A known continuity-scoped v2 key: hh.v2.<syntactically valid marker>.<pending|mutations>.
  // Malformed or unknown keys are not known namespaces and are never deleted.
  function parseNamespaceKey(key) {
    if (typeof key !== "string" || key.indexOf(V2_PREFIX) !== 0) {
      return null;
    }
    var rest = key.slice(V2_PREFIX.length);
    var suffix = null;
    if (rest.length > PENDING_SUFFIX.length && rest.slice(-PENDING_SUFFIX.length) === PENDING_SUFFIX) {
      suffix = PENDING_SUFFIX;
    } else if (rest.length > MUTATIONS_SUFFIX.length && rest.slice(-MUTATIONS_SUFFIX.length) === MUTATIONS_SUFFIX) {
      suffix = MUTATIONS_SUFFIX;
    }
    if (suffix === null) {
      return null;
    }
    var marker = rest.slice(0, rest.length - suffix.length);
    if (!isMarker(marker)) {
      return null;
    }
    return { marker: marker, store: suffix === PENDING_SUFFIX ? "pending" : "mutations", key: key };
  }

  // --- record validation (Contract 11.3) ------------------------------------------------

  function validText(value) {
    return typeof value === "string" && value.length > 0 && value.length <= MAX_TEXT_UNITS;
  }

  function validSelection(selection) {
    return (
      exactKeys(selection, keySet(["message_id", "position"])) &&
      isCanonical(selection.message_id, "S") &&
      isInteger(selection.position) &&
      selection.position >= 0 &&
      selection.position < 5
    );
  }

  function validSourceIdentity(source, shoppingVariant) {
    if (!isObject(source) || typeof source.kind !== "string") {
      return false;
    }
    if (shoppingVariant) {
      if (source.kind === "message") {
        return (
          exactKeys(source, keySet(["kind", "conversation_id", "message_id", "recipe_index"])) &&
          isUuid(source.conversation_id) &&
          isCanonical(source.message_id, "F") &&
          isInteger(source.recipe_index) &&
          source.recipe_index >= 0 &&
          source.recipe_index < 5
        );
      }
      if (source.kind === "favorite") {
        return (
          exactKeys(source, keySet(["kind", "favorite_id", "version"])) &&
          isUuid(source.favorite_id) &&
          isInteger(source.version) &&
          source.version >= 1 &&
          source.version <= 2147483647
        );
      }
      return false;
    }
    // Favorite mutation source identity: text or structured.
    if (source.kind === "text") {
      return exactKeys(source, keySet(["kind"]));
    }
    if (source.kind === "structured") {
      return (
        exactKeys(source, keySet(["kind", "message_id", "recipe_index"])) &&
        isCanonical(source.message_id, "M") &&
        isInteger(source.recipe_index) &&
        source.recipe_index >= 0 &&
        source.recipe_index < 5
      );
    }
    return false;
  }

  function validItemStates(states) {
    if (!Array.isArray(states)) {
      return false;
    }
    var seen = {};
    for (var i = 0; i < states.length; i++) {
      var entry = states[i];
      if (!exactKeys(entry, keySet(["position", "state"]))) {
        return false;
      }
      if (!isInteger(entry.position) || entry.position < 0 || entry.position > MAX_INGREDIENT_POSITION) {
        return false;
      }
      if (seen[entry.position] === true || SHOPPING_STATES[entry.state] !== true) {
        return false;
      }
      seen[entry.position] = true;
    }
    return true;
  }

  function validResource(resource, type) {
    if (!isObject(resource) || resource.type !== type) {
      return false;
    }
    return true;
  }

  function validCommon(record, marker, storeKind) {
    if (!isObject(record) || record.v !== 2) {
      return false;
    }
    if (record.kind !== "pending_turn" && record.kind !== "mutation_recovery" && record.kind !== "uncertainty") {
      return false;
    }
    if (!isUuid(record.owner)) {
      return false;
    }
    if (typeof record.local_attempt_id !== "string" || record.local_attempt_id.length === 0 || record.local_attempt_id.length > 128) {
      return false;
    }
    if (!isInteger(record.captured_at) || record.captured_at < 0) {
      return false;
    }
    if (record.state !== "reserved" && record.state !== "unresolved") {
      return false;
    }
    if (record.local_attempt_id === record.operation_key || record.local_attempt_id === record.server_key) {
      return false;
    }
    // The element kind and the container must agree (Contract 11.2, 11.3).
    if (storeKind === "pending" && record.kind === "mutation_recovery") {
      return false;
    }
    if (storeKind === "mutations" && record.kind === "pending_turn") {
      return false;
    }
    return true;
  }

  function validFullEnvelope(record, marker) {
    if (
      record.kind !== "pending_turn" && record.kind !== "mutation_recovery"
    ) {
      return false;
    }
    if (typeof record.continuity !== "string" || !isMarker(record.continuity)) {
      return false;
    }
    // The record's continuity must equal its namespace marker.
    if (record.continuity !== marker) {
      return false;
    }
    if (record.protocol !== PROTOCOL) {
      return false;
    }
    return true;
  }

  function validateFullPending(record, marker) {
    if (record.kind !== "pending_turn") {
      return false;
    }
    if (!validCommon(record, marker, "pending") || !validFullEnvelope(record, marker)) {
      return false;
    }
    var allowed = keySet([
      "v", "kind", "owner", "continuity", "local_attempt_id", "captured_at", "state", "protocol",
      "conversation", "operation_key", "intent", "text", "baseline", "server_key", "selection",
    ]);
    if (!exactKeys(record, allowed)) {
      return false;
    }
    if (!isUuid(record.conversation) || !isKey(record.operation_key)) {
      return false;
    }
    if (record.intent !== "ordinary" && record.intent !== "bound") {
      return false;
    }
    if (!validText(record.text) || !isCanonical(record.baseline, "BASELINE")) {
      return false;
    }
    if (hasOwn(record, "server_key") && !isKey(record.server_key)) {
      return false;
    }
    if (record.intent === "bound") {
      if (!validSelection(record.selection)) {
        return false;
      }
    } else if (hasOwn(record, "selection")) {
      return false;
    }
    return true;
  }

  function validateFullShoppingCreation(record, marker) {
    if (record.kind !== "mutation_recovery") {
      return false;
    }
    if (!validCommon(record, marker, "mutations") || !validFullEnvelope(record, marker)) {
      return false;
    }
    var allowed = keySet([
      "v", "kind", "owner", "continuity", "local_attempt_id", "captured_at", "state", "protocol",
      "resource", "operation_key", "source_identity", "item_states", "server_key",
    ]);
    if (!exactKeys(record, allowed)) {
      return false;
    }
    if (!validResource(record.resource, "shopping_list")) {
      return false;
    }
    if (!exactKeys(record.resource, keySet(["type", "list_id"])) || record.resource.list_id !== null) {
      return false;
    }
    if (!isKey(record.operation_key)) {
      return false;
    }
    if (!validSourceIdentity(record.source_identity, true)) {
      return false;
    }
    if (!validItemStates(record.item_states)) {
      return false;
    }
    if (hasOwn(record, "server_key") && !isKey(record.server_key)) {
      return false;
    }
    return true;
  }

  function validateFullFavorite(record, marker) {
    if (!validCommon(record, marker, "mutations") || !validFullEnvelope(record, marker)) {
      return false;
    }
    var allowed = keySet([
      "v", "kind", "owner", "continuity", "local_attempt_id", "captured_at", "state", "protocol",
      "resource", "operation", "source_identity",
    ]);
    if (!exactKeys(record, allowed)) {
      return false;
    }
    if (!validResource(record.resource, "favorite") || !exactKeys(record.resource, keySet(["type", "favorite_id"]))) {
      return false;
    }
    if (!validSourceIdentity(record.source_identity, false)) {
      return false;
    }
    if (record.operation === "favorite_save") {
      return record.resource.favorite_id === null;
    }
    if (record.operation === "favorite_edit" || record.operation === "favorite_delete") {
      return isUuid(record.resource.favorite_id);
    }
    return false;
  }

  function validateFullConversation(record, marker) {
    if (!validCommon(record, marker, "mutations") || !validFullEnvelope(record, marker)) {
      return false;
    }
    var allowed = keySet([
      "v", "kind", "owner", "continuity", "local_attempt_id", "captured_at", "state", "protocol",
      "resource", "operation",
    ]);
    if (!exactKeys(record, allowed)) {
      return false;
    }
    if (!validResource(record.resource, "conversation") || !exactKeys(record.resource, keySet(["type", "conversation_id"]))) {
      return false;
    }
    if (record.operation === "conversation_create") {
      return record.resource.conversation_id === null;
    }
    if (record.operation === "conversation_rename" || record.operation === "conversation_delete") {
      return isUuid(record.resource.conversation_id);
    }
    return false;
  }

  function validateFullShoppingListMutation(record, marker) {
    if (!validCommon(record, marker, "mutations") || !validFullEnvelope(record, marker)) {
      return false;
    }
    var allowed = keySet([
      "v", "kind", "owner", "continuity", "local_attempt_id", "captured_at", "state", "protocol",
      "resource", "operation",
    ]);
    if (!exactKeys(record, allowed)) {
      return false;
    }
    if (!validResource(record.resource, "shopping_list") || !exactKeys(record.resource, keySet(["type", "list_id"]))) {
      return false;
    }
    if (!isUuid(record.resource.list_id)) {
      return false;
    }
    return record.operation === "shopping_list_status" || record.operation === "shopping_list_delete";
  }

  function validateFullShoppingItemMutation(record, marker) {
    if (!validCommon(record, marker, "mutations") || !validFullEnvelope(record, marker)) {
      return false;
    }
    var allowed = keySet([
      "v", "kind", "owner", "continuity", "local_attempt_id", "captured_at", "state", "protocol",
      "resource", "operation",
    ]);
    if (!exactKeys(record, allowed)) {
      return false;
    }
    if (
      !validResource(record.resource, "shopping_item") ||
      !exactKeys(record.resource, keySet(["type", "list_id", "item_id"]))
    ) {
      return false;
    }
    if (!isUuid(record.resource.list_id)) {
      return false;
    }
    if (record.operation === "shopping_item_add") {
      return record.resource.item_id === null;
    }
    if (record.operation === "shopping_item_edit" || record.operation === "shopping_item_delete") {
      return isUuid(record.resource.item_id);
    }
    return false;
  }

  function validateFullProfile(record, marker) {
    if (!validCommon(record, marker, "mutations") || !validFullEnvelope(record, marker)) {
      return false;
    }
    // The profile record carries no private profile payload, key or values (Owner
    // decision R3-OD-01): its closed allowlist is exactly these nine fields.
    var allowed = keySet([
      "v", "kind", "owner", "continuity", "local_attempt_id", "captured_at", "state", "protocol",
      "resource", "operation",
    ]);
    if (!exactKeys(record, allowed)) {
      return false;
    }
    if (!exactKeys(record.resource, keySet(["type"])) || record.resource.type !== "profile") {
      return false;
    }
    return record.operation === "profile_update";
  }

  function validateFullMutation(record, marker) {
    if (record.kind !== "mutation_recovery") {
      return false;
    }
    if (!validCommon(record, marker, "mutations") || !validFullEnvelope(record, marker)) {
      return false;
    }
    var resource = record.resource;
    if (!isObject(resource) || typeof resource.type !== "string") {
      return false;
    }
    if (resource.type === "profile") {
      return validateFullProfile(record, marker);
    }
    if (resource.type === "favorite") {
      return validateFullFavorite(record, marker);
    }
    if (resource.type === "conversation") {
      return validateFullConversation(record, marker);
    }
    if (resource.type === "shopping_list") {
      if (record.operation === undefined && record.resource.list_id === null) {
        return validateFullShoppingCreation(record, marker);
      }
      return validateFullShoppingListMutation(record, marker);
    }
    if (resource.type === "shopping_item") {
      return validateFullShoppingItemMutation(record, marker);
    }
    return false;
  }

  function validateUncertainty(record, marker, storeKind) {
    if (record.kind !== "uncertainty") {
      return false;
    }
    if (!validCommon(record, marker, storeKind)) {
      return false;
    }
    if (record.state !== "unresolved") {
      return false;
    }
    var allowed;
    if (storeKind === "pending") {
      allowed = keySet([
        "v", "kind", "owner", "resource", "intent", "local_attempt_id", "captured_at", "state",
      ]);
      if (!exactKeys(record, allowed)) {
        return false;
      }
      if (record.intent !== "ordinary" && record.intent !== "bound") {
        return false;
      }
      return (
        validResource(record.resource, "conversation") &&
        exactKeys(record.resource, keySet(["type", "conversation_id"])) &&
        isUuid(record.resource.conversation_id)
      );
    }
    // Mutation-store indicators: operation present, no intent, no continuity/protocol.
    allowed = keySet([
      "v", "kind", "owner", "resource", "operation", "local_attempt_id", "captured_at", "state",
    ]);
    if (!exactKeys(record, allowed)) {
      return false;
    }
    if (typeof record.operation !== "string" || OPERATIONS[record.operation] !== true) {
      return false;
    }
    var resource = record.resource;
    if (!isObject(resource)) {
      return false;
    }
    if (resource.type === "profile") {
      return record.operation === "profile_update" && exactKeys(resource, keySet(["type"]));
    }
    if (resource.type === "favorite") {
      if (!exactKeys(resource, keySet(["type", "favorite_id"]))) {
        return false;
      }
      if (record.operation === "favorite_save") {
        return resource.favorite_id === null;
      }
      return (record.operation === "favorite_edit" || record.operation === "favorite_delete") && isUuid(resource.favorite_id);
    }
    if (resource.type === "conversation") {
      if (!exactKeys(resource, keySet(["type", "conversation_id"]))) {
        return false;
      }
      if (record.operation === "conversation_create") {
        return resource.conversation_id === null;
      }
      return (
        (record.operation === "conversation_rename" || record.operation === "conversation_delete") &&
        isUuid(resource.conversation_id)
      );
    }
    if (resource.type === "shopping_list") {
      if (!exactKeys(resource, keySet(["type", "list_id"]))) {
        return false;
      }
      if (record.operation === "shopping_list_create") {
        return resource.list_id === null;
      }
      return (
        (record.operation === "shopping_list_status" || record.operation === "shopping_list_delete") &&
        isUuid(resource.list_id)
      );
    }
    if (resource.type === "shopping_item") {
      if (!exactKeys(resource, keySet(["type", "list_id", "item_id"]))) {
        return false;
      }
      if (!isUuid(resource.list_id)) {
        return false;
      }
      if (record.operation === "shopping_item_add") {
        return resource.item_id === null;
      }
      return (
        (record.operation === "shopping_item_edit" || record.operation === "shopping_item_delete") &&
        isUuid(resource.item_id)
      );
    }
    return false;
  }

  // Validate one record against the marker, the owner and the container store kind.
  // Returns { ok: true, record } or { ok: false, reason }.
  function validateRecord(record, marker, storeKind, owner) {
    if (!validCommon(record, marker, storeKind)) {
      return { ok: false, reason: "schema" };
    }
    var ok = false;
    if (record.kind === "pending_turn") {
      ok = validateFullPending(record, marker);
    } else if (record.kind === "mutation_recovery") {
      ok = validateFullMutation(record, marker);
    } else {
      ok = validateUncertainty(record, marker, storeKind);
    }
    if (!ok) {
      return { ok: false, reason: "schema" };
    }
    if (typeof owner === "string" && record.owner !== owner) {
      return { ok: false, reason: "owner" };
    }
    return { ok: true, record: record };
  }

  // --- aging (Contract 11.4) ------------------------------------------------------------

  // An expired full record converts in place to a valid uncertainty record: private
  // payload removed, slot retained, state unresolved. Reserved and unresolved age alike.
  // Returns null for anything that is not a valid full record.
  function ageRecord(record) {
    if (!isObject(record) || record.kind === "uncertainty") {
      return null;
    }
    var base = {
      v: 2,
      kind: "uncertainty",
      owner: record.owner,
      local_attempt_id: record.local_attempt_id,
      captured_at: record.captured_at,
      state: "unresolved",
    };
    if (record.kind === "pending_turn") {
      return {
        v: 2,
        kind: "uncertainty",
        owner: record.owner,
        resource: { type: "conversation", conversation_id: record.conversation },
        intent: record.intent,
        local_attempt_id: record.local_attempt_id,
        captured_at: record.captured_at,
        state: "unresolved",
      };
    }
    if (record.kind !== "mutation_recovery") {
      return null;
    }
    var resource = record.resource;
    if (!isObject(resource)) {
      return null;
    }
    if (resource.type === "shopping_list" && resource.list_id === null && record.operation === undefined) {
      return {
        v: 2,
        kind: "uncertainty",
        owner: record.owner,
        resource: { type: "shopping_list", list_id: null },
        operation: "shopping_list_create",
        local_attempt_id: record.local_attempt_id,
        captured_at: record.captured_at,
        state: "unresolved",
      };
    }
    if (typeof record.operation !== "string") {
      return null;
    }
    var agedResource;
    if (resource.type === "profile") {
      agedResource = { type: "profile" };
    } else if (resource.type === "favorite") {
      agedResource = { type: "favorite", favorite_id: resource.favorite_id };
    } else if (resource.type === "conversation") {
      agedResource = { type: "conversation", conversation_id: resource.conversation_id };
    } else if (resource.type === "shopping_list") {
      agedResource = { type: "shopping_list", list_id: resource.list_id };
    } else if (resource.type === "shopping_item") {
      agedResource = { type: "shopping_item", list_id: resource.list_id, item_id: resource.item_id };
    } else {
      return null;
    }
    base.resource = agedResource;
    base.operation = record.operation;
    return base;
  }

  function isExpired(record, now) {
    return (
      isObject(record) &&
      record.kind !== "uncertainty" &&
      isInteger(record.captured_at) &&
      record.captured_at + MAX_AGE_MS <= now
    );
  }

  // --- operation / conflict overlap (Contract 11.5.1) -----------------------------------

  // The authoritative (resource, operation, intent) predicate of a full or aged record.
  function describeRecord(record) {
    if (!isObject(record)) {
      return null;
    }
    if (record.kind === "pending_turn") {
      return { category: "pending_turn", intent: record.intent, conversation: record.conversation };
    }
    if (record.kind === "uncertainty") {
      if (record.intent === "ordinary" || record.intent === "bound") {
        return {
          category: "pending_turn",
          intent: record.intent,
          conversation: record.resource && record.resource.conversation_id,
          aged: true,
        };
      }
      if (record.operation === "shopping_list_create") {
        return { category: "shopping_create", aged: true };
      }
      return {
        category: "operation",
        operation: record.operation,
        resource: record.resource,
        aged: true,
      };
    }
    if (record.kind === "mutation_recovery") {
      var resource = record.resource;
      if (
        resource &&
        resource.type === "shopping_list" &&
        resource.list_id === null &&
        record.operation === undefined
      ) {
        return { category: "shopping_create", aged: false };
      }
      return {
        category: "operation",
        operation: record.operation,
        resource: record.resource,
        aged: false,
      };
    }
    return null;
  }

  function sameId(left, right) {
    return typeof left === "string" && typeof right === "string" && left.toLowerCase() === right.toLowerCase();
  }

  function itemOp(operation) {
    return (
      operation === "shopping_item_add" ||
      operation === "shopping_item_edit" ||
      operation === "shopping_item_delete"
    );
  }

  // Explicit conflict predicates of Contract 11.5.1. `record` is the unresolved record
  // (full or aged) and `candidate` is a new operation descriptor:
  //   { category: "shopping_create" }
  //   { category: "turn", intent: "ordinary"|"bound", conversation: UUID }
  //   { category: "operation", operation, resource }
  // The caller handles the original admitted dispatch and permitted same-key recovery of
  // the same record (those pass around this table, never through a new reservation).
  function conflicts(record, candidate) {
    var current = describeRecord(record);
    if (current === null || !isObject(candidate)) {
      return false;
    }
    if (candidate.category === "shopping_create") {
      return current.category === "shopping_create";
    }
    if (current.category === "shopping_create") {
      return candidate.category === "shopping_create";
    }
    if (current.category === "pending_turn") {
      if (current.intent === "ordinary") {
        return (
          candidate.category === "turn" &&
          candidate.intent === "ordinary" &&
          sameId(candidate.conversation, current.conversation)
        );
      }
      // A bound pending record never imposes the ordinary fresh-question prerequisite and
      // does not broaden the conflict scope: only its own marked-key recovery applies.
      return false;
    }
    if (current.category !== "operation") {
      return false;
    }
    var operation = current.operation;
    var resource = current.resource || {};
    if (operation === "profile_update") {
      return candidate.category === "operation" && candidate.operation === "profile_update";
    }
    if (operation === "favorite_save") {
      return candidate.category === "operation" && candidate.operation === "favorite_save";
    }
    if (operation === "favorite_edit" || operation === "favorite_delete") {
      return (
        candidate.category === "operation" &&
        (candidate.operation === "favorite_edit" || candidate.operation === "favorite_delete") &&
        sameId(resource.favorite_id, candidate.resource && candidate.resource.favorite_id)
      );
    }
    if (operation === "conversation_create") {
      return candidate.category === "operation" && candidate.operation === "conversation_create";
    }
    if (operation === "conversation_rename" || operation === "conversation_delete") {
      if (
        candidate.category === "operation" &&
        (candidate.operation === "conversation_rename" || candidate.operation === "conversation_delete") &&
        sameId(resource.conversation_id, candidate.resource && candidate.resource.conversation_id)
      ) {
        return true;
      }
      return (
        operation === "conversation_delete" &&
        candidate.category === "turn" &&
        sameId(resource.conversation_id, candidate.conversation)
      );
    }
    if (operation === "shopping_list_status" || operation === "shopping_list_delete") {
      if (candidate.category === "operation") {
        var cand = candidate.resource || {};
        if (
          (candidate.operation === "shopping_list_status" || candidate.operation === "shopping_list_delete") &&
          sameId(resource.list_id, cand.list_id)
        ) {
          return true;
        }
        if (itemOp(candidate.operation) && sameId(resource.list_id, cand.list_id)) {
          return true;
        }
      }
      return false;
    }
    if (operation === "shopping_item_add") {
      if (candidate.category === "operation") {
        var addCand = candidate.resource || {};
        if (candidate.operation === "shopping_item_add" && sameId(resource.list_id, addCand.list_id)) {
          return true;
        }
        if (candidate.operation === "shopping_list_delete" && sameId(resource.list_id, addCand.list_id)) {
          return true;
        }
      }
      return false;
    }
    if (operation === "shopping_item_edit" || operation === "shopping_item_delete") {
      if (candidate.category === "operation") {
        var itemCand = candidate.resource || {};
        if (
          itemOp(candidate.operation) &&
          sameId(resource.list_id, itemCand.list_id) &&
          sameId(resource.item_id, itemCand.item_id)
        ) {
          return true;
        }
        if (candidate.operation === "shopping_list_delete" && sameId(resource.list_id, itemCand.list_id)) {
          return true;
        }
      }
      return false;
    }
    return false;
  }

  // --- storage enumeration and container reading ----------------------------------------

  function storageKeys(storage) {
    if (!storage) {
      return null;
    }
    if (typeof storage.length === "number" && typeof storage.key === "function") {
      var keys = [];
      for (var i = 0; i < storage.length; i++) {
        var name = storage.key(i);
        if (typeof name === "string") {
          keys.push(name);
        }
      }
      return keys;
    }
    // The test harness storage exposes its data object; a real Web Storage always has
    // length/key. Anything else cannot be enumerated (cleanup unverifiable -> fail closed).
    if (isObject(storage.data)) {
      return Object.keys(storage.data);
    }
    return null;
  }

  function rawGet(storage, key) {
    try {
      var raw = storage ? storage.getItem(key) : null;
      return { ok: true, raw: raw === undefined ? null : raw };
    } catch (ignored) {
      return { ok: false, reason: "storage" };
    }
  }

  function rawSet(storage, key, value) {
    try {
      if (!storage) {
        return false;
      }
      storage.setItem(key, value);
      return true;
    } catch (ignored) {
      return false;
    }
  }

  function rawRemove(storage, key) {
    try {
      if (!storage) {
        return false;
      }
      storage.removeItem(key);
      return true;
    } catch (ignored) {
      return false;
    }
  }

  // Parse a v2 container without ever overwriting an unknown/malformed one.
  // Returns { state: "empty"|"valid"|"unknown", entries? } where entries are
  // { raw, record|null, withheld } in their original order.
  function parseContainer(raw, marker, storeKind, owner) {
    if (raw === null || raw === undefined) {
      return { state: "empty", entries: [] };
    }
    var parsed;
    try {
      parsed = JSON.parse(raw);
    } catch (ignored) {
      return { state: "unknown", entries: [] };
    }
    var expectedKind = storeKind === "pending" ? "pending_turn" : "mutation_recovery";
    var listName = storeKind === "pending" ? "turns" : "records";
    var containerKeys = storeKind === "pending" ? keySet(["v", "kind", "turns"]) : keySet(["v", "kind", "records"]);
    if (
      !isObject(parsed) ||
      parsed.v !== 2 ||
      parsed.kind !== expectedKind ||
      !exactKeys(parsed, containerKeys) ||
      !Array.isArray(parsed[listName])
    ) {
      return { state: "unknown", entries: [] };
    }
    var entries = [];
    for (var i = 0; i < parsed[listName].length; i++) {
      var rawEntry = parsed[listName][i];
      var check = validateRecord(rawEntry, marker, storeKind, owner);
      if (check.ok) {
        entries.push({ raw: rawEntry, record: rawEntry, removed: false });
      } else {
        // Failed owner/continuity/schema validation alone withholds the record; it is
        // preserved raw (never destructively deleted) and excluded from occupancy/use.
        entries.push({ raw: rawEntry, record: null, removed: false, withheld: true });
      }
    }
    return { state: "valid", entries: entries };
  }

  function serializeContainer(entries, storeKind) {
    var list = [];
    for (var i = 0; i < entries.length; i++) {
      var entry = entries[i];
      if (entry.removed) {
        continue;
      }
      list.push(entry.record === null ? entry.raw : entry.record);
    }
    var container = { v: 2, kind: storeKind === "pending" ? "pending_turn" : "mutation_recovery" };
    container[storeKind === "pending" ? "turns" : "records"] = list;
    return JSON.stringify(container);
  }

  // --- v1 read-only association (Contract 11.1) -----------------------------------------

  // Reads the legacy hh.pending.v1 envelope without writing, restoring or rebinding it.
  // Safe integer baseline `b` may become an advisory string; an unsafe or ambiguous `b`
  // is discarded (baseline null) while key and text are retained. Malformed records with
  // a recoverable key are quarantined read-only; unknown schema is never interpreted and
  // never overwritten. `owner` filters by the authenticated account when given.
  function readV1(storage, owner, now) {
    var read = rawGet(storage, V1_KEY);
    if (!read.ok) {
      return { state: "unavailable", records: [], expired: 0 };
    }
    if (read.raw === null) {
      return { state: "absent", records: [], expired: 0 };
    }
    var parsed;
    try {
      parsed = JSON.parse(read.raw);
    } catch (ignored) {
      return { state: "unknown", records: [], expired: 0 };
    }
    if (!isObject(parsed) || parsed.v !== 1 || !Array.isArray(parsed.turns)) {
      return { state: "unknown", records: [], expired: 0 };
    }
    var records = [];
    var expired = 0;
    for (var i = 0; i < parsed.turns.length; i++) {
      var item = parsed.turns[i];
      if (!isObject(item)) {
        continue;
      }
      var recoverable =
        typeof item.u === "string" &&
        item.u.length > 0 &&
        typeof item.c === "string" &&
        isUuid(item.c) &&
        typeof item.k === "string" &&
        isKey(item.k) &&
        typeof item.t === "string" &&
        item.t.length > 0 &&
        typeof item.at === "number" &&
        isFinite(item.at);
      if (!recoverable) {
        continue;
      }
      if (typeof owner === "string" && item.u !== owner) {
        continue;
      }
      var baseline = isSafeIntegerNumber(item.b) && item.b >= 0 ? String(item.b) : null;
      if (typeof now === "number" && now - item.at >= MAX_AGE_MS) {
        expired++;
        continue;
      }
      records.push({
        owner: item.u,
        conversationId: item.c.toLowerCase(),
        key: item.k,
        text: item.t,
        baseline: baseline,
        baselineSafe: baseline !== null,
        at: item.at,
        protocol: null,
        intent: null,
        continuity: null,
      });
    }
    return { state: "readable", records: records, expired: expired };
  }

  function isSafeIntegerNumber(value) {
    return (
      typeof value === "number" &&
      isFinite(value) &&
      Math.floor(value) === value &&
      value >= -9007199254740991 &&
      value <= 9007199254740991
    );
  }

  // --- authorized cleanup scopes (Contract 8.2(6)) --------------------------------------

  // Warm prior confirmed generation: exactly its two continuity-scoped keys.
  function cleanupPrior(storage, marker) {
    if (!isMarker(marker)) {
      return { ok: false, reason: "marker", removed: [] };
    }
    var names = [pendingKey(marker), mutationsKey(marker)];
    var removed = [];
    for (var i = 0; i < names.length; i++) {
      if (!rawRemove(storage, names[i])) {
        return { ok: false, reason: "storage", removed: removed };
      }
      removed.push(names[i]);
    }
    return { ok: true, removed: removed };
  }

  // Confirmed logout or account switch (Contract 8.2(6)(c)): the affected confirmed
  // generation's private v2 namespace plus the existing known legacy pending key.
  function cleanupLogout(storage, marker) {
    var result = { ok: true, removed: [] };
    if (isMarker(marker)) {
      var prior = cleanupPrior(storage, marker);
      if (!prior.ok) {
        return { ok: false, reason: prior.reason, removed: prior.removed };
      }
      result.removed = prior.removed;
    }
    if (!rawRemove(storage, V1_KEY)) {
      return { ok: false, reason: "storage", removed: result.removed };
    }
    result.removed.push(V1_KEY);
    return result;
  }

  // Level 2 controlled rollback cleanup (Contract 8.2(6)(d)): every known private
  // namespace (all valid v2 namespaces) and the known v1 key. Unknown/malformed and
  // unrelated keys are preserved.
  function cleanupAll(storage) {
    var keys = storageKeys(storage);
    if (keys === null) {
      return { ok: false, reason: "unverifiable", removed: [] };
    }
    var removed = [];
    for (var i = 0; i < keys.length; i++) {
      var key = keys[i];
      var namespace = parseNamespaceKey(key);
      if (namespace !== null || key === V1_KEY) {
        if (!rawRemove(storage, key)) {
          return { ok: false, reason: "storage", removed: removed };
        }
        removed.push(key);
      }
    }
    return { ok: true, removed: removed };
  }

  // Cold-F5 cold-start cleanup (Contract 8.2(6)(e)): authorized by the first accepted
  // valid /auth/me 200 with marker G, with no prior in-memory confirmed generation.
  // Removes only definitively foreign known v2 namespaces (valid marker different from
  // G) and the known hh.pending.v1 key (payload never read/restored/rebound). Matching
  // v2 records, malformed/unknown keys and unrelated keys are preserved.
  function cleanupColdStart(storage, currentMarker) {
    if (!isMarker(currentMarker)) {
      return { ok: false, reason: "marker", removed: [] };
    }
    var keys = storageKeys(storage);
    if (keys === null) {
      return { ok: false, reason: "unverifiable", removed: [] };
    }
    var removed = [];
    for (var i = 0; i < keys.length; i++) {
      var key = keys[i];
      if (key === V1_KEY) {
        if (!rawRemove(storage, key)) {
          return { ok: false, reason: "storage", removed: removed };
        }
        removed.push(key);
        continue;
      }
      var namespace = parseNamespaceKey(key);
      if (namespace !== null && namespace.marker !== currentMarker) {
        if (!rawRemove(storage, key)) {
          return { ok: false, reason: "storage", removed: removed };
        }
        removed.push(key);
      }
    }
    return { ok: true, removed: removed };
  }

  // --- the continuity-scoped same-tab store ---------------------------------------------

  // A working store over the current tab's storage for one confirmed generation marker.
  // It never reads or touches another namespace; malformed/unknown containers are
  // quarantined without overwrite; failed-validation records are withheld without
  // deletion. Expiry is processed before restoration, disclosure or dispatch.
  function createStore(options) {
    var storage = options && options.storage ? options.storage : null;
    var nowFn = (options && options.now) || function () {
      return 0;
    };
    var marker = null;
    var owner = null;
    var stores = {
      pending: { key: null, state: "empty", entries: [], error: null },
      mutations: { key: null, state: "empty", entries: [], error: null },
    };
    var loaded = false;
    var expiredCount = 0;

    function records() {
      var list = [];
      var kinds = ["pending", "mutations"];
      for (var k = 0; k < kinds.length; k++) {
        var store = stores[kinds[k]];
        for (var i = 0; i < store.entries.length; i++) {
          var entry = store.entries[i];
          if (entry.record !== null && !entry.removed) {
            list.push(entry.record);
          }
        }
      }
      return list;
    }

    function occupied() {
      return records().length;
    }

    function persist(storeKind) {
      var store = stores[storeKind];
      if (store.state === "empty" && recordsIn(storeKind).length === 0) {
        // Nothing to hold: remove the (empty) namespace key if it exists.
        try {
          if (storage && storage.getItem(store.key) !== null) {
            storage.removeItem(store.key);
          }
          return true;
        } catch (ignored) {
          return false;
        }
      }
      if (store.state === "unknown") {
        return false; // never overwrite an unknown schema
      }
      var text = serializeContainer(store.entries, storeKind);
      var hasAny = false;
      for (var i = 0; i < store.entries.length; i++) {
        if (!store.entries[i].removed) {
          hasAny = true;
          break;
        }
      }
      if (!hasAny) {
        try {
          if (storage) {
            storage.removeItem(store.key);
          }
          return true;
        } catch (ignored) {
          return false;
        }
      }
      var ok = rawSet(storage, store.key, text);
      if (ok && store.state === "empty") {
        store.state = "valid";
      }
      return ok;
    }

    function recordsIn(storeKind) {
      var out = [];
      var store = stores[storeKind];
      for (var i = 0; i < store.entries.length; i++) {
        var entry = store.entries[i];
        if (entry.record !== null && !entry.removed) {
          out.push(entry.record);
        }
      }
      return out;
    }

    // Load the namespace for `generation` and `account` after expiry processing. Returns
    // { ok, records, withheld, unknown, expired, storageError }.
    function load(generation, account, now) {
      marker = generation;
      owner = account;
      loaded = false;
      expiredCount = 0;
      stores.pending = { key: pendingKey(marker), state: "empty", entries: [], error: null };
      stores.mutations = { key: mutationsKey(marker), state: "empty", entries: [], error: null };
      var withheld = 0;
      var unknown = [];
      var storageError = false;
      var kinds = ["pending", "mutations"];
      var currentNow = typeof now === "number" ? now : nowFn();
      for (var k = 0; k < kinds.length; k++) {
        var storeKind = kinds[k];
        var store = stores[storeKind];
        var read = rawGet(storage, store.key);
        if (!read.ok) {
          store.error = "storage";
          storageError = true;
          continue;
        }
        var parsed = parseContainer(read.raw, marker, storeKind, owner);
        if (parsed.state === "unknown") {
          store.state = "unknown";
          unknown.push(storeKind);
          continue;
        }
        store.state = parsed.state;
        store.entries = parsed.entries;
        // Process expiry before any restoration, disclosure or dispatch: convert expired
        // full records in place to their minimal indicator; the slot is retained.
        var changed = false;
        for (var i = 0; i < store.entries.length; i++) {
          var entry = store.entries[i];
          if (entry.record === null || entry.removed) {
            continue;
          }
          if (isExpired(entry.record, currentNow)) {
            var aged = ageRecord(entry.record);
            if (aged !== null) {
              entry.record = aged;
              entry.raw = aged;
              expiredCount++;
              changed = true;
            }
          }
        }
        for (var w = 0; w < store.entries.length; w++) {
          if (store.entries[w].withheld === true) {
            withheld++;
          }
        }
        if (changed) {
          if (!persist(storeKind)) {
            store.error = "storage";
            storageError = true;
          }
        }
      }
      loaded = true;
      return {
        ok: !storageError,
        records: records(),
        withheld: withheld,
        unknown: unknown,
        expired: expiredCount,
        storageError: storageError,
        storageUnavailable: !storage,
      };
    }

    // Expiry processing on resume/visibility (Contract 11.3 transition 1): called before
    // restoration, disclosure, conflict admission or dispatch. Returns converted count.
    function processExpiry(now) {
      if (!loaded) {
        return 0;
      }
      var currentNow = typeof now === "number" ? now : nowFn();
      var converted = 0;
      var kinds = ["pending", "mutations"];
      for (var k = 0; k < kinds.length; k++) {
        var storeKind = kinds[k];
        var store = stores[storeKind];
        var changed = false;
        for (var i = 0; i < store.entries.length; i++) {
          var entry = store.entries[i];
          if (entry.record === null || entry.removed) {
            continue;
          }
          if (isExpired(entry.record, currentNow)) {
            var aged = ageRecord(entry.record);
            if (aged !== null) {
              entry.record = aged;
              entry.raw = aged;
              converted++;
              changed = true;
            }
          }
        }
        if (changed) {
          persist(storeKind);
        }
      }
      expiredCount += converted;
      return converted;
    }

    function find(localAttemptId) {
      var kinds = ["pending", "mutations"];
      for (var k = 0; k < kinds.length; k++) {
        var store = stores[kinds[k]];
        for (var i = 0; i < store.entries.length; i++) {
          var entry = store.entries[i];
          if (entry.record !== null && !entry.removed && entry.record.local_attempt_id === localAttemptId) {
            return entry.record;
          }
        }
      }
      return null;
    }

    function storeOfRecord(localAttemptId) {
      var kinds = ["pending", "mutations"];
      for (var k = 0; k < kinds.length; k++) {
        var store = stores[kinds[k]];
        for (var i = 0; i < store.entries.length; i++) {
          var entry = store.entries[i];
          if (entry.record !== null && !entry.removed && entry.record.local_attempt_id === localAttemptId) {
            return kinds[k];
          }
        }
      }
      return null;
    }

    // Does any unresolved record conflict with `candidate`? Optional `exceptId` names the
    // record that is the original operation being legitimately recovered/advanced.
    function conflictFor(candidate, exceptId) {
      var list = records();
      for (var i = 0; i < list.length; i++) {
        if (exceptId && list[i].local_attempt_id === exceptId) {
          continue;
        }
        if (conflicts(list[i], candidate)) {
          return list[i];
        }
      }
      return null;
    }

    // Pre-dispatch reservation: explicit capacity/conflict/duplicate checks, no silent
    // eviction and no overwrite. Record is written state:"reserved" where storage and a
    // valid continuity namespace are available.
    function reserve(record, candidate) {
      if (!loaded || !isMarker(marker) || storage === null) {
        return { ok: false, reason: "gate" };
      }
      var check = validateRecord(record, marker, record && record.kind === "pending_turn" ? "pending" : "mutations", owner);
      if (!check.ok) {
        return { ok: false, reason: "schema" };
      }
      if (find(record.local_attempt_id) !== null) {
        return { ok: false, reason: "duplicate" };
      }
      if (occupied() >= MAX_SLOTS) {
        return { ok: false, reason: "capacity" };
      }
      if (candidate && conflictFor(candidate, null) !== null) {
        return { ok: false, reason: "conflict" };
      }
      var storeKind = record.kind === "pending_turn" ? "pending" : "mutations";
      var store = stores[storeKind];
      if (store.state === "unknown") {
        return { ok: false, reason: "storage" };
      }
      store.entries.push({ raw: record, record: record, removed: false });
      if (!persist(storeKind)) {
        // Roll the in-memory reservation back: storage is unavailable/failed.
        store.entries.pop();
        return { ok: false, reason: "storage" };
      }
      return { ok: true, record: record };
    }

    // Mark an existing record as dispatched/updated. Only the allowed transitions:
    // state reserved -> unresolved; state may stay unresolved on explicit recovery;
    // server_key may be added once after the header was actually sent (never invented).
    function update(localAttemptId, changes) {
      var record = find(localAttemptId);
      if (record === null) {
        return { ok: false, reason: "absent" };
      }
      if (record.kind === "uncertainty") {
        // An aged indicator is a minimal private-payload-free marker: it cannot be
        // updated as a full record or given a server key.
        return { ok: false, reason: "aged" };
      }
      var storeKind = storeOfRecord(localAttemptId);
      var updated = {};
      var keys = Object.keys(record);
      for (var i = 0; i < keys.length; i++) {
        updated[keys[i]] = record[keys[i]];
      }
      if (changes.state !== undefined) {
        updated.state = changes.state;
      }
      if (changes.server_key !== undefined) {
        if (hasOwn(updated, "server_key") || !isKey(changes.server_key)) {
          return { ok: false, reason: "server_key" };
        }
        if (updated.kind === "pending_turn" || (updated.kind === "mutation_recovery" && updated.operation_key !== undefined)) {
          updated.server_key = changes.server_key;
        } else {
          return { ok: false, reason: "server_key" };
        }
      }
      var check = validateRecord(updated, marker, storeKind, owner);
      if (!check.ok) {
        return { ok: false, reason: "schema" };
      }
      // Update the in-memory entry object in place (same slot).
      var store = stores[storeKind];
      for (var e = 0; e < store.entries.length; e++) {
        var entry = store.entries[e];
        if (entry.record !== null && !entry.removed && entry.record.local_attempt_id === localAttemptId) {
          var before = entry.record;
          entry.record = updated;
          entry.raw = updated;
          if (!persist(storeKind)) {
            entry.record = before;
            entry.raw = before;
            throw new Error("storage unavailable");
          }
          return { ok: true, record: updated };
        }
      }
      return { ok: false, reason: "absent" };
    }

    // Explicit resolution or confirmed reconciliation removes the record (its marker).
    function resolve(localAttemptId) {
      var storeKind = storeOfRecord(localAttemptId);
      if (storeKind === null) {
        return { ok: false, reason: "absent" };
      }
      var store = stores[storeKind];
      for (var i = 0; i < store.entries.length; i++) {
        var entry = store.entries[i];
        if (entry.record !== null && !entry.removed && entry.record.local_attempt_id === localAttemptId) {
          entry.removed = true;
          if (!persist(storeKind)) {
            entry.removed = false;
            throw new Error("storage unavailable");
          }
          return { ok: true };
        }
      }
      return { ok: false, reason: "absent" };
    }

    // Apply aging explicitly (tests and direct lifecycle use).
    function age(localAttemptId, now) {
      var storeKind = storeOfRecord(localAttemptId);
      if (storeKind === null) {
        return { ok: false, reason: "absent" };
      }
      var record = find(localAttemptId);
      if (record.kind === "uncertainty") {
        return { ok: true, alreadyAged: true, record: record };
      }
      if (!isExpired(record, typeof now === "number" ? now : nowFn())) {
        return { ok: false, reason: "not_expired" };
      }
      var aged = ageRecord(record);
      if (aged === null) {
        return { ok: false, reason: "schema" };
      }
      var store = stores[storeKind];
      for (var i = 0; i < store.entries.length; i++) {
        var entry = store.entries[i];
        if (entry.record !== null && !entry.removed && entry.record.local_attempt_id === localAttemptId) {
          entry.record = aged;
          entry.raw = aged;
          persist(storeKind);
          return { ok: true, record: aged };
        }
      }
      return { ok: false, reason: "absent" };
    }

    // Full store state for diagnostics/tests; never includes private fields of aged
    // indicators beyond what the stored record has.
    function snapshot() {
      return {
        marker: marker,
        owner: owner,
        loaded: loaded,
        occupied: occupied(),
        max: MAX_SLOTS,
        unknown: [stores.pending.state === "unknown" ? "pending" : null, stores.mutations.state === "unknown" ? "mutations" : null].filter(function (v) {
          return v !== null;
        }),
        records: records().map(function (record) {
          return JSON.parse(JSON.stringify(record));
        }),
        expired: expiredCount,
      };
    }

    function unload() {
      marker = null;
      owner = null;
      loaded = false;
      stores.pending = { key: null, state: "empty", entries: [], error: null };
      stores.mutations = { key: null, state: "empty", entries: [], error: null };
    }

    return {
      load: load,
      processExpiry: processExpiry,
      records: records,
      occupied: occupied,
      find: find,
      conflictFor: conflictFor,
      reserve: reserve,
      update: update,
      resolve: resolve,
      age: age,
      snapshot: snapshot,
      unload: unload,
    };
  }

  return {
    ASSET_GENERATION: ASSET_GENERATION,
    V1_KEY: V1_KEY,
    V2_PREFIX: V2_PREFIX,
    MAX_SLOTS: MAX_SLOTS,
    MAX_AGE_MS: MAX_AGE_MS,
    PROTOCOL: PROTOCOL,
    pendingKey: pendingKey,
    mutationsKey: mutationsKey,
    parseNamespaceKey: parseNamespaceKey,
    validateRecord: validateRecord,
    ageRecord: ageRecord,
    isExpired: isExpired,
    describeRecord: describeRecord,
    conflicts: conflicts,
    storageKeys: storageKeys,
    parseContainer: parseContainer,
    readV1: readV1,
    cleanupPrior: cleanupPrior,
    cleanupLogout: cleanupLogout,
    cleanupAll: cleanupAll,
    cleanupColdStart: cleanupColdStart,
    createStore: createStore,
  };
});
