CREATE TABLE order_events (
    event_id text PRIMARY KEY,
    order_id text NOT NULL,
    total_cents integer NOT NULL CHECK (total_cents > 0),
    currency text NOT NULL CHECK (currency = 'EUR')
);
GRANT SELECT, INSERT ON order_events TO nova_app;
