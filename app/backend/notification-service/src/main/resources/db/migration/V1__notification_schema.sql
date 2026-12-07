CREATE TABLE notifications (
    id           UUID PRIMARY KEY,
    tenant_id    UUID          NOT NULL,
    type         VARCHAR(32)   NOT NULL,
    reference_id UUID          NOT NULL,
    asset_id     UUID,
    channel      VARCHAR(32)   NOT NULL,
    recipient    VARCHAR(500)  NOT NULL,
    subject      VARCHAR(200)  NOT NULL,
    body         VARCHAR(2000) NOT NULL,
    status       VARCHAR(16)   NOT NULL,
    attempts     INTEGER       NOT NULL DEFAULT 0,
    last_error   VARCHAR(500),
    created_at   TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
    sent_at      TIMESTAMPTZ
);

CREATE INDEX idx_notifications_tenant ON notifications (tenant_id, created_at DESC);
CREATE INDEX idx_notifications_reference ON notifications (tenant_id, reference_id);
