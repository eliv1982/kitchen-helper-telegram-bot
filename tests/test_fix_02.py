"""Offline FIX-02 regressions with synthetic recipes and a fake provider."""

from datetime import timedelta

import pytest

from house_helper.core.backend import BackendReply, OpenAIBackend
from house_helper.core.chat_intent import INTENT_CLARIFICATION
from house_helper.core.chat_service import ChatService
from house_helper.core.identity import ConversationKey
from house_helper.core.openai_chat import StandaloneOpenAIBackend
from house_helper.core.recipe_requests import (
    RECIPE_REPEAT_CLARIFY,
    RECIPE_REPEAT_UNAVAILABLE,
    TRUNCATED_NOTE,
)
from house_helper.core.recipes import Ingredient, Recipe, render_recipe
from house_helper.persistence.models import Message, MessageRecipe
from house_helper.web.telegram_chat import HELP
from tests.chat_support import ScriptedBackend, chat_app
from tests.telegram_support import MOTHER, save_buttons, telegram_app
from tests.test_openai_chat import SETTINGS, FakeClient, complete, response
from tests.test_recipe_context_pp01_a2_1 import _reset, _send, bound_body
from tests.test_web_structured_recipes import block

pytestmark = pytest.mark.asyncio

GRATIN = Recipe(
    index=0,
    title="Гратен из пастернака",
    servings="3 порции",
    ingredients=(Ingredient("Пастернак", "420 г"), Ingredient("Сливки 20%", "125 мл")),
    steps=("Запекай под фольгой 27 минут при 175 °C.", "Дай постоять 13 минут без фольги."),
)
PORRIDGE = Recipe(
    index=1,
    title="Каша из полбы",
    servings="2 порции",
    ingredients=(Ingredient("Полба", "180 г"), Ingredient("Вода", "420 мл")),
    steps=("Промой крупу.", "Вари 40 минут, затем укутай на 10 минут."),
)
ORIGINAL = render_recipe(GRATIN) + "\n\nИспользуй только жаропрочную форму."
PROSE_RECIPE = "Для этого блюда нужна жаропрочная форма.\n\n" + ORIGINAL.replace(
    GRATIN.servings, "\n" + GRATIN.servings
)
OTHER = render_recipe(PORRIDGE)
RAW_RECIPE = block({
    "title": GRATIN.title,
    "servings": GRATIN.servings,
    "ingredients": [{"name": "Пастернак", "amount": "420 г"}],
    "steps": list(GRATIN.steps),
})


def conversation_with(recipe_text, current):
    return [
        {"role": "user", "content": "Расскажи, как это приготовить."},
        {"role": "assistant", "content": recipe_text},
        {"role": "user", "content": current},
    ]


@pytest.mark.parametrize(
    ("source", "current"),
    [
        (ORIGINAL, "Фружва"),
        (OTHER, "Щмпло?"),
        (OTHER, "…"),
        ("Можно уточнить вопрос?", "Влптш"),
        (None, "Фвапрл"),
        (None, "asdf qwerty"),
    ],
)
@pytest.mark.parametrize("protocol", [False, True])
async def test_unresolved_short_turn_gets_a_neutral_reply_without_the_provider(source, current, protocol):
    client = FakeClient(AssertionError("an unresolved fragment reached the provider"))
    backend = StandaloneOpenAIBackend(SETTINGS, client=client, recipe_protocol=protocol)
    messages = (
        conversation_with(source, current) if source is not None
        else [{"role": "user", "content": current}]
    )
    assert await complete(backend, messages) == BackendReply(text="Уточни, пожалуйста, чем я могу помочь.")
    assert client.calls == []


@pytest.mark.parametrize("current", [
    "Второе", "2", "Пастернак", "Фольга?", "При какой температуре?", "На 5 порций",
    "Рецепт", "Сырники?", "Яйца", "Гречка", "Сколько?", "Что купить?", "Привет!", "Првиет!", "Спасибо", "👋",
])
async def test_short_requests_greetings_and_current_references_keep_history(current):
    client = FakeClient()
    history = conversation_with(ORIGINAL + "\nФольга замедляет подрумянивание.", current)
    reply = await complete(StandaloneOpenAIBackend(SETTINGS, client=client), history)
    assert reply.text == "Сварите яйца."
    assert client.calls[0]["messages"][1:] == history


