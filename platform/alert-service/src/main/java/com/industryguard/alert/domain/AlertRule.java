package com.industryguard.alert.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.time.Instant;
import java.util.UUID;

/**
 * A rule that raises an alert after a number of consecutive anomalous predictions.
 */
@Entity
@Table(name = "alert_rules")
public class AlertRule {

    @Id
    private UUID id;

    @Column(name = "tenant_id", nullable = false)
    private UUID tenantId;

    @Column(nullable = false, length = 160)
    private String name;

    @Column(name = "asset_id", nullable = false)
    private UUID assetId;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 16)
    private Severity severity;

    @Column(name = "consecutive_threshold", nullable = false)
    private int consecutiveThreshold;

    @Column(name = "anomaly_label", nullable = false, length = 64)
    private String anomalyLabel = "CLASS_1";

    @Column(nullable = false)
    private boolean active = true;

    @Column(name = "created_at", nullable = false)
    private Instant createdAt = Instant.now();

    protected AlertRule() {
    }

    public AlertRule(UUID id, UUID tenantId, String name, UUID assetId, Severity severity,
                     int consecutiveThreshold, String anomalyLabel) {
        this.id = id;
        this.tenantId = tenantId;
        this.name = name;
        this.assetId = assetId;
        this.severity = severity;
        this.consecutiveThreshold = consecutiveThreshold;
        this.anomalyLabel = anomalyLabel;
    }

    public UUID getId() {
        return id;
    }

    public UUID getTenantId() {
        return tenantId;
    }

    public String getName() {
        return name;
    }

    public UUID getAssetId() {
        return assetId;
    }

    public Severity getSeverity() {
        return severity;
    }

    public int getConsecutiveThreshold() {
        return consecutiveThreshold;
    }

    public String getAnomalyLabel() {
        return anomalyLabel;
    }

    public boolean isActive() {
        return active;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }
}
