CREATE TABLE work_orders (
    id           UUID PRIMARY KEY,
    tenant_id    UUID         NOT NULL,
    alert_id     UUID         NOT NULL,
    asset_id     UUID         NOT NULL,
    title        VARCHAR(160) NOT NULL,
    description  VARCHAR(1000),
    assignee     VARCHAR(160),
    status       VARCHAR(32)  NOT NULL,
    priority     VARCHAR(16)  NOT NULL,
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    started_at   TIMESTAMPTZ,
    completed_at TIMESTAMPTZ
);

CREATE INDEX idx_work_orders_tenant ON work_orders (tenant_id, created_at DESC);
CREATE INDEX idx_work_orders_alert ON work_orders (tenant_id, alert_id);
