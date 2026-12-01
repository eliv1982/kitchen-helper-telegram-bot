"""The structured recipes of an assistant answer: where they are stored and how they are read.

The protocol is house_helper.core.recipes: an answer may carry several recipes, each in a
delimited JSON block. This module is the persistence half -- it runs the accepted parser
over an answer that has already been stored as a message and keeps every recipe it
accepted, in the order the answer gave them. It makes no provider call and no other
outside call; the parser is pure.

Identity is (message_id, position). position is the zero-based place of the recipe among
the accepted recipes of that answer, and it is what a person names when they save one of
them as a favourite. The protocol's content fingerprint (Recipe.recipe_id) is not stored:
it is a hash of the fields, not a key, and editing a favourite would make it meaningless.

Ownership. There is no user column here. A recipe belongs to an assistant message, which
belongs to a conversation, which belongs to a user; every read that serves a request takes
the user id of the server-side session and joins through the conversation, so a recipe of
somebody else's answer is not found. There are two writers: record_validated_recipes takes
the Recipe objects a backend already parsed and validated, and is what the turn runner
calls (through persistence.turns.complete_turn) in the transaction that stores the answer;
record_recipes_for_message parses a stored answer, for a caller that has only its text.

Retention. The parent is an assistant message and the foreign key is ON DELETE CASCADE:
a recipe is deleted with its message when the 365-day retention expires it, when its
conversation is purged, and when its user is deleted. A favourite made from a recipe is a
copy with no link here, so it is not affected (favorites.py).

What is stored. The validated fields of the protocol: title, the servings phrase (NULL
when the answer named none), the ordered ingredients (name and amount) and the ordered
steps. The conversational text stays in messages.content; it is not duplicated here. The
values are validated again by the protocol's own rules (recipes.validate_recipe) when they
are read for a copy, so a row hand-edited in the database cannot become a favourite that
the protocol would not have produced.

Writers write first, as everywhere in this layer (see persistence.database): both
record_validated_recipes and record_recipes_for_message start with a DELETE (they replace
the recipes of their message, so running one twice for an answer leaves one set).
Positions are the place of each accepted recipe in the answer (0, 1, ...), assigned when
it is written; the protocol's content fingerprint is not a stored key. Reads write
nothing. Nothing here commits; the caller owns the transaction. Results are plain values,
not ORM objects.
"""

import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Iterable, Optional
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.orm import Session as OrmSession

from house_helper.core.recipes import Ingredient, Recipe, parse_reply, validate_recipe
from house_helper.persistence.conversations import ConversationNotFound
from house_helper.persistence.models import (
    Conversation,
    Message,
    MessageRecipe,
    MessageRole,
)


class MessageNotFound(Exception):
    """No such assistant message for this user: unknown, somebody else's, of the wrong
    role, or expired (not told apart)."""


class RecipeNotFound(Exception):
    """The answer has no accepted recipe at that position."""


class NotAnAnswer(Exception):
    """The message the recipes would belong to does not exist or is not the assistant's."""


class InvalidStoredRecipe(ValueError):
    """A stored recipe row whose JSON the protocol could not have produced or read.

    The stored columns are JSON (SQLite text, PostgreSQL JSONB); a hand-edited or
    otherwise damaged row can hold invalid JSON text (SQLite does not require the text
    to parse), a string where a list belongs, an ingredient without its amount, or a
    non-text field. The decoded shape is checked *before* the values are turned into
    Ingredient/step objects: a string must never become a sequence of one-character
    steps, and a missing key must not escape as KeyError. A text that does not parse is
    translated at the row fetch (SQLAlchemy decodes a JSON column while it builds the
    row, before that check can run) by _recipe_rows/_recipe_row. A ValueError, so
    callers that already treat a protocol refusal as a bad recipe keep doing so; the
    bound-recipe path maps it to the established unavailable-recipe refusal."""


def _recipe_rows(session: OrmSession, statement: Any) -> Any:
    """Every row of one recipe read, translating only unparseable stored JSON.

    SQLAlchemy decodes a JSON column while it builds the row, so a stored value that is
    not JSON text raises json.JSONDecodeError from the fetch, before _stored can check
    the decoded shape. That is the stored row being unreadable -- the same damaged-source
    class InvalidStoredRecipe reports -- so only that decoding failure is translated,
    with its cause kept. Any other database, infrastructure or programming error
    propagates unchanged. Nothing is repaired or rewritten.
    """
    try:
        return session.execute(statement).all()
    except json.JSONDecodeError as error:
        raise InvalidStoredRecipe("the stored recipe JSON is not valid JSON") from error


