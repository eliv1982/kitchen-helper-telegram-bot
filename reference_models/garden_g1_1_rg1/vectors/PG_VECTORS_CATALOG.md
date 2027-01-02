# Garden G1.1 — RG-1 PostgreSQL 16 Vector Catalog (RG1-41, R2)

**Artifact:** isolated, fully reproducible vector catalog for Contract
§3.5. Not a migration, not RG-3/Garden tests, not CI; normative documents
are not modified. Q14 disposition: 52 defined normative IDs are RUN/PASS;
16 undefined historical IDs are excluded; N01–N03 remain supplementary.

## Recorded run environment

- Database (throwaway, isolated): `garden_vectors_rg1`
- Server: `16.15`
- `bytea_output`: `hex`
- psycopg: `3.3.6`; SQLAlchemy: `2.0.54`
- Container: one-off `postgres:16-alpine` bound to `127.0.0.1` with a
  Docker-assigned port; removed after the run. Not the project database.

## Reproduction recipe (including preparation and commands)

Run only against a throwaway database whose name starts with
`garden_vectors`; the runner refuses otherwise.

```bash
docker run --rm -d --name garden-rg1-vectors -e POSTGRES_PASSWORD=throwaway -e POSTGRES_DB=garden_vectors_rg1 -p 127.0.0.1::5432 postgres:16-alpine
wait for pg_isready; PORT=$(docker port garden-rg1-vectors 5432/tcp | sed 's/.*://')
GARDEN_VECTORS_CONFIRM_ISOLATED=1 GARDEN_VECTOR_DSN="postgresql://postgres:throwaway@127.0.0.1:${PORT}/garden_vectors_rg1" .venv/Scripts/python.exe reference_models/garden_g1_1_rg1/vectors/run_vectors.py
python reference_models/garden_g1_1_rg1/vectors/make_catalog_md.py
docker stop garden-rg1-vectors
```

For every vector the runner resets the schema from `schema.sql`, loads
`fixtures.sql`, applies the vector-specific **Setup** SQL below, runs the
exact vector SQL/parameters/sequence, captures psycopg class/SQLSTATE and
SQLAlchemy class, and after every expected error executes `ROLLBACK` and
compares the **complete content of all rows and columns** in
`garden_seed_batches`, `garden_seed_batch_requests`, `vec_t` (and the
effective sequence prefix for V51/P17/P01). `skip` is not PASS.

## Summary

- Normative IDs defined by §3.5 and RUN: **52**
  (V01–V49, V51, P01, P17)
- Supplementary new IDs RUN: **3** (N01–N03)
- PASS: **55**; FAIL: **0**
- Historical defined IDs missing and EXCLUDED from RUN/PASS (Q14): **16** (V50, P02–P16)

## Missing historical IDs — reconciliation (RG1-41 / Q14)

Definitions for these IDs are absent from Contract §3.5. They are not
reconstructed, not counted as executed/PASS, and not replaced.

| Missing ID | Disposition | Justification |
|---|---|---|
| V50 | excluded | Q14: 52 defined normative IDs are RUN/PASS; the 16 undefined historical IDs are excluded from RUN/PASS. Contract §3.5 defines V49 and V51 but not V50; V50 is not reconstructed and not replaced. N01–N03 remain supplementary new IDs only. |
| P02 | excluded | P02–P16 have no definition in Contract §3.5. Per Q14 they are excluded from RUN/PASS, not reconstructed, and not claimed as coverage. N01–N03 remain supplementary new IDs only (not replacements for these historical IDs). |
| P03 | excluded | P02–P16 have no definition in Contract §3.5. Per Q14 they are excluded from RUN/PASS, not reconstructed, and not claimed as coverage. N01–N03 remain supplementary new IDs only (not replacements for these historical IDs). |
| P04 | excluded | P02–P16 have no definition in Contract §3.5. Per Q14 they are excluded from RUN/PASS, not reconstructed, and not claimed as coverage. N01–N03 remain supplementary new IDs only (not replacements for these historical IDs). |
| P05 | excluded | P02–P16 have no definition in Contract §3.5. Per Q14 they are excluded from RUN/PASS, not reconstructed, and not claimed as coverage. N01–N03 remain supplementary new IDs only (not replacements for these historical IDs). |
| P06 | excluded | P02–P16 have no definition in Contract §3.5. Per Q14 they are excluded from RUN/PASS, not reconstructed, and not claimed as coverage. N01–N03 remain supplementary new IDs only (not replacements for these historical IDs). |
| P07 | excluded | P02–P16 have no definition in Contract §3.5. Per Q14 they are excluded from RUN/PASS, not reconstructed, and not claimed as coverage. N01–N03 remain supplementary new IDs only (not replacements for these historical IDs). |
| P08 | excluded | P02–P16 have no definition in Contract §3.5. Per Q14 they are excluded from RUN/PASS, not reconstructed, and not claimed as coverage. N01–N03 remain supplementary new IDs only (not replacements for these historical IDs). |
| P09 | excluded | P02–P16 have no definition in Contract §3.5. Per Q14 they are excluded from RUN/PASS, not reconstructed, and not claimed as coverage. N01–N03 remain supplementary new IDs only (not replacements for these historical IDs). |
| P10 | excluded | P02–P16 have no definition in Contract §3.5. Per Q14 they are excluded from RUN/PASS, not reconstructed, and not claimed as coverage. N01–N03 remain supplementary new IDs only (not replacements for these historical IDs). |
| P11 | excluded | P02–P16 have no definition in Contract §3.5. Per Q14 they are excluded from RUN/PASS, not reconstructed, and not claimed as coverage. N01–N03 remain supplementary new IDs only (not replacements for these historical IDs). |
| P12 | excluded | P02–P16 have no definition in Contract §3.5. Per Q14 they are excluded from RUN/PASS, not reconstructed, and not claimed as coverage. N01–N03 remain supplementary new IDs only (not replacements for these historical IDs). |
| P13 | excluded | P02–P16 have no definition in Contract §3.5. Per Q14 they are excluded from RUN/PASS, not reconstructed, and not claimed as coverage. N01–N03 remain supplementary new IDs only (not replacements for these historical IDs). |
| P14 | excluded | P02–P16 have no definition in Contract §3.5. Per Q14 they are excluded from RUN/PASS, not reconstructed, and not claimed as coverage. N01–N03 remain supplementary new IDs only (not replacements for these historical IDs). |
| P15 | excluded | P02–P16 have no definition in Contract §3.5. Per Q14 they are excluded from RUN/PASS, not reconstructed, and not claimed as coverage. N01–N03 remain supplementary new IDs only (not replacements for these historical IDs). |
| P16 | excluded | P02–P16 have no definition in Contract §3.5. Per Q14 they are excluded from RUN/PASS, not reconstructed, and not claimed as coverage. N01–N03 remain supplementary new IDs only (not replacements for these historical IDs). |

N01–N03 are supplementary new observations only. P01/P17 remain the
defined normative client-side vectors.

## Schema (prepared for every vector)

`schema.sql` mirrors Contract §3.1–§3.2; `users` and `vec_t` are minimal
test fixtures (`vec_t` only for P01). Full text:

