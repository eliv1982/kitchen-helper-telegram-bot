"""The Reader's own DOM scenarios (app.js against the shell with the Recipe Reader on).

The existing DOM suite in tests/test_web_ui_dom.py runs the shell with the Reader switch
off (the accepted WP-2 baseline). This suite runs the same app.js in the mini DOM
(tests/js/fake_dom.js) with the shell rendered for the Recipe Reader, the reader.js module
loaded before chat-logic.js/app.js, and a scripted continuity-form server, so the Reader
controls, focus, draft and reading-position continuity, mobile explicit transitions,
consent prompt, source glass and captured-target Favorite removal are exercised through
the page's own buttons. The Chromium cases below check actual CSS layout and scrolling
with the same scripted API. Static shell/CSS checks live in test_web_reader_workspace.py.

Needs Node.js. The Chromium cases also use a local playwright-core module and the
executable specified by HOUSE_HELPER_READER_CHROMIUM.
"""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from house_helper.web import ui

NODE = shutil.which("node")
ROOT = Path(__file__).parent.parent
CHROMIUM = os.getenv("HOUSE_HELPER_READER_CHROMIUM")

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")

DRIVER = r"""
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const root = process.argv[2];
const H = require(path.join(root, "tests", "js", "harness.js"));
const dom = require(path.join(root, "tests", "js", "reader_scenarios.js")).__dom;
const args = process.argv.slice(3);
if (args.includes("--list")) {
  console.log(JSON.stringify({ names: Object.keys(dom.scenarios) }));
  process.exit(0);
}
const shell = fs.readFileSync(args[0], "utf8");
const plain = fs.readFileSync(args[1], "utf8");
dom.setShell(shell, plain);
(async () => {
  const results = {};
  for (const name of Object.keys(dom.scenarios)) {
    H.environments.length = 0;
    const timer = new Promise((_, reject) => {
      const handle = setTimeout(() => reject(new Error("scenario timed out")), 20000);
      handle.unref();
    });
    try {
      await Promise.race([dom.scenarios[name](), timer]);
      for (const env of H.environments) {
        // (no environment leak checking is needed beyond the scripted network assertions)
      }
      results[name] = { ok: true };
    } catch (error) {
      results[name] = { ok: false, error: String((error && error.stack) || error).split("\n").slice(0, 16).join("\n") };
    }
  }
  console.log(JSON.stringify({ results }));
})();
"""