def _recipe_row(session: OrmSession, statement: Any) -> Any:
    """The first row of one recipe read, under the same rule as _recipe_rows."""
    try:
        return session.execute(statement).first()
    except json.JSONDecodeError as error:
        raise InvalidStoredRecipe("the stored recipe JSON is not valid JSON") from error


@dataclass(frozen=True)
class StoredRecipe:
    """One validated recipe of an answer, as it is stored and as a copy reads it."""

    message_id: int
    position: int
    title: str
    servings: Optional[str]
    ingredients: tuple[Ingredient, ...]
    steps: tuple[str, ...]
    created_at: datetime


@dataclass(frozen=True)
class RecipeSummary:
    """Enough of one stored recipe to name it under its answer: where it is and its title."""

    message_id: int
    position: int
    title: str


def _stored_ingredients(value: Any) -> tuple[Ingredient, ...]:
    """The stored JSON array as Ingredients, refusing any shape the protocol could not
    have produced. The structure is checked before anything is converted: a JSON string
    is not a list (it would otherwise iterate as characters), and each ingredient must
    be an object with exactly `name` and `amount`, both text."""
    if not isinstance(value, list):
        raise InvalidStoredRecipe("the stored ingredients are not a list")
    ingredients: list[Ingredient] = []
    for item in value:
        if not isinstance(item, dict) or set(item) != {"name", "amount"}:
            raise InvalidStoredRecipe("a stored ingredient is not one name and one amount")
        name, amount = item["name"], item["amount"]
        if not isinstance(name, str) or not isinstance(amount, str):
            raise InvalidStoredRecipe("a stored ingredient name or amount is not text")
        ingredients.append(Ingredient(name, amount))
    return tuple(ingredients)


def _stored_steps(value: Any) -> tuple[str, ...]:
    """The stored JSON array of steps, refusing a string or any non-text element: a JSON
    string would otherwise become a sequence of one-character steps."""
    if not isinstance(value, list) or not all(isinstance(step, str) for step in value):
        raise InvalidStoredRecipe("the stored steps are not a list of text")
    return tuple(value)


def _stored(row: Any) -> StoredRecipe:
    if not isinstance(row.title, str):
        raise InvalidStoredRecipe("the stored title is not text")
    if row.servings is not None and not isinstance(row.servings, str):
        raise InvalidStoredRecipe("the stored servings are not text")
    return StoredRecipe(
        message_id=row.message_id,
        position=row.position,
        title=row.title,
        servings=row.servings,
        ingredients=_stored_ingredients(row.ingredients),
        steps=_stored_steps(row.steps),
        created_at=row.created_at,
    )


def _checked(recipe: StoredRecipe) -> StoredRecipe:
    """The same recipe after the protocol's rules. InvalidStoredRecipe (a ValueError) if
    a stored row could not have come from the protocol (a hand-edited database); the
    caller's transaction rolls back and nothing is copied."""
    try:
        checked = validate_recipe(
            recipe.position, recipe.title, recipe.servings, recipe.ingredients, recipe.steps
        )
    except ValueError as error:
        raise InvalidStoredRecipe(str(error)) from error
    return StoredRecipe(
        message_id=recipe.message_id,
        position=recipe.position,
        title=checked.title,
        servings=checked.servings,
        ingredients=checked.ingredients,
        steps=checked.steps,
        created_at=recipe.created_at,
    )


