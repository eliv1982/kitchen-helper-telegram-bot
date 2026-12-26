"""Recognize literal recipe repeats and replay eligible recipe text."""

import re
from typing import Any

from house_helper.core.recipes import Recipe, validate_recipe


_REPEAT = re.compile(
    r"(?:(?:спасибо|благодарю)[\s!.]+)?(?:(?:а )?теперь )?(?:можно |можешь |можете )?"
    r"(?:(?P<repeat>повтори(?:те|ть)?) |"
    r"(?:покажи(?:те)?|показать|пришли(?:те)?|прислать|напиши(?:те)?|написать|дай(?:те)?|дать) )?"
    r"(?:мне )?(?:пожалуйста )?(?P<before>еще раз )?"
    r"(?:(?:этот|(?P<previous>тот же|тот самый|предыдущий|последний)) )?рецепт"
    r"(?: (?P<after>еще раз))?(?: (?:целиком|полностью|без изменений|дословно|как был))?"
    r"(?: пожалуйста)?[.!?…]*"
)

_HEADING_START = r"^[ \t]*(?:#{1,6}[ \t]+)?(?:\*\*)?"
_HEADING_END = r"(?:\*\*)?(?:[ \t]*:(?:\*\*)?|[ \t]*\r?$)"
_RECIPE_INGREDIENTS = re.compile(
    _HEADING_START + r"(?:ингредиенты|что понадобится)(?:[ \t]+(?:\([^\r\n)]*\)|на [^:\r\n*]+))?"
    + _HEADING_END,
    re.I | re.M,
)
_RECIPE_METHOD = re.compile(
    _HEADING_START + r"(?:приготовление|способ приготовления|как приготовить|как готовить|шаги)"
    + _HEADING_END,
    re.I | re.M,
)
_SERVING_COUNT = r"\d+(?:[ \t]*[–—-][ \t]*\d+)?"
_SERVINGS = re.compile(rf"\b{_SERVING_COUNT}[ \t]+порци[яиюй]\b", re.I)
_SERVINGS_LINE = re.compile(
    rf"(?:на[ \t]+)?(?P<phrase>{_SERVINGS.pattern})|порци[ийя]:[ \t]*{_SERVING_COUNT}", re.I
)
_TITLE_SERVINGS = re.compile(rf"[ \t]+\((?:на[ \t]+)?({_SERVINGS.pattern})\)$", re.I)
_TITLE_MARKUP = re.compile(r"^#{1,6}[ \t]+")
_INGREDIENT_LINE = re.compile(
    r"(?:[-*•][ \t]+)?(?P<name>.+?)(?:[ \t]+[–—-][ \t]+|:[ \t]+)(?P<amount>.+)"
)
_STEP_LINE = re.compile(r"(?:(?P<number>[1-9]\d*)[.)]|[-*•])[ \t]+(?P<step>.+)")

RECIPE_REPEAT_UNAVAILABLE = (
    "У меня нет полного предыдущего рецепта в доступной части разговора. "
    "Пришли его, и я смогу повторить."
)
RECIPE_REPEAT_CLARIFY = "Какой из предыдущих рецептов повторить?"
# The web chat appends this to a cut-off reply before storing it in history.
TRUNCATED_NOTE = (
    "\n\n…\n(Ответ получился слишком длинным и оборвался. "
    "Напишите «продолжи», чтобы получить остальное.)"
)


def is_literal_recipe_repeat(text: str) -> bool:
    """A request for the same recipe, with no change or additional task."""
    normalized = " ".join(text.lower().replace("\u0451", "е").replace(",", " ").split())
    # A bare dish or a bare request for a recipe does not ask for a repeat.
    match = _REPEAT.fullmatch(normalized)
    return match is not None and any(match.groupdict().values())


