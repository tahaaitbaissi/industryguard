package com.industryguard.ingestion.api.dto;

import com.industryguard.ingestion.domain.Measurement;

import java.time.Instant;
import java.util.UUID;

/**
 * Stored measurement view. {@code duplicate} is true when the idempotency key matched an
 * existing row.
 */
public record MeasurementResponse(UUID id, UUID sensorId, UUID assetId, Instant capturedAt,
                                  String status, UUID predictionId, String label,
                                  Double confidence, boolean duplicate, Instant createdAt) {

    public static MeasurementResponse from(Measurement measurement, boolean duplicate) {
        return new MeasurementResponse(measurement.getId(), measurement.getSensorId(),
                measurement.getAssetId(), measurement.getCapturedAt(),
                measurement.getStatus().name(), measurement.getPredictionId(),
                measurement.getLabel(), measurement.getConfidence(), duplicate,
                measurement.getCreatedAt());
    }
}
