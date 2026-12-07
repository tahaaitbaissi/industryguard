CREATE TABLE measurements (
    id               UUID PRIMARY KEY,
    tenant_id        UUID         NOT NULL,
    sensor_id        UUID         NOT NULL,
    asset_id         UUID         NOT NULL,
    captured_at      TIMESTAMPTZ  NOT NULL,
    sampling_rate_hz INTEGER,
    window_data      TEXT         NOT NULL,
    checksum         VARCHAR(64)  NOT NULL,
    status           VARCHAR(32)  NOT NULL,
    prediction_id    UUID,
    label            VARCHAR(64),
    confidence       DOUBLE PRECISION,
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_measurements_idempotency UNIQUE (tenant_id, sensor_id, captured_at, checksum)
);

CREATE INDEX idx_measurements_tenant ON measurements (tenant_id, created_at DESC);
CREATE INDEX idx_measurements_sensor ON measurements (tenant_id, sensor_id, captured_at DESC);
