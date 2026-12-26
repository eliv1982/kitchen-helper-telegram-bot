"""Recognize literal recipe repeats and ground short replies in the current turn."""

import re
from typing import Any


_REPEAT = re.compile(
    r"(?:(?:спасибо|благодарю)[\s!.]+)?(?:(?:а )?теперь )?(?:можно |можешь |можете )?"
    r"(?:(?P<repeat>повтори(?:те|ть)?) |"
    r"(?:покажи(?:те)?|показать|пришли(?:те)?|прислать|напиши(?:те)?|написать|дай(?:те)?|дать) )?"
    r"(?:мне )?(?:пожалуйста )?(?P<before>еще раз )?"
    r"(?:(?:этот|(?P<previous>тот же|тот самый|предыдущий|последний)) )?рецепт"
    r"(?: (?P<after>еще раз))?(?: (?:целиком|полностью|без изменений|дословно|как был))?"
    r"(?: пожалуйста)?[.!?…]*"
)

_INGREDIENTS = re.compile(r"^\s*(?:ингредиенты\b|что понадобится\b)", re.I | re.M)
_METHOD = re.compile(r"^\s*(?:приготовление\b|как приготовить\b|как готовить\b)", re.I | re.M)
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
_WORDS = re.compile(r"[^\W_]+")
_SHORT_REFERENCES = re.compile(
    r"(?:\d+|да|нет|давай(?:те)?|эт[аоу]|перв\w*|втор\w*|трет\w*|четверт\w*|"
    r"пят\w*|последн\w*|продолж\w*|повтори(?:те)?|подробнее|почему)"
)

RECIPE_REPEAT_UNAVAILABLE = (
    "У меня нет полного предыдущего рецепта в доступной части разговора. "
    "Пришли его, и я смогу повторить."
)
RECIPE_REPEAT_CLARIFY = "Какой из предыдущих рецептов повторить?"
RECIPE_INTENT_CLARIFY = "Уточни, пожалуйста, чем я могу помочь."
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


def is_plain_recipe(text: str) -> bool:
    """Recognize recipe-like prose for the short-turn intent guard."""
    ingredients = _INGREDIENTS.search(text)
    if ingredients is None:
        return False
    method = _METHOD.search(text, ingredients.end())
    return method is not None and bool(text[method.end():].lstrip(" :\t\r\n"))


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


def recipe_intent_context(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep recipe history from supplying the intent of an unanchored one-word turn.

    An ordinal, a continuation, or a word in the immediate reply can be a real reference.
    Multipart turns already carry an explicit attachment or Reader context.
    """
    if len(messages) < 2 or messages[-1]["role"] != "user":
        return messages
    current = messages[-1]["content"]
    if not isinstance(current, str):
        return messages
    words = _WORDS.findall(current.lower().replace("\u0451", "е"))
    if len(words) > 1 or (words and _SHORT_REFERENCES.fullmatch(words[0])):
        return messages
    replies = [
        message["content"]
        for message in reversed(messages[:-1])
        if message["role"] == "assistant" and isinstance(message["content"], str)
    ]
    if not any(is_plain_recipe(reply) for reply in replies):
        return messages
    if words and words[0] in _WORDS.findall(replies[0].lower().replace("\u0451", "е")):
        return messages
    return messages[-1:]