@pytest.mark.parametrize("current", ["Рецепт", "Брускетта?", "Яйца", "Привет!", "Hello!", "Carbonara?"])
async def test_short_requests_and_greetings_work_without_history(current):
    client = FakeClient()
    messages = [{"role": "user", "content": current}]
    await complete(StandaloneOpenAIBackend(SETTINGS, client=client), messages)
    assert client.calls[0]["messages"][1:] == messages


@pytest.mark.parametrize("current", [
    "Хорошо.", "ЛАДНО!", "Окей", "Ага", "Угу", "Понял.", "Поняла", "Принято",
    "Договорились", "Отлично!", "Пока!", "Счастливо", "Увидимся", "До свидания!",
])
@pytest.mark.parametrize("with_history", [False, True])
async def test_acknowledgments_and_farewells_keep_the_normal_reply(current, with_history):
    messages = (
        conversation_with(ORIGINAL, current) if with_history
        else [{"role": "user", "content": current}]
    )
    client = FakeClient(response("Хорошего дня!"))
    reply = await complete(StandaloneOpenAIBackend(SETTINGS, client=client), messages)

    assert reply.text == "Хорошего дня!"
    (call,) = client.calls
    assert call["messages"][1:] == messages


async def test_legacy_telegram_adapter_clarifies_before_the_provider_and_keeps_context(monkeypatch):
    calls = []

    async def fake(messages, **kwargs):
        calls.append(messages)
        return "Привет!", None

    monkeypatch.setattr("api_client.get_chat_response", fake)
    backend = OpenAIBackend()
    ambiguous = conversation_with(ORIGINAL, "Фружва")
    assert await complete(backend, ambiguous) == BackendReply(text=INTENT_CLARIFICATION)
    assert calls == []

    greeting = conversation_with(ORIGINAL, "Првиет!")
    assert (await complete(backend, greeting)).text == "Привет!"
    assert calls == [greeting]

    repeated = await complete(backend, conversation_with(ORIGINAL, "Можешь повторить рецепт?"))
    assert repeated.text == ORIGINAL
    assert calls == [greeting]


async def test_web_stores_neutral_clarification_and_keeps_earlier_context(tmp_path):
    client = FakeClient(response(RAW_RECIPE))
    backend = StandaloneOpenAIBackend(SETTINGS, client=client, recipe_protocol=True)
    async with chat_app(tmp_path, backend, structured_recipes=True) as chat:
        conversation = await chat.create()
        original = await chat.send(conversation, "Как запечь пастернак?", "original")
        clarified = await chat.send(conversation, "Фружва?", "ambiguous")
        retried = await chat.send(conversation, "Фружва?", "ambiguous")
        clarified_again = await chat.send(conversation, "Фружва?", "ambiguous-again")

        assert original.status_code == clarified.status_code == clarified_again.status_code == 201
        assert retried.status_code == 200
        message = clarified.json()["assistant_message"]
        assert message["text"] == clarified_again.json()["assistant_message"]["text"] == INTENT_CLARIFICATION
        assert not message.get("recipes")
        assert retried.json()["assistant_message"] == message
        assert len(client.calls) == 1

        client.outcome = response("Да, подойдет пергамент.")
        follow_up = await chat.send(conversation, "Пастернак?", "follow-up")

    assert follow_up.json()["assistant_message"]["text"] == "Да, подойдет пергамент."
    assert client.calls[1]["messages"][2]["content"] == original.json()["assistant_message"]["text"]


async def test_linked_telegram_delivers_neutral_clarification_after_a_recipe(tmp_path):
    client = FakeClient(response(RAW_RECIPE))
    backend = StandaloneOpenAIBackend(SETTINGS, client=client, recipe_protocol=True)
    async with telegram_app(tmp_path, backend, structured_recipes=True) as telegram:
        await telegram.pair()
        await telegram.deliver(MOTHER, "Как запечь пастернак?")
        assert save_buttons(telegram.bot.sent[-1])

        await telegram.deliver(MOTHER, "Шмвор?")
        assert telegram.bot.texts(MOTHER)[-1] == INTENT_CLARIFICATION
        assert not save_buttons(telegram.bot.sent[-1])

    assert len(client.calls) == 1


