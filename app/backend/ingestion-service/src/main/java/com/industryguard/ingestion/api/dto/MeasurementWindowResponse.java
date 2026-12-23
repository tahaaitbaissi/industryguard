package com.industryguard.ingestion.api.dto;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

/**
 * Raw window of a stored measurement, used by analytics services such as drift detection.
 */
public record MeasurementWindowResponse(UUID measurementId, UUID sensorId, UUID assetId,
                                        Instant capturedAt, List<Double> window) {
}
