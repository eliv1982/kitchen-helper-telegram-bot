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