def record_validated_recipes(
    session: OrmSession, message_id: int, recipes: Iterable[Recipe], *, now: datetime
) -> tuple[StoredRecipe, ...]:
    """Replace the recipes of the assistant message `message_id` with `recipes`.

    The recipes are the validated objects a backend carried beside its rendered text
    (BackendReply.recipes); they are never extracted from rendered text here. Positions
    are the deterministic place of each recipe in this sequence (0, 1, ...), and every
    recipe is checked by the protocol's own rules again before it is stored. An empty
    sequence leaves none (and clears any earlier set, so a retry of the same completion
    does not duplicate or keep stale rows). NotAnAnswer if the message does not exist or
    is not an assistant message. The DELETE is the first statement. The caller owns the
    transaction and has established that the message is the user's; this function has
    no user argument because a recipe has no owner.
    """
    session.execute(
        sa.delete(MessageRecipe)
        .where(MessageRecipe.message_id == message_id)
        .execution_options(synchronize_session=False)
    )
    role = session.scalar(sa.select(Message.role).where(Message.id == message_id))
    if role != MessageRole.ASSISTANT.value:
        raise NotAnAnswer

    stored: list[StoredRecipe] = []
    rows: list[MessageRecipe] = []
    for position, recipe in enumerate(recipes):
        if not isinstance(recipe, Recipe):
            raise ValueError("a recipe must be a validated Recipe")
        checked = validate_recipe(
            position, recipe.title, recipe.servings, recipe.ingredients, recipe.steps
        )
        rows.append(
            MessageRecipe(
                message_id=message_id,
                position=checked.index,
                title=checked.title,
                servings=checked.servings,
                ingredients=[
                    {"name": ingredient.name, "amount": ingredient.amount}
                    for ingredient in checked.ingredients
                ],
                steps=list(checked.steps),
                created_at=now,
            )
        )
        stored.append(
            StoredRecipe(
                message_id=message_id,
                position=checked.index,
                title=checked.title,
                servings=checked.servings,
                ingredients=checked.ingredients,
                steps=checked.steps,
                created_at=now,
            )
        )
    session.add_all(rows)
    session.flush()
    return tuple(stored)


def record_recipes_for_message(
    session: OrmSession, message_id: int, text: str, *, now: datetime
) -> tuple[StoredRecipe, ...]:
    """Parse `text` and replace the recipes of the assistant message `message_id` with them.

    For a caller that has the answer's text only, such as a repair or a test. The live
    turn path uses record_validated_recipes: its text is already rendered and no longer
    carries the blocks. The rules are otherwise the same -- an answer with no accepted
    recipe leaves none, invalid blocks are not stored, the DELETE is first, and the
    caller owns the transaction.
    """
    return record_validated_recipes(session, message_id, parse_reply(text).recipes, now=now)


def recipe_at(session: OrmSession, message_id: int, position: int) -> StoredRecipe:
    """The stored recipe at (message_id, position), or RecipeNotFound.

    No ownership check: the supported callers (favorites.save_favorite) have already
    found the message through the user's conversation, under its lock. A request-facing
    read uses recipes_for_message or get_recipe_for_user.
    """
    row = _recipe_row(
        session,
        sa.select(
            MessageRecipe.message_id,
            MessageRecipe.position,
            MessageRecipe.title,
            MessageRecipe.servings,
            MessageRecipe.ingredients,
            MessageRecipe.steps,
            MessageRecipe.created_at,
        ).where(
            MessageRecipe.message_id == message_id, MessageRecipe.position == position
        ),
    )
    if row is None:
        raise RecipeNotFound
    return _stored(row)


def _owned_message(session: OrmSession, user_id: UUID, message_id: int, *, now: datetime) -> int:
    found = session.scalar(
        sa.select(Message.id)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(
            Message.id == message_id,
            Message.role == MessageRole.ASSISTANT.value,
            Message.expires_at > now,
            Conversation.user_id == user_id,
        )
    )
    if found is None:
        raise MessageNotFound
    return found


def stored_recipes_for_message(
    session: OrmSession, message_id: int
) -> tuple[StoredRecipe, ...]:
    """Every stored recipe of `message_id`, in answer order, with no ownership check.

    For a caller that has already established ownership of the message in the same
    transaction (persistence.turns._completed replays a request that was found under the
    user's conversation lock). A request-facing read uses recipes_for_message. A plain
    read; the rows are not validated again, because a replay must answer with what was
    stored, not fail over a hand-edited row.
    """
    rows = _recipe_rows(
        session,
        sa.select(
            MessageRecipe.message_id,
            MessageRecipe.position,
            MessageRecipe.title,
            MessageRecipe.servings,
            MessageRecipe.ingredients,
            MessageRecipe.steps,
            MessageRecipe.created_at,
        )
        .where(MessageRecipe.message_id == message_id)
        .order_by(MessageRecipe.position),
    )
    return tuple(_stored(row) for row in rows)


