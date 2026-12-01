"""The migration chain on a real PostgreSQL 16 server (HH-DB-01 CI-09, CI-10, CI-12, CI-16).

What the SQLite and offline tests cannot show: that the whole history executes against
the live server from an empty database, one revision at a time; that `alembic check` and
the autogenerate comparison see the LIVE PostgreSQL catalog with no drift from the
models; that an interrupted chain leaves zero tables (PostgreSQL's transactional DDL);
and that revisions 0013 and 0014 apply their PostgreSQL branches, not only the SQLite
ones.

DDL runs as the per-run migration login (session_user = hh_t_..._migrate, current_user =
..._owner); the data a revision is shown to carry is written and read as the restricted
application login (CI-16, CI-17). These tests CREATE and DROP databases on a throwaway
server; see tests/test_admin_postgres.py for the recipe and the safety harness
(tests/postgres_harness.py: loopback only, a fresh database per test, only databases and
roles of this run are dropped). Without HOUSE_HELPER_TEST_POSTGRES_URL they are skipped,
which is not a pass; in CI the variable is set and a skip FAILS the run (tests/conftest.py).
"""

import os
import threading
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

import house_helper.persistence.models  # noqa: F401  (registers the tables)
from house_helper.core.recipes import Ingredient, Recipe
from house_helper.persistence import conversations as cv
from house_helper.persistence import message_recipes, turns
from house_helper.persistence.base import Base
from house_helper.persistence.database import (
    alembic_config,
    create_session_factory,
    downgrade_database,
    upgrade_database,
)
from house_helper.persistence.models import (
    Message,
    MessageRole,
    TurnRequest,
    TurnStatus,
    User,
)
from tests.postgres_harness import POSTGRES_URL_ENV, Scratch, run_from_environment
from tests.revisions import HEAD_REVISION
from tests.test_persistence_schema import TABLES

pytestmark = [
    pytest.mark.postgres,
    pytest.mark.skipif(
        not os.environ.get(POSTGRES_URL_ENV),
        reason=f"opt-in: set {POSTGRES_URL_ENV} to a local throwaway PostgreSQL "
        "(see tests/test_admin_postgres.py)",
    ),
]

# The one line of history, named revision by revision (CI-09). Kept here rather than
# imported from the SQLite module so this test states the whole chain it walks.
CHAIN = (
    "0001_persistence_foundation",
    "0002_session_provenance",
    "0003_email_login_challenges",
    "0004_email_identity_case",
    "0005_identity_invitations",
    "0006_oidc_state_invitation",
    "0007_favorite_recipes",
    "0008_telegram_links",
    "0009_message_attachments",
    "0010_structured_recipe_favorites",
    "0011_telegram_active_selection",
    "0012_shopping_lists",
    "0013_user_text_size",
    "0014_user_measure_overrides",
    "0015_recipe_context_binding",
)
HEAD = CHAIN[-1]
BEFORE_PROFILE = "0012_shopping_lists"
PROFILE = "0013_user_text_size"
MEASURES = "0014_user_measure_overrides"
assert HEAD == HEAD_REVISION  # one spelling of the head in the tests (CI-08)


@pytest.fixture(scope="session")
def pg_run():
    run = run_from_environment()
    try:
        run.prepare_roles()  # inside the guard: a partial preparation is cleaned up (R2-05)
        yield run
    finally:
        run.close()


@pytest.fixture
def empty(pg_run):
    """An empty database of this run (owned by its NOLOGIN owner, behind the fence);
    dropped afterwards."""
    name = pg_run.create_database(runtime_roles=("app",))
    try:
        yield Scratch(pg_run, name)
    finally:
        pg_run.drop_database(name)


def migrate(scratch, revision):
    """Apply `revision` as the migration login, then close the engine. The ACL contract is
    re-applied after every step (default privileges cover the objects a later step creates)."""
    engine = scratch.migrate_engine()
    try:
        upgrade_database(engine, revision)
        scratch.run.apply_privileges(engine)
    finally:
        engine.dispose()


