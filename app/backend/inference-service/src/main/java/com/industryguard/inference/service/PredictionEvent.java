package com.industryguard.inference.service;

import java.time.Instant;
import java.util.UUID;

/**
 * Event published after a prediction is stored.
 */
public record PredictionEvent(UUID tenantId, UUID assetId, UUID predictionId, String label,
                              double confidence, Instant occurredAt) {
}
