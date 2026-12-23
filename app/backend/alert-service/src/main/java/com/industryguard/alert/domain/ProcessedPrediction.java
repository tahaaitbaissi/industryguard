package com.industryguard.alert.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.time.Instant;
import java.util.UUID;

/**
 * Marker of a prediction event already evaluated by the rule engine.
 *
 * <p>Kafka delivery is at-least-once (the inference outbox retries until published), so
 * the consumer must ignore redelivered events; otherwise the same prediction would
 * advance the consecutive-anomaly counter twice.</p>
 */
@Entity
@Table(name = "processed_predictions")
public class ProcessedPrediction {

    @Id
    @Column(name = "prediction_id")
    private UUID predictionId;

    @Column(name = "tenant_id", nullable = false)
    private UUID tenantId;

    @Column(name = "processed_at", nullable = false)
    private Instant processedAt;

    protected ProcessedPrediction() {
    }

    public ProcessedPrediction(UUID predictionId, UUID tenantId, Instant processedAt) {
        this.predictionId = predictionId;
        this.tenantId = tenantId;
        this.processedAt = processedAt;
    }

    public UUID getPredictionId() {
        return predictionId;
    }

    public UUID getTenantId() {
        return tenantId;
    }

    public Instant getProcessedAt() {
        return processedAt;
    }
}