async def test_legacy_telegram_repeat_uses_only_the_current_dialog_history(monkeypatch):
    async def fake(*args, **kwargs):
        return ORIGINAL, None

    monkeypatch.setattr("api_client.get_chat_response", fake)
    service = ChatService(OpenAIBackend())
    current = ConversationKey("telegram", "current")
    other = ConversationKey("telegram", "other")
    async with service.turn(current) as turn:
        assert (await turn.send("Как запечь пастернак?")).reply == ORIGINAL
        assert (await turn.send("Повтори рецепт.")).reply == ORIGINAL
    async with service.turn(other) as turn:
        assert (await turn.send("Повтори рецепт.")).reply == RECIPE_REPEAT_UNAVAILABLE
    await service.reset(current, source="test")
    async with service.turn(current) as turn:
        assert (await turn.send("Повтори рецепт.")).reply == RECIPE_REPEAT_UNAVAILABLE


@pytest.mark.parametrize("protocol", [False, True])
@pytest.mark.parametrize("current", ["Повтори рецепт", "Спасибо! А теперь повтори мне рецепт."])
async def test_standalone_repeats_the_latest_recipe_verbatim_without_a_provider(protocol, current):
    client = FakeClient()
    backend = StandaloneOpenAIBackend(SETTINGS, client=client, recipe_protocol=protocol)
    history = conversation_with(OTHER, "Как запечь пастернак?") + [
        {"role": "assistant", "content": PROSE_RECIPE},
        {"role": "user", "content": "Для чего фольга?"},
        {"role": "assistant", "content": "Она удерживает влагу."},
        {"role": "user", "content": current},
    ]

    assert await complete(backend, history) == BackendReply(
        text=PROSE_RECIPE, recipes=(GRATIN,) if protocol else ()
    )
    assert client.calls == []


@pytest.mark.parametrize(
    ("history", "expected"),
    [
        ([], RECIPE_REPEAT_UNAVAILABLE),
        ([{"role": "user", "content": ORIGINAL}], RECIPE_REPEAT_UNAVAILABLE),
        ([{"role": "assistant", "content": ORIGINAL + TRUNCATED_NOTE}], RECIPE_REPEAT_UNAVAILABLE),
        ([{"role": "assistant", "content": ORIGINAL + "\n\n" + OTHER}], RECIPE_REPEAT_CLARIFY),
    ],
)
async def test_standalone_literal_repeat_requires_one_visible_assistant_recipe(history, expected):
    client = FakeClient()
    backend = StandaloneOpenAIBackend(SETTINGS, client=client)
    messages = [*history, {"role": "user", "content": "Повтори рецепт."}]
    assert await complete(backend, messages) == BackendReply(text=expected)
    assert client.calls == []


async def test_standalone_keeps_plain_recipe_formatting_and_headings():
    source = (
        ORIGINAL.replace("\n3 порции", "")
        .replace(GRATIN.title, f"### **{GRATIN.title}**")
        .replace("Ингредиенты:", "**Ингредиенты (на 3 порции):**")
        .replace("Пастернак — 420 г", "**Пастернак** — **420 г**")
        .replace("Приготовление:", "### Способ приготовления")
    )
    client = FakeClient()
    backend = StandaloneOpenAIBackend(SETTINGS, client=client, recipe_protocol=True)
    assert await complete(backend, conversation_with(source, "Повтори рецепт.")) == BackendReply(
        text=source, recipes=(GRATIN,)
    )
    assert client.calls == []


async def test_prose_replay_uses_null_for_unstated_servings_and_preserves_qualitative_amounts():
    ingredients = (
        *GRATIN.ingredients,
        Ingredient("Перец", "по вкусу"),
        Ingredient("Вода", "1 стакан"),
    )
    recipe = Recipe(0, GRATIN.title, None, ingredients, GRATIN.steps)
    source = render_recipe(recipe)
    client = FakeClient()
    backend = StandaloneOpenAIBackend(SETTINGS, client=client, recipe_protocol=True)

    assert await complete(backend, conversation_with(source, "Рецепт ещё раз?")) == BackendReply(
        text=source, recipes=(recipe,)
    )
    assert client.calls == []


