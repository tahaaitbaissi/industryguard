package com.industryguard.alert.api.dto;

import java.util.UUID;

/**
 * Result of one evaluation.
 */
public record EvaluationResponse(boolean alertCreated, UUID alertId, int consecutiveCount) {
}
