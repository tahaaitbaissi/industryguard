package com.industryguard.inference.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.time.Instant;
import java.util.UUID;

/**
 * A stored prediction. Scores are kept as a JSON string to avoid a JSONB dependency in
 * the MVP.
 */
@Entity
@Table(name = "predictions")
public class Prediction {

    @Id
    private UUID id;

    @Column(name = "tenant_id", nullable = false)
    private UUID tenantId;

    @Column(name = "asset_id", nullable = false)
    private UUID assetId;

    @Column(nullable = false, length = 64)
    private String label;

    @Column(nullable = false)
    private double confidence;

    @Column(name = "scores", nullable = false, length = 2000)
    private String scores;

    @Column(name = "model_name", length = 64)
    private String modelName;

    @Column(name = "model_version", length = 64)
    private String modelVersion;

    @Column(name = "created_at", nullable = false)
    private Instant createdAt = Instant.now();

    protected Prediction() {
    }

    public Prediction(UUID id, UUID tenantId, UUID assetId, String label, double confidence,
                      String scores, String modelName, String modelVersion) {
        this.id = id;
        this.tenantId = tenantId;
        this.assetId = assetId;
        this.label = label;
        this.confidence = confidence;
        this.scores = scores;
        this.modelName = modelName;
        this.modelVersion = modelVersion;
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

    public String getLabel() {
        return label;
    }

    public double getConfidence() {
        return confidence;
    }

    public String getScores() {
        return scores;
    }

    public String getModelName() {
        return modelName;
    }

    public String getModelVersion() {
        return modelVersion;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }
}