async def test_prose_replay_preserves_servings_stated_with_the_title():
    source = ORIGINAL.replace(f"{GRATIN.title}\n3 порции", f"{GRATIN.title} (на 3 порции)")
    client = FakeClient()
    backend = StandaloneOpenAIBackend(SETTINGS, client=client, recipe_protocol=True)

    assert await complete(backend, conversation_with(source, "Рецепт ещё раз?")) == BackendReply(
        text=source, recipes=(GRATIN,)
    )
    assert client.calls == []


@pytest.mark.parametrize("source", [
    ORIGINAL.replace("Пастернак — 420 г", "Пастернак"),
    ORIGINAL.replace(GRATIN.title + "\n", ""),
    ORIGINAL.replace("2. Дай", "3. Дай"),
    ORIGINAL.replace("420 г", "1" * 101),
])
async def test_prose_replay_does_not_invent_or_accept_invalid_recipe_fields(source):
    client = FakeClient()
    backend = StandaloneOpenAIBackend(SETTINGS, client=client, recipe_protocol=True)

    assert await complete(backend, conversation_with(source, "Повтори рецепт.")) == BackendReply(text=source)
    assert client.calls == []


@pytest.mark.parametrize(
    "current",
    [
        "Покажи этот рецепт.",
        "Повтори рецепт на пять порций.",
        [
            {"type": "text", "text": "Повтори рецепт."},
            {"type": "image", "content_type": "image/png", "data": b"example"},
        ],
    ],
)
async def test_standalone_leaves_recipe_choices_changes_and_photos_on_the_normal_path(current):
    client = FakeClient(response("Расскажу, как это приготовить."))
    backend = StandaloneOpenAIBackend(SETTINGS, client=client)
    reply = await complete(backend, conversation_with(ORIGINAL, current))
    assert reply.text == "Расскажу, как это приготовить."
    assert len(client.calls) == 1
    assert client.calls[0]["messages"][2]["content"] == ORIGINAL


@pytest.mark.parametrize(("stored", "enabled"), [(False, False), (False, True), (True, False)])
async def test_repeat_reuses_the_original_text_and_recipe_through_web_turns(tmp_path, stored, enabled):
    source = BackendReply(text=PROSE_RECIPE, recipes=(GRATIN,) if stored else ())
    backend = ScriptedBackend(source, "Форма нужна для духовки.", "Пересчитанный рецепт.")
    async with chat_app(tmp_path, backend, structured_recipes=enabled) as chat:
        conversation = await chat.create()
        original = await chat.send(conversation, "Как приготовить гратен?", "original")
        follow_up = await chat.send(conversation, "Зачем нужна форма?", "follow-up")
        repeated = await chat.send(conversation, "Пришли рецепт ещё раз, пожалуйста.", "repeat")
        retry = await chat.send(conversation, "Пришли рецепт ещё раз, пожалуйста.", "repeat")
        assert all(result.status_code == 201 for result in (original, follow_up, repeated))
        assert retry.status_code == 200
        assert backend.calls == 2
        original_answer = original.json()["assistant_message"]
        repeat_answer = repeated.json()["assistant_message"]
        assert repeat_answer["text"] == original_answer["text"] == PROSE_RECIPE
        summary = [{"position": 0, "title": GRATIN.title}]
        assert original_answer.get("recipes") == (summary if stored else None)
        assert repeat_answer.get("recipes") == (summary if stored or enabled else None)
        assert retry.json()["assistant_message"] == repeat_answer
        if stored or enabled:
            [copied_recipe] = chat.rows(
                MessageRecipe, MessageRecipe.message_id == repeat_answer["id"]
            )
            assert copied_recipe.title == GRATIN.title
            assert copied_recipe.servings == GRATIN.servings
            assert copied_recipe.ingredients == [
                {"name": item.name, "amount": item.amount} for item in GRATIN.ingredients
            ]
            assert copied_recipe.steps == list(GRATIN.steps)

        adjusted = await chat.send(conversation, "Повтори рецепт на пять порций.", "adjust")
        assert adjusted.json()["assistant_message"]["text"] == "Пересчитанный рецепт."
        assert backend.calls == 3


