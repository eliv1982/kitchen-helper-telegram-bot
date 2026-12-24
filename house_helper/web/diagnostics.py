"""What the chat API says when something goes wrong, and how it is traced.

Every error the chat API answers is one of the entries of CATALOGUE: a stable code
(the client's contract: it never changes wording), the HTTP status, a message in
Russian that is fixed text (nothing from the request, from an exception or from the
provider is ever put into it), and whether trying the same thing again can help. The
two PP-01-A2-3 U-17 continuity refusals are kept apart in CONTINUITY_CATALOGUE
(exact/continuity-only; CATALOGUE remains the unchanged legacy/string-v1 surface). The
body is

    {"detail": <code>, "message": <Russian text>, "retryable": <bool>,
     "correlation_id": <id>}

(`detail` as in the other endpoints of this application), plus `retry_after_seconds`
where waiting is the advice, and `user_message_id` for a failure after the message was
stored, so the page can mark it and offer to send it again.

Correlation ids. Every request to the chat API gets a new id from the SERVER
(new_correlation_id): 64 random bits, "hh-" and 16 hex digits, short enough to read
off a screenshot. It is in the response header X-Correlation-ID, in the body of every
error, and in the log line that describes the error, so a person who reports "hh-..."
can be matched to what the server saw. A value the client sends (an X-Correlation-ID
header of its own, or anything else) is never read: a client-chosen id could collide
with, or impersonate, another request's.

The log line (log_error) holds the id, the code, the HTTP status, the route (the
template, not the URL: no identifier in it) and a diagnostic category: the NAME of an
exception class, or a fixed word. Never an exception's message (SQLAlchemy's and the
provider's contain statement parameters, text of the request and credentials), never
a traceback, never what the user wrote or the assistant answered.
"""

import logging
import secrets
from dataclasses import dataclass
from typing import Any, Optional

from fastapi.responses import JSONResponse

CORRELATION_HEADER = "X-Correlation-ID"

logger = logging.getLogger("house_helper.web.chat")


def new_correlation_id() -> str:
    return "hh-" + secrets.token_hex(8)


@dataclass(frozen=True)
class ErrorSpec:
    status: int
    message: str
    retryable: bool


def _spec(status: int, message: str, retryable: bool = False) -> ErrorSpec:
    return ErrorSpec(status, message, retryable)


