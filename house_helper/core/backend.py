"""The boundary between the chat core and the AI provider.

The core talks to a ChatBackend and nothing else, so it can be exercised
offline with a fake. OpenAIBackend is the legacy Telegram adapter over api_client.
The web adapter uses explicit settings in core.openai_chat.

The Telegram adapter reaches api_client.get_chat_response through the module
attribute on every provider call, so replacing it at runtime keeps working.

api_client is imported when the adapter first runs, not when this module is
imported: it pulls in config, which reads the .env file at import time, and
merely importing the chat core (ChatService, the backend contract, the errors
below) must not load provider configuration. The same goes for the openai SDK
itself: its exception classes are imported on first use too, so that the web
process, which imports the contract and the errors from here, loads neither the
SDK nor the Telegram-side provider layer just by starting.
"""

from dataclasses import dataclass
from typing import Any, Protocol

from house_helper.core.identity import ConversationKey
from house_helper.core.recipe_requests import (
    RECIPE_INTENT_CLARIFY,
    is_plain_recipe,
    recipe_intent_context,
    repeat_text_from_history,
)
from house_helper.core.recipes import Recipe


class BackendError(Exception):
    """The backend failed in a way the application recognizes.

    Raised as-is for a provider API failure with no more specific kind. The
    subclasses below are the specific kinds.
    """


class BackendRateLimitedError(BackendError):
    """The provider is rate limiting requests."""


class BackendConnectionError(BackendError):
    """The provider could not be reached: a connection failure or a timeout."""


class BackendEmptyResponseError(BackendError):
    """The provider answered, but the response is missing, empty or unusable."""


class BackendContextLimitError(BackendError):
    """The provider refused the request because the input is over its context limit.

    Raised only for a *confirmed*, structured context-limit refusal (PP-01-A2-1). The
    web backend sets it from the provider's own machine-readable error code on a 400,
    never from prose and never from every 400: an unknown failure stays a plain
    BackendError. A bound execution treats it as a deterministic, non-retryable refusal;
    anything else keeps its existing retry behaviour."""


@dataclass(frozen=True)
class BackendReply:
    """What a backend returns for one request.

    `truncated` is True when the provider stopped because the answer reached the
    length cap, so `text` ends mid-thought. Only a backend that can tell sets it;
    the default (False) is what every other one means.

    `recipes` are the validated structured recipes of the same answer, in its
    order. A backend parses the provider's own output before it renders `text`
    (see StandaloneOpenAIBackend); `text` is always the plain rendering a person
    may read, with no protocol markers, and the recipes are never extracted from
    it afterwards. Empty when the backend does not speak the protocol or the
    answer carried none.
    """

    text: str
    usage: dict[str, int] | None = None
    truncated: bool = False
    recipes: tuple[Recipe, ...] = ()


class ChatBackend(Protocol):
    """Anything that can answer a conversation.

    `messages` is the conversation so far, user and assistant turns only,
    ending with the pending user message; the system prompt is the backend's
    own business. A message's content is a string, or (the web chat only, for a
    message that came with a photo) a list of parts, {"type": "text", "text": str}
    and {"type": "image", "content_type": str, "data": bytes}: a backend that
    cannot show a picture is never given one. `conversation` names the conversation being answered, on
    whatever channel it lives; it and `context_len` are carried over from the
    current call as-is and only label the backend's log lines.

    Recognized failures are raised as BackendError subclasses. Anything else,
    cancellation included, must propagate untouched.
    """

    async def complete(
        self,
        messages: list[dict[str, Any]],
        *,
        conversation: ConversationKey,
        context_len: int,
    ) -> BackendReply: ...


def _log_label(conversation: ConversationKey) -> str:
    """The name a conversation is logged under, e.g. "telegram:39" or "web:39".

    Channel-qualified, so the same subject on two channels never looks like one
    conversation in the logs. A label for reading logs only: the key itself
    stays the conversation's identity.
    """
    return f"{conversation.channel}:{conversation.subject}"


class OpenAIBackend:
    """ChatBackend backed by api_client.get_chat_response.

    The failure kinds follow the order in which they were always checked, and
    the original exception stays attached as __cause__.
    """

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        conversation: ConversationKey,
        context_len: int,
    ) -> BackendReply:
        repeated = repeat_text_from_history(messages)
        if repeated is not None:
            return BackendReply(text=repeated)

        # Deferred on purpose, see the module docstring.
        import api_client
        from openai import APIConnectionError, APIError, APITimeoutError, RateLimitError

        filtered = recipe_intent_context(messages)
        isolated = filtered is not messages
        try:
            text, usage = await api_client.get_chat_response(
                filtered,
                user_id=_log_label(conversation),
                context_len=len(filtered) if isolated else context_len,
            )
        except RateLimitError as exc:
            raise BackendRateLimitedError("OpenAI rate limit exceeded") from exc
        except (APITimeoutError, APIConnectionError) as exc:
            raise BackendConnectionError("OpenAI could not be reached") from exc
        except api_client.InvalidResponseError as exc:
            raise BackendEmptyResponseError("OpenAI response is unusable") from exc
        except APIError as exc:
            raise BackendError("OpenAI API error") from exc
        if isolated and is_plain_recipe(text):
            text = RECIPE_INTENT_CLARIFY
        return BackendReply(text=text, usage=usage)
