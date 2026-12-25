"""The page's files, read as text: what they must never contain, and what they must agree on.

No browser and no Node here, so these run everywhere. They are the part of the checking that a
scripted server cannot do for the drawing code (app.js): that nothing a person or the assistant
wrote can ever be interpreted as markup or script, that nothing is loaded from anywhere else,
that the ids the script looks for are in the shell the server sends, and that the style keeps
the contrast and touch-target promises its header makes.

These are scans, not proofs: they catch the way code of this kind usually goes wrong (innerHTML,
eval, a remote script), not every way. The behaviour is checked in tests/test_web_ui_logic.py,
tests/test_web_ui_integration.py and, by hand, in a browser (README).
"""

import hashlib
import re
from pathlib import Path

import pytest

from house_helper.web import ui

STATIC = Path(ui.STATIC_DIR)
APP = (STATIC / "app.js").read_text(encoding="utf-8")
LOGIC = (STATIC / "chat-logic.js").read_text(encoding="utf-8")
CSS = (STATIC / "app.css").read_text(encoding="utf-8")
IDENTITY = (STATIC / "identity.js").read_text(encoding="utf-8")
STORAGE = (STATIC / "storage.js").read_text(encoding="utf-8")
READER = (STATIC / "reader.js").read_text(encoding="utf-8")
SCRIPTS = {"app.js": APP, "chat-logic.js": LOGIC, "identity.js": IDENTITY, "storage.js": STORAGE, "reader.js": READER}


def code_of(source: str) -> str:
    """The source without its comments and string literals' contents left in place, for scans
    that must not trip over a sentence in a comment that names what the code avoids."""
    without_blocks = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    return re.sub(r"(?m)^\s*//.*$|(?<=[;{}),])\s*//.*$", "", without_blocks)


# --- nothing is ever interpreted as markup or script -----------------------------------------------------------

BANNED = [
    r"\.innerHTML", r"\.outerHTML", r"insertAdjacentHTML", r"document\.write", r"createContextualFragment",
    r"\bDOMParser\b", r"\.srcdoc", r"\beval\s*\(", r"\bnew\s+Function\b", r"(?<![\w.])Function\s*\(",
    r"set(?:Timeout|Interval)\s*\(\s*[\"'`]", r"javascript:", r"<script", r"\bimportScripts\b", r"\bimport\s*\(",
    r"\bnew\s+(?:Shared)?Worker\b", r"\bXMLHttpRequest\b", r"\bWebSocket\b", r"\bEventSource\b", r"sendBeacon",
    r"\bpostMessage\b", r"window\.open", r"\blocation\s*(?:\.href|\.assign|\.replace)?\s*=(?!=)", r"document\.cookie",
    r"\blocalStorage\b", r"\bindexedDB\b", r"Math\.random", r"\.setAttribute\(\s*[\"']on", r"\.setAttribute\(\s*[\"']style",
    r"\.onclick\s*=", r"\.on[a-z]+\s*=(?!=)", r"\bwith\s*\(",
]


@pytest.mark.parametrize("name", sorted(SCRIPTS))
@pytest.mark.parametrize("pattern", BANNED)
def test_the_scripts_contain_no_way_to_turn_text_into_code_or_markup(name, pattern):
    assert re.search(pattern, code_of(SCRIPTS[name])) is None, f"{name}: {pattern}"


def test_text_reaches_the_page_only_as_text_nodes():
    code = code_of(APP)

    assert code.count(".textContent") >= 20 and "createTextNode" in code
    # The one helper that builds elements refuses attributes that run code or style.
    assert re.search(r"/\^\(on\|style\$\)/i\.test\(name\)", code) is not None
    # Nothing builds a string of HTML and hands it over.
    assert not re.search(r"[\"'`]\s*<[a-zA-Z]", code), "a string that starts a tag"


def test_the_only_storage_is_session_storage_and_only_the_page_touches_it_and_the_logic_is_given_it():
    assert "sessionStorage" in code_of(APP)
    assert "sessionStorage" not in code_of(LOGIC)  # the logic only uses the storage it is handed
    assert "sessionStorage" not in code_of(IDENTITY)
    assert "sessionStorage" not in code_of(STORAGE)
    assert "hh.pending.v1" in STORAGE and "hh.pending.v1" in LOGIC
    # What the legacy record may hold is the key's five short names (the scenarios check the values).
    assert 'c: record.conversationId, k: record.key, t: record.text, b: record.baseline, at: record.at' in LOGIC