CATALOGUE: dict[str, ErrorSpec] = {
    # The request itself
    "invalid_request": _spec(400, "Запрос не удалось разобрать."),
    "unsupported_media_type": _spec(415, "Запрос должен быть в формате JSON."),
    "request_too_large": _spec(413, "Запрос слишком большой."),
    "forbidden_origin": _spec(403, "Запрос отклонен: он пришел не с нашего сайта."),
    "idempotency_key_required": _spec(
        400, "Не удалось отправить сообщение: у запроса нет ключа. Обновите страницу и попробуйте еще раз."
    ),
    "invalid_idempotency_key": _spec(
        400, "Не удалось отправить сообщение: ключ запроса некорректен. Обновите страницу и попробуйте еще раз."
    ),
    "empty_message": _spec(400, "Сообщение не должно быть пустым."),
    "invalid_message_text": _spec(400, "В сообщении есть недопустимые символы."),
    "empty_title": _spec(400, "Название не может быть пустым."),
    "title_too_long": _spec(400, "Название слишком длинное: максимум 200 символов."),
    "invalid_title": _spec(
        400, "В названии есть недопустимые символы: переносы строк и управляющие символы запрещены."
    ),
    "message_too_long": _spec(
        400, "Сообщение слишком длинное (максимум {max_length} символов). Сократите его и отправьте снова."
    ),
    "invalid_query": _spec(400, "Параметры запроса указаны неверно."),
    "invalid_display_name": _spec(
        400,
        "Имя должно быть непустым, не длиннее 200 символов и без невидимых или управляющих символов.",
    ),
    "invalid_text_size": _spec(
        400, "Не удалось сохранить размер текста. Выберите «Обычный» или «Крупный»."
    ),
    "invalid_measure": _spec(
        400,
        "Укажите объем целым числом в миллилитрах: стакан — от 50 до 1000, "
        "чайная ложка — от 1 до 20, столовая ложка — от 5 до 50.",
    ),
    # PP-01-A2-3 WP-1: the exact identity protocol.
    "invalid_identity_format": _spec(400, "Формат идентификаторов указан неверно."),
    "unsupported_identity_format": _spec(
        400, "Этот формат идентификаторов не поддерживается."
    ),
    "identity_guard_required": _spec(
        400, "В запросе нет обязательного признака формата идентификаторов."
    ),
    # Who and what
    "not_authenticated": _spec(401, "Войдите в аккаунт, чтобы продолжить."),
    "session_mismatch": _spec(409, "Сессия не совпадает с ожидаемым аккаунтом."),
    "conversation_not_found": _spec(404, "Диалог не найден."),
    "message_not_found": _spec(404, "Этот ответ не найден: возможно, он уже удален."),
    "turn_not_found": _spec(
        404, "Сведения об этом запросе недоступны: возможно, он уже удален."
    ),
    "favorite_not_found": _spec(404, "Этого рецепта нет в избранном."),
    "recipe_not_found": _spec(404, "В этом ответе нет такого рецепта."),
    # PP-01-A2-1: the durable recipe context of a message.
    "recipe_reference_required": _spec(
        400,
        "Для вопроса по рецепту нужна ссылка на рецепт. Обновите страницу и попробуйте еще раз.",
    ),
    "recipe_bound_key_required": _spec(
        400,
        "Не удалось отправить вопрос по рецепту: нужен ключ запроса для рецепта. Обновите страницу и попробуйте еще раз.",
    ),
    "recipe_binding_conflict": _spec(
        409, "Этот ключ запроса уже связан с другим рецептом. Отправьте вопрос заново."
    ),
    "recipe_consent_required": _spec(
        409, "Этот рецепт был до сброса контекста. Подтвердите, что хотите использовать его в этом вопросе."
    ),
    "recipe_consent_stale": _spec(
        409, "Контекст диалога изменился. Подтвердите использование рецепта заново."
    ),
    "recipe_authorization_expired": _spec(
        409, "Контекст диалога был сброшен после этого вопроса. Отправьте вопрос заново."
    ),
    "recipe_source_unavailable": _spec(
        409, "Выбранный рецепт больше недоступен. Откройте его заново и задайте вопрос."
    ),
    "recipe_context_limit": _spec(
        409,
        "Ответ не помещается в контекст помощника вместе с рецептом. Сократите вопрос или выберите другой рецепт.",
    ),
    "recipe_reader_disabled": _spec(
        409, "Вопросы по рецепту сейчас недоступны."
    ),
    "recipe_boundary_unrepresentable": _spec(
        409,
        "Контекст диалога слишком длинный для вопросов по рецепту. Начните новый диалог.",
    ),
    "favorite_conflict": _spec(
        409, "Этот рецепт уже изменен. Обновите страницу и повторите."
    ),
    "favorites_full": _spec(
        409, "В избранном набралось максимальное число рецептов. Уберите ненужные, чтобы добавить новый."
    ),
    "shopping_list_not_found": _spec(404, "Список покупок не найден."),
    "shopping_list_item_not_found": _spec(404, "Этого пункта нет в списке покупок."),
    "shopping_list_completed": _spec(
        409, "Список покупок завершен. Откройте его, чтобы изменить."
    ),
    "shopping_lists_full": _spec(
        409,
        "Сохранено максимальное число списков покупок. Удалите ненужный, чтобы сохранить новый.",
    ),
    "shopping_list_items_full": _spec(
        409,
        "В списке покупок максимальное число пунктов. Удалите ненужный, чтобы добавить новый.",
    ),
    "shopping_list_key_reused": _spec(
        409, "Этот ключ запроса уже использован для другого списка покупок. Сохраните список заново."
    ),
    "shopping_list_deleted": _spec(
        409, "Этот список покупок уже удален. Сохраните новый список."
    ),
    "attachment_not_found": _spec(404, "Фото не найдено: возможно, оно уже удалено."),
    "attachment_unusable": _spec(
        409, "Это фото нельзя прикрепить: оно уже использовано или устарело. Отправьте его заново."
    ),
    "telegram_unavailable": _spec(503, "Подключение Telegram сейчас недоступно."),
    "telegram_already_linked": _spec(
        409, "Telegram уже подключен. Сначала отключите его, чтобы подключить другой аккаунт."
    ),
    # Idempotency and concurrency
    "idempotency_key_reused": _spec(
        409, "Этот ключ запроса уже использован для другого сообщения. Отправьте сообщение заново."
    ),
    "conversation_busy": _spec(
        409,
        "В этом диалоге еще готовится предыдущий ответ. Подождите немного и повторите.",
        retryable=True,
    ),
    "turn_in_progress": _spec(409, "Ответ на это сообщение еще готовится. Подождите немного.", retryable=True),
    "turn_superseded": _spec(
        409,
        "Это сообщение уже нельзя повторить: в диалоге появились новые. Отправьте его заново как новое.",
    ),
    "idempotency_key_unusable": _spec(
        409, "Этот запрос больше нельзя повторить. Отправьте сообщение заново."
    ),
    # The assistant
    "provider_rate_limited": _spec(
        503, "Сейчас слишком много запросов к помощнику. Подождите немного и попробуйте снова.", True
    ),
    "provider_unreachable": _spec(
        502, "Не удалось связаться с помощником. Попробуйте еще раз чуть позже.", True
    ),
    "provider_timeout": _spec(504, "Помощник слишком долго готовил ответ. Попробуйте еще раз.", True),
    "provider_empty_response": _spec(
        502,
        "Помощник вернул пустой ответ. Попробуйте переформулировать вопрос или повторить позже.",
        True,
    ),
    "provider_error": _spec(
        502, "Помощник сейчас не может ответить. Попробуйте еще раз чуть позже.", True
    ),
    "interrupted": _spec(
        503, "Работа над ответом была прервана. Отправьте сообщение еще раз.", True
    ),
    "chat_unavailable": _spec(503, "Помощник сейчас недоступен."),
    # The service
    "service_unavailable": _spec(
        503, "Сервис временно недоступен. Попробуйте еще раз чуть позже.", True
    ),
    "internal_error": _spec(500, "Что-то пошло не так. Попробуйте еще раз чуть позже.", True),
}

