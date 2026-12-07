package com.industryguard.alert.api.dto;

import com.industryguard.alert.domain.AlertRule;

import java.util.UUID;

/**
 * Rule view.
 */
public record RuleResponse(UUID id, String name, UUID assetId, String severity,
                           int consecutiveThreshold, String anomalyLabel, boolean active) {

    public static RuleResponse from(AlertRule rule) {
        return new RuleResponse(rule.getId(), rule.getName(), rule.getAssetId(),
                rule.getSeverity().name(), rule.getConsecutiveThreshold(),
                rule.getAnomalyLabel(), rule.isActive());
    }
}