def test_the_page_calls_only_its_own_origin_and_names_no_other_address():
    for name, source in SCRIPTS.items():
        code = code_of(source)
        assert not re.search(r"https?://", code), name
        assert "//cdn" not in code and "unpkg" not in code and "jsdelivr" not in code, name
    paths = re.findall(r'http\(\s*"(GET|POST|PATCH|DELETE)",\s*("[^"]*")', LOGIC) + re.findall(
        r'http\(\s*"(GET|POST|PATCH|DELETE)",\s*(\S+?),', LOGIC
    )
    assert paths, "the requests of the logic were not found"
    for method, path in paths:
        assert path.startswith('"/api/') or path.startswith('"/auth/'), path
    assert {method for method, _ in paths} == {"GET", "POST", "PATCH", "DELETE"}
    # The shopping lists are read and written only through those routes.
    assert any("/api/shopping-lists" in path for _, path in paths)
    # Every request goes through one of two places, and each asks for the cookie of this site only: the
    # conversations' http() and the Telegram panel's call() (a controller of its own, which talks to
    # /api/telegram and nothing else).
    assert LOGIC.count("deps.fetch(") == 2
    assert LOGIC.count('credentials: "same-origin"') == 2
    telegram_paths = re.findall(r'call\(\s*"(GET|POST|DELETE)",\s*"([^"]*)"', LOGIC)
    assert telegram_paths and all(path.startswith("/api/telegram") for _, path in telegram_paths)
    assert 'credentials: "same-origin"' in LOGIC and 'redirect: "error"' in LOGIC
    # The fetch mode and the referrer policy are the browser's own (see ui.py: Origin).
    assert not re.search(r"\bmode\s*:", LOGIC) and not re.search(r"referrerPolicy", LOGIC)
    assert not re.search(r"\bmode\s*:", code_of(APP)) and "referrerPolicy" not in APP


def test_the_user_id_is_kept_to_tell_whose_page_it_is_and_is_never_sent():
    code = code_of(LOGIC)

    assert not re.search(r"\bX-User\b|Authorization|document\.cookie", code)
    # The server's /auth/me names the person (user_id), and only classifyMe reads that field...
    me_start = code.index("function classifyMe(")
    me_end = code.index("function classifyRead(")
    assert code.count("user_id") == code[me_start:me_end].count("user_id") > 0
    # ...the page keeps the id (the principal, and the owner written in each record of an unresolved message)
    # only to know whose page and whose record it is. It is sent nowhere: no request line mentions it, the
    # bodies are the conversation's own title, the message text, nothing, the conversation, message and
    # optional recipe position of an answer to keep, the editable fields of a favorite, a shopping item's
    # state/name/amount or list status, the source and initial states of a shopping list, the profile's two
    # own fields, and the e-mail address, and the headers are the idempotency keys alone.
    for line in code.splitlines():
        if re.search(r"http\(|json:|headers|\.body|Idempotency", line):
            assert not re.search(r"principal|userId|owner|user_id", line), line
    # The bodies built from object literals: the message attempt's text is composed in a
    # local body first so a bound question can add its exact recipe reference and, when
    # explicitly confirmed, consent -- never an owner; the rest are unchanged.
    assert re.findall(r"json:\s*(\{[^}]*\})", code) == [
        "{}",
        "{ state: itemState }",
        "{ name: checked.name, amount: checked.amount }",
        "{ name: checked.name, amount: checked.amount }",
        "{ status: status }",
        "{ email: checked.address }",
    ]
    # The message body adds only the recipe tuple and the exact confirmed consent fields.
    assert "var body = { text: turn.text };" in code
    assert "body.recipe = boundParts.recipe;" in code
    assert "body.consent = boundParts.consent;" in code
    assert "body.recipe = parts.recipe;" not in code
    # The consent tuple built for a bound correction carries the exact values only.
    assert "message_id: exact ? String(tuple.messageId) : Number(tuple.messageId)" not in code
    assert "Reader.boundRecipeBody(" in code
    # PP-01-A1: the title write names its body through sendTitleMutation, and the two bodies
    # it can carry are the conversation's own title or its reset -- never an owner.
    assert '{ title: prepared.text }' in code and '{ title: null }' in code
    # (PP-01-A1-R5: the write carries its own operation token, never an owner.)
    assert "sendTitleMutation(mine, id, op, edit, { title: prepared.text }, \"save\")" in code
    assert "sendTitleMutation(mine, id, op, null, { title: null }, \"reset\")" in code
    # The keep body names the answer (and, when a recipe is kept on its own, its position);
    # the edit body is built by editBody from the kind's editable fields. Neither can carry an owner.
    assert "var body = { conversation_id: conversationId, message_id: messageId };" in code
    assert "body.recipe_index = recipeIndex;" in code
    assert "function editBody(draft, kind, version)" in code
    # One key for a message, and the keyed writes/reads: each frozen with the request it
    # stands for (the message attempt, the shopping creation and its deliberate same-key
    # recovery, and the exact-only turn-status lookup).
    assert "Idempotency-Key" in code and code.count('"Idempotency-Key"') == 4


