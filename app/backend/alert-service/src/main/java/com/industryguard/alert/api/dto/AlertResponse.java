package com.industryguard.alert.api.dto;

import com.industryguard.alert.domain.Alert;

import java.time.Instant;
import java.util.UUID;

/**
 * Alert view.
 */
public record AlertResponse(UUID id, UUID ruleId, UUID assetId, String status, String severity,
                            String message, Instant triggeredAt, Instant acknowledgedAt,
                            Instant closedAt, UUID lastPredictionId) {

    public static AlertResponse from(Alert alert) {
        return new AlertResponse(alert.getId(), alert.getRuleId(), alert.getAssetId(),
                alert.getStatus().name(), alert.getSeverity().name(), alert.getMessage(),
                alert.getTriggeredAt(), alert.getAcknowledgedAt(), alert.getClosedAt(),
                alert.getLastPredictionId());
    }
}