def downgrade(scratch, revision):
    engine = scratch.migrate_engine()
    try:
        downgrade_database(engine, revision)
    finally:
        engine.dispose()


def as_app(scratch, work):
    """`work(engine)` on the restricted application login, engine closed afterwards."""
    engine = scratch.app_engine()
    try:
        return work(engine)
    finally:
        engine.dispose()


def _tables(scratch) -> set:
    return as_app(scratch, lambda engine: set(sa.inspect(engine).get_table_names()))


def _version(scratch) -> list:
    def read(engine):
        with engine.connect() as connection:
            return connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalars().all()

    return as_app(scratch, read)


def _columns(scratch, table: str = "users") -> dict:
    return as_app(
        scratch, lambda engine: {column["name"]: column for column in sa.inspect(engine).get_columns(table)}
    )


def _checks(scratch, table: str = "users") -> dict:
    return as_app(
        scratch,
        lambda engine: {
            check["name"]: check["sqltext"]
            for check in sa.inspect(engine).get_check_constraints(table)
        },
    )


# --- the chain ---------------------------------------------------------------------


def test_the_chain_applies_from_empty_one_revision_at_a_time(empty):
    assert _tables(empty) == set()

    for revision in CHAIN:
        migrate(empty, revision)
        assert _version(empty) == [revision]
        assert "alembic_version" in _tables(empty)

    assert _version(empty) == [HEAD_REVISION]
    assert _tables(empty) == TABLES | {"alembic_version"}


def test_a_second_upgrade_head_is_a_no_op(empty):
    migrate(empty, HEAD_REVISION)
    tables_before, version_before = _tables(empty), _version(empty)

    migrate(empty, HEAD_REVISION)

    assert (_tables(empty), _version(empty)) == (tables_before, version_before)


def test_an_interrupted_chain_leaves_zero_tables(empty):
    # PostgreSQL DDL is transactional, so a migration process that dies before its
    # commit leaves nothing behind (CI-16). The whole chain runs in an outer
    # transaction that this test rolls back; Alembic uses that transaction because the
    # connection already has one (env.py hands its connection to the context).
    engine = empty.migrate_engine()
    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            config = alembic_config()
            config.attributes["connection"] = connection
            command.upgrade(config, HEAD_REVISION)
            assert "users" in set(sa.inspect(connection).get_table_names())
            transaction.rollback()
    finally:
        engine.dispose()

    assert _tables(empty) == set()  # not even alembic_version


# --- the live catalog ---------------------------------------------------------------


def test_alembic_check_is_clean_on_the_live_catalog(empty):
    migrate(empty, HEAD_REVISION)

    engine = empty.migrate_engine()
    try:
        config = alembic_config()
        with engine.connect() as connection:
            config.attributes["connection"] = connection
            command.check(config)  # raises AutogenerateDiffsDetected on any drift
    finally:
        engine.dispose()


def test_the_migrated_schema_has_no_drift_from_the_models_on_postgresql(empty):
    # CI-10: the comparison runs against PostgreSQL's own catalog, not rendered SQL.
    migrate(empty, HEAD_REVISION)

    def compare(engine):
        with engine.connect() as connection:
            context = MigrationContext.configure(connection, opts={"compare_type": True})
            return compare_metadata(context, Base.metadata)

    assert as_app(empty, compare) == []


def test_the_comparison_sees_a_planted_difference(empty):
    # Guard the guard: the live comparison must notice a schema that is not the models'.
    migrate(empty, HEAD_REVISION)
    engine = empty.migrate_engine()
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql("ALTER TABLE users ADD COLUMN planted_by_the_test INTEGER")
    finally:
        engine.dispose()

    def compare(app):
        with app.connect() as connection:
            context = MigrationContext.configure(connection, opts={"compare_type": True})
            return compare_metadata(context, Base.metadata)

    drift = as_app(empty, compare)
    assert any("planted_by_the_test" in repr(change) for change in drift), drift


