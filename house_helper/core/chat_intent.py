"""Resolve bare chat turns when the text or conversation supplies a clear cue."""

import re
from difflib import get_close_matches
from typing import Any
from unicodedata import category, normalize

from house_helper.core.assistant_identity import ASSISTANT_NAME
from house_helper.core.ingredient_reference import MatchStatus, match_ingredient


INTENT_CLARIFICATION = "Уточни, пожалуйста, чем я могу помочь."

_WORDS = re.compile(r"[^\W_]+")
_BARE_RUSSIAN_WORD = re.compile(r"[а-я]{2,32}")
_KEYBOARD_ROWS = ("qwertyuiop", "asdfghjkl", "zxcvbnm", "йцукенгшщзхъ", "фывапролджэ", "ячсмитьбю")
_GREETINGS = ("привет", "приветик", "здравствуй", "здравствуйте", "здрасьте", "салют")
_SOCIAL_WORDS = frozenset(
    (
        "прив приветствую хай "
        "спасибо благодарю пожалуйста ок окей ага угу понятно ясно хорошо ладно "
        "понял поняла поняли понято принял приняла принято договорились согласен согласна "
        "конечно точно верно отлично замечательно здорово супер класс круто "
        "пока счастливо прощай прощайте увидимся услышимся бывай бывайте чао"
    ).split()
)
_SHORT_TOPICS = frozenset(
    (
        "рецепт рецепты рецептик меню идеи варианты ужин обед завтрак десерт гарнир "
        "замена хранение заморозка температура время пропорции порции граммы калории тесто "
        "покупки список помощь помоги подскажи посоветуй объясни рассчитай пересчитай "
        "суп борщ щи каша омлет салат рагу плов паста пицца гратен шарлотка сырники "
        "блины оладьи котлеты пельмени вареники запеканка брускетта суши "
        "яйцо яйца вода молоко масло картошка яблоки"
    ).split()
)
_REFERENCES = re.compile(
    r"(?:\d+|да|нет|давай(?:те)?|эт[аоу]|перв\w*|втор\w*|трет\w*|четверт\w*|"
    r"пят\w*|последн\w*|продолж\w*|повтори(?:те)?|подробнее|почему|зачем|"
    r"как|где|когда|сколько|дальше|еще|до|после|нов(?:ый|ая|ое|ые)|"
    r"коротк(?:ий|ая|ое|ие|ую|о)|короче|попроще|один|два|три|четыре|пять)"
)


def _words(text: str) -> list[str]:
    return _WORDS.findall(normalize("NFC", text).casefold().replace("\u0451", "е"))


def _is_keyboard_run(word: str) -> bool:
    return len(word) >= 4 and any(word in row or word[::-1] in row for row in _KEYBOARD_ROWS)


def needs_intent_clarification(messages: list[dict[str, Any]]) -> bool:
    """Clarify a bare fragment when neither the turn nor the visible dialog grounds it.

    A Russian word can stand on its own as a greeting, request or topic, or refer to
    something already mentioned. Phrases, other languages and multipart turns go
    through ordinary interpretation. Bare punctuation and keyboard runs also give
    the user a chance to clarify.
    """
    if not messages or messages[-1]["role"] != "user":
        return False
    current = messages[-1]["content"]
    if not isinstance(current, str):
        return False

    words = _words(current)
    if not words:
        punctuation = current.strip()
        return bool(punctuation) and all(
            category(symbol).startswith("P") for symbol in punctuation if not symbol.isspace()
        )
    if len(words) > 1:
        return all(_is_keyboard_run(word) for word in words)

    word = words[0]
    if (
        word in _SHORT_TOPICS
        or word in _SOCIAL_WORDS
        or word == ASSISTANT_NAME.casefold()
        or get_close_matches(word, _GREETINGS, n=1, cutoff=0.8)
        or _REFERENCES.fullmatch(word)
    ):
        return False

    for message in reversed(messages[:-1]):
        text = message["content"]
        if isinstance(text, str):
            prior_words = _words(text)
            # A user repeating the same opaque fragment does not ground it.
            if word in prior_words and (message["role"] == "assistant" or len(prior_words) > 1):
                return False

    return _is_keyboard_run(word) or (
        _BARE_RUSSIAN_WORD.fullmatch(word) is not None
        and match_ingredient(word).status is MatchStatus.UNRECOGNIZED
    )