def plain_recipe_count(text: str) -> int:
    """Count ingredient-and-method pairs with content under both headings."""
    count = 0
    for section in _RECIPE_INGREDIENTS.split(text)[1:]:
        parts = _RECIPE_METHOD.split(section, maxsplit=1)
        if len(parts) == 2 and all(part.strip() for part in parts):
            count += 1
    return count


def repeat_text_from_history(messages: list[dict[str, Any]]) -> str | None:
    """Replay eligible assistant text from the caller's already-authorized history.

    A multipart request goes through the normal backend path. The web turn handles
    stored recipes and explicit Reader bindings before calling the backend.
    """
    if not messages or messages[-1]["role"] != "user":
        return None
    current = messages[-1]["content"]
    if not isinstance(current, str) or not is_literal_recipe_repeat(current):
        return None
    for message in reversed(messages[:-1]):
        text = message["content"]
        if message["role"] != "assistant" or not isinstance(text, str):
            continue
        count = plain_recipe_count(text)
        if count:
            if text.endswith(TRUNCATED_NOTE):
                return RECIPE_REPEAT_UNAVAILABLE
            return text if count == 1 else RECIPE_REPEAT_CLARIFY
    return RECIPE_REPEAT_UNAVAILABLE


def _unbold(line: str) -> str:
    if line.startswith("**") and line.endswith("**") and "**" not in line[2:-2]:
        return line[2:-2].strip()
    return line


def recipes_from_replayed_prose(text: str) -> tuple[Recipe, ...]:
    """Structure one eligible replay when its prose explicitly supplies the fields.

    The caller keeps the original text. An ambiguous layout or a missing required
    field leaves the replay as prose; an unstated serving count uses protocol null.
    """
    headings = list(_RECIPE_INGREDIENTS.finditer(text))
    if len(headings) != 1:
        return ()
    heading = headings[0]
    method = _RECIPE_METHOD.search(text, heading.end())
    if method is None:
        return ()

    header_servings = _SERVINGS.search(heading[0])
    serving_phrases = [header_servings[0]] if header_servings is not None else []
    title_lines = [line.strip() for line in text[:heading.start()].splitlines() if line.strip()]
    servings_line = _SERVINGS_LINE.fullmatch(_unbold(title_lines[-1])) if title_lines else None
    if servings_line is not None:
        title_lines.pop()
        serving_phrases.append(servings_line["phrase"] or servings_line[0])
    if not title_lines:
        return ()
    title = _unbold(_TITLE_MARKUP.sub("", title_lines[-1]))
    title_servings = _TITLE_SERVINGS.search(title)
    if title_servings is not None:
        title = title[:title_servings.start()]
        serving_phrases.append(title_servings[1])
    if len({phrase.casefold() for phrase in serving_phrases}) > 1:
        return ()
    servings = serving_phrases[0] if serving_phrases else None
    if re.search(r"[.!?…:;]$|^(?:[-*•]|\d+[.)])[ \t]+", title):
        return ()

    ingredients = []
    for line in text[heading.end():method.start()].splitlines():
        line = line.strip()
        if not line:
            continue
        item = _INGREDIENT_LINE.fullmatch(_unbold(line))
        if item is None:
            return ()
        ingredients.append({
            "name": _unbold(item["name"].strip()),
            "amount": _unbold(item["amount"].strip()),
        })

    steps = []
    blank_line = False
    method_lines = iter(text[method.end():].splitlines())
    for line in method_lines:
        line = line.strip()
        if not line:
            blank_line = True
            continue
        step = _STEP_LINE.fullmatch(line)
        if step is None:
            # A separate paragraph after the list is conversation, kept in the replay text.
            if steps and blank_line and not any(
                _STEP_LINE.fullmatch(rest.strip()) for rest in method_lines
            ):
                break
            return ()
        if step["number"] is not None and step["number"] != str(len(steps) + 1):
            return ()
        steps.append(step["step"])
        blank_line = False

    try:
        return (validate_recipe(0, title, servings, ingredients, steps),)
    except ValueError:
        return ()