# --- 0013 and 0014, on their PostgreSQL branches ------------------------------------


def test_0013_applies_its_postgresql_branch(empty):
    migrate(empty, BEFORE_PROFILE)
    migrate(empty, PROFILE)

    assert _version(empty) == [PROFILE]
    column = _columns(empty)["text_size"]
    assert column["nullable"] is False
    assert "normal" in str(column["default"])
    checks = _checks(empty)
    assert set(checks) >= {"ck_users_text_size_max_length", "ck_users_text_size_valid"}

    def write(engine):
        with engine.begin() as connection:
            connection.execute(
                sa.text(
                    "INSERT INTO users (id, display_name, created_at, updated_at) "
                    "VALUES (:id, :name, now(), now())"
                ),
                {"id": uuid.uuid4(), "name": "Elena"},
            )
            assert connection.execute(sa.text("SELECT text_size FROM users")).scalar() == "normal"
            connection.execute(sa.text("UPDATE users SET text_size = 'large'"))

    as_app(empty, write)

    def refused(engine):
        with pytest.raises(sa.exc.IntegrityError):  # ck_users_text_size_valid
            with engine.begin() as connection:
                connection.execute(sa.text("UPDATE users SET text_size = 'huge'"))

    as_app(empty, refused)


def test_0014_applies_its_postgresql_branch(empty):
    migrate(empty, HEAD_REVISION)

    columns = _columns(empty)
    for column, minimum, maximum in (
        ("measure_glass_ml", 50, 1000),
        ("measure_teaspoon_ml", 1, 20),
        ("measure_tablespoon_ml", 5, 50),
    ):
        assert columns[column]["nullable"] is True, column
        rule = _checks(empty)[f"ck_users_{column}_range"]
        # PostgreSQL renders BETWEEN as two comparisons in pg_get_constraintdef.
        assert f"{column} >= {minimum}" in rule and f"{column} <= {maximum}" in rule, column

    def write(engine):
        with engine.begin() as connection:
            connection.execute(
                sa.text(
                    "INSERT INTO users (id, display_name, created_at, updated_at) "
                    "VALUES (:id, :name, now(), now())"
                ),
                {"id": uuid.uuid4(), "name": "Elena"},
            )
            connection.execute(
                sa.text("UPDATE users SET measure_glass_ml = 250, measure_teaspoon_ml = 5, measure_tablespoon_ml = 15")
            )
            assert connection.execute(
                sa.text("SELECT measure_glass_ml FROM users")
            ).scalar() == 250

    as_app(empty, write)

    def refused(engine):
        for statement in (
            "UPDATE users SET measure_glass_ml = 49",  # below the range
            "UPDATE users SET measure_glass_ml = 1001",  # above the range
            "UPDATE users SET measure_teaspoon_ml = 0",
            "UPDATE users SET measure_tablespoon_ml = 51",
        ):
            with pytest.raises(sa.exc.IntegrityError):
                with engine.begin() as connection:
                    connection.execute(sa.text(statement))

    as_app(empty, refused)


