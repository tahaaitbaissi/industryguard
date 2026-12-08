ALTER TABLE work_orders
    ADD COLUMN verdict          VARCHAR(24),
    ADD COLUMN root_cause       VARCHAR(160),
    ADD COLUMN confirmed_label  VARCHAR(64),
    ADD COLUMN feedback_notes   VARCHAR(1000),
    ADD COLUMN spare_parts      TEXT;