CHROMIUM_DRIVER = r"""
"use strict";
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright-core");
const [root, shell, executablePath, viewportWidth, serializedAssets, scenario] = process.argv.slice(2);
const H = require(path.join(root, "tests", "js", "harness.js"));
const R = require(path.join(root, "tests", "js", "reader_scenarios.js")).__helpers;
const { TEXT } = require(path.join(root, "house_helper/web/static/reader.js"));
const assets = JSON.parse(serializedAssets);
const width = Number(viewportWidth);
const origin = "http://reader.test";
const conversation = H.conversation("11111111-1111-4111-8111-111111111111", 0, "Длинное название диалога о рецептах");
const base = "/api/conversations/" + conversation.id;
const history = H.exactHistoryBody(conversation.id, [
  R.exactMsg("1", "user", "Приготовь"),
  R.exactMsg("2", "assistant", "Борщ", { recipes: [{ position: 0, title: "Борщ" }] }),
  R.exactMsg("3", "assistant", "Каша", { recipes: [{ position: 0, title: "Каша" }] }),
]);
const recipe = R.recipeResponse({ title: "Борщ по домашнему рецепту" });
recipe.body.steps = Array.from({ length: 60 }, (_, i) =>
  "Этап " + (i + 1) + ". Проверьте кастрюлю и подготовьте ингредиенты.");
const me = H.meWithMarker(H.MARKERS.A);
me.body.session_expires_at = new Date(Date.now() + 86400000).toISOString();
const profile = H.exactProfileResponse();
if (scenario === "accessibility") {
  profile.body.text_size = "large";
}
const recipePath = base + "/messages/2/recipes/0";
const api = {
  "/auth/me": me,
  "/api/conversations": H.exactJson(200, { conversations: [conversation], has_more: false }),
  [base + "/messages"]: history,
  [recipePath]: recipe,
  [base + "/messages/3/recipes/0"]: R.recipeResponse({ messageId: "3", title: "Каша" }),
  "/api/profile": profile,
  "/api/favorites": R.exactFavoriteList([]),
  "/api/shopping-lists": H.exactJson(200, { lists: [] }),
  "/api/telegram": H.exactJson(200, {}),
};

(async () => {
  const browser = await chromium.launch({ executablePath, ignoreDefaultArgs: ["--disable-back-forward-cache"] });
  try {
    const mobile = width === 390;
    const page = await browser.newPage({ viewport: { width, height: mobile ? 844 : 800 } });
    page.setDefaultTimeout(5000);
    let verification = null;
    let permitSend = false;
    const sent = [];
    const reads = [];
    const unexpected = [];
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    await page.route("**/*", async (route) => {
      const request = route.request();
      const url = new URL(request.url());
      const filename = url.pathname.slice("/static/".length);
      if (permitSend && url.origin === origin && url.pathname === base + "/messages" && request.method() === "POST") {
        sent.push({ body: request.postDataJSON(), key: request.headers()["idempotency-key"] });
        const reply = R.exactTurnResponse(conversation.id, { userText: "Обычный вопрос" });
        return route.fulfill({ status: reply.status, json: reply.body, headers: reply.headers });
      }
      if (url.origin !== origin || request.method() !== "GET") {
        unexpected.push(request.method() + " " + url.pathname);
        return route.abort();
      }
      if (url.pathname === "/") {
        return route.fulfill({ path: shell, contentType: "text/html; charset=utf-8" });
      }
      if (url.pathname === "/away") {
        return route.fulfill({ contentType: "text/html; charset=utf-8", body: "<title>Другая страница</title>" });
      }
      if (url.pathname.startsWith("/static/") && Object.hasOwn(assets, filename)) {
        return route.fulfill({ path: path.join(root, "house_helper/web/static", filename), contentType: assets[filename] });
      }
      const reply = api[url.pathname];
      if (!reply) {
        unexpected.push(request.method() + " " + url.pathname);
        return route.abort();
      }
      if (url.pathname === "/auth/me" && verification) {
        await verification;
      }
      reads.push(url.pathname + url.search);
      return route.fulfill({ status: reply.status, json: reply.body, headers: reply.headers });
    });

    const open = (title) => page.getByRole("button", { name: TEXT.openActionNamed.replace("{title}", title), exact: true });
    const body = page.locator("#reader-body");
    const app = page.locator("#screen-app");
    const title = page.locator("#reader-title");
    const input = page.locator("#composer-input");
    const showConversation = page.locator("#reader-chat-toggle");
    const returnToReader = page.locator("#reader-return");
    const conversationTitle = page.locator("#chat-title");
    const contextToggle = page.locator("#composer-context-toggle");
    const scrollTop = () => body.evaluate((node) => node.scrollTop);
    const focus = () => page.evaluate(() => document.activeElement.id || document.activeElement.tagName);
    const loaded = () => body.getByText("Этап 60.", { exact: false }).waitFor({ state: "attached" });
    const holdVerification = () => {
      let release;
      verification = new Promise((resolve) => { release = resolve; });
      return () => {
        verification = null;
        release();
      };
    };

    if (scenario === "history") {
      await page.goto(origin + "/away");
    }
    await page.goto(origin);
    if (scenario === "accessibility") {
      await page.locator('html[data-text-size="large"]').waitFor({ state: "attached" });
    }
    await open("Борщ").press("Enter");
    await loaded();

    if (scenario === "navigation") {
      await showConversation.click();
      await open("Каша").press("Enter");
      await body.getByText("Сварите бульон.").waitFor();
      assert.equal(await title.textContent(), "Каша");
      const readCount = reads.filter((entry) => entry === recipePath + "?measures=1").length;
      const historyItem = page.locator("#reader-nav").getByRole("button", { name: recipe.body.title, exact: true });
      await historyItem.press("Enter");
      assert.deepEqual(errors, [], "history activation must not throw");
      await loaded();
      assert.equal(await historyItem.getAttribute("aria-current"), "true");
      assert.equal(reads.filter((entry) => entry === recipePath + "?measures=1").length, readCount + 1);
      await page.locator("#reader-forward").click();
      await body.getByText("Сварите бульон.").waitFor();
      assert.equal(await title.textContent(), "Каша");
      console.log(JSON.stringify({ scenario, width, selected: recipe.body.title, revalidated: true, forward: "Каша" }));
    } else if (scenario === "accessibility") {
      await page.waitForFunction(() => document.activeElement.id === "reader-title");
      await page.keyboard.press("Tab");
      assert.equal(await focus(), "reader-chat-toggle", "Tab reaches the Reader controls");
      await page.screenshot({ path: path.join(path.dirname(shell), "reader-large.png") });
      await showConversation.press("Enter");
      await conversationTitle.waitFor();
      const layout = await conversationTitle.evaluate((heading) => {
        const header = heading.parentElement;
        const style = getComputedStyle(header);
        const bounds = heading.getBoundingClientRect();
        return {
          titleWidth: bounds.width,
          available: header.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight),
          lineHeight: parseFloat(getComputedStyle(heading).lineHeight),
          titleHeight: bounds.height,
          viewport: document.documentElement.clientWidth,
          scrollWidth: document.documentElement.scrollWidth,
        };
      });
      assert.ok(layout.titleWidth >= layout.available * 0.75, JSON.stringify(layout));
      assert.ok(layout.titleHeight < layout.lineHeight * 4, JSON.stringify(layout));
      assert.equal(layout.viewport, layout.scrollWidth);
      await page.screenshot({ path: path.join(path.dirname(shell), "conversation-large.png") });
      if (mobile) {
        await open("Каша").press("Enter");
        await body.getByText("Сварите бульон.").waitFor();
        await page.waitForFunction(() => document.activeElement.id === "reader-title");
      }
      await page.locator("#reader-close").press("Enter");
      assert.equal(await focus(), "chat-title", "closing returns focus to the conversation");
      console.log(JSON.stringify({ scenario, width, layout }));
    } else if (scenario === "reload") {
      await showConversation.click();
      await input.fill("Черновик только в этом документе");
      await contextToggle.click();
      const pointer = await page.evaluate(() => Object.entries(sessionStorage)
        .filter(([key]) => key.startsWith("hh.reader.")));
      assert.equal(pointer.length, 1);
      assert.deepEqual(Object.keys(JSON.parse(pointer[0][1])).sort(),
        ["asset_generation", "captured_at", "conversation", "message_id", "owner", "position", "v"]);
      assert.equal(await page.evaluate(() => JSON.stringify(sessionStorage).includes("Черновик")), false);

      const release = holdVerification();
      reads.length = 0;
      await page.reload({ waitUntil: "domcontentloaded" });
      await app.waitFor({ state: "hidden" });
      assert.equal(await body.textContent(), "");
      assert.deepEqual(reads, [], "cold reload cannot read private data before verification");
      release();
      await loaded();
      assert.equal(await page.evaluate(() => performance.getEntriesByType("navigation")[0].type), "reload");
      assert.equal(await scrollTop(), 0, "a cold reload has no reading offset in the pointer");
      assert.equal(await page.evaluate((key) => sessionStorage.getItem(key), pointer[0][0]), pointer[0][1]);
      assert.equal(await focus(), "BODY", "a cold reload does not move focus into either pane");
      await showConversation.click();
      assert.equal(await page.locator("#composer-context-label").textContent(),
        TEXT.composerEngaged.replace("{title}", recipe.body.title));
      assert.equal(await contextToggle.textContent(), TEXT.composerReengage);
      assert.equal(await input.inputValue(), "", "a cold reload stores no unsent draft");
      assert.deepEqual(unexpected, [], "the cold lifecycle uses only reads");

      permitSend = true; // An explicit user send after verifying the read-only lifecycle.
      await input.fill("Обычный вопрос");
      await input.press("Control+Enter");
      await page.locator("#messages").getByText("Сварите бульон.", { exact: true }).waitFor();
      assert.equal(sent.length, 1);
      assert.equal(sent[0].body.recipe, undefined);
      assert.equal(sent[0].body.consent, undefined);
      assert.match(sent[0].key, /^web-/);
      await contextToggle.click();
      assert.equal(await contextToggle.textContent(), TEXT.composerDisengage);

      permitSend = false;
      delete me.body.session_continuity;
      reads.length = 0;
      await page.reload();
      await page.locator("#screen-unavailable").waitFor();
      assert.deepEqual(reads, ["/auth/me"], "matching owner without a marker cannot restore private data");
      assert.equal(await body.textContent(), "");
      assert.equal(await page.evaluate((key) => sessionStorage.getItem(key), pointer[0][0]), pointer[0][1]);
      console.log(JSON.stringify({ scenario, width, restored: recipe.body.title, pointerFields: 7,
        ordinarySend: true, markerlessWithheld: true }));
    } else {
      const draft = "Черновик во время проверки";
      await showConversation.click();
      await input.fill(draft);
      if (mobile) {
        await returnToReader.click();
      }
      const before = await body.evaluate((node) => {
        node.scrollTop = 180;
        return node.scrollTop;
      });
      assert.equal(before, 180, "the recipe must actually scroll");
      if (mobile) {
        await showConversation.click();
        await returnToReader.click();
        assert.equal(await scrollTop(), before, "mobile round trip");
        await showConversation.click();
        await returnToReader.waitFor(); // Verify while the mobile Reader has no layout box.
      }
      const assertRestored = async (release) => {
        await app.waitFor({ state: "hidden" });
        assert.equal(await body.textContent(), "", "private content is withheld during verification");
        assert.equal(await input.inputValue(), "");
        release();
        await loaded();
        await page.waitForFunction((text) => document.querySelector("#composer-input").value === text, draft);
        if (mobile) {
          await returnToReader.click();
        }
        assert.equal(await scrollTop(), before, width + "px after same-session " + scenario);
      };
      if (scenario === "history") {
        await page.evaluate(() => {
          window.readerHistoryRestored = false;
          window.addEventListener("pageshow", (event) => { window.readerHistoryRestored = event.persisted; });
        });
        await page.goto(origin + "/away?next");
        const back = holdVerification();
        await page.goBack({ waitUntil: "commit" });
        await page.waitForFunction(() => window.readerHistoryRestored === true);
        await assertRestored(back);
        if (mobile) {
          await showConversation.click();
        }
        await page.evaluate(() => { window.readerHistoryRestored = false; });
        await page.goBack({ waitUntil: "commit" });
        const forward = holdVerification();
        await page.goForward({ waitUntil: "commit" });
        await page.waitForFunction(() => window.readerHistoryRestored === true);
        await assertRestored(forward);
      } else {
        const release = holdVerification();
        await page.evaluate(() => window.dispatchEvent(new Event("online")));
        await assertRestored(release);
      }
      await page.locator("#reader-close").press("Enter");
      await conversationTitle.waitFor();
      assert.equal(await input.inputValue(), draft);
      console.log(JSON.stringify({ scenario, width, scrollTop: before, draftPreserved: true }));
    }
    assert.deepEqual(errors, [], "no uncaught browser errors");
    assert.deepEqual(unexpected, [], "only expected requests are dispatched");
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
"""


