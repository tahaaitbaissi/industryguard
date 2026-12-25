package com.industryguard.alert.service;

import java.time.Instant;
import java.util.UUID;

/**
 * Domain event published to {@code industryguard.alerts} when a new alert is created.
 */
public record AlertCreatedEvent(UUID alertId, UUID tenantId, UUID assetId, UUID ruleId,
                                String ruleName, String severity, String faultClass,
                                double confidence, int confirmations, Instant triggeredAt,
                                String message) {
}