def summaries_for_messages(
    session: OrmSession, message_ids: Iterable[int]
) -> dict[int, tuple[RecipeSummary, ...]]:
    """The stored recipes of each of `message_ids`, in answer order, as summaries.

    The caller has already found the messages through the user's conversation (the
    history route does), so this makes no ownership decision of its own. A message with
    no stored recipe is absent from the mapping. A plain read.
    """
    ids = list(message_ids)
    if not ids:
        return {}
    rows = session.execute(
        sa.select(
            MessageRecipe.message_id, MessageRecipe.position, MessageRecipe.title
        )
        .where(MessageRecipe.message_id.in_(ids))
        .order_by(MessageRecipe.message_id, MessageRecipe.position)
    ).all()
    grouped: dict[int, list[RecipeSummary]] = {}
    for row in rows:
        grouped.setdefault(row.message_id, []).append(
            RecipeSummary(message_id=row.message_id, position=row.position, title=row.title)
        )
    return {message_id: tuple(items) for message_id, items in grouped.items()}


def recipes_for_message(
    session: OrmSession, user_id: UUID, message_id: int, *, now: datetime
) -> tuple[StoredRecipe, ...]:
    """Every stored recipe of the user's unexpired assistant message, in answer order.

    MessageNotFound if the message is not the user's, is not an assistant's or has
    expired. A message with no stored recipe answers with an empty tuple: the answer
    carried none (or none has been extracted yet). A plain read.
    """
    _owned_message(session, user_id, message_id, now=now)
    rows = _recipe_rows(
        session,
        sa.select(
            MessageRecipe.message_id,
            MessageRecipe.position,
            MessageRecipe.title,
            MessageRecipe.servings,
            MessageRecipe.ingredients,
            MessageRecipe.steps,
            MessageRecipe.created_at,
        )
        .where(MessageRecipe.message_id == message_id)
        .order_by(MessageRecipe.position),
    )
    return tuple(_checked(_stored(row)) for row in rows)


def get_recipe_for_user(
    session: OrmSession, user_id: UUID, message_id: int, position: int, *, now: datetime
) -> StoredRecipe:
    """One recipe of the user's unexpired assistant message (MessageNotFound,
    RecipeNotFound as above)."""
    _owned_message(session, user_id, message_id, now=now)
    return _checked(recipe_at(session, message_id, position))


def get_recipe_in_conversation(
    session: OrmSession,
    user_id: UUID,
    conversation_id: UUID,
    message_id: int,
    position: int,
    *,
    now: datetime,
) -> StoredRecipe:
    """One recipe of an unexpired assistant message of the user's named conversation.

    The same rule as get_recipe_for_user with the conversation named as well, for a
    caller that identifies the source by both ids (the shopping-list screen reads the
    recipe it is about to copy). ConversationNotFound if the conversation is not the
    user's (unknown and somebody else's are not told apart); MessageNotFound if it holds
    no such unexpired assistant message; RecipeNotFound if the answer has no accepted
    recipe at that position. A plain read; the recipe is validated again by the
    protocol's own rules before it is returned.
    """
    found = session.scalar(
        sa.select(Conversation.id).where(
            Conversation.id == conversation_id, Conversation.user_id == user_id
        )
    )
    if found is None:
        raise ConversationNotFound
    message = session.scalar(
        sa.select(Message.id).where(
            Message.id == message_id,
            Message.conversation_id == conversation_id,
            Message.role == MessageRole.ASSISTANT.value,
            Message.expires_at > now,
        )
    )
    if message is None:
        raise MessageNotFound
    return _checked(recipe_at(session, message_id, position))


def message_ids_with_recipes(
    session: OrmSession, message_ids: Iterable[int]
) -> set[int]:
    """Which of `message_ids` have at least one stored recipe. The caller has already
    found the messages through the user's conversation, so this makes no ownership
    decision of its own. A plain read."""
    ids = list(message_ids)
    if not ids:
        return set()
    found = session.scalars(
        sa.select(MessageRecipe.message_id).where(MessageRecipe.message_id.in_(ids)).distinct()
    ).all()
    return set(found)


__all__ = [
    "MessageNotFound",
    "NotAnAnswer",
    "RecipeNotFound",
    "RecipeSummary",
    "StoredRecipe",
    "get_recipe_for_user",
    "get_recipe_in_conversation",
    "message_ids_with_recipes",
    "recipe_at",
    "recipes_for_message",
    "record_recipes_for_message",
    "record_validated_recipes",
    "stored_recipes_for_message",
    "summaries_for_messages",
]