# PP-01-A2-3 U-17 (Contract §5.2-§5.3): the two continuity-protocol refusals belong to
# the exact/continuity catalogue only and are deliberately NOT added to the legacy
# formal wire catalogue above (CATALOGUE stays the unchanged legacy/string-v1 surface).
# Neither has retry fields: `continuity_unavailable` is retryable but emits no
# retry_after_seconds and no Retry-After header.
CONTINUITY_CATALOGUE: dict[str, ErrorSpec] = {
    "session_continuity_mismatch": _spec(
        409, "Сессия изменилась. Обновите страницу."
    ),
    "continuity_unavailable": _spec(
        503, "Проверка сессии сейчас недоступна. Попробуйте еще раз чуть позже.", True
    ),
}

# Every code an ApiError may carry; the legacy catalogue itself is untouched.
_ALL_CATALOGUE: dict[str, ErrorSpec] = {**CATALOGUE, **CONTINUITY_CATALOGUE}

# Seconds, for the codes where the advice is to wait and ask again.
RETRY_AFTER_SECONDS: dict[str, int] = {
    "conversation_busy": 5,
    "turn_in_progress": 5,
    "provider_rate_limited": 30,
}


class ApiError(Exception):
    """A failure with a code of the CATALOGUE.

    `category` is the diagnostic word for the log (an exception class name or a fixed
    word); `user_message_id` is set when the user's message had been stored before the
    failure. `logged` tells the route wrapper that the failure has been written to the
    log already, with the correlation id it was given.
    """

    def __init__(
        self,
        code: str,
        *,
        category: Optional[str] = None,
        user_message_id: Optional[int] = None,
        context: Optional[dict[str, Any]] = None,
        extra_body: Optional[dict[str, Any]] = None,
        **format_values: Any,
    ) -> None:
        super().__init__(code)
        if code not in _ALL_CATALOGUE:
            raise KeyError(code)
        self.code = code
        self.category = category
        self.user_message_id = user_message_id
        self.context = context or {}
        # Server-made values the client needs for a specific code (the current reset
        # boundary of a recipe-consent challenge). Never request or exception text.
        self.extra_body = extra_body or {}
        self.format_values = format_values
        self.logged = False

    @property
    def spec(self) -> ErrorSpec:
        return _ALL_CATALOGUE[self.code]

    @property
    def message(self) -> str:
        return self.spec.message.format(**self.format_values)


