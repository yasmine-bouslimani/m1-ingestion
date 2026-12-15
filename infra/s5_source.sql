CREATE SCHEMA IF NOT EXISTS nova_source;

CREATE TABLE IF NOT EXISTS nova_source.clients (
    customer_id text PRIMARY KEY,
    name text NOT NULL,
    updated_at timestamptz NOT NULL
);

INSERT INTO nova_source.clients (customer_id, name, updated_at) VALUES
    ('CLI-1', 'Ariane', '2026-12-10T09:00:00Z'),
    ('CLI-2', 'Basile', '2026-12-10T09:00:00Z'),
    ('CLI-3', 'Camille', '2026-12-11T09:00:00Z'),
    ('CLI-4', 'Daria', '2026-12-11T09:00:00Z')
ON CONFLICT (customer_id) DO NOTHING;

GRANT USAGE ON SCHEMA nova_source TO nova_app;
GRANT SELECT ON nova_source.clients TO nova_app;
