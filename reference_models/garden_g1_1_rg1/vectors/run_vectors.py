"""Run the RG-1 PostgreSQL 16 vector catalog (RG1-41) in an isolated database.

Safety: requires GARDEN_VECTOR_DSN pointing to a database whose name starts
with ``garden_vectors`` and GARDEN_VECTORS_CONFIRM_ISOLATED=1.  It resets the
schema of that throwaway database for every vector.  Never point this at a
project or production database.

Dependencies: psycopg 3.x, SQLAlchemy 2.0.x (existing project runtime deps).
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Optional

import psycopg
import sqlalchemy as sa
from sqlalchemy.exc import SQLAlchemyError

HERE = Path(__file__).resolve().parent
SCHEMA_SQL = (HERE / "schema.sql").read_text(encoding="utf-8")
FIXTURES_SQL = (HERE / "fixtures.sql").read_text(encoding="utf-8")

U1 = "10000000-0000-4000-8000-000000000001"
U2 = "10000000-0000-4000-8000-000000000002"
U_DEL = "10000000-0000-4000-8000-000000000003"
B1 = "20000000-0000-4000-8000-000000000001"

TS = "'2027-01-01T10:00:00Z'"


def bid(n: int) -> str:
    return f"20000000-0000-4000-8000-{1000 + n:012d}"


def lid(n: int) -> str:
    return f"30000000-0000-4000-8000-{1000 + n:012d}"


def literal(v: Any) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, Raw):
        return v.sql
    if isinstance(v, int):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"


class Raw:
    def __init__(self, sql: str):
        self.sql = sql


def insert_batch(n: int, **fields) -> str:
    base = {
        "id": Raw(f"'{bid(n)}'"),
        "user_id": Raw(f"'{U1}'"),
        "culture": "Томат",
        "culture_search": "томат",
        "remaining_kind": "unknown",
        "expiry_precision": "unknown",
        "created_at": Raw("now()"),
        "updated_at": Raw("now()"),
    }
    base.update(fields)
    cols = ", ".join(base.keys())
    vals = ", ".join(literal(v) for v in base.values())
    return f"INSERT INTO garden_seed_batches ({cols}) VALUES ({vals});"


def update_expiry(*, precision="day", year=None, month=None, day=None) -> str:
    sets = [f"expiry_precision='{precision}'",
            f"expiry_year={literal(year) if year is not None else 'NULL'}",
            f"expiry_month={literal(month) if month is not None else 'NULL'}",
            f"expiry_day={literal(day) if day is not None else 'NULL'}"]
    return (f"UPDATE garden_seed_batches SET {', '.join(sets)} "
            f"WHERE id='{B1}';")


def ledger_insert(n: int, *, user_id=U1, key: Raw | str, fp: Raw | str,
                  batch_id: Optional[str] = B1) -> str:
    k = key.sql if isinstance(key, Raw) else literal(key)
    f = fp.sql if isinstance(fp, Raw) else literal(fp)
    b = "NULL" if batch_id is None else f"'{batch_id}'"
    return (
        "INSERT INTO garden_seed_batch_requests "
        "(id, user_id, idempotency_key, request_fingerprint, batch_id, created_at) "
        f"VALUES ('{lid(n)}', '{user_id}', {k}, {f}, {b}, now());"
    )


PSYCOPG_BY_SQLSTATE = {
    "23514": "CheckViolation",
    "23502": "NotNullViolation",
    "23505": "UniqueViolation",
    "23503": "ForeignKeyViolation",
    "22001": "StringDataRightTruncation",
    "22P02": "InvalidTextRepresentation",
    "42804": "DatatypeMismatch",
    "22021": "CharacterNotInRepertoire",
    "54000": "ProgramLimitExceeded",
}


def V(id_: str, sql: str, operand_type: str, *, desc: str,
      mode="error", expected: Optional[dict] = None, setup=(),
      params=None, sa_params=None, sa_check=True,
      post_select: Optional[str] = None,
      expected_select: Any = None,
      custom: Optional[str] = None) -> dict:
    exp = dict(expected or {})
    # psycopg exposes the specific SQLSTATE subclass; SQLAlchemy wraps by
    # SQLSTATE class.  Normalise expected psycopg class from SQLSTATE.
    if exp.get("sqlstate") in PSYCOPG_BY_SQLSTATE:
        exp["psycopg_class"] = PSYCOPG_BY_SQLSTATE[exp["sqlstate"]]
    return {
        "id": id_, "desc": desc, "sql": sql, "operand_type": operand_type,
        "mode": mode, "expected": exp, "setup": list(setup),
        "params": params, "sa_params": sa_params, "sa_check": sa_check,
        "post_select": post_select, "expected_select": expected_select,
        "custom": custom,
    }


def check_unchanged(sql) -> dict:
    return {"sqlstate": sql, "unchanged": True}


def build_vectors() -> list[dict]:
    vs: list[dict] = []

    # --- V01–V10 expiry CHECK negatives (UPDATE base batch) ---
    expiry_neg = [
        ("V01", update_expiry(precision="day", year=2027, month=2, day=0),
         "инт. день 0", 23514, "ck_garden_seed_batches_expiry_shape"),
        ("V02", update_expiry(precision="day", year=2027, month=2, day=-1),
         "int день -1", 23514, "ck_garden_seed_batches_expiry_shape"),
        ("V03", update_expiry(precision="day", year=2027, month=1, day=32),
         "int month=1 day=32", 23514, "ck_garden_seed_batches_expiry_shape"),
        ("V04", update_expiry(precision="day", year=2027, month=2, day=30),
         "int 30.02.2027", 23514, "ck_garden_seed_batches_expiry_shape"),
        ("V05", update_expiry(precision="day", year=2027, month=2, day=29),
         "int 29.02.2027 non-leap", 23514, "ck_garden_seed_batches_expiry_shape"),
        ("V06", update_expiry(precision="day", year=1900, month=2, day=29),
         "int 29.02.1900 century non-leap", 23514, "ck_garden_seed_batches_expiry_shape"),
        ("V07", update_expiry(precision="day", year=2100, month=2, day=29),
         "int 29.02.2100 century non-leap", 23514, "ck_garden_seed_batches_expiry_shape"),
        ("V08", update_expiry(precision="month", year=2027, month=0),
         "int month 0", 23514, "ck_garden_seed_batches_expiry_shape"),
        ("V09", update_expiry(precision="month", year=2027, month=13),
         "int month 13", 23514, "ck_garden_seed_batches_expiry_shape"),
        ("V10", update_expiry(precision="day", year=2027, month=4, day=31),
         "int 31.04.2027", 23514, "ck_garden_seed_batches_expiry_shape"),
    ]
    for vid, sql, desc, state, cons in expiry_neg:
        vs.append(V(vid, sql, desc, desc=desc, expected={
            "sqlstate": f"{state}", "psycopg_class": "IntegrityError",
            "sqlalchemy_class": "IntegrityError", "constraint": cons,
            "unchanged": True,
        }))

    # --- V11–V14 valid expiry (UPDATE base batch) ---
    for vid, y, m, d, desc in [
        ("V11", 2028, 2, 29, "29.02.2028 leap"),
        ("V12", 2000, 2, 29, "29.02.2000 leap"),
        ("V13", 2027, 1, 31, "31.01.2027"),
        ("V14", 2027, 4, 30, "30.04.2027"),
    ]:
        vs.append(V(
            vid, update_expiry(precision="day", year=y, month=m, day=d),
            f"int {y}/{m}/{d}", desc=desc, mode="success",
            expected={"sqlstate": None, "rowcount": 1,
                      "stored": f"day / {y} / {m} / {d}"},
            post_select=("SELECT expiry_precision || ' / ' || expiry_year "
                         f"|| ' / ' || expiry_month || ' / ' || expiry_day "
                         f"FROM garden_seed_batches WHERE id='{B1}';"),
            expected_select=f"day / {y} / {m} / {d}",
            sa_check=False,
        ))

    # --- V15–V23 remaining/origin inserts ---
    def ins(n, desc, operand, expected, **fields):
        return V(f"V{n}", insert_batch(n, **fields), operand, desc=desc,
                 expected=expected)

    vs.append(ins(15, "culture NULL -> NOT NULL", "NULL",
                  {"sqlstate": "23502", "psycopg_class": "IntegrityError",
                   "sqlalchemy_class": "IntegrityError", "unchanged": True},
                  culture=None, culture_search="x"))
    vs.append(ins(16, "remaining_kind=exact count NULL -> shape CHECK",
                  "NULL/integer",
                  {"sqlstate": "23514", "psycopg_class": "IntegrityError",
                   "sqlalchemy_class": "IntegrityError",
                   "constraint": "ck_garden_seed_batches_remaining_shape",
                   "unchanged": True},
                  remaining_kind="exact", remaining_count=None))
    vs.append(ins(17, "exact count=0 -> CHECK", "integer",
                  {"sqlstate": "23514", "psycopg_class": "IntegrityError",
                   "sqlalchemy_class": "IntegrityError",
                   "constraint": "ck_garden_seed_batches_remaining_shape",
                   "unchanged": True},
                  remaining_kind="exact", remaining_count=0))
    vs.append(ins(18, "zero with count=5 -> CHECK", "integer",
                  {"sqlstate": "23514", "psycopg_class": "IntegrityError",
                   "sqlalchemy_class": "IntegrityError",
                   "constraint": "ck_garden_seed_batches_remaining_shape",
                   "unchanged": True},
                  remaining_kind="zero", remaining_count=5))
    vs.append(ins(19, "fraction 'some' -> dictionary CHECK", "text",
                  {"sqlstate": "23514", "psycopg_class": "IntegrityError",
                   "sqlalchemy_class": "IntegrityError",
                   "constraint": "ck_garden_seed_batches_remaining_shape",
                   "unchanged": True},
                  remaining_kind="fraction", remaining_fraction="some"))
    vs.append(ins(20, "qualitative 'little' accepted", "text",
                  {"sqlstate": None, "rowcount": 1,
                   "stored": "remaining_kind='qualitative', remaining_qualifier='little'"},
                  remaining_kind="qualitative", remaining_qualifier="little",
                  ) | {"mode": "success", "post_select":
                       ("SELECT remaining_kind || '=' || remaining_qualifier "
                        f"FROM garden_seed_batches WHERE id='{bid(20)}';"),
                       "expected_select":
                       "qualitative=little", "sa_check": False})
    vs.append(ins(21, "origin='gift' -> origin CHECK", "text",
                  {"sqlstate": "23514", "psycopg_class": "IntegrityError",
                   "sqlalchemy_class": "IntegrityError",
                   "constraint": "ck_garden_seed_batches_origin",
                   "unchanged": True},
                  origin="gift"))
    vs.append(ins(22, "purchased + collected_year -> cross CHECK",
                  "text/smallint",
                  {"sqlstate": "23514", "psycopg_class": "IntegrityError",
                   "sqlalchemy_class": "IntegrityError",
                   "constraint": "ck_garden_seed_batches_collected_year",
                   "unchanged": True},
                  origin="purchased", collected_year=2025))
    vs.append(ins(23, "self_collected + 2100 accepted", "text/smallint",
                  {"sqlstate": None, "rowcount": 1,
                   "stored": "origin='self_collected', collected_year=2100"},
                  origin="self_collected", collected_year=2100) | {
        "mode": "success",
        "post_select": ("SELECT origin || '=' || collected_year "
                        f"FROM garden_seed_batches WHERE id='{bid(23)}';"),
        "expected_select": "self_collected=2100", "sa_check": False})

    # --- V24 varchar(100) overflow before CHECK ---
    vs.append(V("V24", insert_batch(24, culture=Raw("repeat('x',101)"),
                                    culture_search="x"),
                "text expression (not varchar(100))",
                desc="culture length 101 -> varchar(100) 22001 before CHECK",
                expected={"sqlstate": "22001",
                          "psycopg_class": "StringDataRightTruncation",
                          "sqlalchemy_class": "DataError", "unchanged": True}))

    # --- V25–V30 integer assignment/type expression errors ---
    vers = [
        ("V25", "'abc'", "untyped string literal", "22P02",
         "InvalidTextRepresentation", "DataError", "нечисловая строка"),
        ("V26", "'1.5'", "untyped string literal", "22P02",
         "InvalidTextRepresentation", "DataError", "дробная строка"),
        ("V27", "CAST('abc' AS text)", "typed text", "42804",
         "DatatypeMismatch", "ProgrammingError", "typed text в integer"),
        ("V28", "CAST('1.5' AS varchar)", "typed varchar", "42804",
         "DatatypeMismatch", "ProgrammingError", "typed varchar в integer"),
        ("V29", "TRUE", "boolean", "42804",
         "DatatypeMismatch", "ProgrammingError", "boolean в integer"),
        ("V30", "ARRAY[1]", "integer[]", "42804",
         "DatatypeMismatch", "ProgrammingError", "integer[] в integer"),
    ]
    for vid, expr, operand, state, pgclass, saclass, desc in vers:
        vs.append(V(vid, insert_batch(int(vid[1:]), version=Raw(expr)),
                    operand, desc=desc, expected={
                        "sqlstate": f"{state}",
                        "psycopg_class": pgclass,
                        "sqlalchemy_class": saclass,
                        "unchanged": True}))

    # --- V31–V33 positive text assignments ---
    vs.append(V("V31", insert_batch(31, notes=Raw("TRUE")), "boolean",
                desc="boolean TRUE assigned to varchar notes",
                mode="success",
                expected={"sqlstate": None, "rowcount": 1,
                          "stored": "'true' (length=4)"},
                post_select=("SELECT notes || '|' || length(notes) "
                             f"FROM garden_seed_batches WHERE id='{bid(31)}';"),
                expected_select="true|4", sa_check=False))
    vs.append(V("V32", insert_batch(32, notes=Raw("ARRAY[1]")), "integer[]",
                desc="integer[] assigned to varchar notes",
                mode="success",
                expected={"sqlstate": None, "rowcount": 1,
                          "stored": "'{1}' (length=3)"},
                post_select=("SELECT notes || '|' || length(notes) "
                             f"FROM garden_seed_batches WHERE id='{bid(32)}';"),
                expected_select="{1}|3", sa_check=False))
    vs.append(V("V33",
                "SET bytea_output='hex';\n" + insert_batch(
                    33, notes=Raw("decode('616263','hex')")),
                "bytea (bytea_output=hex)",
                desc="bytea assigned to varchar notes; hex output",
                mode="success",
                expected={"sqlstate": None, "rowcount": 1,
                          "stored": "'\\x616263' (length=8)"},
                post_select=("SELECT notes || '|' || length(notes) "
                             f"FROM garden_seed_batches WHERE id='{bid(33)}';"),
                expected_select="\\x616263|8", sa_check=False,
                custom="v33"))

    # --- V34–V35 numeric -> integer assignment ---
    vs.append(V("V34", insert_batch(34, version=Raw("CAST(1.5 AS numeric)")),
                "numeric", desc="numeric 1.5 -> integer rounds to 2",
                mode="success",
                expected={"sqlstate": None, "rowcount": 1, "stored": "version=2"},
                post_select=f"SELECT version FROM garden_seed_batches WHERE id='{bid(34)}';",
                expected_select=2, sa_check=False))
    vs.append(V("V35", insert_batch(35, version=Raw("CAST(0.4 AS numeric)")),
                "numeric", desc="numeric 0.4 -> integer 0 fails version CHECK",
                expected={"sqlstate": "23514",
                          "psycopg_class": "IntegrityError",
                          "sqlalchemy_class": "IntegrityError",
                          "constraint": "ck_garden_seed_batches_version",
                          "unchanged": True}))

    # --- V36/V37/V38 NUL and encoding server errors ---
    vs.append(V("V36", "SELECT chr(0);", "text (server)",
                desc="SELECT chr(0) -> 54000 program_limit_exceeded",
                expected={"sqlstate": "54000",
                          "psycopg_class": "ProgramLimitExceeded",
                          "sqlalchemy_class": "not_normalized",
                          "sqlalchemy_observed": "OperationalError",
                          "unchanged": True}))
    vs.append(V("V37", "SELECT convert_from(decode('00','hex'), 'UTF8');",
                "bytea -> text (server)",
                desc="server-side NUL byte to UTF8 text -> 22021",
                expected={"sqlstate": "22021",
                          "psycopg_class": "CharacterNotInRepertoire",
                          "sqlalchemy_class": "DataError",
                          "unchanged": True}))
    vs.append(V("V38", insert_batch(38, notes=Raw("chr(0)")), "text (server)",
                desc="INSERT notes=chr(0) -> 54000",
                expected={"sqlstate": "54000",
                          "psycopg_class": "ProgramLimitExceeded",
                          "sqlalchemy_class": "not_normalized",
                          "sqlalchemy_observed": "OperationalError",
                          "unchanged": True}))

    # --- V39–V43 ledger key/fingerprint checks ---
    vs.append(V("V39", ledger_insert(39, key=Raw("'A B'"),
                                     fp=Raw("repeat('a',64)")),
                "text", desc="idempotency key contains space -> key_chars CHECK",
                expected={"sqlstate": "23514",
                          "psycopg_class": "IntegrityError",
                          "sqlalchemy_class": "IntegrityError",
                          "constraint": "ck_garden_seed_batch_requests_key_chars",
                          "unchanged": True}))
    vs.append(V("V40", ledger_insert(40, key=Raw("repeat('A',129)"),
                                     fp=Raw("repeat('a',64)")),
                "text expression (not varchar(128))",
                desc="key length 129 -> varchar(128) 22001 before CHECK",
                expected={"sqlstate": "22001",
                          "psycopg_class": "StringDataRightTruncation",
                          "sqlalchemy_class": "DataError", "unchanged": True}))
    vs.append(V("V41", ledger_insert(41, key="k1",
                                     fp=Raw("repeat('a',63)")),
                "text expression", desc="fingerprint 63 chars -> fingerprint_chars CHECK",
                expected={"sqlstate": "23514",
                          "psycopg_class": "IntegrityError",
                          "sqlalchemy_class": "IntegrityError",
                          "constraint": "ck_garden_seed_batch_requests_fingerprint_chars",
                          "unchanged": True}))
    vs.append(V("V42", ledger_insert(42, key="k2",
                                     fp=Raw("repeat('g',64)")),
                "text expression", desc="fingerprint contains 'g' -> chars CHECK",
                expected={"sqlstate": "23514",
                          "psycopg_class": "IntegrityError",
                          "sqlalchemy_class": "IntegrityError",
                          "constraint": "ck_garden_seed_batch_requests_fingerprint_chars",
                          "unchanged": True}))
    vs.append(V("V43", ledger_insert(43, key="k3",
                                     fp=Raw("repeat('a',65)")),
                "text expression (not varchar(64))",
                desc="fingerprint 65 chars -> varchar(64) 22001",
                expected={"sqlstate": "22001",
                          "psycopg_class": "StringDataRightTruncation",
                          "sqlalchemy_class": "DataError", "unchanged": True}))

    # --- V44–V47 positive ledger, unique conflict, composite FK, NO ACTION ---
    vs.append(V("V44", ledger_insert(44, key="key-ok",
                                     fp=Raw("repeat('a',64)"), batch_id=B1),
                "text/uuid", desc="valid ledger insert with active own batch",
                mode="success",
                expected={"sqlstate": None, "rowcount": 1,
                          "stored": "key-ok -> B1 -> " + "a" * 64},
                post_select=("SELECT idempotency_key || '->' || batch_id "
                             "|| '->' || request_fingerprint "
                             "FROM garden_seed_batch_requests "
                             f"WHERE id='{lid(44)}';"),
                expected_select=f"key-ok->{B1}->{'a' * 64}",
                sa_check=False))
    setup45 = ledger_insert(45, key="key-dup", fp=Raw("repeat('a',64)"),
                            batch_id=B1)
    vs.append(V("V45",
                ledger_insert(46, key="key-dup", fp=Raw("repeat('b',64)"),
                              batch_id=B1),
                "text", desc="duplicate (user_id, idempotency_key) -> unique_violation",
                setup=[setup45],
                expected={"sqlstate": "23505",
                          "psycopg_class": "UniqueViolation",
                          "sqlalchemy_class": "IntegrityError",
                          "constraint": "uq_garden_seed_batch_requests_user_key",
                          "unchanged": True}))
    vs.append(V("V46", ledger_insert(46, user_id=U2, key="key-u2",
                                     fp=Raw("repeat('a',64)"), batch_id=B1),
                "uuid", desc="user2 ledger references user1 batch -> composite FK 23503",
                expected={"sqlstate": "23503",
                          "psycopg_class": "ForeignKeyViolation",
                          "sqlalchemy_class": "IntegrityError",
                          "constraint": "fk_garden_seed_batch_requests_batch",
                          "unchanged": True}))
    setup47 = ledger_insert(47, key="key-fk", fp=Raw("repeat('a',64)"),
                            batch_id=B1)
    vs.append(V("V47", f"DELETE FROM garden_seed_batches WHERE id='{B1}';",
                "uuid", desc="delete batch with active ledger -> ON DELETE NO ACTION 23503",
                setup=[setup47],
                expected={"sqlstate": "23503",
                          "psycopg_class": "ForeignKeyViolation",
                          "sqlalchemy_class": "IntegrityError",
                          "constraint": "fk_garden_seed_batch_requests_batch",
                          "unchanged": True}))

    # --- V48 user cascade ---
    setup48 = [
        f"INSERT INTO users (id) VALUES ('{U_DEL}');",
        (f"INSERT INTO garden_seed_batches (id,user_id,culture,culture_search,"
         f"remaining_kind,expiry_precision,created_at,updated_at) VALUES "
         f"('{bid(48)}','{U_DEL}','Томат','томат','unknown','unknown',now(),now());"),
        ledger_insert(48, user_id=U_DEL, key="key-del",
                      fp=Raw("repeat('a',64)"), batch_id=bid(48)),
    ]
    vs.append(V("V48", f"DELETE FROM users WHERE id='{U_DEL}';", "uuid",
                desc="delete user -> cascades both Garden tables",
                setup=setup48, mode="success",
                expected={"sqlstate": None, "rowcount": 1,
                          "stored": "garden_seed_batches=0, garden_seed_batch_requests=0 for U_DEL"},
                post_select=(
                    "SELECT (SELECT count(*) FROM garden_seed_batches WHERE user_id="
                    f"'{U_DEL}')::text || ',' || "
                    "(SELECT count(*) FROM garden_seed_batch_requests WHERE user_id="
                    f"'{U_DEL}')::text;"),
                expected_select="0,0", sa_check=False, custom="v48"))

    # --- V49 stored boolean/array/bytea text values ---
    setup49 = [
        insert_batch(49, notes=Raw("TRUE")),
        insert_batch(50, notes=Raw("ARRAY[1]")),
        "SET bytea_output='hex';",
        insert_batch(51, notes=Raw("decode('616263','hex')")),
    ]
    vs.append(V(
        "V49",
        "SELECT notes, length(notes) FROM garden_seed_batches "
        f"WHERE id IN ('{bid(49)}','{bid(50)}','{bid(51)}') ORDER BY id;",
        "—", desc="select stored notes/length for V31–V33 assignments",
        setup=setup49, mode="select",
        expected={"sqlstate": None,
                  "stored": "[('true',4), ('{1}',3), ('\\\\x616263',8)]"},
        expected_select=[["true", 4], ["{1}", 3], ["\\x616263", 8]],
        sa_check=False, custom="v49"))

    # --- V51 sequence: negative UPDATEs rolled back, then positive V14 ---
    vs.append(V("V51",
                "SELECT expiry_precision, expiry_year, expiry_month, expiry_day "
                f"FROM garden_seed_batches WHERE id='{B1}';",
                "integer sequence", desc="negative UPDATEs rolled back; V14 accepted; row = day/2027/4/30",
                mode="select", custom="v51",
                expected={"sqlstate": None, "stored": "day / 2027 / 4 / 30"},
                expected_select=["day", 2027, 4, 30], sa_check=False))

    # --- P01 client-side NUL bind ---
    vs.append(V(
        "P01", "INSERT INTO vec_t (notes) VALUES (%s); -- param: Python str 'a\\x00b'",
        "text-параметр с U+0000 (bind)", desc="client psycopg.DataError before send; sqlstate None",
        mode="client_error", params=("a\x00b",),
        expected={"sqlstate": None, "psycopg_class": "DataError",
                  "sqlalchemy_class": "DataError", "unchanged": True},
        custom="p01"))

    # --- P17 series of errors + ROLLBACK leaves base row unchanged ---
    vs.append(V(
        "P17", "SELECT notes, version FROM garden_seed_batches "
        f"WHERE id='{B1}';",
        "—", desc="after series of errors and ROLLBACK base row preserved ('base',1)",
        mode="select", custom="p17",
        expected={"sqlstate": None, "stored": "base, 1"},
        expected_select=["base", 1], sa_check=False))

    return vs


def supplementary_vectors() -> list[dict]:
    """New, non-historical supplementary vectors (NOT replacements claimed for
    missing V50/P02–P16; see GAPS)."""
    vs: list[dict] = []
    # N01: invalid UUID text literal -> 22P02 (PostgreSQL native uuid type;
    # relevant to historical RG1-35 N/A disposition).
    sql = insert_batch(901, id=Raw("'not-a-uuid'"))
    vs.append(V("N01", sql, "untyped string literal into uuid",
                desc="invalid UUID literal into PostgreSQL uuid -> 22P02",
                expected={"sqlstate": "22P02",
                          "psycopg_class": "InvalidTextRepresentation",
                          "sqlalchemy_class": "DataError",
                          "unchanged": True}))
    # N02: Python int bind into integer version -> accepted
    vs.append(V("N02", "INSERT INTO garden_seed_batches (id,user_id,culture,"
                "culture_search,remaining_kind,expiry_precision,version,"
                "created_at,updated_at) VALUES (%s,%s,%s,%s,%s,%s,%s,now(),now());",
                "Python int bind -> integer",
                desc="client int parameter accepted as version=1",
                mode="success",
                params=(bid(902), U1, "Томат", "томат", "unknown", "unknown", 1),
                custom="param_success",
                expected={"sqlstate": None, "rowcount": 1, "stored": "version=1"},
                post_select=f"SELECT version FROM garden_seed_batches WHERE id='{bid(902)}';",
                expected_select=1, sa_check=False))
    # N03: Python bool bind into integer version -> 42804
    vs.append(V("N03", "INSERT INTO garden_seed_batches (id,user_id,culture,"
                "culture_search,remaining_kind,expiry_precision,version,"
                "created_at,updated_at) VALUES (%s,%s,%s,%s,%s,%s,%s,now(),now());",
                "Python bool bind -> boolean -> integer",
                desc="client bool parameter into integer column -> datatype_mismatch",
                mode="client_error",
                params=(bid(903), U1, "Томат", "томат", "unknown", "unknown", True),
                sa_check=False,
                expected={"sqlstate": "42804",
                          "psycopg_class": "DatatypeMismatch",
                          "unchanged": True}))
    return vs


GAPS = [
    {"id": "V50", "status": "EXCLUDED (historical definition absent; Q14)",
     "disposition": "excluded",
     "rationale": (
         "Q14: 52 defined normative IDs are RUN/PASS; the 16 undefined historical IDs are "
         "excluded from RUN/PASS. Contract §3.5 defines V49 and V51 but not V50; V50 is not "
         "reconstructed and not replaced. N01–N03 remain supplementary new IDs only."),
     "replacement_id": None},
    *[{"id": f"P{i:02d}", "status": "EXCLUDED (historical definition absent; Q14)",
       "disposition": "excluded",
       "rationale": (
           "P02–P16 have no definition in Contract §3.5. Per Q14 they are excluded from "
           "RUN/PASS, not reconstructed, and not claimed as coverage. N01–N03 remain "
           "supplementary new IDs only (not replacements for these historical IDs).")}
      for i in range(2, 17)],
]


def reset_and_fixture(conn: psycopg.Connection, setup: list[str]) -> None:
    with conn.cursor() as cur:
        cur.execute("DROP TABLE IF EXISTS vec_t CASCADE;")
        cur.execute("DROP TABLE IF EXISTS garden_seed_batch_requests CASCADE;")
        cur.execute("DROP TABLE IF EXISTS garden_seed_batches CASCADE;")
        cur.execute("DROP TABLE IF EXISTS users CASCADE;")
        cur.execute(SCHEMA_SQL)
        cur.execute(FIXTURES_SQL)
        for s in setup:
            cur.execute(s)
    conn.commit()


BATCH_COLS = (
    "id, user_id, culture, culture_search, variety, variety_search, "
    "remaining_kind, remaining_count, remaining_fraction, "
    "remaining_qualifier, expiry_precision, expiry_year, expiry_month, "
    "expiry_day, manufacturer, origin, collected_year, sowing_period, "
    "growing_features, plant_height, package_instructions, notes, "
    "last_reviewed_at, version, created_at, updated_at"
)
LEDGER_COLS = (
    "id, user_id, idempotency_key, request_fingerprint, batch_id, created_at"
)


def full_snapshot(conn: psycopg.Connection) -> tuple:
    """Complete content of every table/column touched by the catalog,
    including the `users` table (R3: V51/P17 rollback verification)."""
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM users ORDER BY id;")
        users = tuple(cur.fetchall())
        cur.execute(f"SELECT {BATCH_COLS} FROM garden_seed_batches ORDER BY id;")
        batches = tuple(cur.fetchall())
        cur.execute(f"SELECT {LEDGER_COLS} FROM garden_seed_batch_requests "
                    "ORDER BY id;")
        ledger = tuple(cur.fetchall())
        cur.execute("SELECT notes FROM vec_t ORDER BY notes NULLS FIRST;")
        vec = tuple(cur.fetchall())
    return (users, batches, ledger, vec)


def snapshot(conn: psycopg.Connection) -> tuple:
    # Kept name for minimal churn; now compares ALL rows and ALL columns.
    return full_snapshot(conn)


def error_info(exc: BaseException) -> dict:
    sqlstate = getattr(exc, "sqlstate", None)
    diag = getattr(exc, "diag", None)
    constraint = getattr(diag, "constraint_name", None) if diag else None
    return {
        "psycopg_class": type(exc).__name__,
        "psycopg_module": type(exc).__module__,
        "sqlstate": sqlstate,
        "constraint": constraint,
        "diag_message": getattr(diag, "message_primary", None) if diag else str(exc),
    }


def sa_class_for(sql: str, params: dict | None, engine: sa.Engine) -> dict:
    from sqlalchemy import text
    try:
        with engine.connect() as c:
            try:
                c.execute(text(sql), params or {})
                c.commit()
                return {"sqlalchemy_class": None, "sqlstate": None,
                        "orig_class": None}
            except SQLAlchemyError as e:
                orig = getattr(e, "orig", None)
                info = {
                    "sqlalchemy_class": type(e).__name__,
                    "orig_class": type(orig).__name__ if orig is not None else None,
                    "sqlstate": getattr(orig, "sqlstate", None),
                }
                c.rollback()
                return info
    except Exception as e:  # pragma: no cover
        return {"sqlalchemy_class": f"ENGINE-{type(e).__name__}",
                "sqlstate": None, "orig_class": None}


def run_one(conn: psycopg.Connection, engine: sa.Engine, v: dict) -> dict:
    reset_and_fixture(conn, v["setup"])
    before = snapshot(conn)
    out = {
        "id": v["id"], "desc": v["desc"], "sql": v["sql"],
        "operand_type": v["operand_type"],
        "mode": v["mode"],
        "setup": list(v["setup"]),
        "params": repr(v["params"]) if v["params"] is not None else None,
        "expected": v["expected"],
        "actual": {},
        "pass": False,
    }
    custom = v.get("custom")
    try:
        # ---- custom sequences -------------------------------------------
        if custom == "v51":
            neg_sqls = [
                update_expiry(precision="day", year=2027, month=2, day=0),
                update_expiry(precision="day", year=2027, month=2, day=-1),
                update_expiry(precision="day", year=2027, month=1, day=32),
                update_expiry(precision="day", year=2027, month=2, day=30),
                update_expiry(precision="day", year=2027, month=2, day=29),
                update_expiry(precision="day", year=1900, month=2, day=29),
                update_expiry(precision="day", year=2100, month=2, day=29),
                update_expiry(precision="month", year=2027, month=0),
                update_expiry(precision="month", year=2027, month=13),
                update_expiry(precision="day", year=2027, month=4, day=31),
            ]
            negative_results = []
            rollback_intact = []
            for q in neg_sqls:
                try:
                    with conn.cursor() as cur:
                        cur.execute(q)
                    conn.rollback()
                    negative_results.append("UNEXPECTED SUCCESS")
                    rollback_intact.append(False)
                except psycopg.Error as e:
                    info = error_info(e)
                    negative_results.append(info["sqlstate"])
                    conn.rollback()
                    rollback_intact.append(full_snapshot(conn) == before)
            with conn.cursor() as cur:
                cur.execute(update_expiry(precision="day", year=2027,
                                          month=4, day=30))
                upd_rc = cur.rowcount
            conn.commit()
            with conn.cursor() as cur:
                cur.execute(v["sql"])
                row = cur.fetchone()
            conn.commit()
            out["sequence"] = (neg_sqls
                               + [update_expiry(precision="day", year=2027,
                                                month=4, day=30), v["sql"]])
            out["actual"] = {
                "negative_sqlstates": negative_results,
                "rollback_all_rows_fields_intact": rollback_intact,
                "update_rowcount": upd_rc,
                "select_result": list(row) if row else None,
                "sqlstate": None,
            }
            out["pass"] = (negative_results == ["23514"] * len(neg_sqls)
                           and all(rollback_intact)
                           and upd_rc == 1
                           and list(row) == v["expected_select"])
            return out

        if custom == "p17":
            neg_sqls = [
                update_expiry(precision="day", year=2027, month=2, day=30),
                insert_batch(917, culture=None, culture_search="x"),
                insert_batch(918, origin="gift"),
            ]
            errs = []
            rollback_intact = []
            for q in neg_sqls:
                try:
                    with conn.cursor() as cur:
                        cur.execute(q)
                    conn.rollback()
                    errs.append("UNEXPECTED SUCCESS")
                    rollback_intact.append(False)
                except psycopg.Error as e:
                    info = error_info(e)
                    errs.append(info["sqlstate"])
                    conn.rollback()
                    rollback_intact.append(full_snapshot(conn) == before)
            with conn.cursor() as cur:
                cur.execute(v["sql"])
                row = cur.fetchone()
            conn.commit()
            out["sequence"] = neg_sqls + [v["sql"]]
            out["actual"] = {"sequence_sqlstates": errs,
                             "rollback_all_rows_fields_intact": rollback_intact,
                             "select_result": list(row) if row else None,
                             "sqlstate": None}
            out["pass"] = (errs == ["23514", "23502", "23514"]
                           and all(rollback_intact)
                           and list(row) == ["base", 1])
            return out

        if custom == "p01":
            # psycopg client path
            err = None
            try:
                with conn.cursor() as cur:
                    cur.execute(v["sql"].split(" --")[0], v["params"])
                conn.commit()
            except Exception as e:  # psycopg.DataError expected
                err = e
                conn.rollback()
            after = full_snapshot(conn)
            ps = error_info(err) if err else {}
            # SQLAlchemy path
            sa_info = sa_class_for("INSERT INTO vec_t (notes) VALUES (:p)",
                                   {"p": "a\x00b"}, engine)
            out["sequence"] = [
                {"step": "psycopg.execute", "sql": "INSERT INTO vec_t (notes) VALUES (%s);",
                 "params": repr(("a\\x00b",))},
                {"step": "psycopg.rollback"},
                {"step": "sqlalchemy.execute", "sql": "INSERT INTO vec_t (notes) VALUES (:p);",
                 "params": "{'p': 'a\\\\x00b'}"},
                {"step": "sqlalchemy.rollback"},
            ]
            out["actual"] = {
                **ps,
                "sqlstate": ps.get("sqlstate"),
                "client_exception": type(err).__name__ if err else None,
                "client_module": type(err).__module__ if err else None,
                "sqlalchemy_class": sa_info.get("sqlalchemy_class"),
                "sqlalchemy_sqlstate": sa_info.get("sqlstate"),
                "unchanged_all_rows_fields": after == before,
            }
            out["pass"] = (
                err is not None and type(err).__name__ == "DataError"
                and ps.get("sqlstate") is None
                and sa_info.get("sqlalchemy_class") == "DataError"
                and out["actual"]["unchanged_all_rows_fields"]
            )
            return out

        if custom == "v33":
            with conn.cursor() as cur:
                cur.execute("SET bytea_output='hex';")
                cur.execute(v["sql"].split("\n", 1)[1])
                rc = cur.rowcount
            conn.commit()
            with conn.cursor() as cur:
                cur.execute(v["post_select"])
                row = cur.fetchone()
            conn.commit()
            out["actual"] = {"sqlstate": None, "rowcount": rc,
                             "select_result": row[0] if row else None}
            out["pass"] = rc == 1 and row and row[0] == v["expected_select"]
            return out

        if custom == "v48":
            with conn.cursor() as cur:
                cur.execute(v["sql"])
                rc = cur.rowcount
            conn.commit()
            with conn.cursor() as cur:
                cur.execute(v["post_select"])
                row = cur.fetchone()
            conn.commit()
            out["actual"] = {"sqlstate": None, "rowcount": rc,
                             "select_result": row[0] if row else None}
            out["pass"] = rc == 1 and row and row[0] == v["expected_select"]
            return out

        if custom == "v49":
            with conn.cursor() as cur:
                cur.execute(v["sql"])
                rows = [list(r) for r in cur.fetchall()]
            conn.commit()
            out["actual"] = {"sqlstate": None, "select_result": rows}
            out["pass"] = rows == v["expected_select"]
            return out

        if custom == "param_success":
            with conn.cursor() as cur:
                cur.execute(v["sql"], v["params"])
                rc = cur.rowcount
            conn.commit()
            with conn.cursor() as cur:
                cur.execute(v["post_select"])
                row = cur.fetchone()
            conn.commit()
            out["actual"] = {"sqlstate": None, "rowcount": rc,
                             "select_result": row[0] if row else None}
            out["pass"] = rc == 1 and row and row[0] == v["expected_select"]
            return out

        # ---- generic modes ----------------------------------------------
        err = None
        rows = None
        rc = None
        try:
            with conn.cursor() as cur:
                if v["params"] is not None:
                    cur.execute(v["sql"], v["params"])
                else:
                    cur.execute(v["sql"])
                rc = cur.rowcount
                if cur.description is not None:
                    rows = [list(r) for r in cur.fetchall()]
            conn.commit()
        except psycopg.Error as e:
            err = e
            conn.rollback()

        if err is not None:
            info = error_info(err)
            # Verify rollback and no partial state change.
            after = snapshot(conn)
            unchanged = after == before
            sa_info = {}
            single = "\n" not in v["sql"] and v["sql"].strip().endswith(";")
            if v.get("sa_check", True) and single and v["params"] is None:
                sa_info = sa_class_for(v["sql"], v.get("sa_params"), engine)
            out["actual"] = {
                **info,
                "sqlalchemy_class": sa_info.get("sqlalchemy_class"),
                "sqlalchemy_sqlstate": sa_info.get("sqlstate"),
                "unchanged": unchanged,
            }
            exp = v["expected"]
            ps_ok = info["sqlstate"] == exp.get("sqlstate")
            class_ok = type(err).__name__ == exp.get("psycopg_class")
            cons_ok = (exp.get("constraint") is None
                       or info["constraint"] == exp.get("constraint"))
            sa_ok = True
            if exp.get("sqlalchemy_class") == "not_normalized":
                # R3: never accept ENGINE-* driver failures; for V36/V38 the
                # observed SQLAlchemy class must equal the recorded expected
                # one (OperationalError in this environment), and the psycopg
                # class + SQLSTATE are strictly asserted below.
                sa_name = sa_info.get("sqlalchemy_class")
                observed = exp.get("sqlalchemy_observed")
                sa_ok = bool(sa_name) and not str(sa_name).startswith("ENGINE-")
                if observed:
                    sa_ok = sa_ok and sa_name == observed
                else:
                    sa_ok = sa_ok and sa_name not in (
                        "IntegrityError", "DataError", "ProgrammingError")
            elif exp.get("sqlalchemy_class") is not None:
                sa_ok = (sa_info.get("sqlalchemy_class")
                         == exp["sqlalchemy_class"])
            if exp.get("sqlalchemy_observed") is not None:
                out["actual"]["sqlalchemy_observed_expected"] = \
                    exp["sqlalchemy_observed"]
                out["actual"]["sqlalchemy_observed_matches"] = (
                    sa_info.get("sqlalchemy_class")
                    == exp["sqlalchemy_observed"])
            unchanged_ok = (exp.get("unchanged") is not True) or unchanged
            # psycopg class and SQLSTATE are strictly asserted (V36/V38 too).
            if exp.get("sqlstate") != info["sqlstate"]:
                ps_ok = False
            out["pass"] = bool(ps_ok and class_ok and cons_ok and sa_ok
                               and unchanged_ok)
            return out

        # No exception: expected success/select
        exp = v["expected"]
        if v["mode"] in ("error", "client_error"):
            out["actual"] = {"sqlstate": None, "rowcount": rc,
                             "select_result": rows,
                             "unexpected": "no exception raised"}
            out["pass"] = False
            return out
        actual = {"sqlstate": None, "rowcount": rc,
                  "select_result": rows}
        if v["post_select"]:
            with conn.cursor() as cur:
                cur.execute(v["post_select"])
                row = cur.fetchone()
            conn.commit()
            actual["select_result"] = row[0] if row else None
            ok_select = (row is not None
                         and row[0] == v["expected_select"])
        elif v["expected_select"] is not None:
            ok_select = rows == v["expected_select"]
        else:
            ok_select = True
        out["actual"] = actual
        out["pass"] = bool(ok_select)
        return out
    except Exception as e:  # pragma: no cover - diagnostic
        import traceback
        try:
            conn.rollback()
        except Exception:
            pass
        out["actual"] = {"runner_exception": repr(e),
                         "traceback": traceback.format_exc()}
        return out


def main() -> int:
    dsn = os.environ.get("GARDEN_VECTOR_DSN")
    confirm = os.environ.get("GARDEN_VECTORS_CONFIRM_ISOLATED")
    if not dsn:
        print("Refusing: set GARDEN_VECTOR_DSN (isolated PostgreSQL 16 database).",
              file=sys.stderr)
        return 2
    if confirm != "1":
        print("Refusing: set GARDEN_VECTORS_CONFIRM_ISOLATED=1 for a throwaway database.",
              file=sys.stderr)
        return 2
    try:
        conn = psycopg.connect(dsn, autocommit=False)
    except Exception as e:
        print(f"Cannot connect: {e}", file=sys.stderr)
        return 2
    with conn.cursor() as cur:
        cur.execute("SELECT current_database(), current_setting('server_version'), "
                    "current_setting('bytea_output');")
        db, server_version, bytea_output = cur.fetchone()
    conn.rollback()
    if not db.startswith("garden_vectors"):
        print(f"Refusing: database {db!r} does not start with 'garden_vectors'.",
              file=sys.stderr)
        return 2
    import sqlalchemy
    engine = sa.create_engine(dsn.replace("postgresql://", "postgresql+psycopg://"))
    vectors = build_vectors() + supplementary_vectors()
    results = []
    for v in vectors:
        res = run_one(conn, engine, v)
        res["normative"] = v["id"] in {
            f"V{i:02d}" for i in list(range(1, 50)) + [51]
        } | {"P01", "P17"}
        results.append(res)
        print(("PASS " if res["pass"] else "FAIL ") + v["id"] + " " + v["desc"])
        if not res["pass"]:
            print("   expected:", json.dumps(v["expected"], ensure_ascii=False))
            print("   actual:  ", json.dumps(res["actual"], ensure_ascii=False))
    conn.close()
    engine.dispose()

    out = {
        "catalog": "Garden G1.1 RG-1 PostgreSQL 16 vectors (RG1-41, R2)",
        "database": db,
        "server_version": server_version,
        "bytea_output": bytea_output,
        "psycopg_version": psycopg.__version__,
        "sqlalchemy_version": sqlalchemy.__version__,
        "schema_sql": SCHEMA_SQL,
        "fixtures_sql": FIXTURES_SQL,
        "commands": [
            "docker run --rm -d --name garden-rg1-vectors -e POSTGRES_PASSWORD=throwaway -e POSTGRES_DB=garden_vectors_rg1 -p 127.0.0.1::5432 postgres:16-alpine",
            "wait for pg_isready; PORT=$(docker port garden-rg1-vectors 5432/tcp | sed 's/.*://')",
            "GARDEN_VECTORS_CONFIRM_ISOLATED=1 GARDEN_VECTOR_DSN=\"postgresql://postgres:throwaway@127.0.0.1:${PORT}/garden_vectors_rg1\" .venv/Scripts/python.exe reference_models/garden_g1_1_rg1/vectors/run_vectors.py",
            "python reference_models/garden_g1_1_rg1/vectors/make_catalog_md.py",
            "docker stop garden-rg1-vectors",
        ],
        "results": results,
        "gaps": GAPS,
        "counts": {
            "normative_defined_run": sum(1 for r in results if r["normative"]),
            "supplementary_run": sum(1 for r in results if not r["normative"]),
            "pass": sum(1 for r in results if r["pass"]),
            "fail": sum(1 for r in results if not r["pass"]),
            "historical_defined_missing_excluded": 16,
            "historical_missing_ids": ["V50"] + [f"P{i:02d}" for i in range(2, 17)],
        },
    }
    out_path = HERE / "results.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    print(f"wrote {out_path}")
    print(json.dumps(out["counts"], indent=2))
    return 0 if out["counts"]["fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