# --- the shell and the script agree about the ids -----------------------------------------------------------------


def _shell_ids() -> set[str]:
    return set(re.findall(r'\bid="([^"]+)"', ui.render_shell(telegram=True, email=True)))


def test_every_element_the_script_looks_for_is_in_the_shell():
    wanted = set(re.findall(r'byId\("([^"]+)"\)', APP))
    ids = _shell_ids()

    assert wanted and wanted <= ids, wanted - ids
    # The ones a deployment may lack are looked at only when they exist.
    for identifier in ("email-form", "email-input", "email-submit", "email-result"):
        without = set(re.findall(r'\bid="([^"]+)"', ui.render_shell(telegram=True, email=False)))
        assert identifier in wanted and identifier not in without
    assert "if (els.emailForm)" in APP
    shell_without_telegram = set(re.findall(r'\bid="([^"]+)"', ui.render_shell(telegram=False, email=True)))
    assert "login-telegram" not in wanted and "login-telegram" not in shell_without_telegram


def test_the_script_and_the_style_use_the_same_breakpoint_and_the_script_looks_only_for_ids_that_exist_in_the_style():
    assert '"(max-width: 52rem)"' in APP and "@media (max-width: 52rem)" in CSS
    classes_in_css = set(re.findall(r"\.([a-zA-Z][\w-]*)", CSS))
    used = set(re.findall(r'class:\s*"([^"]+)"', APP))
    for group in used:
        for name in group.split():
            if name.startswith(("btn", "msg", "conv", "notice", "chip", "hint", "loading", "spinner", "empty", "older", "banner", "counter", "shop")):
                assert name in classes_in_css, f"app.js uses .{name}, which the style does not define"


def test_a_long_answer_takes_the_reading_column_and_a_short_one_keeps_its_bubble():
    rules = _merged_rules()

    # app.js marks a long answer (a recipe, usually); the style gives it the reading column.
    assert 'classes += " msg-wide";' in code_of(APP)
    assert rules[".msg-wide"]["width"] == "100%"
    assert rules[".msg-wide"]["max-width"] == "100%"
    # Short bubbles keep a comfortable cap; only a long answer may fill the reading column.
    assert "max-width: min(46rem, 94%);" in CSS


def test_the_viewport_allows_zoom_and_the_markup_asks_for_no_fixed_sizes():
    html = ui.render_shell(telegram=True, email=True)
    viewport = re.search(r'name="viewport" content="([^"]+)"', html).group(1)

    assert "width=device-width" in viewport and "initial-scale=1" in viewport
    assert "user-scalable" not in viewport and "maximum-scale" not in viewport
    # An on-screen keyboard shrinks the page (the header and the composer stay in view above it) instead of covering it.
    assert "interactive-widget=resizes-content" in viewport
    assert 'style="' not in html


# --- the style ------------------------------------------------------------------------------------------------------


def _tokens() -> dict[str, str]:
    root = re.search(r":root\s*\{(.*?)\}", CSS, re.S).group(1)
    return dict(re.findall(r"--([a-z-]+):\s*(#[0-9a-fA-F]{6})\s*;", root))


def _luminance(colour: str) -> float:
    red, green, blue = (int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5))
    linear = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * linear(red) + 0.7152 * linear(green) + 0.0722 * linear(blue)


def contrast(foreground: str, background: str) -> float:
    tokens = _tokens()
    a, b = _luminance(tokens[foreground]), _luminance(tokens[background])
    lighter, darker = max(a, b), min(a, b)
    return (lighter + 0.05) / (darker + 0.05)


