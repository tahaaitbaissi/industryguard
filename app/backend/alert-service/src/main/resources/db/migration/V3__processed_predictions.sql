-- Idempotent consumer: one marker row per evaluated prediction event, written in the
-- same transaction as the rule counters and alerts.
CREATE TABLE processed_predictions (
    prediction_id UUID PRIMARY KEY,
    tenant_id     UUID        NOT NULL,
    processed_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_processed_predictions_tenant ON processed_predictions (tenant_id);
