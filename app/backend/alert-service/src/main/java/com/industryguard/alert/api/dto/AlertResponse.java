package com.industryguard.alert.api.dto;

import com.industryguard.alert.domain.Alert;

import java.time.Instant;
import java.util.UUID;

/**
 * Alert view, including the triage telemetry captured when the alert was raised.
 */
public record AlertResponse(UUID id, UUID ruleId, UUID assetId, String status, String severity,
                            String message, String faultClass, Double confidence,
                            int confirmations, Instant triggeredAt, Instant slaDueAt,
                            Instant acknowledgedAt, Instant closedAt, UUID lastPredictionId) {

    public static AlertResponse from(Alert alert) {
        return new AlertResponse(alert.getId(), alert.getRuleId(), alert.getAssetId(),
                alert.getStatus().name(), alert.getSeverity().name(), alert.getMessage(),
                alert.getFaultClass(), alert.getConfidence(), alert.getConfirmations(),
                alert.getTriggeredAt(), alert.getSlaDueAt(), alert.getAcknowledgedAt(),
                alert.getClosedAt(), alert.getLastPredictionId());
    }
}