TEXT_PAIRS = [
    ("text", "bg"), ("text", "surface"), ("text", "pale"), ("muted", "bg"), ("muted", "surface"), ("muted", "pale"),
    ("on-color", "blue"), ("on-color", "blue-dark"), ("on-color", "green"), ("on-color", "green-dark"),
    ("blue", "surface"), ("blue", "pale"), ("blue", "bg"), ("green-dark", "surface"), ("green-dark", "green-pale"),
    ("green", "surface"), ("green", "green-pale"), ("red-dark", "red-pale"), ("red-dark", "surface"), ("red-dark", "bg"),
    ("red", "surface"), ("red", "red-pale"),
]
EDGE_PAIRS = [("field-edge", "surface"), ("field-edge", "bg"), ("blue", "surface"), ("green", "surface"), ("red", "surface"), ("on-color", "blue")]


def test_the_palette_is_the_approved_family_and_the_tokens_are_what_the_rules_use():
    tokens = _tokens()

    # Royal blue, deep green, pale blue surfaces, a light neutral ground, red for errors.
    assert _luminance(tokens["blue"]) < 0.1 and tokens["blue"][3:5] > tokens["blue"][1:3] and int(tokens["blue"][5:7], 16) > int(tokens["blue"][1:3], 16)
    assert int(tokens["green"][3:5], 16) > int(tokens["green"][1:3], 16) and int(tokens["green"][3:5], 16) > int(tokens["green"][5:7], 16)
    assert _luminance(tokens["pale"]) > 0.8 and _luminance(tokens["bg"]) > 0.9
    assert int(tokens["red"][1:3], 16) > 150 and int(tokens["red"][3:5], 16) < 70
    assert "color-scheme: light" in CSS
    # Colours are written once, as tokens.
    outside = re.sub(r":root\s*\{.*?\}", "", CSS, flags=re.S)
    assert re.findall(r"#[0-9a-fA-F]{3,8}\b", outside) == []


@pytest.mark.parametrize("foreground, background", TEXT_PAIRS)
def test_text_has_at_least_4_5_to_1_on_its_ground(foreground, background):
    assert contrast(foreground, background) >= 4.5, (foreground, background, contrast(foreground, background))


@pytest.mark.parametrize("foreground, background", EDGE_PAIRS)
def test_the_edge_of_a_control_has_at_least_3_to_1_on_its_ground(foreground, background):
    assert contrast(foreground, background) >= 3.0, (foreground, background, contrast(foreground, background))


def _rules() -> list[tuple[str, dict[str, str]]]:
    outside_root = re.sub(r":root\s*\{.*?\}", "", CSS, flags=re.S)
    stripped = re.sub(r"/\*.*?\*/", "", outside_root, flags=re.S)
    rules = []
    for selector, body in re.findall(r"([^{}@]+)\{([^{}]*)\}", stripped):
        declarations = dict(
            (name.strip(), value.strip()) for name, value in (d.split(":", 1) for d in body.split(";") if ":" in d)
        )
        rules.append((" ".join(selector.split()), declarations))
    return rules


def _merged_rules() -> dict[str, dict[str, str]]:
    """The declarations of each selector, those of a media query laid over the plain ones."""
    merged: dict[str, dict[str, str]] = {}
    for selector, declarations in _rules():
        merged.setdefault(selector, {}).update(declarations)
    return merged


def test_every_rule_that_sets_both_a_colour_and_a_background_keeps_the_contrast():
    checked = 0
    for selector, declarations in _rules():
        colour = re.fullmatch(r"var\(--([a-z-]+)\)", declarations.get("color", ""))
        background = re.fullmatch(r"var\(--([a-z-]+)\)", declarations.get("background", ""))
        if colour and background:
            checked += 1
            assert contrast(colour.group(1), background.group(1)) >= 4.5, selector
    assert checked >= 8


def test_touch_targets_are_at_least_44_css_pixels():
    rules = _merged_rules()
    root_size = 16  # the browser's default, which the normal text size keeps

    # The normal size changes nothing; the profile's large mode only grows every rem, so
    # these targets can get larger and never smaller.
    assert not re.search(r"^\s*html\s*\{[^}]*font-size", CSS, re.MULTILINE)
    assert re.search(r'html\[data-text-size="large"\]\s*\{\s*font-size:\s*120%;', CSS)
    for selector in (".btn", ".chip", "input[type=\"email\"], textarea"):
        height = rules[selector]["min-height"]
        assert height.endswith("rem") and float(height[:-3]) * root_size >= 44, selector
    assert float(rules[".conv-item"]["min-height"][:-3]) * root_size >= 44
    assert float(rules[".telegram-more summary"]["min-height"][:-3]) * root_size >= 44
    assert float(rules[".btn"]["min-width"][:-3]) * root_size >= 44
    for selector in (".chat-actions-toggle", ".chat-menu-item"):
        assert float(rules[selector]["min-height"][:-3]) * root_size >= 44, selector
    assert float(rules[".chat-actions-toggle"]["min-width"][:-3]) * root_size >= 44
    # The shopping controls: the whole row is the checkbox's label, and the state control and
    # the name/amount fields are the size of the rest.
    assert float(rules[".shop-check"]["min-height"][:-3]) * root_size >= 44
    assert float(rules[".shop-state"]["min-height"][:-3]) * root_size >= 44
    assert float(rules['.shop-field input[type="text"]']["min-height"][:-3]) * root_size >= 44
    assert float(rules[".tab"]["min-height"][:-3]) * root_size >= 44
    # The profile's choices are whole rows too, and its name field and save button use the
    # same button and field sizes as the rest.
    assert float(rules[".profile-choice"]["min-height"][:-3]) * root_size >= 44
    assert float(rules['.profile-field input[type="text"]']["min-height"][:-3]) * root_size >= 44


