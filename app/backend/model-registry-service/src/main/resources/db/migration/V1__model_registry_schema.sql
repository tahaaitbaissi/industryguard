CREATE TABLE model_versions (
    id                UUID PRIMARY KEY,
    tenant_id         UUID         NOT NULL,
    name              VARCHAR(160) NOT NULL,
    version           VARCHAR(64)  NOT NULL,
    stage             VARCHAR(24)  NOT NULL,
    artifact_checksum VARCHAR(64)  NOT NULL,
    metrics           TEXT,
    created_at        TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    promoted_at       TIMESTAMPTZ,
    CONSTRAINT uq_model_version UNIQUE (tenant_id, name, version)
);

CREATE INDEX idx_model_versions_tenant ON model_versions (tenant_id, created_at DESC);
CREATE INDEX idx_model_versions_stage ON model_versions (tenant_id, name, stage);
