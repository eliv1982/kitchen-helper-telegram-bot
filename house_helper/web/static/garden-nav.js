/*
 * GF-02 / GF-03: the Garden entry in the Kitchen shell.
 *
 * Loaded only when HOUSE_HELPER_GARDEN_ENABLED is on (the shell then carries the link
 * #garden-link). Before leaving Kitchen, a non-empty unsent composer draft asks for
 * confirmation; declining keeps the person on the page with the draft intact. Nothing
 * here reads or writes sessionStorage, localStorage or any recovery record, so the
 * accepted continuity/recovery contracts are left exactly as they were: the browser's
 * own full navigation preserves the same-tab recovery store for the return to Kitchen.
 */
(function () {
  "use strict";

  var link = document.getElementById("garden-link");
  var input = document.getElementById("composer-input");
  if (!link || !input) {
    return;
  }

  link.addEventListener("click", function (event) {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
      return;
    }
    if (input.value.trim() === "") {
      return;
    }
    if (!window.confirm("Перейти в «Сад и огород»? Набранное сообщение не отправлено и будет потеряно.")) {
      event.preventDefault();
    }
  });
})();
