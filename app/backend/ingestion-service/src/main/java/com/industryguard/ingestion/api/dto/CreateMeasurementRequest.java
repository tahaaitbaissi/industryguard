package com.industryguard.ingestion.api.dto;

import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

/**
 * Measurement intake payload.
 */
public record CreateMeasurementRequest(@NotNull UUID sensorId,
                                       @NotNull Instant capturedAt,
                                       @NotEmpty List<Double> window,
                                       Integer samplingRateHz) {
}