def _populated_0014(scratch) -> dict:
    """A database as 0014 leaves it, with a user, a conversation, two messages, one pending
    turn request and a SYSTEM_NOTE reset marker, plus a second conversation with no reset
    marker. The assistant message is a recipe source the binding may name; the marker is
    the surviving evidence the 0015 backfill must read. Written as the restricted
    application login (CI-16/CI-17)."""

    def write(engine):
        with engine.begin() as connection:
            user_id, conversation_id, turn_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
            plain_conversation = uuid.uuid4()
            connection.execute(
                sa.text(
                    "INSERT INTO users (id, display_name, created_at, updated_at) "
                    "VALUES (:id, 'Elena', now(), now())"
                ),
                {"id": user_id},
            )
            connection.execute(
                sa.text(
                    "INSERT INTO conversations (id, user_id, created_at, updated_at) "
                    "VALUES (:id, :user, now(), now())"
                ),
                {"id": conversation_id, "user": user_id},
            )
            connection.execute(
                sa.text(
                    "INSERT INTO conversations (id, user_id, created_at, updated_at) "
                    "VALUES (:id, :user, now(), now())"
                ),
                {"id": plain_conversation, "user": user_id},
            )
            source = connection.execute(
                sa.text(
                    "INSERT INTO messages (conversation_id, role, content, created_at, expires_at) "
                    "VALUES (:conversation, 'assistant', 'Вот рецепт.', now(), now() + interval '365 days') "
                    "RETURNING id"
                ),
                {"conversation": conversation_id},
            ).scalar()
            asked = connection.execute(
                sa.text(
                    "INSERT INTO messages (conversation_id, role, content, created_at, expires_at) "
                    "VALUES (:conversation, 'user', 'Дай рецепт', now(), now() + interval '365 days') "
                    "RETURNING id"
                ),
                {"conversation": conversation_id},
            ).scalar()
            note = connection.execute(
                sa.text(
                    "INSERT INTO messages (conversation_id, role, content, created_at, expires_at) "
                    "VALUES (:conversation, 'system_note', 'reset', now(), now() + interval '365 days') "
                    "RETURNING id"
                ),
                {"conversation": conversation_id},
            ).scalar()
            connection.execute(
                sa.text(
                    "INSERT INTO turn_requests (id, conversation_id, idempotency_key, "
                    "request_fingerprint, status, attempt_count, created_at, updated_at, "
                    "user_message_id, user_message_role, assistant_message_role, expires_at) "
                    "VALUES (:id, :conversation, 'k-1', :fingerprint, 'pending', 0, now(), now(), "
                    ":asked, 'user', 'assistant', now() + interval '365 days')"
                ),
                {
                    "id": turn_id,
                    "conversation": conversation_id,
                    "fingerprint": "a" * 64,
                    "asked": asked,
                },
            )
        return {
            "user": user_id,
            "conversation": conversation_id,
            "plain_conversation": plain_conversation,
            "source": source,
            "asked": asked,
            "note": note,
            "turn": turn_id,
        }

    return as_app(scratch, write)


def _conversation_boundary(scratch, conversation_id) -> int:
    def read(engine):
        with engine.connect() as connection:
            return connection.execute(
                sa.text("SELECT context_reset_boundary FROM conversations WHERE id = :id"),
                {"id": conversation_id},
            ).scalar()

    return as_app(scratch, read)


