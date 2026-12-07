CREATE TABLE sites (
    id         UUID PRIMARY KEY,
    tenant_id  UUID         NOT NULL,
    name       VARCHAR(160) NOT NULL,
    country    VARCHAR(80),
    active     BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE assets (
    id          UUID PRIMARY KEY,
    tenant_id   UUID         NOT NULL,
    site_id     UUID         NOT NULL REFERENCES sites (id),
    code        VARCHAR(64)  NOT NULL,
    name        VARCHAR(160) NOT NULL,
    category    VARCHAR(64),
    criticality VARCHAR(32),
    active      BOOLEAN      NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_assets_tenant_code UNIQUE (tenant_id, code)
);

CREATE TABLE sensors (
    id               UUID PRIMARY KEY,
    tenant_id        UUID        NOT NULL,
    asset_id         UUID        NOT NULL REFERENCES assets (id),
    code             VARCHAR(64) NOT NULL,
    kind             VARCHAR(32) NOT NULL,
    unit             VARCHAR(32),
    sampling_rate_hz INTEGER,
    active           BOOLEAN     NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_sensors_tenant_code UNIQUE (tenant_id, code)
);

CREATE INDEX idx_assets_tenant ON assets (tenant_id);
CREATE INDEX idx_sensors_tenant ON sensors (tenant_id);