```sql
-- Garden G1.1 RG-1 — PostgreSQL 16 vector test schema.
-- Isolated throwaway database only.  Mirrors Contract §3.1–§3.2; does NOT
-- represent an implementation migration (0016 is prospective).
--
-- `users` and `vec_t` are minimal test fixtures outside the two Garden tables.
-- `vec_t` exists solely for the client-side psycopg NUL bind vector P01.

CREATE TABLE users (
    id uuid PRIMARY KEY
);

CREATE TABLE garden_seed_batches (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    culture varchar(100) NOT NULL,
    culture_search text NOT NULL,
    variety varchar(100),
    variety_search text,
    remaining_kind varchar(16) NOT NULL,
    remaining_count integer,
    remaining_fraction varchar(24),
    remaining_qualifier varchar(16),
    expiry_precision varchar(8) NOT NULL,
    expiry_year smallint,
    expiry_month smallint,
    expiry_day smallint,
    manufacturer varchar(120),
    origin varchar(16) NOT NULL DEFAULT 'unknown',
    collected_year smallint,
    sowing_period varchar(300),
    growing_features varchar(2000),
    plant_height varchar(100),
    package_instructions varchar(2000),
    notes varchar(4000),
    last_reviewed_at timestamptz,
    version integer NOT NULL DEFAULT 1,
    created_at timestamptz NOT NULL,
    updated_at timestamptz NOT NULL,
    CONSTRAINT pk_garden_seed_batches PRIMARY KEY (id),
    CONSTRAINT fk_garden_seed_batches_user FOREIGN KEY (user_id)
        REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT uq_garden_seed_batches_user_id_id UNIQUE (user_id, id),
    CONSTRAINT ck_garden_seed_batches_remaining_kind CHECK (
        remaining_kind IN ('zero','exact','fraction','qualitative','unknown')
    ),
    CONSTRAINT ck_garden_seed_batches_remaining_shape CHECK (
        (remaining_kind = 'zero' AND remaining_count IS NULL
            AND remaining_fraction IS NULL AND remaining_qualifier IS NULL)
        OR (remaining_kind = 'unknown' AND remaining_count IS NULL
            AND remaining_fraction IS NULL AND remaining_qualifier IS NULL)
        OR (remaining_kind = 'exact' AND remaining_count IS NOT NULL
            AND remaining_count BETWEEN 1 AND 1000000
            AND remaining_fraction IS NULL AND remaining_qualifier IS NULL)
        OR (remaining_kind = 'fraction' AND remaining_count IS NULL
            AND remaining_fraction IS NOT NULL
            AND remaining_fraction IN ('full','almost_full','three_quarters',
                'half','quarter','less_than_quarter')
            AND remaining_qualifier IS NULL)
        OR (remaining_kind = 'qualitative' AND remaining_count IS NULL
            AND remaining_fraction IS NULL
            AND remaining_qualifier IS NOT NULL
            AND remaining_qualifier IN ('many','medium','little'))
    ),
    CONSTRAINT ck_garden_seed_batches_expiry_precision CHECK (
        expiry_precision IN ('unknown','year','month','day')
    ),
    CONSTRAINT ck_garden_seed_batches_expiry_shape CHECK (
        (expiry_precision = 'unknown' AND expiry_year IS NULL
            AND expiry_month IS NULL AND expiry_day IS NULL)
        OR (expiry_precision = 'year' AND expiry_year IS NOT NULL
            AND expiry_year BETWEEN 1900 AND 2100
            AND expiry_month IS NULL AND expiry_day IS NULL)
        OR (expiry_precision = 'month' AND expiry_year IS NOT NULL
            AND expiry_year BETWEEN 1900 AND 2100
            AND expiry_month IS NOT NULL
            AND expiry_month BETWEEN 1 AND 12 AND expiry_day IS NULL)
        OR (expiry_precision = 'day' AND expiry_year IS NOT NULL
            AND expiry_year BETWEEN 1900 AND 2100
            AND expiry_month IS NOT NULL
            AND expiry_month BETWEEN 1 AND 12
            AND expiry_day IS NOT NULL AND expiry_day BETWEEN 1 AND 31
            AND expiry_day <= CASE expiry_month
                WHEN 2 THEN CASE
                    WHEN (expiry_year % 4 = 0
                          AND (expiry_year % 100 <> 0 OR expiry_year % 400 = 0))
                    THEN 29 ELSE 28 END
                WHEN 4 THEN 30 WHEN 6 THEN 30 WHEN 9 THEN 30 WHEN 11 THEN 30
                ELSE 31 END)
    ),
    CONSTRAINT ck_garden_seed_batches_origin CHECK (
        origin IN ('purchased','self_collected','unknown')
    ),
    CONSTRAINT ck_garden_seed_batches_collected_year CHECK (
        collected_year IS NULL
        OR (origin = 'self_collected' AND collected_year BETWEEN 1900 AND 2100)
    ),
    CONSTRAINT ck_garden_seed_batches_version CHECK (
        version BETWEEN 1 AND 2147483647
    ),
    -- Text constraints SC-DB-02 (names are fixture-local; the Contract does
    -- not assign individual names to these length checks).
    CONSTRAINT ck_garden_seed_batches_culture CHECK (
        culture IS NOT NULL AND length(culture) BETWEEN 1 AND 100
    ),
    CONSTRAINT ck_garden_seed_batches_variety CHECK (
        variety IS NULL OR length(variety) BETWEEN 1 AND 100
    ),
    CONSTRAINT ck_garden_seed_batches_manufacturer CHECK (
        manufacturer IS NULL OR length(manufacturer) BETWEEN 1 AND 120
    ),
    CONSTRAINT ck_garden_seed_batches_sowing_period CHECK (
        sowing_period IS NULL OR length(sowing_period) BETWEEN 1 AND 300
    ),
    CONSTRAINT ck_garden_seed_batches_growing_features CHECK (
        growing_features IS NULL OR length(growing_features) BETWEEN 1 AND 2000
    ),
    CONSTRAINT ck_garden_seed_batches_plant_height CHECK (
        plant_height IS NULL OR length(plant_height) BETWEEN 1 AND 100
    ),
    CONSTRAINT ck_garden_seed_batches_package_instructions CHECK (
        package_instructions IS NULL
        OR length(package_instructions) BETWEEN 1 AND 2000
    ),
    CONSTRAINT ck_garden_seed_batches_notes CHECK (
        notes IS NULL OR length(notes) BETWEEN 1 AND 4000
    ),
    CONSTRAINT ck_garden_seed_batches_culture_search CHECK (
        culture_search IS NOT NULL AND length(culture_search) >= 1
    ),
    CONSTRAINT ck_garden_seed_batches_variety_search CHECK (
        (variety IS NULL AND variety_search IS NULL)
        OR (variety IS NOT NULL AND variety_search IS NOT NULL
            AND length(variety_search) >= 1)
    )
);

CREATE INDEX ix_garden_seed_batches_user_created_id
    ON garden_seed_batches (user_id, created_at, id);

CREATE TABLE garden_seed_batch_requests (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    idempotency_key varchar(128) NOT NULL,
    request_fingerprint varchar(64) NOT NULL,
    batch_id uuid,
    created_at timestamptz NOT NULL,
    CONSTRAINT pk_garden_seed_batch_requests PRIMARY KEY (id),
    CONSTRAINT fk_garden_seed_batch_requests_user FOREIGN KEY (user_id)
        REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT uq_garden_seed_batch_requests_user_key
        UNIQUE (user_id, idempotency_key),
    CONSTRAINT fk_garden_seed_batch_requests_batch FOREIGN KEY (user_id, batch_id)
        REFERENCES garden_seed_batches (user_id, id) ON DELETE NO ACTION,
    CONSTRAINT ck_garden_seed_batch_requests_key_length CHECK (
        idempotency_key IS NOT NULL AND length(idempotency_key) BETWEEN 1 AND 128
    ),
    CONSTRAINT ck_garden_seed_batch_requests_key_chars CHECK (
        idempotency_key ~ '^[!-~]{1,128}$'
    ),
    CONSTRAINT ck_garden_seed_batch_requests_fingerprint_length CHECK (
        request_fingerprint IS NOT NULL AND length(request_fingerprint) = 64
    ),
    CONSTRAINT ck_garden_seed_batch_requests_fingerprint_chars CHECK (
        request_fingerprint ~ '^[0-9a-f]{64}$'
    )
);

CREATE INDEX ix_garden_seed_batch_requests_batch_id
    ON garden_seed_batch_requests (batch_id);

-- Test helper only (P01): plain text target for client-side NUL bind.
CREATE TABLE vec_t (
    notes text
);
```