def test_0015_applies_to_a_populated_0014_database_and_leaves_it_at_null(empty):
    migrate(empty, MEASURES)
    found = _populated_0014(empty)

    migrate(empty, HEAD_REVISION)

    assert _version(empty) == [HEAD_REVISION]
    columns = _columns(empty, "turn_requests")
    assert columns["recipe_message_id"]["nullable"] is True
    assert columns["recipe_position"]["nullable"] is True
    assert columns["recipe_reset_boundary"]["nullable"] is True
    # Exact PostgreSQL types (the same the ORM declares).
    assert str(columns["recipe_message_id"]["type"]).upper() in ("BIGINT", "INTEGER")
    assert str(columns["recipe_position"]["type"]).upper() in ("INTEGER",)
    assert str(columns["recipe_reset_boundary"]["type"]).upper() in ("BIGINT", "INTEGER")
    checks = _checks(empty, "turn_requests")
    assert {
        "ck_turn_requests_recipe_binding_paired",
        "ck_turn_requests_recipe_message_id_range",
        "ck_turn_requests_recipe_position_range",
        "ck_turn_requests_recipe_reset_boundary_range",
    } <= set(checks)
    # No foreign key may block retaining or deleting the referenced message.
    fks = as_app(empty, lambda engine: sa.inspect(engine).get_foreign_keys("turn_requests"))
    assert not any(
        {"recipe_message_id", "recipe_reset_boundary"} & set(key["constrained_columns"])
        for key in fks
    )

    # A2-LOCK-09: the durable conversation boundary is added NOT NULL with the 0 default,
    # its CHECK is present, and the surviving reset marker is the backfilled value. A
    # conversation with no surviving marker keeps 0 (no cross-conversation contamination).
    conversation_columns = _columns(empty, "conversations")
    boundary_column = conversation_columns["context_reset_boundary"]
    assert boundary_column["nullable"] is False
    assert "0" in str(boundary_column["default"])
    assert str(boundary_column["type"]).upper() in ("BIGINT", "INTEGER")
    assert "ck_conversations_context_reset_boundary_non_negative" in _checks(
        empty, "conversations"
    )
    assert _conversation_boundary(empty, found["conversation"]) == found["note"]
    assert _conversation_boundary(empty, found["plain_conversation"]) == 0

    def read_existing(engine):
        with engine.connect() as connection:
            return connection.execute(
                sa.text(
                    "SELECT recipe_message_id, recipe_position, recipe_reset_boundary "
                    "FROM turn_requests WHERE id = :id"
                ),
                {"id": found["turn"]},
            ).one()

    row = as_app(empty, read_existing)
    assert tuple(row) == (None, None, None)  # the populated 0014 row is untouched

    def write_valid(engine):
        with engine.begin() as connection:
            connection.execute(
                sa.text(
                    "UPDATE turn_requests SET recipe_message_id = :source, recipe_position = 0, "
                    "recipe_reset_boundary = 0 WHERE id = :id"
                ),
                {"source": found["source"], "id": found["turn"]},
            )
            connection.execute(
                sa.text(
                    "UPDATE turn_requests SET recipe_message_id = 9007199254740991, "
                    "recipe_position = 4, recipe_reset_boundary = 9007199254740991 "
                    "WHERE id = :id"
                ),
                {"id": found["turn"]},
            )
            # The reference is a plain value: deleting its message is not blocked.
            connection.execute(
                sa.text("DELETE FROM messages WHERE id = :id"), {"id": found["source"]}
            )

    as_app(empty, write_valid)

    def refused(engine):
        for statement in (
            "UPDATE turn_requests SET recipe_message_id = NULL WHERE id = :id",  # partial
            "UPDATE turn_requests SET recipe_message_id = 0, recipe_position = 0, "
            "recipe_reset_boundary = 0 WHERE id = :id",  # below the range
            "UPDATE turn_requests SET recipe_message_id = 5, recipe_position = 5, "
            "recipe_reset_boundary = 0 WHERE id = :id",  # above the range
            "UPDATE turn_requests SET recipe_message_id = 5, recipe_position = 0, "
            "recipe_reset_boundary = 9007199254740992 WHERE id = :id",  # boundary too large
        ):
            with pytest.raises(sa.exc.IntegrityError):
                with engine.begin() as connection:
                    connection.execute(sa.text(statement), {"id": found["turn"]})

    as_app(empty, refused)


def test_0015_downgrades_to_the_populated_0014_schema_and_re_upgrades(empty):
    migrate(empty, MEASURES)
    found = _populated_0014(empty)
    migrate(empty, HEAD_REVISION)

    def bind(engine):
        with engine.begin() as connection:
            connection.execute(
                sa.text(
                    "UPDATE turn_requests SET recipe_message_id = :source, recipe_position = 0, "
                    "recipe_reset_boundary = 0 WHERE id = :id"
                ),
                {"source": found["source"], "id": found["turn"]},
            )

    as_app(empty, bind)

    downgrade(empty, MEASURES)

    assert _version(empty) == [MEASURES]
    assert not {"recipe_message_id", "recipe_position", "recipe_reset_boundary"} & set(
        _columns(empty, "turn_requests")
    )
    assert "context_reset_boundary" not in _columns(empty, "conversations")
    # The row itself (and its own columns) survives; only the 0015 fields are gone.
    def read_turn(engine):
        with engine.connect() as connection:
            return connection.execute(
                sa.text(
                    "SELECT idempotency_key, user_message_role, status FROM turn_requests WHERE id = :id"
                ),
                {"id": found["turn"]},
            ).one()

    assert tuple(as_app(empty, read_turn)) == ("k-1", "user", "pending")

    migrate(empty, HEAD_REVISION)

    assert _version(empty) == [HEAD_REVISION]
    row = as_app(empty, read_existing_for(found["turn"]))
    assert tuple(row) == (None, None, None)  # the binding is not expressible at 0014
    # The durable boundary is backfilled again from the surviving marker; the plain
    # conversation still has none.
    assert _conversation_boundary(empty, found["conversation"]) == found["note"]
    assert _conversation_boundary(empty, found["plain_conversation"]) == 0


