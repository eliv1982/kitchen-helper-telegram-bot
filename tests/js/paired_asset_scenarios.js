"use strict";
/*
 * PP-01-A2-3 WP-2 Client Identity Foundation: paired asset generation scenarios.
 *
 * The shell, identity.js, storage.js, chat-logic.js and app.js carry one generation
 * constant (OD-05). A mismatched bootstrap fails before exact mutation; a backend change
 * after the capability read is rejected without falling back to string-v1 or legacy.
 */
const assert = require("node:assert/strict");
const H = require("./harness.js");
Object.assign(H, require("./identity_scenarios.js").__helpers);
const Identity = require("../../house_helper/web/static/identity.js");
const Storage = require("../../house_helper/web/static/storage.js");

const FORMAT = "X-HH-Identity-Format";
const TOKEN = H.CONTINUITY_TOKEN;

exports.wp2_paired_asset_generation_constants_match = async () => {
  assert.equal(typeof H.Logic.ASSET_GENERATION, "string");
  assert.match(H.Logic.ASSET_GENERATION, /^[0-9a-f]{32}$/);
  assert.equal(Identity.ASSET_GENERATION, H.Logic.ASSET_GENERATION);
  assert.equal(Storage.ASSET_GENERATION, H.Logic.ASSET_GENERATION);
};

exports.wp2_paired_asset_mismatched_shell_fails_before_any_request = async () => {
  const timers = new H.Timers();
  const net = new H.Net();
  const controller = H.Logic.createController({
    fetch: net.fetch,
    storage: new H.Storage(),
    crypto: H.fakeCrypto(),
    setTimeout: timers.setTimeout,
    clearTimeout: timers.clearTimeout,
    now: () => timers.now,
    AbortController,
    assetGeneration: "00000000000000000000000000000000",
    onChange: () => {},
    announce: () => {},
  });
  await controller.start();
  await controller.idle();
  const view = controller.getView();
  assert.equal(view.screen, "unavailable");
  assert.equal(net.log.length, 0, "no request at all is sent by a mismatched bootstrap");
  assert.equal(controller.continuityState().assetMismatch, true);
};

exports.wp2_paired_asset_matching_generation_boots_normally = async () => {
  const env = H.continuitySignedIn(H.makeEnv(), H.MARKERS.A, []);
  const view = await env.boot();
  assert.equal(view.screen, "app");
  assert.equal(env.ctl.continuityState().assetMismatch, false);
  assert.equal(env.ctl.continuityState().active, true);
};

exports.wp2_paired_asset_backend_change_after_capability_rejected_before_side_effects = async () => {
  // Capability confirmed with string-v1-continuity, then the covered route answers like
  // an older legacy server: no applied confirmation and an unconfirmed refusal. No
  // side-effect response is applied, no record is resolved and no downgrade is sent.
  const env = H.continuitySignedIn(H.makeEnv(), H.MARKERS.A, []);
  await env.boot();
  env.net.route("PATCH", "/api/profile", H.apiError(400, "invalid_request"));
  env.ctl.beginProfileEdit();
  const result = await env.ctl.saveProfile({
    displayName: "Имя", textSize: "normal", measures: { glass_ml: "", teaspoon_ml: "", tablespoon_ml: "" },
  });
  assert.equal(result.ok, false);
  assert.equal(result.reason, "unavailable");
  const patches = env.net.requests("PATCH", "/api/profile");
  assert.equal(patches.length, 1);
  assert.equal(patches[0].headers[FORMAT.toLowerCase()], TOKEN);
  assert.equal(env.ctl._state().profile.displayName, "Елена", "no unconfirmed response changes state");
  assert.equal(env.ctl.recoveries().length, 1);
  assert.equal(env.ctl.recoveries()[0].state, "unresolved");
  assert.equal(env.net.log.some((r) => r.headers[FORMAT.toLowerCase()] === "string-v1"), false);
  assert.equal(env.net.log.some((r) => r.headers[FORMAT.toLowerCase()] === undefined && r.method === "POST"), false);
};

exports.wp2_paired_asset_omitted_generation_fails_closed = async () => {
  const timers = new H.Timers();
  const net = new H.Net();
  // An app that supplies no assetGeneration (the baseline app.js shape) must fail closed
  // before any request: generation validation is mandatory in production.
  const controller = H.Logic.createController({
    fetch: net.fetch,
    storage: new H.Storage(),
    crypto: H.fakeCrypto(),
    setTimeout: timers.setTimeout,
    clearTimeout: timers.clearTimeout,
    now: () => timers.now,
    AbortController,
    onChange: () => {},
    announce: () => {},
  });
  await controller.start();
  await controller.idle();
  assert.equal(controller.getView().screen, "unavailable");
  assert.equal(net.log.length, 0, "no request at all without a paired generation");
  assert.equal(controller.continuityState().assetMismatch, true);
};
