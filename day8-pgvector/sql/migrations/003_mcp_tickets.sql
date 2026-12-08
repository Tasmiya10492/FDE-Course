-- Store support tickets created through the Day 21 MCP server.
CREATE TABLE IF NOT EXISTS mcp_tickets (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    subject VARCHAR(200) NOT NULL CHECK (BTRIM(subject) <> ''),
    description TEXT NOT NULL CHECK (BTRIM(description) <> ''),
    requester_email VARCHAR(254) NOT NULL CHECK (BTRIM(requester_email) <> ''),
    created_by_role TEXT NOT NULL CHECK (
        created_by_role IN ('Employee', 'HR')
    ),
    status TEXT NOT NULL DEFAULT 'open' CHECK (
        status IN ('open', 'in_progress', 'closed')
    ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_mcp_tickets_created_at
    ON mcp_tickets (created_at DESC);