## Base fixtures

```sql
-- Fixed canonical fixtures for the RG-1 PostgreSQL vector catalog.
-- UUIDs are fixed so every vector has an exactly reproducible statement.
INSERT INTO users (id) VALUES
    ('10000000-0000-4000-8000-000000000001'),
    ('10000000-0000-4000-8000-000000000002');

-- Base batch B1 (user U1): valid row, notes 'base', version 1.
INSERT INTO garden_seed_batches (
    id, user_id, culture, culture_search, remaining_kind, remaining_fraction,
    expiry_precision, expiry_year, expiry_month, origin, notes,
    version, created_at, updated_at
) VALUES (
    '20000000-0000-4000-8000-000000000001',
    '10000000-0000-4000-8000-000000000001',
    'Томат', 'томат', 'fraction', 'half',
    'month', 2027, 5, 'unknown', 'base',
    1, '2027-01-01T10:00:00Z', '2027-01-01T10:00:00Z'
);
```

## Vectors (preparation, exact SQL/parameters, expected and actual)

### V01 — инт. день 0

- Normative ID (in §3.5): yes
- Operand type: `инт. день 0`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batches_expiry_shape", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batches_expiry_shape", "diag_message": "new row for relation \"garden_seed_batches\" violates check constraint \"ck_garden_seed_batches_expiry_shape\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batches_expiry_shape`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2027, expiry_month=2, expiry_day=0 WHERE id='20000000-0000-4000-8000-000000000001';
```

### V02 — int день -1

- Normative ID (in §3.5): yes
- Operand type: `int день -1`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batches_expiry_shape", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batches_expiry_shape", "diag_message": "new row for relation \"garden_seed_batches\" violates check constraint \"ck_garden_seed_batches_expiry_shape\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batches_expiry_shape`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2027, expiry_month=2, expiry_day=-1 WHERE id='20000000-0000-4000-8000-000000000001';
```

### V03 — int month=1 day=32

- Normative ID (in §3.5): yes
- Operand type: `int month=1 day=32`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batches_expiry_shape", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batches_expiry_shape", "diag_message": "new row for relation \"garden_seed_batches\" violates check constraint \"ck_garden_seed_batches_expiry_shape\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batches_expiry_shape`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2027, expiry_month=1, expiry_day=32 WHERE id='20000000-0000-4000-8000-000000000001';
```

### V04 — int 30.02.2027

- Normative ID (in §3.5): yes
- Operand type: `int 30.02.2027`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batches_expiry_shape", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batches_expiry_shape", "diag_message": "new row for relation \"garden_seed_batches\" violates check constraint \"ck_garden_seed_batches_expiry_shape\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batches_expiry_shape`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2027, expiry_month=2, expiry_day=30 WHERE id='20000000-0000-4000-8000-000000000001';
```

### V05 — int 29.02.2027 non-leap

- Normative ID (in §3.5): yes
- Operand type: `int 29.02.2027 non-leap`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batches_expiry_shape", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batches_expiry_shape", "diag_message": "new row for relation \"garden_seed_batches\" violates check constraint \"ck_garden_seed_batches_expiry_shape\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batches_expiry_shape`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2027, expiry_month=2, expiry_day=29 WHERE id='20000000-0000-4000-8000-000000000001';
```

### V06 — int 29.02.1900 century non-leap

- Normative ID (in §3.5): yes
- Operand type: `int 29.02.1900 century non-leap`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batches_expiry_shape", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batches_expiry_shape", "diag_message": "new row for relation \"garden_seed_batches\" violates check constraint \"ck_garden_seed_batches_expiry_shape\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batches_expiry_shape`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=1900, expiry_month=2, expiry_day=29 WHERE id='20000000-0000-4000-8000-000000000001';
```

### V07 — int 29.02.2100 century non-leap

- Normative ID (in §3.5): yes
- Operand type: `int 29.02.2100 century non-leap`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batches_expiry_shape", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batches_expiry_shape", "diag_message": "new row for relation \"garden_seed_batches\" violates check constraint \"ck_garden_seed_batches_expiry_shape\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batches_expiry_shape`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2100, expiry_month=2, expiry_day=29 WHERE id='20000000-0000-4000-8000-000000000001';
```

### V08 — int month 0

- Normative ID (in §3.5): yes
- Operand type: `int month 0`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batches_expiry_shape", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batches_expiry_shape", "diag_message": "new row for relation \"garden_seed_batches\" violates check constraint \"ck_garden_seed_batches_expiry_shape\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batches_expiry_shape`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
UPDATE garden_seed_batches SET expiry_precision='month', expiry_year=2027, expiry_month=0, expiry_day=NULL WHERE id='20000000-0000-4000-8000-000000000001';
```

### V09 — int month 13

- Normative ID (in §3.5): yes
- Operand type: `int month 13`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batches_expiry_shape", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batches_expiry_shape", "diag_message": "new row for relation \"garden_seed_batches\" violates check constraint \"ck_garden_seed_batches_expiry_shape\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batches_expiry_shape`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
UPDATE garden_seed_batches SET expiry_precision='month', expiry_year=2027, expiry_month=13, expiry_day=NULL WHERE id='20000000-0000-4000-8000-000000000001';
```

### V10 — int 31.04.2027

- Normative ID (in §3.5): yes
- Operand type: `int 31.04.2027`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batches_expiry_shape", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batches_expiry_shape", "diag_message": "new row for relation \"garden_seed_batches\" violates check constraint \"ck_garden_seed_batches_expiry_shape\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batches_expiry_shape`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2027, expiry_month=4, expiry_day=31 WHERE id='20000000-0000-4000-8000-000000000001';
```

### V11 — 29.02.2028 leap

- Normative ID (in §3.5): yes
- Operand type: `int 2028/2/29`
- Mode: `success`; params: `None`
- Expected: `{"rowcount": 1, "sqlstate": null, "stored": "day / 2028 / 2 / 29"}`
- Actual: `{"rowcount": 1, "select_result": "day / 2028 / 2 / 29", "sqlstate": null}`
- SQLSTATE / class: `sqlstate=None`; psycopg=`None`; SQLAlchemy=`None`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2028, expiry_month=2, expiry_day=29 WHERE id='20000000-0000-4000-8000-000000000001';
```

### V12 — 29.02.2000 leap

- Normative ID (in §3.5): yes
- Operand type: `int 2000/2/29`
- Mode: `success`; params: `None`
- Expected: `{"rowcount": 1, "sqlstate": null, "stored": "day / 2000 / 2 / 29"}`
- Actual: `{"rowcount": 1, "select_result": "day / 2000 / 2 / 29", "sqlstate": null}`
- SQLSTATE / class: `sqlstate=None`; psycopg=`None`; SQLAlchemy=`None`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2000, expiry_month=2, expiry_day=29 WHERE id='20000000-0000-4000-8000-000000000001';
```

### V13 — 31.01.2027

- Normative ID (in §3.5): yes
- Operand type: `int 2027/1/31`
- Mode: `success`; params: `None`
- Expected: `{"rowcount": 1, "sqlstate": null, "stored": "day / 2027 / 1 / 31"}`
- Actual: `{"rowcount": 1, "select_result": "day / 2027 / 1 / 31", "sqlstate": null}`
- SQLSTATE / class: `sqlstate=None`; psycopg=`None`; SQLAlchemy=`None`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2027, expiry_month=1, expiry_day=31 WHERE id='20000000-0000-4000-8000-000000000001';
```

