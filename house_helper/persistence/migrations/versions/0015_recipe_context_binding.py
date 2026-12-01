"""durable recipe context: a conversation's reset boundary and a request's binding

PP-01-A2-1 (KHD-63, amended by A2-LOCK-09). Two additive changes:

1. conversations.context_reset_boundary (the A2-LOCK-09 amendment). One NOT NULL column
   with a non-negative CHECK and a database default of 0, holding the latest effective
   context-reset cutoff of the conversation as a message id (0 = no known reset). Existing
   conversations are BACKFILLED from the greatest surviving reset-note id associated with
   each one: a system_note message still physically present, expired or not. A conversation
   with no surviving reset note -- including one whose note was already deleted, which
   cannot be reconstructed -- keeps the accepted 0 default. The backfill never invents a
   value and never revives a reset that no surviving row records. This column, not a reset
   note, is what the application reads (persistence.conversations.current_reset_boundary),
   so a note that later expires or is purged cannot lower it.

2. turn_requests' three nullable recipe-context columns, holding one request's explicit
   reference to a stored structured recipe and the durable conversation boundary in force
   when the request was accepted:

    recipe_message_id     1..9007199254740991, or NULL
    recipe_position       0..4,                or NULL (zero-based)
    recipe_reset_boundary 0..9007199254740991, or NULL (0 = no reset boundary)

   The three are all NULL or all present (one pairing CHECK), and each has its own range
   CHECK (a NULL passes). The bound message id is a plain value, NOT a foreign key: the
   existing 365-day retention and the deletion of a conversation must not be blocked by a
   reference held here. Nothing of these three is backfilled: every existing row stays at
   NULL/NULL/NULL, which the pairing CHECK accepts.

SQLite. The conversation column is added with one ALTER TABLE ADD COLUMN carrying its
column-level CHECK; the three request columns are added one per ALTER, the pairing rule
riding on the third (SQLite accepts a column CHECK that reads other columns of the same
row). No table is rebuilt on upgrade. SQLite's INTEGER affinity does not guarantee the
INTEGER storage class, so the conversation's non-negative rule and each request range rule
also require typeof(column) = 'integer': a fractional REAL cannot satisfy the comparison
and be stored. PostgreSQL gets ordinary ALTER TABLE statements and table-level CHECKs (its
integer types cannot hold a fraction, so the comparison is the whole rule there).

Downgrade removes the conversation column and its CHECK, and the three request columns
and their four CHECKs, restoring the 0014 shape. On SQLite the request table is rebuilt in
batch mode (DROP COLUMN cannot remove the pairing CHECK that names the dropped columns);
turn_requests has no children, so the rebuild cascades nothing. The conversation column is
dropped in place (its check names only that column). A person's binding is not data the
older schema can express, so it is lost; nothing else is.

Written out in full rather than imported from the models (see 0001). Constraint names
are spelled out (op.f).

Revision ID: 0015_recipe_context_binding
Revises: 0014_user_measure_overrides
Create Date: 2026-11-29
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0015_recipe_context_binding"
down_revision: Union[str, None] = "0014_user_measure_overrides"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

MAX_RECIPE_MESSAGE_ID = 9007199254740991  # 2**53 - 1

# The durable conversation boundary (A2-LOCK-09). One column, one CHECK, one backfill.
_BOUNDARY_CHECK = "ck_conversations_context_reset_boundary_non_negative"
_BOUNDARY_RULE = "context_reset_boundary >= 0"
# SQLite's INTEGER affinity does not guarantee the INTEGER storage class, so a fractional
# REAL would satisfy the comparison and be stored. The SQLite rule also requires
# typeof(...) = 'integer' (the same mechanism as the request range rules below).
_BOUNDARY_RULE_SQLITE = (
    "typeof(context_reset_boundary) = 'integer' AND context_reset_boundary >= 0"
)
# The backfill selection rule: for each conversation, the greatest id among the
# system_note messages still physically present for it (expired but not yet purged ones
# included), or 0 when it has none. It reads surviving evidence only; an already-deleted
# reset note cannot be reconstructed, so such a conversation keeps the 0 default.
_BOUNDARY_BACKFILL = (
    "UPDATE conversations SET context_reset_boundary = ("
    "SELECT COALESCE(MAX(messages.id), 0) FROM messages "
    "WHERE messages.conversation_id = conversations.id AND messages.role = 'system_note')"
)

# (column, minimum, maximum) for the three request range rules. NULL passes each.
_RANGES = (
    ("recipe_message_id", 1, MAX_RECIPE_MESSAGE_ID),
    ("recipe_position", 0, 4),
    ("recipe_reset_boundary", 0, MAX_RECIPE_MESSAGE_ID),
)
_PAIRED = "ck_turn_requests_recipe_binding_paired"
_PAIRED_RULE = (
    "(recipe_message_id IS NULL AND recipe_position IS NULL "
    "AND recipe_reset_boundary IS NULL) OR "
    "(recipe_message_id IS NOT NULL AND recipe_position IS NOT NULL "
    "AND recipe_reset_boundary IS NOT NULL)"
)


def _range_name(column: str) -> str:
    return f"ck_turn_requests_{column}_range"


def _add_conversation_boundary() -> None:
    if op.get_context().dialect.name == "sqlite":
        op.execute(
            "ALTER TABLE conversations ADD COLUMN context_reset_boundary INTEGER "
            f"NOT NULL DEFAULT 0 CONSTRAINT {_BOUNDARY_CHECK} "
            f"CHECK ({_BOUNDARY_RULE_SQLITE})"
        )
    else:
        op.add_column(
            "conversations",
            sa.Column(
                "context_reset_boundary",
                sa.BigInteger(),
                nullable=False,
                server_default=sa.text("0"),
            ),
        )
        op.create_check_constraint(
            op.f(_BOUNDARY_CHECK), "conversations", _BOUNDARY_RULE
        )
    op.execute(_BOUNDARY_BACKFILL)


def _add_turn_request_binding() -> None:
    if op.get_context().dialect.name == "sqlite":
        # One ADD COLUMN per field, in order; the pairing CHECK rides on the last one so
        # that all three columns exist when SQLite parses it. No rebuild, no cascade.
        for index, (column, minimum, maximum) in enumerate(_RANGES):
            # No DEFAULT clause: the columns are nullable and the model declares no
            # server default, so the reflected schema matches the models exactly (a
            # DEFAULT NULL would show up as a differing default).
            statement = (
                f"ALTER TABLE turn_requests ADD COLUMN {column} INTEGER "
                f"CONSTRAINT {_range_name(column)} CHECK "
                f"({column} IS NULL OR (typeof({column}) = 'integer' "
                f"AND {column} BETWEEN {minimum} AND {maximum}))"
            )
            if index == len(_RANGES) - 1:
                # A second column constraint on the same ADD COLUMN; all three columns
                # exist by now, so SQLite can parse the pairing rule.
                statement += f" CONSTRAINT {_PAIRED} CHECK ({_PAIRED_RULE})"
            op.execute(statement)
        return
    # recipe_message_id and recipe_reset_boundary use the existing _BIGINT_ID type;
    # recipe_position is the protocol's small zero-based index (Integer).
    for column, _, _ in _RANGES:
        column_type = sa.Integer() if column == "recipe_position" else sa.BigInteger()
        op.add_column("turn_requests", sa.Column(column, column_type, nullable=True))
    for column, minimum, maximum in _RANGES:
        op.create_check_constraint(
            op.f(_range_name(column)),
            "turn_requests",
            f"{column} IS NULL OR {column} BETWEEN {minimum} AND {maximum}",
        )
    op.create_check_constraint(op.f(_PAIRED), "turn_requests", _PAIRED_RULE)


def upgrade() -> None:
    _add_conversation_boundary()
    _add_turn_request_binding()


def _drop_turn_request_binding() -> None:
    if op.get_context().dialect.name == "sqlite":
        # DROP COLUMN would leave the pairing CHECK naming a column that no longer
        # exists, so the table is rebuilt without the three columns and their rules.
        with op.batch_alter_table("turn_requests", recreate="always") as batch:
            # The batch API prefixes a check name with the metadata's
            # ck_%(table_name)s_ convention, so it is given the short part only.
            batch.drop_constraint(_PAIRED.removeprefix("ck_turn_requests_"), type_="check")
            for column, _, _ in _RANGES:
                batch.drop_constraint(
                    _range_name(column).removeprefix("ck_turn_requests_"), type_="check"
                )
            for column, _, _ in _RANGES:
                batch.drop_column(column)
        return
    op.drop_constraint(op.f(_PAIRED), "turn_requests", type_="check")
    for column, _, _ in _RANGES:
        op.drop_constraint(op.f(_range_name(column)), "turn_requests", type_="check")
    for column, _, _ in _RANGES:
        op.drop_column("turn_requests", column)


def downgrade() -> None:
    if op.get_context().dialect.name == "sqlite":
        # The conversation boundary's CHECK names only its own column, so SQLite can drop
        # it in place (not so for the request table's multi-column pairing rule below).
        op.execute("ALTER TABLE conversations DROP COLUMN context_reset_boundary")
    else:
        op.drop_constraint(op.f(_BOUNDARY_CHECK), "conversations", type_="check")
        op.drop_column("conversations", "context_reset_boundary")
    _drop_turn_request_binding()