def test_keyboard_focus_is_visible_and_motion_and_hidden_are_handled():
    rules = _merged_rules()

    assert ":focus-visible" in rules and re.match(r"([3-9]|\d\d)px solid var\(--", rules[":focus-visible"]["outline"])
    assert ".topbar :focus-visible" in rules  # on the blue bar the ring is the light colour
    assert "@media (prefers-reduced-motion: reduce)" in CSS
    assert rules["[hidden]"]["display"] == "none !important"
    assert "outline: none" not in re.sub(r"h1:focus\s*\{[^}]*\}", "", CSS)  # the one heading that takes focus by script only


def test_the_style_loads_nothing_and_uses_system_fonts():
    assert "@import" not in CSS and "url(" not in CSS and "@font-face" not in CSS
    stack = re.search(r"font:\s*[^;]*?([^;]*system-ui[^;]*);", CSS)
    assert stack is not None and "Segoe UI" in stack.group(1) and "sans-serif" in stack.group(1)


def test_the_icon_is_a_plain_image_with_no_script_or_reference():
    icon = (STATIC / "icon.svg").read_text(encoding="utf-8")

    assert icon.lstrip().startswith("<svg") and "<script" not in icon and "onload" not in icon
    assert "href" not in icon and "xlink" not in icon and "<image" not in icon and "<foreignObject" not in icon.lower()


def _webp_dimensions(name: str) -> tuple[int, int]:
    data = (STATIC / name).read_bytes()
    assert data[:4] == b"RIFF" and data[8:12] == b"WEBP", name
    chunk = data[12:16]
    if chunk == b"VP8X":
        return 1 + int.from_bytes(data[24:27], "little"), 1 + int.from_bytes(data[27:30], "little")
    assert chunk == b"VP8 " and data[23:26] == b"\x9d\x01\x2a", name
    width = int.from_bytes(data[26:28], "little") & 0x3FFF
    height = int.from_bytes(data[28:30], "little") & 0x3FFF
    return width, height


def test_the_fedya_artwork_is_same_origin_webp_with_explicit_sizes_and_an_optimized_portrait():
    assert ui.ASSETS["fedya-full.webp"] == "image/webp"
    assert ui.ASSETS["fedya-portrait.webp"] == "image/webp"
    assert _webp_dimensions("fedya-full.webp") == (1024, 1536)
    assert _webp_dimensions("fedya-portrait.webp") == (160, 160)
    # The portrait is a small downscaled copy for header and message avatars, not the
    # 2.6 MB source file; the original full-body WebP ships as it was.
    assert (STATIC / "fedya-portrait.webp").stat().st_size < 64 * 1024
    # The approved full-body WebP ships byte for byte (its checksum is the source's).
    assert hashlib.sha256((STATIC / "fedya-full.webp").read_bytes()).hexdigest() == (
        "3b08f9a6ea2dbea06fac43c77fbbca67affe4baa9481c21cc6715ebd4700a4de"
    )