### V14 — 30.04.2027

- Normative ID (in §3.5): yes
- Operand type: `int 2027/4/30`
- Mode: `success`; params: `None`
- Expected: `{"rowcount": 1, "sqlstate": null, "stored": "day / 2027 / 4 / 30"}`
- Actual: `{"rowcount": 1, "select_result": "day / 2027 / 4 / 30", "sqlstate": null}`
- SQLSTATE / class: `sqlstate=None`; psycopg=`None`; SQLAlchemy=`None`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2027, expiry_month=4, expiry_day=30 WHERE id='20000000-0000-4000-8000-000000000001';
```

### V15 — culture NULL -> NOT NULL

- Normative ID (in §3.5): yes
- Operand type: `NULL`
- Mode: `error`; params: `None`
- Expected: `{"psycopg_class": "NotNullViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23502", "unchanged": true}`
- Actual: `{"constraint": null, "diag_message": "null value in column \"culture\" of relation \"garden_seed_batches\" violates not-null constraint", "psycopg_class": "NotNullViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23502", "sqlstate": "23502", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23502`; psycopg=`NotNullViolation`; SQLAlchemy=`IntegrityError`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at) VALUES ('20000000-0000-4000-8000-000000001015', '10000000-0000-4000-8000-000000000001', NULL, 'x', 'unknown', 'unknown', now(), now());
```

### V16 — remaining_kind=exact count NULL -> shape CHECK

- Normative ID (in §3.5): yes
- Operand type: `NULL/integer`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batches_remaining_shape", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batches_remaining_shape", "diag_message": "new row for relation \"garden_seed_batches\" violates check constraint \"ck_garden_seed_batches_remaining_shape\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batches_remaining_shape`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, remaining_count) VALUES ('20000000-0000-4000-8000-000000001016', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'exact', 'unknown', now(), now(), NULL);
```

### V17 — exact count=0 -> CHECK

- Normative ID (in §3.5): yes
- Operand type: `integer`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batches_remaining_shape", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batches_remaining_shape", "diag_message": "new row for relation \"garden_seed_batches\" violates check constraint \"ck_garden_seed_batches_remaining_shape\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batches_remaining_shape`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, remaining_count) VALUES ('20000000-0000-4000-8000-000000001017', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'exact', 'unknown', now(), now(), 0);
```

### V18 — zero with count=5 -> CHECK

- Normative ID (in §3.5): yes
- Operand type: `integer`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batches_remaining_shape", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batches_remaining_shape", "diag_message": "new row for relation \"garden_seed_batches\" violates check constraint \"ck_garden_seed_batches_remaining_shape\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batches_remaining_shape`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, remaining_count) VALUES ('20000000-0000-4000-8000-000000001018', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'zero', 'unknown', now(), now(), 5);
```

### V19 — fraction 'some' -> dictionary CHECK

- Normative ID (in §3.5): yes
- Operand type: `text`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batches_remaining_shape", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batches_remaining_shape", "diag_message": "new row for relation \"garden_seed_batches\" violates check constraint \"ck_garden_seed_batches_remaining_shape\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batches_remaining_shape`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, remaining_fraction) VALUES ('20000000-0000-4000-8000-000000001019', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'fraction', 'unknown', now(), now(), 'some');
```

### V20 — qualitative 'little' accepted

- Normative ID (in §3.5): yes
- Operand type: `text`
- Mode: `success`; params: `None`
- Expected: `{"rowcount": 1, "sqlstate": null, "stored": "remaining_kind='qualitative', remaining_qualifier='little'"}`
- Actual: `{"rowcount": 1, "select_result": "qualitative=little", "sqlstate": null}`
- SQLSTATE / class: `sqlstate=None`; psycopg=`None`; SQLAlchemy=`None`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, remaining_qualifier) VALUES ('20000000-0000-4000-8000-000000001020', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'qualitative', 'unknown', now(), now(), 'little');
```

### V21 — origin='gift' -> origin CHECK

- Normative ID (in §3.5): yes
- Operand type: `text`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batches_origin", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batches_origin", "diag_message": "new row for relation \"garden_seed_batches\" violates check constraint \"ck_garden_seed_batches_origin\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batches_origin`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, origin) VALUES ('20000000-0000-4000-8000-000000001021', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), 'gift');
```

### V22 — purchased + collected_year -> cross CHECK

- Normative ID (in §3.5): yes
- Operand type: `text/smallint`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batches_collected_year", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batches_collected_year", "diag_message": "new row for relation \"garden_seed_batches\" violates check constraint \"ck_garden_seed_batches_collected_year\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batches_collected_year`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, origin, collected_year) VALUES ('20000000-0000-4000-8000-000000001022', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), 'purchased', 2025);
```

### V23 — self_collected + 2100 accepted

- Normative ID (in §3.5): yes
- Operand type: `text/smallint`
- Mode: `success`; params: `None`
- Expected: `{"rowcount": 1, "sqlstate": null, "stored": "origin='self_collected', collected_year=2100"}`
- Actual: `{"rowcount": 1, "select_result": "self_collected=2100", "sqlstate": null}`
- SQLSTATE / class: `sqlstate=None`; psycopg=`None`; SQLAlchemy=`None`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, origin, collected_year) VALUES ('20000000-0000-4000-8000-000000001023', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), 'self_collected', 2100);
```

### V24 — culture length 101 -> varchar(100) 22001 before CHECK

- Normative ID (in §3.5): yes
- Operand type: `text expression (not varchar(100))`
- Mode: `error`; params: `None`
- Expected: `{"psycopg_class": "StringDataRightTruncation", "sqlalchemy_class": "DataError", "sqlstate": "22001", "unchanged": true}`
- Actual: `{"constraint": null, "diag_message": "value too long for type character varying(100)", "psycopg_class": "StringDataRightTruncation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "DataError", "sqlalchemy_sqlstate": "22001", "sqlstate": "22001", "unchanged": true}`
- SQLSTATE / class: `sqlstate=22001`; psycopg=`StringDataRightTruncation`; SQLAlchemy=`DataError`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at) VALUES ('20000000-0000-4000-8000-000000001024', '10000000-0000-4000-8000-000000000001', repeat('x',101), 'x', 'unknown', 'unknown', now(), now());
```

### V25 — нечисловая строка

- Normative ID (in §3.5): yes
- Operand type: `untyped string literal`
- Mode: `error`; params: `None`
- Expected: `{"psycopg_class": "InvalidTextRepresentation", "sqlalchemy_class": "DataError", "sqlstate": "22P02", "unchanged": true}`
- Actual: `{"constraint": null, "diag_message": "invalid input syntax for type integer: \"abc\"", "psycopg_class": "InvalidTextRepresentation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "DataError", "sqlalchemy_sqlstate": "22P02", "sqlstate": "22P02", "unchanged": true}`
- SQLSTATE / class: `sqlstate=22P02`; psycopg=`InvalidTextRepresentation`; SQLAlchemy=`DataError`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, version) VALUES ('20000000-0000-4000-8000-000000001025', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), 'abc');
```

### V26 — дробная строка

- Normative ID (in §3.5): yes
- Operand type: `untyped string literal`
- Mode: `error`; params: `None`
- Expected: `{"psycopg_class": "InvalidTextRepresentation", "sqlalchemy_class": "DataError", "sqlstate": "22P02", "unchanged": true}`
- Actual: `{"constraint": null, "diag_message": "invalid input syntax for type integer: \"1.5\"", "psycopg_class": "InvalidTextRepresentation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "DataError", "sqlalchemy_sqlstate": "22P02", "sqlstate": "22P02", "unchanged": true}`
- SQLSTATE / class: `sqlstate=22P02`; psycopg=`InvalidTextRepresentation`; SQLAlchemy=`DataError`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, version) VALUES ('20000000-0000-4000-8000-000000001026', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), '1.5');
```

### V27 — typed text в integer

- Normative ID (in §3.5): yes
- Operand type: `typed text`
- Mode: `error`; params: `None`
- Expected: `{"psycopg_class": "DatatypeMismatch", "sqlalchemy_class": "ProgrammingError", "sqlstate": "42804", "unchanged": true}`
- Actual: `{"constraint": null, "diag_message": "column \"version\" is of type integer but expression is of type text", "psycopg_class": "DatatypeMismatch", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "ProgrammingError", "sqlalchemy_sqlstate": "42804", "sqlstate": "42804", "unchanged": true}`
- SQLSTATE / class: `sqlstate=42804`; psycopg=`DatatypeMismatch`; SQLAlchemy=`ProgrammingError`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, version) VALUES ('20000000-0000-4000-8000-000000001027', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), CAST('abc' AS text));
```

