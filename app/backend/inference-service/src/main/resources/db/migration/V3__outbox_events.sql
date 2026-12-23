-- Transactional outbox: prediction events are committed with the prediction and
-- relayed to Kafka by OutboxRelay until published_at is set.
CREATE TABLE outbox_events (
    id           UUID PRIMARY KEY,
    tenant_id    UUID         NOT NULL,
    aggregate_id UUID         NOT NULL,
    topic        VARCHAR(160) NOT NULL,
    event_key    VARCHAR(160) NOT NULL,
    payload      VARCHAR(4000) NOT NULL,
    attempts     INTEGER      NOT NULL DEFAULT 0,
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    published_at TIMESTAMPTZ
);

CREATE INDEX idx_outbox_pending ON outbox_events (created_at) WHERE published_at IS NULL;
CREATE INDEX idx_outbox_tenant ON outbox_events (tenant_id, created_at DESC);
