-- Day 24: Store validated orders and safely record rejected CSV rows.
BEGIN;

CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    customer_name TEXT NOT NULL,
    customer_email TEXT NOT NULL,
    phone TEXT NOT NULL,
    country TEXT NOT NULL,
    order_date DATE NOT NULL,
    amount NUMERIC(12, 2) NOT NULL CHECK (amount >= 0),
    status TEXT NOT NULL CHECK (
        status IN ('pending', 'paid', 'shipped', 'cancelled', 'refunded')
    ),
    notes TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS rejected_rows (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_file TEXT NOT NULL,
    file_line_number INTEGER NOT NULL,
    reason TEXT NOT NULL,
    masked_row JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_rejected_source_line UNIQUE (source_file, file_line_number)
);

CREATE INDEX IF NOT EXISTS idx_rejected_rows_reason
    ON rejected_rows (reason);

COMMIT;
