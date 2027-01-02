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
