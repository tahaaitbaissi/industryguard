CREATE TABLE drift_reports (
    id                UUID PRIMARY KEY,
    tenant_id         UUID             NOT NULL,
    asset_id          UUID             NOT NULL,
    status            VARCHAR(32)      NOT NULL,
    score             DOUBLE PRECISION,
    reference_windows INTEGER          NOT NULL,
    current_windows   INTEGER          NOT NULL,
    threshold         DOUBLE PRECISION NOT NULL,
    generated_at      TIMESTAMPTZ      NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_drift_reports_tenant_asset
    ON drift_reports (tenant_id, asset_id, generated_at DESC);