async def test_repeat_does_not_restore_recipe_history_after_reset(tmp_path):
    backend = ScriptedBackend(BackendReply(text=ORIGINAL, recipes=(GRATIN,)))
    async with chat_app(tmp_path, backend) as chat:
        conversation = await chat.create()
        await chat.send(conversation, "Как запечь пастернак?", "original")
        _reset(chat, conversation)
        result = await chat.send(conversation, "Можно рецепт ещё раз?", "repeat")

    assert result.status_code == 201
    assert result.json()["assistant_message"]["text"] == RECIPE_REPEAT_UNAVAILABLE
    assert backend.calls == 1


async def test_repeat_does_not_use_expired_or_other_conversations_recipe(tmp_path):
    backend = ScriptedBackend(BackendReply(text=ORIGINAL, recipes=(GRATIN,)))
    async with chat_app(tmp_path, backend) as chat:
        conversation = await chat.create()
        another = await chat.create()
        original = await chat.send(conversation, "Как запечь пастернак?", "original")
        result = await chat.send(another, "Повтори рецепт.", "repeat")
        assert result.json()["assistant_message"]["text"] == RECIPE_REPEAT_UNAVAILABLE

        message_id = original.json()["assistant_message"]["id"]
        expires = chat.clock() + timedelta(seconds=1)
        with chat.base.factory() as db, db.begin():
            db.get(Message, message_id).expires_at = expires
        chat.clock.advance(seconds=2)
        result = await chat.send(conversation, "Повтори рецепт.", "repeat")
        assert result.json()["assistant_message"]["text"] == RECIPE_REPEAT_UNAVAILABLE
        assert backend.calls == 1


async def test_standalone_web_turn_replays_a_stored_structured_recipe(tmp_path):
    client = FakeClient(response("Используй жаропрочную форму.\n\n" + RAW_RECIPE + "\n\nПодавай теплым."))
    backend = StandaloneOpenAIBackend(SETTINGS, client=client, recipe_protocol=True)
    async with chat_app(tmp_path, backend) as chat:
        conversation = await chat.create()
        original = await chat.send(conversation, "Как приготовить гратен?", "original")
        repeated = await chat.send(conversation, "Спасибо, а теперь повтори рецепт.", "repeat")

    assert original.status_code == repeated.status_code == 201
    first = original.json()["assistant_message"]
    second = repeated.json()["assistant_message"]
    assert second["text"] == first["text"]
    assert second["text"].startswith("Используй жаропрочную форму.")
    assert second["text"].endswith("Подавай теплым.")
    assert second["recipes"] == first["recipes"] == [{"position": 0, "title": GRATIN.title}]
    assert len(client.calls) == 1


async def test_linked_telegram_replay_of_prose_has_a_recipe_save_button(tmp_path):
    backend = ScriptedBackend(PROSE_RECIPE)
    async with telegram_app(tmp_path, backend, structured_recipes=True) as telegram:
        await telegram.pair()
        await telegram.deliver(MOTHER, "Как запечь пастернак?")
        assert not save_buttons(telegram.bot.sent[-1])

        await telegram.deliver(MOTHER, "Спасибо! Пришли тот же рецепт.")
        assert telegram.bot.texts(MOTHER)[-1] == PROSE_RECIPE
        [button] = save_buttons(telegram.bot.sent[-1])
        [recipe] = telegram.chat.rows(MessageRecipe)
        assert button["callback_data"] == f"fav:{recipe.message_id}:0"
        assert recipe.title == GRATIN.title
        assert backend.calls == 1


