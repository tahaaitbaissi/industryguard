package com.industryguard.notification.api.dto;

import com.industryguard.notification.domain.Notification;

import java.time.Instant;
import java.util.UUID;

/**
 * Notification view.
 */
public record NotificationResponse(UUID id, String type, UUID referenceId, UUID assetId,
                                   String channel, String recipient, String subject,
                                   String body, String status, int attempts, String lastError,
                                   Instant createdAt, Instant sentAt) {

    public static NotificationResponse from(Notification notification) {
        return new NotificationResponse(notification.getId(), notification.getType(),
                notification.getReferenceId(), notification.getAssetId(),
                notification.getChannel(), notification.getRecipient(),
                notification.getSubject(), notification.getBody(),
                notification.getStatus().name(), notification.getAttempts(),
                notification.getLastError(), notification.getCreatedAt(),
                notification.getSentAt());
    }
}