def test_the_fedya_presentation_is_responsive_and_adds_no_animation_yet():
    by_selector: dict[str, list[dict[str, str]]] = {}
    for selector, declarations in _rules():
        by_selector.setdefault(selector, []).append(declarations)

    # Header portrait: compact beside the brand; the large-text narrow layout moves the whole
    # brand group (portrait and name) to its own centred row instead of squeezing the name.
    assert by_selector[".brand-wrap"][0]["display"] == "flex"
    assert by_selector[".brand-portrait"][0]["width"] == "2.5rem"
    assert by_selector['html[data-text-size="large"] .brand-wrap'][0]["order"] == "3"
    assert by_selector['html[data-text-size="large"] .brand-wrap'][0]["flex"] == "1 1 100%"
    # New conversation: beside the greeting on wide screens, compact above it on narrow ones.
    assert by_selector[".empty-welcome"][0]["display"] == "flex"
    assert by_selector[".welcome-art"][0]["width"] == "11rem"
    assert by_selector[".empty-welcome"][-1]["flex-direction"] == "column"
    assert by_selector[".welcome-art"][-1]["width"] == "6.5rem"
    # Assistant messages: a small portrait and label row.
    assert by_selector[".msg-head"][0]["display"] == "flex"
    assert by_selector[".msg-avatar"][0]["width"] == "1.75rem"
    # The artwork's hooks stay ready for a later animation; nothing animates it now.
    for selector in (".brand-portrait", ".welcome-art img", ".msg-avatar", ".msg-head"):
        for declarations in by_selector[selector]:
            assert "animation" not in declarations and "transition" not in declarations, selector


# --- the layout: what keeps the page from scrolling, and where the parts of the side column stay ------------------------


def test_the_page_cannot_be_made_taller_than_the_window_by_what_is_in_the_messages():
    rules = _merged_rules()

    # Each message holds a visually-hidden "who wrote this" label, which is positioned (out of the flow).
    assert rules[".visually-hidden"]["position"] == "absolute !important"
    # With no positioned box above it, the containing block of such a label is the page, and the label, at its
    # place in a long conversation, stretched the page by the length of the whole list (found in a real browser:
    # a blank page below the application). The scrolled list is therefore the containing block of its labels...
    assert rules[".messages"]["position"] == "relative" and rules[".messages"]["overflow-y"] == "auto"
    # ...and the application, exactly as tall as the window, holds whatever else sticks out.
    assert rules[".app"]["position"] == "relative" and rules[".app"]["overflow"] == "clip"
    assert rules[".app"]["height"] == "100dvh"


def test_the_shopping_pane_scrolls_inside_the_window_and_long_names_wrap():
    rules = _merged_rules()

    assert rules[".shopping-body"]["flex"] == "1"
    assert rules[".shopping-body"]["min-height"] == "0"
    assert rules[".shopping-body"]["overflow-y"] == "auto"
    assert rules[".shopping-content"]["max-width"] == "var(--recipe-column)"
    # A long product name or amount wraps inside its row: no horizontal scrolling.
    assert rules[".shop-check-text"]["overflow-wrap"] == "anywhere"
    assert ".shop-item-controls" in rules and rules[".shop-item-controls"]["flex-wrap"] == "wrap"
    # The three tabs share the desktop side column equally (one base .tab rule; the narrow
    # drawer's wrap rule comes later in the file).
    tab_rules = [declarations for selector, declarations in _rules() if selector == ".tab"]
    assert tab_rules[0]["flex"] == "1"


def test_a_mass_estimate_wraps_under_its_ingredient_at_every_width():
    rules = _merged_rules()

    # KH-F01-B2: the hint is drawn in the released B1.1 hint style, and a long conditional
    # assumption label wraps inside the ingredient line instead of widening the column.
    assert ".measure-hint" in rules
    assert rules[".recipe-mass-hint"]["overflow-wrap"] == "anywhere"


def test_the_side_column_keeps_its_top_and_its_foot_and_scrolls_the_list_between_them():
    rules = _merged_rules()

    assert rules[".sidebar"]["display"] == "flex" and rules[".sidebar"]["flex-direction"] == "column"
    assert rules[".conv-list"]["overflow-y"] == "auto" and rules[".conv-list"]["min-height"] == "0"
    assert rules[".telegram"]["flex"] == "none" and rules[".tabs"]["flex"] == "none"
    assert rules[".profile-open"]["flex"] == "none"
    html = ui.render_shell(telegram=True, email=True)
    # The tabs, the button for a new conversation and the list are in this order; Telegram
    # comes after them, and the profile's entry point closes the column.
    order = [
        html.index(marker)
        for marker in (
            'id="tab-chats"',
            'id="new-conversation"',
            'id="conversation-list"',
            'id="telegram"',
            'id="profile-open"',
        )
    ]
    assert order == sorted(order)