async def test_bound_repeat_needs_reset_consent_and_copies_only_the_selected_recipe(tmp_path):
    backend = ScriptedBackend(BackendReply(text=ORIGINAL + "\n\n" + OTHER, recipes=(GRATIN, PORRIDGE)))
    async with chat_app(tmp_path, backend, recipe_reader=True) as chat:
        conversation = await chat.create()
        original = await chat.send(conversation, "Покажи два рецепта.", "original")
        message_id = original.json()["assistant_message"]["id"]
        boundary = _reset(chat, conversation)
        repeat = bound_body("Повтори рецепт.", message_id, position=1)
        refused = await _send(chat, conversation, repeat, "recipe-without-consent")
        assert refused.status_code == 409
        assert refused.json()["detail"] == "recipe_consent_required"

        consent = {"message_id": message_id, "position": 1, "reset_boundary": boundary}
        allowed = await _send(chat, conversation, {**repeat, "consent": consent}, "recipe-with-consent")
        assert allowed.status_code == 201, allowed.text
        assert allowed.json()["assistant_message"]["text"] == OTHER

        other_client = await chat.second_user()
        other_conversation = await chat.create(other_client)
        foreign = await _send(chat, other_conversation, repeat, "recipe-foreign", client=other_client)
        assert foreign.status_code == 404
        assert foreign.json()["detail"] == "recipe_not_found"
        assert backend.calls == 1


async def test_repeat_does_not_present_a_truncated_answer_as_a_complete_recipe(tmp_path):
    backend = ScriptedBackend(BackendReply(text=ORIGINAL, truncated=True))
    async with chat_app(tmp_path, backend) as chat:
        conversation = await chat.create()
        await chat.send(conversation, "Как приготовить гратен?", "original")
        repeated = await chat.send(conversation, "Повтори, пожалуйста, рецепт.", "repeat")
    assert repeated.json()["assistant_message"]["text"] == RECIPE_REPEAT_UNAVAILABLE
    assert backend.calls == 1


async def test_ambiguous_repeat_asks_which_recipe_and_reader_uses_selected_one(tmp_path):
    source = BackendReply(text=ORIGINAL + "\n\n" + OTHER, recipes=(GRATIN, PORRIDGE))
    backend = ScriptedBackend(source)
    async with chat_app(tmp_path, backend, recipe_reader=True) as chat:
        conversation = await chat.create()
        original = await chat.send(conversation, "Покажи два рецепта.", "original")
        message_id = original.json()["assistant_message"]["id"]
        multiple = await chat.send(conversation, "Рецепт ещё раз?", "multiple")
        assert multiple.json()["assistant_message"]["text"] == "Какой из предыдущих рецептов повторить?"

        selected = await _send(
            chat, conversation, bound_body("Рецепт ещё раз?", message_id, position=1), "recipe-repeat"
        )

    assert selected.status_code == 201, selected.text
    assert selected.json()["assistant_message"]["text"] == OTHER
    assert selected.json()["assistant_message"]["recipes"] == [
        {"position": 0, "title": PORRIDGE.title}
    ]
    assert backend.calls == 1


@pytest.mark.parametrize("question", [
    "Как тебя зовут и с чем ты можешь помочь?",
    "С кем я говорю? Ты можешь оформить доставку продуктов?",
])
async def test_provider_gets_the_implemented_identity_and_shopping_list_scope(question):
    import api_client

    client = FakeClient()
    await complete(
        StandaloneOpenAIBackend(SETTINGS, client=client),
        [{"role": "user", "content": question}],
    )
    prompt = client.calls[0]["messages"][0]["content"]
    assert prompt is api_client.SYSTEM_MESSAGE
    assert prompt.startswith("Ты — Федя, домашний помощник.")
    assert "На вопрос, кто ты, скажи «Я Федя, ИИ-помощник по кухне»." in prompt
    assert "Список покупок составляй только по рецепту. Уточняй это, описывая свои возможности." in prompt
    assert "пользователь может сам сохранить список из рецепта и редактировать его" in prompt
    assert "Заказ продуктов, доставка и подключение к магазинам недоступны" in prompt
    assert "посуду, способ и режим приготовления для конкретного блюда" in prompt
    assert "не предлагай выбор моделей, настройку, управление приборами или диагностику" in prompt
    assert "как включить" not in prompt
    assert "кухонной техники" not in HELP
