CREATE TABLE predictions (
    id         UUID PRIMARY KEY,
    tenant_id  UUID         NOT NULL,
    asset_id   UUID         NOT NULL,
    label      VARCHAR(64)  NOT NULL,
    confidence DOUBLE PRECISION NOT NULL,
    scores     VARCHAR(2000) NOT NULL,
    model_name VARCHAR(64),
    created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_predictions_tenant ON predictions (tenant_id, created_at DESC);
CREATE INDEX idx_predictions_asset ON predictions (tenant_id, asset_id, created_at DESC);