def read_existing_for(turn_id):
    def read(engine):
        with engine.connect() as connection:
            return connection.execute(
                sa.text(
                    "SELECT recipe_message_id, recipe_position, recipe_reset_boundary "
                    "FROM turn_requests WHERE id = :id"
                ),
                {"id": turn_id},
            ).one()

    return read


def test_0013_and_0014_downgrade_and_upgrade_again(empty):
    migrate(empty, HEAD_REVISION)

    downgrade(empty, BEFORE_PROFILE)

    assert _version(empty) == [BEFORE_PROFILE]
    assert not {"text_size", "measure_glass_ml", "measure_teaspoon_ml", "measure_tablespoon_ml"} & set(
        _columns(empty)
    )

    migrate(empty, HEAD_REVISION)
    assert _version(empty) == [HEAD_REVISION]
    assert {"text_size", "measure_glass_ml", "measure_teaspoon_ml", "measure_tablespoon_ml"} <= set(
        _columns(empty)
    )


# --- 0004's offline refusal is asserted in the dialect tests -----------------------
# (tests/test_persistence_migrations.py: SQLite offline is refused with its documented
# error; PostgreSQL offline renders the CHECK swap. CI-11.)


# --- PP-01-A2-1-R2: two-connection reset/authorization concurrency (PREPARED, NOT RUN) --
#
# A2-LOCK-09 orders reset creation, turn acceptance and the final bound authorization by
# the conversation's row lock (every writer there takes `UPDATE conversations` first). The
# tests below exercise the actual supported reset operation (conversations.
# advance_context_reset) and the actual persistence transaction paths across TWO
# connections; they use barriers and committed events, not sleeps. They are prepared and
# collected but NOT executed here: PostgreSQL execution is authorized separately. See the
# implementation record for the handoff.

NOW = datetime(2026, 11, 30, 12, 0, 0, tzinfo=timezone.utc)
YEAR = timedelta(days=365)


def _seed_bound_world(engine) -> dict:
    """A user, a conversation and one stored structured recipe (an assistant message)."""
    factory = create_session_factory(engine)
    with factory() as db, db.begin():
        user = User(display_name="Elena")
        db.add(user)
        db.flush()
        conversation = cv.create_conversation(db, user.id, now=NOW)
        assistant = Message(
            conversation_id=conversation.id,
            role=MessageRole.ASSISTANT.value,
            content="Вот рецепт.",
            created_at=NOW,
            expires_at=NOW + YEAR,
        )
        db.add(assistant)
        db.flush()
        message_recipes.record_validated_recipes(
            db,
            assistant.id,
            (
                Recipe(
                    index=0,
                    title="Борщ",
                    servings="4 порции",
                    ingredients=(Ingredient("Свекла", "2 шт."),),
                    steps=("Сварить свеклу.",),
                ),
            ),
            now=NOW,
        )
        return {"user": user.id, "conversation": conversation.id, "source": assistant.id}


def _system_note_count(scratch, conversation_id) -> int:
    def read(engine):
        with engine.connect() as connection:
            return connection.execute(
                sa.text(
                    "SELECT count(*) FROM messages WHERE conversation_id = :id "
                    "AND role = 'system_note'"
                ),
                {"id": conversation_id},
            ).scalar()

    return as_app(scratch, read)