### V28 — typed varchar в integer

- Normative ID (in §3.5): yes
- Operand type: `typed varchar`
- Mode: `error`; params: `None`
- Expected: `{"psycopg_class": "DatatypeMismatch", "sqlalchemy_class": "ProgrammingError", "sqlstate": "42804", "unchanged": true}`
- Actual: `{"constraint": null, "diag_message": "column \"version\" is of type integer but expression is of type character varying", "psycopg_class": "DatatypeMismatch", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "ProgrammingError", "sqlalchemy_sqlstate": "42804", "sqlstate": "42804", "unchanged": true}`
- SQLSTATE / class: `sqlstate=42804`; psycopg=`DatatypeMismatch`; SQLAlchemy=`ProgrammingError`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, version) VALUES ('20000000-0000-4000-8000-000000001028', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), CAST('1.5' AS varchar));
```

### V29 — boolean в integer

- Normative ID (in §3.5): yes
- Operand type: `boolean`
- Mode: `error`; params: `None`
- Expected: `{"psycopg_class": "DatatypeMismatch", "sqlalchemy_class": "ProgrammingError", "sqlstate": "42804", "unchanged": true}`
- Actual: `{"constraint": null, "diag_message": "column \"version\" is of type integer but expression is of type boolean", "psycopg_class": "DatatypeMismatch", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "ProgrammingError", "sqlalchemy_sqlstate": "42804", "sqlstate": "42804", "unchanged": true}`
- SQLSTATE / class: `sqlstate=42804`; psycopg=`DatatypeMismatch`; SQLAlchemy=`ProgrammingError`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, version) VALUES ('20000000-0000-4000-8000-000000001029', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), TRUE);
```

### V30 — integer[] в integer

- Normative ID (in §3.5): yes
- Operand type: `integer[]`
- Mode: `error`; params: `None`
- Expected: `{"psycopg_class": "DatatypeMismatch", "sqlalchemy_class": "ProgrammingError", "sqlstate": "42804", "unchanged": true}`
- Actual: `{"constraint": null, "diag_message": "column \"version\" is of type integer but expression is of type integer[]", "psycopg_class": "DatatypeMismatch", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "ProgrammingError", "sqlalchemy_sqlstate": "42804", "sqlstate": "42804", "unchanged": true}`
- SQLSTATE / class: `sqlstate=42804`; psycopg=`DatatypeMismatch`; SQLAlchemy=`ProgrammingError`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, version) VALUES ('20000000-0000-4000-8000-000000001030', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), ARRAY[1]);
```

### V31 — boolean TRUE assigned to varchar notes

- Normative ID (in §3.5): yes
- Operand type: `boolean`
- Mode: `success`; params: `None`
- Expected: `{"rowcount": 1, "sqlstate": null, "stored": "'true' (length=4)"}`
- Actual: `{"rowcount": 1, "select_result": "true|4", "sqlstate": null}`
- SQLSTATE / class: `sqlstate=None`; psycopg=`None`; SQLAlchemy=`None`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, notes) VALUES ('20000000-0000-4000-8000-000000001031', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), TRUE);
```

### V32 — integer[] assigned to varchar notes

- Normative ID (in §3.5): yes
- Operand type: `integer[]`
- Mode: `success`; params: `None`
- Expected: `{"rowcount": 1, "sqlstate": null, "stored": "'{1}' (length=3)"}`
- Actual: `{"rowcount": 1, "select_result": "{1}|3", "sqlstate": null}`
- SQLSTATE / class: `sqlstate=None`; psycopg=`None`; SQLAlchemy=`None`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, notes) VALUES ('20000000-0000-4000-8000-000000001032', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), ARRAY[1]);
```

### V33 — bytea assigned to varchar notes; hex output

- Normative ID (in §3.5): yes
- Operand type: `bytea (bytea_output=hex)`
- Mode: `success`; params: `None`
- Expected: `{"rowcount": 1, "sqlstate": null, "stored": "'\\x616263' (length=8)"}`
- Actual: `{"rowcount": 1, "select_result": "\\x616263|8", "sqlstate": null}`
- SQLSTATE / class: `sqlstate=None`; psycopg=`None`; SQLAlchemy=`None`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
SET bytea_output='hex';
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, notes) VALUES ('20000000-0000-4000-8000-000000001033', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), decode('616263','hex'));
```

### V34 — numeric 1.5 -> integer rounds to 2

- Normative ID (in §3.5): yes
- Operand type: `numeric`
- Mode: `success`; params: `None`
- Expected: `{"rowcount": 1, "sqlstate": null, "stored": "version=2"}`
- Actual: `{"rowcount": 1, "select_result": 2, "sqlstate": null}`
- SQLSTATE / class: `sqlstate=None`; psycopg=`None`; SQLAlchemy=`None`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, version) VALUES ('20000000-0000-4000-8000-000000001034', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), CAST(1.5 AS numeric));
```

### V35 — numeric 0.4 -> integer 0 fails version CHECK

- Normative ID (in §3.5): yes
- Operand type: `numeric`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batches_version", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batches_version", "diag_message": "new row for relation \"garden_seed_batches\" violates check constraint \"ck_garden_seed_batches_version\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batches_version`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, version) VALUES ('20000000-0000-4000-8000-000000001035', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), CAST(0.4 AS numeric));
```

### V36 — SELECT chr(0) -> 54000 program_limit_exceeded

- Normative ID (in §3.5): yes
- Operand type: `text (server)`
- Mode: `error`; params: `None`
- Expected: `{"psycopg_class": "ProgramLimitExceeded", "sqlalchemy_class": "not_normalized", "sqlalchemy_observed": "OperationalError", "sqlstate": "54000", "unchanged": true}`
- Actual: `{"constraint": null, "diag_message": "null character not permitted", "psycopg_class": "ProgramLimitExceeded", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "OperationalError", "sqlalchemy_observed_expected": "OperationalError", "sqlalchemy_observed_matches": true, "sqlalchemy_sqlstate": "54000", "sqlstate": "54000", "unchanged": true}`
- SQLSTATE / class: `sqlstate=54000`; psycopg=`ProgramLimitExceeded`; SQLAlchemy=`OperationalError`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
SELECT chr(0);
```

### V37 — server-side NUL byte to UTF8 text -> 22021

