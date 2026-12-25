/*
 * House Helper — PP-01-A2-3 WP-3 Adaptive Workspace UI: the Reader presentation logic.
 *
 * Pure data in, pure data out, with no DOM and no globals of its own: the page loads this
 * file before chat-logic.js when the Recipe Reader switch is on, and Node requires it from
 * the scenarios. It owns the parts of the Adaptive Workspace that are the Reader's own:
 *
 *  - bounded session-local navigation (20 entries, forward truncation, consecutive-only
 *    duplicate suppression, a deliberate nonconsecutive return is a valid new entry);
 *  - the versioned restoration pointer (no content, annotations, navigation, source glass
 *    or consent in it; continuity-scoped; validated against owner, asset generation and age);
 *  - the future-intent selection of the contextual composer (exact tuple, immutable at
 *    dispatch, `recipe-` key policy, representability boundary R above S);
 *  - the consent tuple rule (pre-reset is `recipe.message_id <= reset_boundary`, equality
 *    included; a supplied consent is always validated against the exact tuple and boundary);
 *  - the ephemeral source-glass validation (whole millilitres 50-1000, no default);
 *  - the freshness fence snapshot (account epoch, Reader lifetime, exact tuple, request
 *    sequence, profile revision, effective targets, source-glass echo).
 */

