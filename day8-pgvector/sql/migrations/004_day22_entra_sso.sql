-- Day 22: Link Microsoft Entra identities to existing HR application users.

BEGIN;

CREATE TABLE IF NOT EXISTS entra_identities (
    -- Microsoft Entra tenant ID (the tid claim).
    tenant_id UUID NOT NULL,

    -- Microsoft Entra user object ID (the oid claim).
    object_id UUID NOT NULL,

    -- Existing HR application user. Deleting that user removes this link.
    user_id UUID NOT NULL
        REFERENCES users(id) ON DELETE CASCADE,

    -- Record when the Microsoft identity was linked.
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- One Microsoft identity can link to only one HR application user.
    PRIMARY KEY (tenant_id, object_id),

    -- One HR application user can have only one linked Entra identity.
    UNIQUE (user_id)
);

-- Helps find the Entra identity associated with an HR application user.
CREATE INDEX IF NOT EXISTS idx_entra_identities_user_id
    ON entra_identities (user_id);

COMMIT;
