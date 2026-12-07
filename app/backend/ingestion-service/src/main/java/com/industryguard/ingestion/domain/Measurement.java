package com.industryguard.ingestion.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.time.Instant;
import java.util.UUID;

/**
 * One validated sensor window. The unique key (tenant, sensor, capturedAt, checksum)
 * makes ingestion idempotent.
 */
@Entity
@Table(name = "measurements")
public class Measurement {

    @Id
    private UUID id;

    @Column(name = "tenant_id", nullable = false)
    private UUID tenantId;

    @Column(name = "sensor_id", nullable = false)
    private UUID sensorId;

    @Column(name = "asset_id", nullable = false)
    private UUID assetId;

    @Column(name = "captured_at", nullable = false)
    private Instant capturedAt;

    @Column(name = "sampling_rate_hz")
    private Integer samplingRateHz;

    @Column(name = "window_data", nullable = false, columnDefinition = "text")
    private String windowData;

    @Column(nullable = false, length = 64)
    private String checksum;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 32)
    private MeasurementStatus status = MeasurementStatus.PENDING_INFERENCE;

    @Column(name = "prediction_id")
    private UUID predictionId;

    @Column(length = 64)
    private String label;

    private Double confidence;

    @Column(name = "created_at", nullable = false)
    private Instant createdAt = Instant.now();

    protected Measurement() {
    }

    public Measurement(UUID id, UUID tenantId, UUID sensorId, UUID assetId, Instant capturedAt,
                       Integer samplingRateHz, String windowData, String checksum) {
        this.id = id;
        this.tenantId = tenantId;
        this.sensorId = sensorId;
        this.assetId = assetId;
        this.capturedAt = capturedAt;
        this.samplingRateHz = samplingRateHz;
        this.windowData = windowData;
        this.checksum = checksum;
    }

    /**
     * Records the model output returned by the inference service.
     */
    public void markPredicted(UUID predictionId, String label, double confidence) {
        this.predictionId = predictionId;
        this.label = label;
        this.confidence = confidence;
        this.status = MeasurementStatus.PREDICTED;
    }

    public UUID getId() {
        return id;
    }

    public UUID getTenantId() {
        return tenantId;
    }

    public UUID getSensorId() {
        return sensorId;
    }

    public UUID getAssetId() {
        return assetId;
    }

    public Instant getCapturedAt() {
        return capturedAt;
    }

    public Integer getSamplingRateHz() {
        return samplingRateHz;
    }

    public String getWindowData() {
        return windowData;
    }

    public String getChecksum() {
        return checksum;
    }

    public MeasurementStatus getStatus() {
        return status;
    }

    public UUID getPredictionId() {
        return predictionId;
    }

    public String getLabel() {
        return label;
    }

    public Double getConfidence() {
        return confidence;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }
}