- Normative ID (in §3.5): yes
- Operand type: `bytea -> text (server)`
- Mode: `error`; params: `None`
- Expected: `{"psycopg_class": "CharacterNotInRepertoire", "sqlalchemy_class": "DataError", "sqlstate": "22021", "unchanged": true}`
- Actual: `{"constraint": null, "diag_message": "invalid byte sequence for encoding \"UTF8\": 0x00", "psycopg_class": "CharacterNotInRepertoire", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "DataError", "sqlalchemy_sqlstate": "22021", "sqlstate": "22021", "unchanged": true}`
- SQLSTATE / class: `sqlstate=22021`; psycopg=`CharacterNotInRepertoire`; SQLAlchemy=`DataError`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
SELECT convert_from(decode('00','hex'), 'UTF8');
```

### V38 — INSERT notes=chr(0) -> 54000

- Normative ID (in §3.5): yes
- Operand type: `text (server)`
- Mode: `error`; params: `None`
- Expected: `{"psycopg_class": "ProgramLimitExceeded", "sqlalchemy_class": "not_normalized", "sqlalchemy_observed": "OperationalError", "sqlstate": "54000", "unchanged": true}`
- Actual: `{"constraint": null, "diag_message": "null character not permitted", "psycopg_class": "ProgramLimitExceeded", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "OperationalError", "sqlalchemy_observed_expected": "OperationalError", "sqlalchemy_observed_matches": true, "sqlalchemy_sqlstate": "54000", "sqlstate": "54000", "unchanged": true}`
- SQLSTATE / class: `sqlstate=54000`; psycopg=`ProgramLimitExceeded`; SQLAlchemy=`OperationalError`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, notes) VALUES ('20000000-0000-4000-8000-000000001038', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), chr(0));
```

### V39 — idempotency key contains space -> key_chars CHECK