def test_a_reset_racing_a_bound_acceptance_cannot_revive_after_it_commits(empty):
    migrate(empty, HEAD_REVISION)
    accept_engine, reset_engine = empty.app_engine(), empty.app_engine()
    try:
        world = _seed_bound_world(accept_engine)
        barrier = threading.Barrier(2)
        outcome: dict = {}

        def accept():
            with create_session_factory(accept_engine)() as db:
                barrier.wait(timeout=20)
                try:
                    with db.begin():
                        outcome["claim"] = turns.begin_turn(
                            db,
                            world["user"],
                            world["conversation"],
                            "recipe-race",
                            "Вопрос",
                            clock=lambda: NOW,
                            lease=timedelta(seconds=90),
                            max_context_messages=40,
                            recipe=turns.RecipeBinding(world["source"], 0),
                            recipe_reader_enabled=True,
                        )
                except turns.RecipeConsentRequired as refusal:
                    outcome["consent_required"] = refusal.boundary

        def reset():
            with create_session_factory(reset_engine)() as db:
                barrier.wait(timeout=20)
                with db.begin():
                    outcome["boundary"] = cv.advance_context_reset(
                        db, world["user"], world["conversation"], clock=lambda: NOW
                    )

        threads = [threading.Thread(target=accept), threading.Thread(target=reset)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)

        assert outcome["boundary"] > 0
        assert _conversation_boundary(empty, world["conversation"]) == outcome["boundary"]
        if "claim" in outcome:
            # Accepted before the reset committed: it stored the earlier boundary, and the
            # final check after the reset refuses it terminally.
            claim = outcome["claim"]
            assert claim.recipe_reset_boundary == 0
            with create_session_factory(accept_engine)() as db, db.begin():
                reason = turns.revalidate_bound_claim(db, claim, clock=lambda: NOW)
            assert reason == turns.REFUSAL_AUTHORIZATION
        else:
            # Reset committed first: the recipe is now pre-boundary, so acceptance needs
            # explicit consent naming the new boundary; it is not silently accepted.
            assert outcome["consent_required"] == outcome["boundary"]
    finally:
        accept_engine.dispose()
        reset_engine.dispose()


def test_a_reset_before_the_final_authorization_check_prevents_the_call(empty):
    migrate(empty, HEAD_REVISION)
    engine, other = empty.app_engine(), empty.app_engine()
    try:
        world = _seed_bound_world(engine)
        factory = create_session_factory(engine)
        with factory() as db, db.begin():
            claim = turns.begin_turn(
                db,
                world["user"],
                world["conversation"],
                "recipe-final",
                "Вопрос",
                clock=lambda: NOW,
                lease=timedelta(seconds=90),
                max_context_messages=40,
                recipe=turns.RecipeBinding(world["source"], 0),
                recipe_reader_enabled=True,
            )
        assert isinstance(claim, turns.Claim)

        with create_session_factory(other)() as db, db.begin():
            cv.advance_context_reset(db, world["user"], world["conversation"], clock=lambda: NOW)

        with factory() as db, db.begin():
            reason = turns.revalidate_bound_claim(db, claim, clock=lambda: NOW)
        with factory() as db:
            stored = db.scalars(sa.select(TurnRequest)).one()

        assert reason == turns.REFUSAL_AUTHORIZATION  # the provider is never called
        assert stored.status == TurnStatus.CANCELLED.value
    finally:
        engine.dispose()
        other.dispose()


