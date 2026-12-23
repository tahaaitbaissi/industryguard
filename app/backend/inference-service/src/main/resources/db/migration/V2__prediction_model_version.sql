-- Model identity comes from the active PRODUCTION version in model-registry.
ALTER TABLE predictions
    ADD COLUMN model_version VARCHAR(64);