- Normative ID (in §3.5): yes
- Operand type: `text`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batch_requests_key_chars", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batch_requests_key_chars", "diag_message": "new row for relation \"garden_seed_batch_requests\" violates check constraint \"ck_garden_seed_batch_requests_key_chars\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batch_requests_key_chars`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batch_requests (id, user_id, idempotency_key, request_fingerprint, batch_id, created_at) VALUES ('30000000-0000-4000-8000-000000001039', '10000000-0000-4000-8000-000000000001', 'A B', repeat('a',64), '20000000-0000-4000-8000-000000000001', now());
```

### V40 — key length 129 -> varchar(128) 22001 before CHECK

- Normative ID (in §3.5): yes
- Operand type: `text expression (not varchar(128))`
- Mode: `error`; params: `None`
- Expected: `{"psycopg_class": "StringDataRightTruncation", "sqlalchemy_class": "DataError", "sqlstate": "22001", "unchanged": true}`
- Actual: `{"constraint": null, "diag_message": "value too long for type character varying(128)", "psycopg_class": "StringDataRightTruncation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "DataError", "sqlalchemy_sqlstate": "22001", "sqlstate": "22001", "unchanged": true}`
- SQLSTATE / class: `sqlstate=22001`; psycopg=`StringDataRightTruncation`; SQLAlchemy=`DataError`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batch_requests (id, user_id, idempotency_key, request_fingerprint, batch_id, created_at) VALUES ('30000000-0000-4000-8000-000000001040', '10000000-0000-4000-8000-000000000001', repeat('A',129), repeat('a',64), '20000000-0000-4000-8000-000000000001', now());
```

### V41 — fingerprint 63 chars -> fingerprint_chars CHECK

- Normative ID (in §3.5): yes
- Operand type: `text expression`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batch_requests_fingerprint_chars", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batch_requests_fingerprint_chars", "diag_message": "new row for relation \"garden_seed_batch_requests\" violates check constraint \"ck_garden_seed_batch_requests_fingerprint_chars\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batch_requests_fingerprint_chars`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batch_requests (id, user_id, idempotency_key, request_fingerprint, batch_id, created_at) VALUES ('30000000-0000-4000-8000-000000001041', '10000000-0000-4000-8000-000000000001', 'k1', repeat('a',63), '20000000-0000-4000-8000-000000000001', now());
```

### V42 — fingerprint contains 'g' -> chars CHECK

- Normative ID (in §3.5): yes
- Operand type: `text expression`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "ck_garden_seed_batch_requests_fingerprint_chars", "psycopg_class": "CheckViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23514", "unchanged": true}`
- Actual: `{"constraint": "ck_garden_seed_batch_requests_fingerprint_chars", "diag_message": "new row for relation \"garden_seed_batch_requests\" violates check constraint \"ck_garden_seed_batch_requests_fingerprint_chars\"", "psycopg_class": "CheckViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23514", "sqlstate": "23514", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23514`; psycopg=`CheckViolation`; SQLAlchemy=`IntegrityError`; constraint=`ck_garden_seed_batch_requests_fingerprint_chars`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batch_requests (id, user_id, idempotency_key, request_fingerprint, batch_id, created_at) VALUES ('30000000-0000-4000-8000-000000001042', '10000000-0000-4000-8000-000000000001', 'k2', repeat('g',64), '20000000-0000-4000-8000-000000000001', now());
```

### V43 — fingerprint 65 chars -> varchar(64) 22001

- Normative ID (in §3.5): yes
- Operand type: `text expression (not varchar(64))`
- Mode: `error`; params: `None`
- Expected: `{"psycopg_class": "StringDataRightTruncation", "sqlalchemy_class": "DataError", "sqlstate": "22001", "unchanged": true}`
- Actual: `{"constraint": null, "diag_message": "value too long for type character varying(64)", "psycopg_class": "StringDataRightTruncation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "DataError", "sqlalchemy_sqlstate": "22001", "sqlstate": "22001", "unchanged": true}`
- SQLSTATE / class: `sqlstate=22001`; psycopg=`StringDataRightTruncation`; SQLAlchemy=`DataError`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batch_requests (id, user_id, idempotency_key, request_fingerprint, batch_id, created_at) VALUES ('30000000-0000-4000-8000-000000001043', '10000000-0000-4000-8000-000000000001', 'k3', repeat('a',65), '20000000-0000-4000-8000-000000000001', now());
```

### V44 — valid ledger insert with active own batch

- Normative ID (in §3.5): yes
- Operand type: `text/uuid`
- Mode: `success`; params: `None`
- Expected: `{"rowcount": 1, "sqlstate": null, "stored": "key-ok -> B1 -> aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}`
- Actual: `{"rowcount": 1, "select_result": "key-ok->20000000-0000-4000-8000-000000000001->aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "sqlstate": null}`
- SQLSTATE / class: `sqlstate=None`; psycopg=`None`; SQLAlchemy=`None`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batch_requests (id, user_id, idempotency_key, request_fingerprint, batch_id, created_at) VALUES ('30000000-0000-4000-8000-000000001044', '10000000-0000-4000-8000-000000000001', 'key-ok', repeat('a',64), '20000000-0000-4000-8000-000000000001', now());
```

### V45 — duplicate (user_id, idempotency_key) -> unique_violation

- Normative ID (in §3.5): yes
- Operand type: `text`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "uq_garden_seed_batch_requests_user_key", "psycopg_class": "UniqueViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23505", "unchanged": true}`
- Actual: `{"constraint": "uq_garden_seed_batch_requests_user_key", "diag_message": "duplicate key value violates unique constraint \"uq_garden_seed_batch_requests_user_key\"", "psycopg_class": "UniqueViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23505", "sqlstate": "23505", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23505`; psycopg=`UniqueViolation`; SQLAlchemy=`IntegrityError`; constraint=`uq_garden_seed_batch_requests_user_key`
- Result: **PASS**

**Setup (after schema + base fixtures):**

```sql
INSERT INTO garden_seed_batch_requests (id, user_id, idempotency_key, request_fingerprint, batch_id, created_at) VALUES ('30000000-0000-4000-8000-000000001045', '10000000-0000-4000-8000-000000000001', 'key-dup', repeat('a',64), '20000000-0000-4000-8000-000000000001', now());
```

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batch_requests (id, user_id, idempotency_key, request_fingerprint, batch_id, created_at) VALUES ('30000000-0000-4000-8000-000000001046', '10000000-0000-4000-8000-000000000001', 'key-dup', repeat('b',64), '20000000-0000-4000-8000-000000000001', now());
```

### V46 — user2 ledger references user1 batch -> composite FK 23503

- Normative ID (in §3.5): yes
- Operand type: `uuid`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "fk_garden_seed_batch_requests_batch", "psycopg_class": "ForeignKeyViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23503", "unchanged": true}`
- Actual: `{"constraint": "fk_garden_seed_batch_requests_batch", "diag_message": "insert or update on table \"garden_seed_batch_requests\" violates foreign key constraint \"fk_garden_seed_batch_requests_batch\"", "psycopg_class": "ForeignKeyViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23503", "sqlstate": "23503", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23503`; psycopg=`ForeignKeyViolation`; SQLAlchemy=`IntegrityError`; constraint=`fk_garden_seed_batch_requests_batch`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batch_requests (id, user_id, idempotency_key, request_fingerprint, batch_id, created_at) VALUES ('30000000-0000-4000-8000-000000001046', '10000000-0000-4000-8000-000000000002', 'key-u2', repeat('a',64), '20000000-0000-4000-8000-000000000001', now());
```

### V47 — delete batch with active ledger -> ON DELETE NO ACTION 23503

- Normative ID (in §3.5): yes
- Operand type: `uuid`
- Mode: `error`; params: `None`
- Expected: `{"constraint": "fk_garden_seed_batch_requests_batch", "psycopg_class": "ForeignKeyViolation", "sqlalchemy_class": "IntegrityError", "sqlstate": "23503", "unchanged": true}`
- Actual: `{"constraint": "fk_garden_seed_batch_requests_batch", "diag_message": "update or delete on table \"garden_seed_batches\" violates foreign key constraint \"fk_garden_seed_batch_requests_batch\" on table \"garden_seed_batch_requests\"", "psycopg_class": "ForeignKeyViolation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "IntegrityError", "sqlalchemy_sqlstate": "23503", "sqlstate": "23503", "unchanged": true}`
- SQLSTATE / class: `sqlstate=23503`; psycopg=`ForeignKeyViolation`; SQLAlchemy=`IntegrityError`; constraint=`fk_garden_seed_batch_requests_batch`
- Result: **PASS**

**Setup (after schema + base fixtures):**

```sql
INSERT INTO garden_seed_batch_requests (id, user_id, idempotency_key, request_fingerprint, batch_id, created_at) VALUES ('30000000-0000-4000-8000-000000001047', '10000000-0000-4000-8000-000000000001', 'key-fk', repeat('a',64), '20000000-0000-4000-8000-000000000001', now());
```

**Vector SQL / exact expression:**

```sql
DELETE FROM garden_seed_batches WHERE id='20000000-0000-4000-8000-000000000001';
```

### V48 — delete user -> cascades both Garden tables

- Normative ID (in §3.5): yes
- Operand type: `uuid`
- Mode: `success`; params: `None`
- Expected: `{"rowcount": 1, "sqlstate": null, "stored": "garden_seed_batches=0, garden_seed_batch_requests=0 for U_DEL"}`
- Actual: `{"rowcount": 1, "select_result": "0,0", "sqlstate": null}`
- SQLSTATE / class: `sqlstate=None`; psycopg=`None`; SQLAlchemy=`None`; constraint=`None`
- Result: **PASS**

**Setup (after schema + base fixtures):**

```sql
INSERT INTO users (id) VALUES ('10000000-0000-4000-8000-000000000003');
INSERT INTO garden_seed_batches (id,user_id,culture,culture_search,remaining_kind,expiry_precision,created_at,updated_at) VALUES ('20000000-0000-4000-8000-000000001048','10000000-0000-4000-8000-000000000003','Томат','томат','unknown','unknown',now(),now());
INSERT INTO garden_seed_batch_requests (id, user_id, idempotency_key, request_fingerprint, batch_id, created_at) VALUES ('30000000-0000-4000-8000-000000001048', '10000000-0000-4000-8000-000000000003', 'key-del', repeat('a',64), '20000000-0000-4000-8000-000000001048', now());
```

**Vector SQL / exact expression:**

```sql
DELETE FROM users WHERE id='10000000-0000-4000-8000-000000000003';
```

### V49 — select stored notes/length for V31–V33 assignments

- Normative ID (in §3.5): yes
- Operand type: `—`
- Mode: `select`; params: `None`
- Expected: `{"sqlstate": null, "stored": "[('true',4), ('{1}',3), ('\\\\x616263',8)]"}`
- Actual: `{"select_result": [["true", 4], ["{1}", 3], ["\\x616263", 8]], "sqlstate": null}`
- SQLSTATE / class: `sqlstate=None`; psycopg=`None`; SQLAlchemy=`None`; constraint=`None`
- Result: **PASS**

**Setup (after schema + base fixtures):**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, notes) VALUES ('20000000-0000-4000-8000-000000001049', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), TRUE);
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, notes) VALUES ('20000000-0000-4000-8000-000000001050', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), ARRAY[1]);
SET bytea_output='hex';
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, notes) VALUES ('20000000-0000-4000-8000-000000001051', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), decode('616263','hex'));
```

**Vector SQL / exact expression:**

```sql
SELECT notes, length(notes) FROM garden_seed_batches WHERE id IN ('20000000-0000-4000-8000-000000001049','20000000-0000-4000-8000-000000001050','20000000-0000-4000-8000-000000001051') ORDER BY id;
```

### V51 — negative UPDATEs rolled back; V14 accepted; row = day/2027/4/30

- Normative ID (in §3.5): yes
- Operand type: `integer sequence`
- Mode: `select`; params: `None`
- Expected: `{"sqlstate": null, "stored": "day / 2027 / 4 / 30"}`
- Actual: `{"negative_sqlstates": ["23514", "23514", "23514", "23514", "23514", "23514", "23514", "23514", "23514", "23514"], "rollback_all_rows_fields_intact": [true, true, true, true, true, true, true, true, true, true], "select_result": ["day", 2027, 4, 30], "sqlstate": null, "update_rowcount": 1}`
- SQLSTATE / class: `sqlstate=None`; psycopg=`None`; SQLAlchemy=`None`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
SELECT expiry_precision, expiry_year, expiry_month, expiry_day FROM garden_seed_batches WHERE id='20000000-0000-4000-8000-000000000001';
```

**Complete execution sequence:**

1. `UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2027, expiry_month=2, expiry_day=0 WHERE id='20000000-0000-4000-8000-000000000001';`
2. `UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2027, expiry_month=2, expiry_day=-1 WHERE id='20000000-0000-4000-8000-000000000001';`
3. `UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2027, expiry_month=1, expiry_day=32 WHERE id='20000000-0000-4000-8000-000000000001';`
4. `UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2027, expiry_month=2, expiry_day=30 WHERE id='20000000-0000-4000-8000-000000000001';`
5. `UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2027, expiry_month=2, expiry_day=29 WHERE id='20000000-0000-4000-8000-000000000001';`
6. `UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=1900, expiry_month=2, expiry_day=29 WHERE id='20000000-0000-4000-8000-000000000001';`
7. `UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2100, expiry_month=2, expiry_day=29 WHERE id='20000000-0000-4000-8000-000000000001';`
8. `UPDATE garden_seed_batches SET expiry_precision='month', expiry_year=2027, expiry_month=0, expiry_day=NULL WHERE id='20000000-0000-4000-8000-000000000001';`
9. `UPDATE garden_seed_batches SET expiry_precision='month', expiry_year=2027, expiry_month=13, expiry_day=NULL WHERE id='20000000-0000-4000-8000-000000000001';`
10. `UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2027, expiry_month=4, expiry_day=31 WHERE id='20000000-0000-4000-8000-000000000001';`
11. `UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2027, expiry_month=4, expiry_day=30 WHERE id='20000000-0000-4000-8000-000000000001';`
12. `SELECT expiry_precision, expiry_year, expiry_month, expiry_day FROM garden_seed_batches WHERE id='20000000-0000-4000-8000-000000000001';`