def test_concurrent_resets_serialize_and_the_boundary_is_the_greater(empty):
    migrate(empty, HEAD_REVISION)
    engine_a, engine_b = empty.app_engine(), empty.app_engine()
    try:
        world = _seed_bound_world(engine_a)
        barrier = threading.Barrier(2)
        found: list[int] = []

        def reset(engine):
            with create_session_factory(engine)() as db:
                barrier.wait(timeout=20)
                with db.begin():
                    found.append(
                        cv.advance_context_reset(
                            db, world["user"], world["conversation"], clock=lambda: NOW
                        )
                    )

        threads = [
            threading.Thread(target=reset, args=(engine_a,)),
            threading.Thread(target=reset, args=(engine_b,)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)

        assert len(found) == 2 and len(set(found)) == 2
        assert _conversation_boundary(empty, world["conversation"]) == max(found)
        assert _system_note_count(empty, world["conversation"]) == 2
    finally:
        engine_a.dispose()
        engine_b.dispose()


def test_a_rolled_back_reset_leaves_no_partial_boundary(empty):
    migrate(empty, HEAD_REVISION)
    engine = empty.app_engine()
    try:
        world = _seed_bound_world(engine)
        with create_session_factory(engine)() as db:
            try:
                with db.begin():
                    cv.advance_context_reset(
                        db, world["user"], world["conversation"], clock=lambda: NOW
                    )
                    raise RuntimeError("the caller changed its mind")
            except RuntimeError:
                pass
        assert _conversation_boundary(empty, world["conversation"]) == 0
        assert _system_note_count(empty, world["conversation"]) == 0
    finally:
        engine.dispose()


def test_a_raw_system_note_does_not_move_the_boundary_but_the_supported_reset_does(empty):
    migrate(empty, HEAD_REVISION)
    engine = empty.app_engine()
    try:
        world = _seed_bound_world(engine)
        # A lower-level note, inserted outside the supported operation: sequence id
        # allocated, boundary untouched.
        with create_session_factory(engine)() as db, db.begin():
            db.add(
                Message(
                    conversation_id=world["conversation"],
                    role=MessageRole.SYSTEM_NOTE.value,
                    content="raw",
                    created_at=NOW,
                    expires_at=NOW + YEAR,
                )
            )
        assert _conversation_boundary(empty, world["conversation"]) == 0

        with create_session_factory(engine)() as db, db.begin():
            boundary = cv.advance_context_reset(
                db, world["user"], world["conversation"], clock=lambda: NOW
            )
        assert boundary > 0
        assert _conversation_boundary(empty, world["conversation"]) == boundary
    finally:
        engine.dispose()


def test_an_unobserved_reset_that_is_purged_does_not_revive(empty):
    migrate(empty, HEAD_REVISION)
    engine, other = empty.app_engine(), empty.app_engine()
    try:
        world = _seed_bound_world(engine)
        factory = create_session_factory(engine)
        with factory() as db, db.begin():
            claim = turns.begin_turn(
                db,
                world["user"],
                world["conversation"],
                "recipe-unseen",
                "Вопрос",
                clock=lambda: NOW,
                lease=timedelta(seconds=90),
                max_context_messages=40,
                recipe=turns.RecipeBinding(world["source"], 0),
                recipe_reader_enabled=True,
            )
        assert isinstance(claim, turns.Claim)

        # A reset no retry observes, then its marker is purged.
        with create_session_factory(other)() as db, db.begin():
            boundary = cv.advance_context_reset(
                db, world["user"], world["conversation"], clock=lambda: NOW
            )
        with factory() as db, db.begin():
            db.execute(
                sa.delete(Message).where(Message.id == boundary).execution_options(
                    synchronize_session=False
                )
            )
        assert _conversation_boundary(empty, world["conversation"]) == boundary  # durable

        with factory() as db, db.begin():
            reason = turns.revalidate_bound_claim(db, claim, clock=lambda: NOW)
        with factory() as db:
            stored = db.scalars(sa.select(TurnRequest)).one()
            recipe = message_recipes.get_recipe_in_conversation(
                db, world["user"], world["conversation"], world["source"], 0, now=NOW
            )

        assert reason == turns.REFUSAL_AUTHORIZATION  # the provider is never called
        assert stored.status == TurnStatus.CANCELLED.value
        assert recipe.title == "Борщ"  # the source itself was still available
    finally:
        engine.dispose()
        other.dispose()