def test_the_profile_pane_and_the_large_text_size_wrap_instead_of_scrolling_sideways():
    rules = _merged_rules()

    # The pane scrolls down only: a long name, an address or a status badge wraps inside
    # its row at every width, including 320 px with the large size.
    assert rules[".profile-body"]["overflow-x"] == "hidden"
    assert rules[".profile-body"]["overflow-y"] == "auto"
    assert rules[".profile-body"]["min-height"] == "0"
    assert rules[".profile-content"]["max-width"] == "var(--recipe-column)"
    assert rules[".profile-method"]["flex-wrap"] == "wrap"
    assert rules[".profile-method-name"]["overflow-wrap"] == "anywhere"
    assert rules[".profile-method-address"]["overflow-wrap"] == "anywhere"
    # The compact view of the saved settings wraps a long name or value inside its row too.
    assert rules[".profile-value"]["flex-wrap"] == "wrap"
    assert rules[".profile-value dd"]["overflow-wrap"] == "anywhere"
    # The three tabs never break a label inside a word: the label's own width is the floor,
    # and the composer's field may shrink below its character width beside the send button.
    assert rules[".tab"]["min-width"] == "max-content"
    assert rules[".tab"]["white-space"] == "nowrap"
    assert rules[".tab"]["overflow-wrap"] == "normal"
    assert not re.search(r"\.tab\s*\{[^}]*overflow-wrap:\s*anywhere", CSS)
    assert rules[".composer-row textarea"]["min-width"] == "0"
    assert rules[".brand"]["overflow-wrap"] == "anywhere"
    # At the large size on a 320 px screen the top bar wraps instead of squeezing the
    # product's name into a column of single letters: the buttons share the first row
    # and the name is the full second row.
    large_topbar = rules['html[data-text-size="large"] .topbar']
    large_brand = rules['html[data-text-size="large"] .brand']
    assert large_topbar["flex-wrap"] == "wrap"
    assert large_brand["order"] == "3"
    assert large_brand["flex"] == "1 1 100%"
    assert large_brand["overflow-wrap"] == "normal"
    # The profile button says its pane is open (the tabs have the same kind of state).
    assert rules['.profile-open[aria-pressed="true"]']["background"] == "var(--green-dark)"


def test_the_three_section_labels_fit_the_side_column_on_one_line():
    """KH-PROFILE-01A-FIX-01: «Диалоги», «Избранное», «Покупки» on one line, at both sizes.

    The labels have no break point inside a word, so the only thing that keeps them on one
    line is room. A real-browser measurement is the budget (Chrome 156, Windows, the system
    font: the widest label is «Избранное», 80 px at the tab's 15.2 px semibold; at the large
    size the same label at 18.24 px is 96 px). The equal share of the desktop column must
    leave a margin over that at the normal root size and at the profile's 120%, because a
    fallback font may be slightly wider. The narrow drawer wraps whole buttons instead
    (asserted by its own later rule), so this budget is the desktop row's.
    """
    rules = _merged_rules()

    def rem(value: str) -> float:
        assert value.endswith("rem"), value
        return float(value[:-3])

    workspace = [declarations for selector, declarations in _rules() if selector == ".workspace"][0]
    sidebar = float(workspace["grid-template-columns"].split()[0].removesuffix("rem"))
    side_padding = 2 * rem(rules[".sidebar"]["padding"])
    gap = rem(rules[".tabs"]["gap"])
    tab_padding = 2 * rem(rules[".tab"]["padding"].split()[1])
    borders = 2 * float(re.search(r"([\d.]+)px", rules[".tab"]["border"]).group(1))

    def tab_content(root_px: float) -> float:
        share = (sidebar - side_padding - 2 * gap) / 3 * root_px
        return share - tab_padding * root_px - borders

    # Six percent of headroom over the measured label, at the normal and at the large root size.
    assert tab_content(16) >= 80 * 1.06, tab_content(16)
    assert tab_content(19.2) >= 96 * 1.06, tab_content(19.2)
    # Equal thirds on the desktop row.
    assert [declarations for selector, declarations in _rules() if selector == ".tab"][0]["flex"] == "1"
    # In the drawer the row wraps whole buttons, never a word: two equal tabs and the third
    # on its own line when three do not fit, all three in one row when they do.
    assert re.search(r"\.tabs\s*\{\s*flex-wrap:\s*wrap;", CSS)
    assert re.search(r"\.tab\s*\{\s*flex:\s*1 1 30%;", CSS)


