package com.industryguard.alert.service;

import java.time.Instant;
import java.util.UUID;

/**
 * Prediction event consumed from Kafka.
 */
public record PredictionEvent(UUID tenantId, UUID assetId, UUID predictionId, String label,
                              double confidence, Instant occurredAt) {
}