# The frozen M string-identity domain (Contract §2.1). It is used here only to decide
# whether the *optional* accepted-error `user_message_id` is representable in exact mode.
# An unrepresentable value is omitted; it is never stringified, replaced with another
# value, or allowed to replace the original public error.
_M_IDENTITY_MIN = 1
_M_IDENTITY_MAX = 9223372036854775807


def _representable_m_identity(value: Any) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, int)
        and _M_IDENTITY_MIN <= value <= _M_IDENTITY_MAX
    )


def error_body(
    error: ApiError, correlation_id: str, *, exact: bool = False
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "detail": error.code,
        "message": error.message,
        "retryable": error.spec.retryable,
        "correlation_id": correlation_id,
    }
    retry_after = RETRY_AFTER_SECONDS.get(error.code)
    if retry_after is not None:
        body["retry_after_seconds"] = retry_after
    if error.user_message_id is not None:
        # PP-01-A2-3: the message identity is a canonical M string in exact mode; the
        # legacy surface keeps the JSON number it always sent. The member is optional
        # (Contract §3.6, §5.3 / AC-23): in exact mode an unrepresentable stored value is
        # omitted rather than stringified, while the original status, code, retry semantics
        # and every other valid field are preserved (RA02-01).
        if not exact:
            body["user_message_id"] = error.user_message_id
        elif _representable_m_identity(error.user_message_id):
            body["user_message_id"] = str(error.user_message_id)
    for name, value in error.extra_body.items():
        if exact and name == "reset_boundary":
            body[name] = str(value)  # B is a canonical string in exact mode
        else:
            body[name] = value
    return body


def error_response(
    error: ApiError, correlation_id: str, headers: dict[str, str], *, exact: bool = False
) -> JSONResponse:
    extra = dict(headers)
    retry_after = RETRY_AFTER_SECONDS.get(error.code)
    if retry_after is not None:
        extra["Retry-After"] = str(retry_after)
    return JSONResponse(
        error_body(error, correlation_id, exact=exact),
        status_code=error.spec.status,
        headers=extra,
    )


def log_error(error: ApiError, correlation_id: str, route: str) -> None:
    """One line about a failed request; see the module docstring for what is in it."""
    spec = error.spec
    if error.code == "chat_unavailable" or error.code in _NOTEWORTHY:
        level = logging.WARNING  # a missing configuration; probing
    elif spec.status >= 500:
        level = logging.ERROR
    else:
        level = logging.INFO
    # The context holds only values the server made itself or validated (a conversation
    # id that parsed as a UUID, an attempt number): nothing the client typed.
    context = "".join(f" {name}={value}" for name, value in error.context.items())
    logger.log(
        level,
        "Chat request failed: correlation_id=%s code=%s status=%d route=%s category=%s%s",
        correlation_id,
        error.code,
        spec.status,
        route,
        error.category or "-",
        context,
    )
    error.logged = True


# 4xx answers worth a warning rather than an info line: someone tried something that
# looks like probing, not a typo.
_NOTEWORTHY = frozenset({"forbidden_origin", "idempotency_key_reused"})
