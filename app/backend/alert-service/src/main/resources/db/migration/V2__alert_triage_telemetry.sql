ALTER TABLE alerts
    ADD COLUMN fault_class   VARCHAR(64),
    ADD COLUMN confidence    DOUBLE PRECISION,
    ADD COLUMN confirmations INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN sla_due_at    TIMESTAMPTZ;
