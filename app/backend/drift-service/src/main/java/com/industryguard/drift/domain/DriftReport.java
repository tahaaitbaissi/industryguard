package com.industryguard.drift.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.time.Instant;
import java.util.UUID;

/**
 * One persisted drift assessment for a tenant and an asset. Rows are never deleted.
 */
@Entity
@Table(name = "drift_reports")
public class DriftReport {

    @Id
    private UUID id;

    @Column(name = "tenant_id", nullable = false)
    private UUID tenantId;

    @Column(name = "asset_id", nullable = false)
    private UUID assetId;

    @Column(nullable = false, length = 32)
    private String status;

    @Column
    private Double score;

    @Column(name = "reference_windows", nullable = false)
    private int referenceWindows;

    @Column(name = "current_windows", nullable = false)
    private int currentWindows;

    @Column(nullable = false)
    private double threshold;

    @Column(name = "generated_at", nullable = false)
    private Instant generatedAt;

    protected DriftReport() {
    }

    public DriftReport(UUID id, UUID tenantId, UUID assetId, String status, Double score,
                       int referenceWindows, int currentWindows, double threshold,
                       Instant generatedAt) {
        this.id = id;
        this.tenantId = tenantId;
        this.assetId = assetId;
        this.status = status;
        this.score = score;
        this.referenceWindows = referenceWindows;
        this.currentWindows = currentWindows;
        this.threshold = threshold;
        this.generatedAt = generatedAt;
    }

    public UUID getId() {
        return id;
    }

    public UUID getTenantId() {
        return tenantId;
    }

    public UUID getAssetId() {
        return assetId;
    }

    public String getStatus() {
        return status;
    }

    public Double getScore() {
        return score;
    }

    public int getReferenceWindows() {
        return referenceWindows;
    }

    public int getCurrentWindows() {
        return currentWindows;
    }

    public double getThreshold() {
        return threshold;
    }

    public Instant getGeneratedAt() {
        return generatedAt;
    }
}