def _run(driver: Path, *args: str) -> str:
    completed = subprocess.run(
        [NODE, str(driver), str(ROOT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=240,
    )
    assert completed.returncode == 0, completed.stderr or completed.stdout
    return completed.stdout


def _names() -> list[str]:
    with tempfile.TemporaryDirectory() as folder:
        driver = Path(folder) / "driver.js"
        driver.write_text(DRIVER, encoding="utf-8")
        output = _run(driver, "--list")
        return json.loads(output.strip().splitlines()[-1])["names"]


NAMES = _names() if NODE is not None else []


@pytest.fixture(scope="module")
def results(tmp_path_factory):
    folder = tmp_path_factory.mktemp("reader_dom")
    shell = folder / "reader-shell.html"
    shell.write_text(
        ui.render_shell(telegram=True, email=True, recipe_reader=True, structured_recipes=True),
        encoding="utf-8",
    )
    plain = folder / "reader-shell-plain.html"
    plain.write_text(
        ui.render_shell(telegram=True, email=True, recipe_reader=True, structured_recipes=False),
        encoding="utf-8",
    )
    driver = folder / "driver.js"
    driver.write_text(DRIVER, encoding="utf-8")
    output = _run(driver, str(shell), str(plain))
    return json.loads(output.strip().splitlines()[-1])["results"]


def test_the_reader_dom_scenarios_were_found():
    assert len(NAMES) >= 4
    assert all(name.startswith("wp3_dom_") for name in NAMES)


@pytest.mark.parametrize("name", NAMES)
def test_reader_dom_scenario(results, name):
    assert results[name]["ok"], results[name].get("error")


@pytest.mark.skipif(CHROMIUM is None, reason="set HOUSE_HELPER_READER_CHROMIUM to run the rendered regressions")
@pytest.mark.parametrize("scenario", ["navigation", "accessibility", "reload", "verification", "history"])
@pytest.mark.parametrize("width", [390, 1280])
def test_reader_chromium(tmp_path, width, scenario):
    shell = tmp_path / "reader-shell.html"
    shell.write_text(
        ui.render_shell(telegram=True, email=True, recipe_reader=True, structured_recipes=True),
        encoding="utf-8",
    )
    driver = tmp_path / "reader-chromium.js"
    driver.write_text(CHROMIUM_DRIVER, encoding="utf-8")
    print(_run(driver, str(shell), CHROMIUM, str(width), json.dumps(ui.ASSETS), scenario).strip())
