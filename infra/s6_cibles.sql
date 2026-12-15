BEGIN;

CREATE SCHEMA IF NOT EXISTS nova_ingestion;

CREATE TABLE IF NOT EXISTS nova_ingestion.runs (
    run_id uuid PRIMARY KEY,
    scope text NOT NULL,
    processed_at timestamptz NOT NULL DEFAULT current_timestamp,
    summary jsonb NOT NULL
);

CREATE TABLE IF NOT EXISTS nova_ingestion.commandes (
    scope text NOT NULL,
    order_id text NOT NULL,
    customer_id text NOT NULL,
    product_id text NOT NULL,
    ordered_on date NOT NULL,
    total_cents integer NOT NULL,
    currency text NOT NULL,
    run_id uuid NOT NULL REFERENCES nova_ingestion.runs,
    source text NOT NULL,
    origin text NOT NULL,
    PRIMARY KEY (scope, order_id)
);

CREATE TABLE IF NOT EXISTS nova_ingestion.produits (
    scope text NOT NULL,
    product_id text NOT NULL,
    label text NOT NULL,
    price_cents integer NOT NULL,
    currency text NOT NULL,
    run_id uuid NOT NULL REFERENCES nova_ingestion.runs,
    source text NOT NULL,
    origin text NOT NULL,
    PRIMARY KEY (scope, product_id)
);

CREATE TABLE IF NOT EXISTS nova_ingestion.clients (
    scope text NOT NULL,
    customer_id text NOT NULL,
    name text NOT NULL,
    updated_at timestamptz NOT NULL,
    run_id uuid NOT NULL REFERENCES nova_ingestion.runs,
    source text NOT NULL,
    origin text NOT NULL,
    PRIMARY KEY (scope, customer_id)
);

CREATE TABLE IF NOT EXISTS nova_ingestion.rejets (
    run_id uuid NOT NULL REFERENCES nova_ingestion.runs,
    source text NOT NULL,
    origin text NOT NULL,
    record_id text,
    reason text NOT NULL,
    payload text NOT NULL,
    rejected_at timestamptz NOT NULL DEFAULT current_timestamp
);

GRANT USAGE ON SCHEMA nova_ingestion TO nova_app;
GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA nova_ingestion TO nova_app;
GRANT UPDATE (summary) ON nova_ingestion.runs TO nova_app;

COMMIT;
