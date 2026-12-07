CREATE TABLE alert_rules (
    id                    UUID PRIMARY KEY,
    tenant_id             UUID         NOT NULL,
    name                  VARCHAR(160) NOT NULL,
    asset_id              UUID         NOT NULL,
    severity              VARCHAR(16)  NOT NULL,
    consecutive_threshold INTEGER      NOT NULL,
    anomaly_label         VARCHAR(64)  NOT NULL DEFAULT 'CLASS_1',
    active                BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at            TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE rule_states (
    id                    UUID PRIMARY KEY,
    tenant_id             UUID    NOT NULL,
    rule_id               UUID    NOT NULL REFERENCES alert_rules (id),
    asset_id              UUID    NOT NULL,
    consecutive_anomalies INTEGER NOT NULL DEFAULT 0,
    last_prediction_id    UUID,
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_rule_states UNIQUE (tenant_id, rule_id, asset_id)
);

CREATE TABLE alerts (
    id                  UUID PRIMARY KEY,
    tenant_id           UUID         NOT NULL,
    rule_id             UUID         NOT NULL REFERENCES alert_rules (id),
    asset_id            UUID         NOT NULL,
    status              VARCHAR(32)  NOT NULL,
    severity            VARCHAR(16)  NOT NULL,
    message             VARCHAR(400) NOT NULL,
    triggered_at        TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    acknowledged_at     TIMESTAMPTZ,
    closed_at           TIMESTAMPTZ,
    last_prediction_id  UUID
);

CREATE INDEX idx_alert_rules_tenant ON alert_rules (tenant_id, asset_id);
CREATE INDEX idx_alerts_tenant ON alerts (tenant_id, triggered_at DESC);
CREATE INDEX idx_alerts_open ON alerts (tenant_id, rule_id, asset_id, status);