def test_the_long_telegram_text_is_in_a_details_and_what_matters_at_a_glance_is_not():
    html = ui.render_shell(telegram=True, email=True)
    block = re.search(r'<details id="telegram-more"([^>]*)>(.*?)</details>', html, re.S)

    assert block is not None
    # The shell does not decide whether it is open: the script does, by the state of the account (below).
    assert not re.search(r"\bopen\b", block.group(1))
    assert re.search(r"<summary>[^<]+</summary>", block.group(2))
    assert 'id="telegram-privacy"' in block.group(2)
    for glance in ("telegram-title", "telegram-text", "telegram-notice", "telegram-connect", "telegram-disconnect", "telegram-confirm"):
        assert f'id="{glance}"' in html and f'id="{glance}"' not in block.group(2), glance
    # The script shows the expander only when the logic has something to put in it, and empties and closes it with the panel.
    assert "els.telegramMore.hidden = !panel.privacy" in APP
    assert "els.telegramMore.open = false" in APP


def test_the_long_telegram_text_is_open_until_the_account_is_linked_and_the_readers_choice_is_left_alone():
    # Open by default unless the panel says "linked"; set only when that default changes, so a redraw of the
    # panel (a code, a poll, the question about disconnecting) does not undo what the reader opened or closed.
    assert 'var openByDefault = panel.phase !== "linked";' in APP
    assert "if (openByDefault !== explanationOpen) {" in APP
    assert "els.telegramMore.open = openByDefault;" in APP
    assert "explanationOpen = null;" in APP
    # The text itself is the same as before: it is not shortened, nor made a separate consent.
    assert "Что происходит с данными" in ui.render_shell(telegram=True, email=True)


# --- PP-01-A2-3 WP-2: paired assets, generation and attachment reset --------------------------

def test_the_shell_and_every_script_carry_the_same_paired_asset_generation():
    import hashlib

    generation = ui.asset_generation()
    assert len(generation) == 32 and all(c in "0123456789abcdef" for c in generation)
    # The deterministic digest is over the scripts with their own generation lines
    # removed; whitespace-only lines do not affect it. WP-3 adds reader.js to the paired
    # set; it is loaded only when the Recipe Reader switch is on.
    names = ("identity.js", "storage.js", "reader.js", "chat-logic.js", "app.js")
    digest = hashlib.sha256()
    for name in names:
        text = (STATIC / name).read_text(encoding="utf-8")
        lines = [l for l in text.splitlines() if l.strip() and "var ASSET_GENERATION = " not in l]
        digest.update((name + "\n").encode("utf-8"))
        digest.update("\n".join(lines).encode("utf-8"))
        digest.update(b"\n")
    assert digest.hexdigest()[:32] == generation
    for name in names:
        text = (STATIC / name).read_text(encoding="utf-8")
        assert f'var ASSET_GENERATION = "{generation}";' in text, name
    html = ui.render_shell(telegram=True, email=True)
    assert f'data-asset-generation="{generation}"' in html
    for name in ("identity.js", "storage.js", "chat-logic.js", "app.js"):
        assert f'<script src="/static/{name}?v={generation}"></script>' in html, name
    assert f'<script src="/static/reader.js?v={generation}"></script>' not in html
    order = [html.index(f'<script src="/static/{name}?v={generation}"></script>') for name in ("identity.js", "storage.js", "chat-logic.js", "app.js")]
    assert order == sorted(order)
    reader_html = ui.render_shell(telegram=True, email=True, recipe_reader=True)
    reader_order = [
        reader_html.index(f'<script src="/static/{name}?v={generation}"></script>')
        for name in names
    ]
    assert reader_order == sorted(reader_order)
    # The published static names include the new modules.
    assert ui.ASSETS["identity.js"] == "text/javascript; charset=utf-8"
    assert ui.ASSETS["storage.js"] == "text/javascript; charset=utf-8"
    assert ui.ASSETS["reader.js"] == "text/javascript; charset=utf-8"


def test_the_page_removes_stale_attachment_dom_and_ignores_late_callbacks():
    app = code_of(APP)
    assert "function invalidateAttachmentDom()" in app
    assert "photoToken !== photoGeneration" in app
    assert "photo.suppressed === true" in app
    assert "photo.isConnected === false" in app
    assert "invalidateAttachmentDom();" in app
    assert "lastViewGeneration !== view.generation" in app
    # Audit F7: app.js's own generation constant is part of the paired validation.
    assert "ASSET_GENERATION === Logic.ASSET_GENERATION" in app
    # The photo element is built with the server's validated url and no continuity header.
    assert 'h("img", { class: "msg-photo", src: item.photo.url' in APP
    assert not re.search(r"attachments[^\n]*X-HH-Session-Continuity", app)
