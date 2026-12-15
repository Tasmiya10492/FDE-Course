-- Day 24: Store conversations separately for controlled retention.
BEGIN;

CREATE TABLE IF NOT EXISTS conversation_records (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_reference TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Supports efficient deletion of records older than the retention cutoff.
CREATE INDEX IF NOT EXISTS idx_conversation_records_created_at
    ON conversation_records (created_at);

COMMIT;