(function (root, factory) {
  "use strict";
  var api = factory();
  if (typeof module === "object" && module !== null && module.exports) {
    module.exports = api;
  } else {
    root.HouseHelperReader = api;
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // The paired asset generation constant (PP-01-A2-3 WP-2 OD-05): the same deterministic
  // digest ui.py writes into the shell and every script carries.
  var ASSET_GENERATION = "c3535305207a9d913ce57d8526efec2e";

  var MAX_NAV_ENTRIES = 20; // Owner-accepted provisional bound (OD-06)
  var GLASS_MIN = 50;
  var GLASS_MAX = 1000;
  var POINTER_VERSION = 1;
  var POINTER_PREFIX = "hh.reader.v1.";
  var POINTER_MAX_AGE_MS = 6 * 60 * 60 * 1000;
  var MAX_RECIPE_POSITIONS = 5;
  // Bound-chat message ids travel in the exact `S` domain (16 digits, up to 2^53 - 1):
  // a recipe above it stays readable but cannot be selected for a bound question.
  var S_MAX = "9007199254740991";
  var B_MAX = "9007199254740991";
  var R_MAX = "999999999999999999";

  var TEXT = {
    paneTitle: "Рецепт",
    openAction: "Читать рецепт",
    openActionNamed: "Читать рецепт «{title}»",
    close: "Закрыть рецепт",
    back: "Назад",
    forward: "Вперед",
    conversationToggleShow: "Показать диалог",
    conversationToggleHide: "Скрыть диалог",
    navLabel: "История рецептов",
    navPosition: "Рецепт {index} из {total}",
    loading: "Загружаем рецепт…",
    failed: "Не удалось открыть рецепт.",
    unexpected: "Не удалось открыть рецепт. Попробуйте еще раз чуть позже.",
    gone: "Рецепт сейчас недоступен: возможно, он удален или срок его хранения истек.",
    compositionFailed:
      "Не удалось выполнить пересчет в ваших мерах. Исходные количества рецепта показаны как есть.",
    readerDisabled:
      "Режим рецепта сейчас недоступен. Рецепт можно читать без пересчета в ваших мерах.",
    annotationsStale:
      "Подсказки в ваших мерах устарели и скрыты. Обновите рецепт, чтобы пересчитать их заново.",
    annotationsInvalid:
      "Подсказки в ваших мерах не удалось проверить, поэтому они скрыты. Исходные количества рецепта показаны как есть.",
    annotationsFenced:
      "Профиль сохраняется: подсказки в ваших мерах скрыты до подтверждения актуальных данных.",
    annotationsPending: "Обновляем пересчет в ваших мерах…",
    annotationsRetry: "Обновить рецепт",
    sourceGlassQuestion: "Какой стакан имеется в виду в рецепте?",
    sourceGlassExplanation:
      "В рецепте не указан объем стакана, поэтому мы не можем точно пересчитать эти количества.",
    sourceGlass200: "200 мл",
    sourceGlass250: "250 мл",
    sourceGlassOther: "Другой объем",
    sourceGlassUnknown: "Не знаю — оставить исходное количество без пересчета",
    sourceGlassOtherLabel: "Объем, мл",
    sourceGlassApply: "Применить",
    sourceGlassInvalid: "Укажите целое число от 50 до 1000 мл.",
    sourceGlassNote: "Выбор действует, пока открыт рецепт, и не сохраняется в профиле.",
    sourceGlassDraftHint: "Черновик: объем применится после нажатия «Применить».",
    sourceGlassConfirmed: "Выбрано: {value} мл",
    sourceGlassPending: "Применяем {value} мл…",
    sourceGlassFailed: "Не удалось применить объем. Попробуйте еще раз.",
    measuresRetryFailed: "Не удалось обновить пересчет в ваших мерах. Попробуйте еще раз.",
    composerEngaged: "Вопрос по рецепту «{title}»",
    composerDisengage: "Задать обычный вопрос",
    composerReengage: "Спросить по рецепту",
    composerUnrepresentable:
      "К этому рецепту нельзя привязать вопрос: ссылка на него слишком велика для отправки. Рецепт можно читать.",
    composerDisabled: "Вопросы по рецепту сейчас недоступны.",
    consentTitle: "Нужно подтверждение",
    consentRequired:
      "Этот рецепт был до сброса контекста. Подтвердите, что хотите использовать его именно в этом вопросе.",
    consentStale:
      "Контекст диалога изменился. Подтвердите использование этого рецепта в этом вопросе заново.",
    consentSent:
      "Подтвердите использование выбранного рецепта в этом вопросе.",
    consentRecipe: "Рецепт «{title}»",
    consentQuestion: "Вопрос: «{text}»",
    consentConfirm: "Подтвердить и спросить",
    consentCancel: "Отмена",
    consentPendingHint: "Подтвердите использование рецепта или отмените вопрос.",
    removeStale:
      "Сохраненный рецепт изменился. Проверьте текущую копию в «Избранном» и подтвердите удаление там.",
    removeUnverified:
      "Не удалось проверить текущую сохраненную копию рецепта, поэтому удаление отложено. Откройте рецепт заново.",
    favoriteSaveAction: "Сохранить «{title}»",
    favoriteSavedLabel: "В избранном",
    favoriteOpen: "Открыть",
    favoriteRemove: "Убрать из избранного",
    favoriteRemoveAsk: "Убрать этот рецепт из избранного?",
    favoriteRemoveConfirm: "Убрать",
    favoriteRemoveKeep: "Оставить",
    shoppingAction: "Что купить?",
  };

  function isObject(value) {
    return typeof value === "object" && value !== null && !Array.isArray(value);
  }

  function hasOwn(object, key) {
    return Object.prototype.hasOwnProperty.call(object, key);
  }

  function isInteger(value) {
    return typeof value === "number" && isFinite(value) && Math.floor(value) === value;
  }

  function isUuidText(value) {
    return typeof value === "string" && /^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/.test(value);
  }

  function canonicalDecimal(value) {
    if (typeof value === "string") {
      return /^(?:0|[1-9][0-9]*)$/.test(value) ? value : null;
    }
    if (isInteger(value) && value >= 0) {
      return String(value);
    }
    return null;
  }

  function compareDecimal(left, right, identity) {
    var a = canonicalDecimal(left);
    var b = canonicalDecimal(right);
    if (a === null || b === null) {
      return null;
    }
    if (identity && typeof identity.compare === "function") {
      return identity.compare(a, b);
    }
    if (a.length !== b.length) {
      return a.length < b.length ? -1 : 1;
    }
    return a === b ? 0 : a < b ? -1 : 1;
  }

  function withinDomain(value, maxText, identity, domain) {
    var text = canonicalDecimal(value);
    if (text === null) {
      return false;
    }
    if (identity && typeof identity.isCanonical === "function") {
      return identity.isCanonical(text, domain);
    }
    return compareDecimal(text, maxText) <= 0;
  }

  // --- exact tuples -----------------------------------------------------------------------

  function tupleOf(conversationId, messageId, position, title) {
    return {
      conversationId: typeof conversationId === "string" ? conversationId.toLowerCase() : "",
      messageId: messageId,
      position: position,
      title: typeof title === "string" ? title : "",
    };
  }

  function validTuple(tuple, identity) {
    if (!isObject(tuple)) {
      return false;
    }
    if (!isUuidText(tuple.conversationId)) {
      return false;
    }
    if (!isInteger(tuple.position) || tuple.position < 0 || tuple.position >= MAX_RECIPE_POSITIONS) {
      return false;
    }
    if (typeof tuple.messageId === "string") {
      if (identity && typeof identity.isCanonical === "function") {
        return identity.isCanonical(tuple.messageId, "M") || identity.isCanonical(tuple.messageId, "R");
      }
      return /^[1-9][0-9]{0,18}$/.test(tuple.messageId) && tuple.messageId.length <= 19;
    }
    return isInteger(tuple.messageId) && tuple.messageId >= 1;
  }

  function sameTuple(left, right) {
    return (
      isObject(left) &&
      isObject(right) &&
      left.conversationId === right.conversationId &&
      left.messageId === right.messageId &&
      left.position === right.position
    );
  }

  function tupleKey(tuple) {
    return tuple.conversationId + "|" + String(tuple.messageId) + "|" + String(tuple.position);
  }

  function copyTuple(tuple) {
    return tupleOf(tuple.conversationId, tuple.messageId, tuple.position, tuple.title);
  }

  // A recipe is bindable only while its message id fits the bound reference's exact S
  // domain. Above it the recipe remains readable; the boundary is explicit (Contract 9.1).
  function bindable(tuple, identity) {
    if (!validTuple(tuple, identity)) {
      return { ok: false, reason: "invalid" };
    }
    if (!withinDomain(tuple.messageId, S_MAX, identity, "S")) {
      return { ok: false, reason: "unrepresentable" };
    }
    return { ok: true, reason: null };
  }

  // --- navigation (bounded, session-local, forward-truncating) ----------------------------

  function createState() {
    return {
      open: false,
      active: null,
      status: "idle", // idle | loading | ready | error | gone
      error: null,
      canonical: null,
      measures: null,
      measuresStatus: null, // available | composition_failed | reader_disabled
      annotationsStatus: "none", // none | pending | available | composition_failed | reader_disabled | stale | invalid | fenced
      annotationsPending: false,
      annotationsError: null,
      annotationsFenced: false,
      deactivated: false,
      nav: [],
      navIndex: -1,
      intent: null,
      engaged: false,
      boundary: null, // null | "unrepresentable"
      sourceGlass: null,
      sourceGlassUnknown: false,
      sourceGlassPending: null,
      sourceGlassError: null,
      sourceGlassOtherOpen: false,
      sourceGlassDraft: "",
      consent: null,
      readerLifetime: 0,
      requestSeq: 0,
      chatVisible: false,
      glassByTuple: {},
      restoreAttempted: false,
    };
  }

  function resetState(state) {
    var fresh = createState();
    Object.keys(fresh).forEach(function (key) {
      state[key] = fresh[key];
    });
    return state;
  }

  // Add one visited recipe. Only a consecutive duplicate (the entry the person is already
  // on) is suppressed; a deliberate return to an earlier recipe after an intervening entry
  // is a new valid entry. Forward entries are truncated. The list is bounded at 20.
  function pushNavigation(state, tuple) {
    if (state.navIndex >= 0 && state.navIndex < state.nav.length && sameTuple(state.nav[state.navIndex], tuple)) {
      return { added: false, index: state.navIndex };
    }
    var kept = state.navIndex >= 0 ? state.nav.slice(0, state.navIndex + 1) : [];
    kept.push(copyTuple(tuple));
    if (kept.length > MAX_NAV_ENTRIES) {
      kept = kept.slice(kept.length - MAX_NAV_ENTRIES);
    }
    state.nav = kept;
    state.navIndex = kept.length - 1;
    return { added: true, index: state.navIndex };
  }

  // Revalidation updates the title of an entry without changing its place in the history.
  function renameNavigation(state, tuple, title) {
    if (typeof title !== "string" || title === "") {
      return;
    }
    for (var i = 0; i < state.nav.length; i++) {
      if (sameTuple(state.nav[i], tuple)) {
        state.nav[i] = tupleOf(state.nav[i].conversationId, state.nav[i].messageId, state.nav[i].position, title);
        return;
      }
    }
  }

  function goBack(state) {
    if (state.navIndex <= 0) {
      return null;
    }
    state.navIndex--;
    return copyTuple(state.nav[state.navIndex]);
  }

  function goForward(state) {
    if (state.navIndex >= state.nav.length - 1) {
      return null;
    }
    state.navIndex++;
    return copyTuple(state.nav[state.navIndex]);
  }

  function navView(state) {
    return {
      index: state.navIndex,
      count: state.nav.length,
      max: MAX_NAV_ENTRIES,
      canBack: state.navIndex > 0,
      canForward: state.navIndex >= 0 && state.navIndex < state.nav.length - 1,
      entries: state.nav.map(function (entry, index) {
        return {
          index: index,
          title: entry.title || TEXT.paneTitle,
          current: index === state.navIndex,
        };
      }),
    };
  }

  // --- future intent and representability ------------------------------------------------

  function selectIntent(state, tuple, identity) {
    var check = bindable(tuple, identity);
    if (!check.ok) {
      state.intent = null;
      state.engaged = false;
      state.boundary = check.reason === "unrepresentable" ? "unrepresentable" : null;
      return check;
    }
    state.intent = copyTuple(tuple);
    state.engaged = true;
    state.boundary = null;
    return { ok: true, reason: null };
  }

  function disengageIntent(state) {
    if (state.intent !== null) {
      state.engaged = false;
    }
    return state.intent !== null;
  }

  function reengageIntent(state, identity) {
    if (state.intent === null || state.deactivated) {
      return { ok: false, reason: state.deactivated ? "disabled" : "none" };
    }
    var check = bindable(state.intent, identity);
    if (!check.ok) {
      state.engaged = false;
      state.boundary = "unrepresentable";
      return check;
    }
    state.engaged = true;
    state.boundary = null;
    return { ok: true, reason: null };
  }

  function clearIntent(state) {
    state.intent = null;
    state.engaged = false;
    state.boundary = null;
  }

  // The body fields of a bound message. The tuple is captured at dispatch and never read
  // from live navigation state afterwards. `recipe-` keys are made by the caller.
  function boundRecipeBody(tuple, consent, exact, identity) {
    var messageId = tuple.messageId;
    if (exact) {
      messageId = String(messageId);
    } else if (typeof messageId === "string") {
      messageId = Number(messageId);
    }
    var recipe = { message_id: messageId, position: tuple.position };
    if (!consent) {
      return { recipe: recipe };
    }
    var boundary = consent.resetBoundary;
    if (exact) {
      boundary = String(boundary);
    } else if (typeof boundary === "string") {
      boundary = Number(boundary);
    }
    return {
      recipe: recipe,
      consent: {
        message_id: messageId,
        position: tuple.position,
        reset_boundary: boundary,
      },
    };
  }

  // --- consent tuple rule (Architecture 7.7; Scope WP3-AC-21) -----------------------------

  function isPreReset(messageId, resetBoundary, identity) {
    var order = compareDecimal(messageId, resetBoundary, identity);
    if (order === null) {
      return null;
    }
    return order <= 0; // equality is pre-reset
  }

  // A supplied consent is always validated against the exact recipe tuple and boundary,
  // whether the recipe is before or after the reset boundary. No silent substitution.
  function consentMatches(consent, tuple, boundary, identity) {
    if (!isObject(consent) || !isObject(tuple)) {
      return false;
    }
    if (Object.keys(consent).sort().join(",") !== "message_id,position,reset_boundary") {
      return false;
    }
    var messageId = canonicalDecimal(consent.message_id);
    var tupleId = canonicalDecimal(tuple.messageId);
    if (messageId === null || tupleId === null || messageId !== tupleId) {
      return false;
    }
    if (!isInteger(tuple.position) || consent.position !== tuple.position) {
      return false;
    }
    if (!withinDomain(consent.reset_boundary, B_MAX, identity, "B")) {
      return false;
    }
    if (boundary !== undefined && boundary !== null) {
      var given = canonicalDecimal(consent.reset_boundary);
      var expected = canonicalDecimal(boundary);
      if (given === null || expected === null || given !== expected) {
        return false;
      }
    }
    return true;
  }

  // --- source glass (ephemeral, no default, no mutation) ----------------------------------

  function normalizeGlass(raw) {
    if (raw === null || raw === undefined) {
      return { ok: true, value: null };
    }
    var text = typeof raw === "string" ? raw.replace(/^[ \t\r\n\f\v]+|[ \t\r\n\f\v]+$/g, "") : String(raw);
    if (!/^[0-9]+$/.test(text)) {
      return { ok: false, reason: "invalid" };
    }
    var number = Number(text);
    if (!isInteger(number) || number < GLASS_MIN || number > GLASS_MAX) {
      return { ok: false, reason: "invalid" };
    }
    return { ok: true, value: number };
  }

  // --- restoration pointer (versioned, continuity-scoped, no private content) --------------

  function pointerKey(marker) {
    return POINTER_PREFIX + marker;
  }

  function pointerFrom(tuple, owner, assetGeneration, capturedAt) {
    return {
      v: POINTER_VERSION,
      owner: owner,
      conversation: tuple.conversationId,
      message_id: tuple.messageId,
      position: tuple.position,
      asset_generation: assetGeneration,
      captured_at: capturedAt,
    };
  }

  function encodePointer(pointer) {
    return JSON.stringify(pointer);
  }

  var POINTER_KEYS = ["v", "owner", "conversation", "message_id", "position", "asset_generation", "captured_at"];

  function validatePointer(pointer, context) {
    if (!isObject(pointer)) {
      return { ok: false, reason: "shape" };
    }
    var keys = Object.keys(pointer);
    if (keys.length !== POINTER_KEYS.length) {
      return { ok: false, reason: "shape" };
    }
    for (var i = 0; i < POINTER_KEYS.length; i++) {
      if (!hasOwn(pointer, POINTER_KEYS[i])) {
        return { ok: false, reason: "shape" };
      }
    }
    if (pointer.v !== POINTER_VERSION) {
      return { ok: false, reason: "version" };
    }
    if (typeof pointer.owner !== "string" || pointer.owner === "" || pointer.owner !== context.owner) {
      return { ok: false, reason: "owner" };
    }
    if (typeof pointer.asset_generation !== "string" || pointer.asset_generation !== context.assetGeneration) {
      return { ok: false, reason: "asset" };
    }
    if (!isUuidText(pointer.conversation)) {
      return { ok: false, reason: "shape" };
    }
    var identity = context.identity;
    var tuple = tupleOf(pointer.conversation, pointer.message_id, pointer.position, "");
    if (typeof pointer.message_id !== "string" || !identity || !identity.isCanonical(pointer.message_id, "M")) {
      return { ok: false, reason: "shape" };
    }
    if (!isInteger(pointer.position) || pointer.position < 0 || pointer.position >= MAX_RECIPE_POSITIONS) {
      return { ok: false, reason: "shape" };
    }
    if (!isInteger(pointer.captured_at) || pointer.captured_at < 0) {
      return { ok: false, reason: "shape" };
    }
    var maxAge = typeof context.maxAgeMs === "number" ? context.maxAgeMs : POINTER_MAX_AGE_MS;
    if (pointer.captured_at > context.now + 60 * 1000 || context.now - pointer.captured_at > maxAge) {
      return { ok: false, reason: "expired" };
    }
    if (!validTuple(tuple, identity)) {
      return { ok: false, reason: "shape" };
    }
    return { ok: true, tuple: copyTuple(tuple) };
  }

  // Reads the pointer for this continuity marker only: the key itself is continuity-scoped,
  // and the payload carries no content, annotations, navigation, source glass or consent.
  function readPointer(storage, marker, context) {
    if (!storage || typeof storage.getItem !== "function" || typeof marker !== "string" || marker === "") {
      return { state: "absent", tuple: null };
    }
    var raw;
    try {
      raw = storage.getItem(pointerKey(marker));
    } catch (ignored) {
      return { state: "unavailable", tuple: null };
    }
    if (raw === null || raw === undefined) {
      return { state: "absent", tuple: null };
    }
    var parsed;
    try {
      parsed = JSON.parse(raw);
    } catch (ignored) {
      return { state: "invalid", tuple: null };
    }
    var checked = validatePointer(parsed, context);
    if (!checked.ok) {
      return { state: "invalid", tuple: null, reason: checked.reason };
    }
    return { state: "ok", tuple: checked.tuple };
  }

  function writePointer(storage, marker, pointer) {
    if (!storage || typeof storage.setItem !== "function" || typeof marker !== "string" || marker === "") {
      return false;
    }
    try {
      storage.setItem(pointerKey(marker), encodePointer(pointer));
      return true;
    } catch (ignored) {
      return false;
    }
  }

  function clearPointer(storage, marker) {
    if (!storage || typeof storage.removeItem !== "function" || typeof marker !== "string" || marker === "") {
      return false;
    }
    try {
      storage.removeItem(pointerKey(marker));
      return true;
    } catch (ignored) {
      return false;
    }
  }

  // --- freshness fence (Contract 8.4; Architecture 7.9; Scope WP3-AC-22) -------------------

  function sameTargets(left, right) {
    if (left === null || right === null) {
      return left === right;
    }
    return (
      left.glass_ml === right.glass_ml &&
      left.teaspoon_ml === right.teaspoon_ml &&
      left.tablespoon_ml === right.tablespoon_ml
    );
  }

  function captureFence(state, snapshot) {
    return {
      seq: snapshot.seq,
      epoch: snapshot.epoch,
      generation: snapshot.generation,
      profileRevision: snapshot.profileRevision,
      lifetime: state.readerLifetime,
      tuple: state.active ? copyTuple(state.active) : null,
      glass: snapshot.glass,
      targets: snapshot.targets,
      gateOpen: snapshot.gateOpen,
    };
  }

  // Canonical content may be applied whenever it still belongs to the active tuple and is
  // not a stale request sequence; annotations additionally require the whole freshness fence.
  function canonicalFenceValid(state, fence, current) {
    if (!fence || !state.active) {
      return false;
    }
    if (current.epoch !== fence.epoch || current.generation !== fence.generation) {
      return false;
    }
    if (!sameTuple(state.active, fence.tuple)) {
      return false;
    }
    return fence.seq === current.seq;
  }

  function annotationFenceValid(state, fence, current) {
    if (!canonicalFenceValid(state, fence, current)) {
      return false;
    }
    if (state.annotationsFenced) {
      // An ambiguous profile save fences every dependent annotation until an authoritative
      // profile read reconciles it (Architecture 7.9).
      return false;
    }
    if (fence.lifetime !== state.readerLifetime) {
      return false;
    }
    if (fence.profileRevision !== current.profileRevision) {
      return false;
    }
    if (fence.targets === null || current.targets === null) {
      return false;
    }
    if (!sameTargets(fence.targets, current.targets)) {
      return false;
    }
    if (current.exact && !current.gateOpen) {
      return false;
    }
    return fence.glass === current.glass;
  }

  function glassByTupleStore() {
    return {};
  }

  return {
    ASSET_GENERATION: ASSET_GENERATION,
    TEXT: TEXT,
    MAX_NAV_ENTRIES: MAX_NAV_ENTRIES,
    GLASS_MIN: GLASS_MIN,
    GLASS_MAX: GLASS_MAX,
    POINTER_VERSION: POINTER_VERSION,
    POINTER_MAX_AGE_MS: POINTER_MAX_AGE_MS,
    R_MAX: R_MAX,
    S_MAX: S_MAX,
    B_MAX: B_MAX,
    tupleOf: tupleOf,
    validTuple: validTuple,
    sameTuple: sameTuple,
    tupleKey: tupleKey,
    copyTuple: copyTuple,
    bindable: bindable,
    createState: createState,
    resetState: resetState,
    pushNavigation: pushNavigation,
    renameNavigation: renameNavigation,
    goBack: goBack,
    goForward: goForward,
    navView: navView,
    selectIntent: selectIntent,
    disengageIntent: disengageIntent,
    reengageIntent: reengageIntent,
    clearIntent: clearIntent,
    boundRecipeBody: boundRecipeBody,
    isPreReset: isPreReset,
    consentMatches: consentMatches,
    normalizeGlass: normalizeGlass,
    pointerKey: pointerKey,
    pointerFrom: pointerFrom,
    encodePointer: encodePointer,
    validatePointer: validatePointer,
    readPointer: readPointer,
    writePointer: writePointer,
    clearPointer: clearPointer,
    sameTargets: sameTargets,
    captureFence: captureFence,
    canonicalFenceValid: canonicalFenceValid,
    annotationFenceValid: annotationFenceValid,
    glassByTupleStore: glassByTupleStore,
  };
});