### P01 — client psycopg.DataError before send; sqlstate None

- Normative ID (in §3.5): yes
- Operand type: `text-параметр с U+0000 (bind)`
- Mode: `client_error`; params: `('a\x00b',)`
- Expected: `{"psycopg_class": "DataError", "sqlalchemy_class": "DataError", "sqlstate": null, "unchanged": true}`
- Actual: `{"client_exception": "DataError", "client_module": "psycopg", "constraint": null, "diag_message": null, "psycopg_class": "DataError", "psycopg_module": "psycopg", "sqlalchemy_class": "DataError", "sqlalchemy_sqlstate": null, "sqlstate": null, "unchanged_all_rows_fields": true}`
- SQLSTATE / class: `sqlstate=None`; psycopg=`DataError`; SQLAlchemy=`DataError`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO vec_t (notes) VALUES (%s); -- param: Python str 'a\x00b'
```

**Complete execution sequence:**

1. `{'step': 'psycopg.execute', 'sql': 'INSERT INTO vec_t (notes) VALUES (%s);', 'params': "('a\\\\x00b',)"}`
2. `{'step': 'psycopg.rollback'}`
3. `{'step': 'sqlalchemy.execute', 'sql': 'INSERT INTO vec_t (notes) VALUES (:p);', 'params': "{'p': 'a\\\\x00b'}"}`
4. `{'step': 'sqlalchemy.rollback'}`

### P17 — after series of errors and ROLLBACK base row preserved ('base',1)

- Normative ID (in §3.5): yes
- Operand type: `—`
- Mode: `select`; params: `None`
- Expected: `{"sqlstate": null, "stored": "base, 1"}`
- Actual: `{"rollback_all_rows_fields_intact": [true, true, true], "select_result": ["base", 1], "sequence_sqlstates": ["23514", "23502", "23514"], "sqlstate": null}`
- SQLSTATE / class: `sqlstate=None`; psycopg=`None`; SQLAlchemy=`None`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
SELECT notes, version FROM garden_seed_batches WHERE id='20000000-0000-4000-8000-000000000001';
```

**Complete execution sequence:**

1. `UPDATE garden_seed_batches SET expiry_precision='day', expiry_year=2027, expiry_month=2, expiry_day=30 WHERE id='20000000-0000-4000-8000-000000000001';`
2. `INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at) VALUES ('20000000-0000-4000-8000-000000001917', '10000000-0000-4000-8000-000000000001', NULL, 'x', 'unknown', 'unknown', now(), now());`
3. `INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at, origin) VALUES ('20000000-0000-4000-8000-000000001918', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now(), 'gift');`
4. `SELECT notes, version FROM garden_seed_batches WHERE id='20000000-0000-4000-8000-000000000001';`

### N01 — invalid UUID literal into PostgreSQL uuid -> 22P02

- Normative ID (in §3.5): no (supplementary N-series)
- Operand type: `untyped string literal into uuid`
- Mode: `error`; params: `None`
- Expected: `{"psycopg_class": "InvalidTextRepresentation", "sqlalchemy_class": "DataError", "sqlstate": "22P02", "unchanged": true}`
- Actual: `{"constraint": null, "diag_message": "invalid input syntax for type uuid: \"not-a-uuid\"", "psycopg_class": "InvalidTextRepresentation", "psycopg_module": "psycopg.errors", "sqlalchemy_class": "DataError", "sqlalchemy_sqlstate": "22P02", "sqlstate": "22P02", "unchanged": true}`
- SQLSTATE / class: `sqlstate=22P02`; psycopg=`InvalidTextRepresentation`; SQLAlchemy=`DataError`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id, user_id, culture, culture_search, remaining_kind, expiry_precision, created_at, updated_at) VALUES ('not-a-uuid', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', now(), now());
```

### N02 — client int parameter accepted as version=1

- Normative ID (in §3.5): no (supplementary N-series)
- Operand type: `Python int bind -> integer`
- Mode: `success`; params: `('20000000-0000-4000-8000-000000001902', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', 1)`
- Expected: `{"rowcount": 1, "sqlstate": null, "stored": "version=1"}`
- Actual: `{"rowcount": 1, "select_result": 1, "sqlstate": null}`
- SQLSTATE / class: `sqlstate=None`; psycopg=`None`; SQLAlchemy=`None`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id,user_id,culture,culture_search,remaining_kind,expiry_precision,version,created_at,updated_at) VALUES (%s,%s,%s,%s,%s,%s,%s,now(),now());
```

### N03 — client bool parameter into integer column -> datatype_mismatch

- Normative ID (in §3.5): no (supplementary N-series)
- Operand type: `Python bool bind -> boolean -> integer`
- Mode: `client_error`; params: `('20000000-0000-4000-8000-000000001903', '10000000-0000-4000-8000-000000000001', 'Томат', 'томат', 'unknown', 'unknown', True)`
- Expected: `{"psycopg_class": "DatatypeMismatch", "sqlstate": "42804", "unchanged": true}`
- Actual: `{"constraint": null, "diag_message": "column \"version\" is of type integer but expression is of type boolean", "psycopg_class": "DatatypeMismatch", "psycopg_module": "psycopg.errors", "sqlalchemy_class": null, "sqlalchemy_sqlstate": null, "sqlstate": "42804", "unchanged": true}`
- SQLSTATE / class: `sqlstate=42804`; psycopg=`DatatypeMismatch`; SQLAlchemy=`None`; constraint=`None`
- Result: **PASS**

**Vector SQL / exact expression:**

```sql
INSERT INTO garden_seed_batches (id,user_id,culture,culture_search,remaining_kind,expiry_precision,version,created_at,updated_at) VALUES (%s,%s,%s,%s,%s,%s,%s,now(),now());
```

## Notes on observed classes and oracle hardening (R2)

- SQLAlchemy mapping by SQLSTATE class: 23xx → `IntegrityError`;
  22xx → `DataError`; 42xxx → `ProgrammingError`.
- V36/V38 (`54000`, `chr(0)`): the oracle strictly asserts psycopg
  `ProgramLimitExceeded` AND SQLSTATE `54000`; SQLAlchemy class must
  equal the recorded observed class (`OperationalError` under
  SQLAlchemy 2.0.54); `ENGINE-*` driver failures are NEVER accepted.
- V44 asserts the stored fingerprint equals 64 lowercase 'a' characters
  in addition to key and batch id.
- Every negative-vector ROLLBACK compares ALL significant rows and
  fields of `users`, `garden_seed_batches`, `garden_seed_batch_requests`
  and `vec_t` (complete table snapshots), including V51/P17 sequence steps.
- P01 is a client-side psycopg `DataError` with `sqlstate=None`; no
  server SQLSTATE is required or reported.
- V41 with a 63-character fingerprint raises
  `ck_garden_seed_batch_requests_fingerprint_chars` (23514);
  V43/V40 overflow `varchar` first with 22001.
- Not RUN: migration 0015→0016→0015, roles/ACL, backup/restore,
  two-connection races, browser, RG-5 rehearsal.

