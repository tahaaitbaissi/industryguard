package com.industryguard.alert.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import jakarta.persistence.UniqueConstraint;

import java.time.Instant;
import java.util.UUID;

/**
 * Per-rule, per-asset counter of consecutive anomalous predictions.
 */
@Entity
@Table(name = "rule_states",
        uniqueConstraints = @UniqueConstraint(columnNames = {"tenant_id", "rule_id", "asset_id"}))
public class RuleState {

    @Id
    private UUID id;

    @Column(name = "tenant_id", nullable = false)
    private UUID tenantId;

    @Column(name = "rule_id", nullable = false)
    private UUID ruleId;

    @Column(name = "asset_id", nullable = false)
    private UUID assetId;

    @Column(name = "consecutive_anomalies", nullable = false)
    private int consecutiveAnomalies;

    @Column(name = "last_prediction_id")
    private UUID lastPredictionId;

    @Column(name = "updated_at", nullable = false)
    private Instant updatedAt = Instant.now();

    protected RuleState() {
    }

    public RuleState(UUID id, UUID tenantId, UUID ruleId, UUID assetId) {
        this.id = id;
        this.tenantId = tenantId;
        this.ruleId = ruleId;
        this.assetId = assetId;
    }

    public void update(int consecutiveAnomalies, UUID lastPredictionId) {
        this.consecutiveAnomalies = consecutiveAnomalies;
        this.lastPredictionId = lastPredictionId;
        this.updatedAt = Instant.now();
    }

    public UUID getId() {
        return id;
    }

    public UUID getTenantId() {
        return tenantId;
    }

    public UUID getRuleId() {
        return ruleId;
    }

    public UUID getAssetId() {
        return assetId;
    }

    public int getConsecutiveAnomalies() {
        return consecutiveAnomalies;
    }

    public UUID getLastPredictionId() {
        return lastPredictionId;
    }

    public Instant getUpdatedAt() {
        return updatedAt;
    }
}
