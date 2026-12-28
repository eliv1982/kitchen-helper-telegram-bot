"use strict";
/*
 * GF-02 / GF-03: the Kitchen -> Garden navigation guard (house_helper/web/static/
 * garden-nav.js), run in Node against a minimal document/window stub. No storage is
 * provided: any read of sessionStorage/localStorage throws, proving the guard leaves
 * the accepted recovery/continuity storage untouched.
 */

const fs = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");

const source = fs.readFileSync(process.argv[2], "utf8");

function element(id) {
  return {
    id,
    listeners: {},
    addEventListener(type, listener) {
      (this.listeners[type] = this.listeners[type] || []).push(listener);
    },
  };
}

function run({ hasLink = true, hasInput = true, value = "", confirmAnswer = true, clickInit = {} } = {}) {
  const link = element("garden-link");
  const input = { id: "composer-input", value };
  const confirmations = [];
  const document = {
    getElementById(id) {
      if (id === "garden-link" && hasLink) return link;
      if (id === "composer-input" && hasInput) return input;
      return null;
    },
  };
  const windowObject = {
    confirm(message) {
      confirmations.push(message);
      return confirmAnswer;
    },
  };
  for (const name of ("sessionStorage", "localStorage", "indexedDB", "fetch")) {
    Object.defineProperty(windowObject, name, {
      get() {
        throw new Error(name + " must not be touched");
      },
    });
  }
  Object.defineProperty(windowObject, "location", {
    get() {
      throw new Error("location must not be assigned");
    },
  });
  vm.runInNewContext(source, { document, window: windowObject });
  const event = {
    defaultPrevented: false,
    preventDefault() {
      this.defaultPrevented = true;
    },
    button: 0,
    metaKey: false,
    ctrlKey: false,
    shiftKey: false,
    altKey: false,
    ...clickInit,
  };
  for (const listener of link.listeners.click || []) listener.call(link, event);
  return { event, confirmations };
}

const scenarios = {
  empty_composer_goes_straight_through() {
    const result = run({ value: "" });
    assert.equal(result.confirmations.length, 0);
    assert.equal(result.event.defaultPrevented, false);
  },
  whitespace_only_draft_goes_straight_through() {
    const result = run({ value: "   \n\t " });
    assert.equal(result.confirmations.length, 0);
    assert.equal(result.event.defaultPrevented, false);
  },
  unsent_draft_confirming_goes_to_garden() {
    const result = run({ value: "Что приготовить на ужин?", confirmAnswer: true });
    assert.equal(result.confirmations.length, 1);
    assert.ok(result.confirmations[0].includes("«Сад и огород»"));
    assert.ok(result.confirmations[0].includes("не отправлено"));
    assert.equal(result.event.defaultPrevented, false);
  },
  unsent_draft_declining_stays_on_kitchen_with_draft() {
    const result = run({ value: "Что приготовить на ужин?", confirmAnswer: false });
    assert.equal(result.confirmations.length, 1);
    assert.equal(result.event.defaultPrevented, true);
  },
  drafts_with_modified_clicks_are_not_intercepted() {
    for (const clickInit of [{ ctrlKey: true }, { metaKey: true }, { shiftKey: true }, { altKey: true }, { button: 1 }]) {
      const result = run({ value: "черновик", clickInit });
      assert.equal(result.confirmations.length, 0, JSON.stringify(clickInit));
      assert.equal(result.event.defaultPrevented, false, JSON.stringify(clickInit));
    }
  },
  missing_link_or_composer_is_safe() {
    run({ hasLink: false, value: "черновик" });
    run({ hasInput: false, value: "черновик" });
  },
  recovery_storage_is_never_read_or_written() {
    const result = run({ value: "черновик", confirmAnswer: false });
    assert.equal(result.event.defaultPrevented, true);
  },
};

const results = {};
for (const [name, scenario] of Object.entries(scenarios)) {
  try {
    scenario();
    results[name] = { ok: true };
  } catch (error) {
    results[name] = { ok: false, error: String((error && error.stack) || error) };
  }
}
console.log(JSON.stringify({ results }));
