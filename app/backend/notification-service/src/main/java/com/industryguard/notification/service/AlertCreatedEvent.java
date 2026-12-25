package com.industryguard.notification.service;

import java.time.Instant;
import java.util.UUID;

/**
 * Alert-created domain event consumed from {@code industryguard.alerts}.
 */
public record AlertCreatedEvent(UUID alertId, UUID tenantId, UUID assetId, UUID ruleId,
                                String ruleName, String severity, String faultClass,
                                double confidence, int confirmations, Instant triggeredAt,
                                String message) {
}
