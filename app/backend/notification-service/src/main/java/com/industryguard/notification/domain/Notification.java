package com.industryguard.notification.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.time.Instant;
import java.util.UUID;

/**
 * One delivery attempt record for an alert and a channel.
 */
@Entity
@Table(name = "notifications")
public class Notification {

    @Id
    private UUID id;

    @Column(name = "tenant_id", nullable = false)
    private UUID tenantId;

    @Column(nullable = false, length = 32)
    private String type;

    @Column(name = "reference_id", nullable = false)
    private UUID referenceId;

    @Column(name = "asset_id")
    private UUID assetId;

    @Column(nullable = false, length = 32)
    private String channel;

    @Column(nullable = false, length = 500)
    private String recipient;

    @Column(nullable = false, length = 200)
    private String subject;

    @Column(nullable = false, length = 2000)
    private String body;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 16)
    private NotificationStatus status = NotificationStatus.PENDING;

    @Column(nullable = false)
    private int attempts;

    @Column(name = "last_error", length = 500)
    private String lastError;

    @Column(name = "created_at", nullable = false)
    private Instant createdAt = Instant.now();

    @Column(name = "sent_at")
    private Instant sentAt;

    protected Notification() {
    }

    public Notification(UUID id, UUID tenantId, String type, UUID referenceId, UUID assetId,
                        String channel, String recipient, String subject, String body) {
        this.id = id;
        this.tenantId = tenantId;
        this.type = type;
        this.referenceId = referenceId;
        this.assetId = assetId;
        this.channel = channel;
        this.recipient = recipient;
        this.subject = subject;
        this.body = body;
    }

    public void markSent() {
        status = NotificationStatus.SENT;
        attempts++;
        sentAt = Instant.now();
        lastError = null;
    }

    public void markFailed(String error) {
        status = NotificationStatus.FAILED;
        attempts++;
        lastError = error == null ? "delivery failed" : error.substring(0, Math.min(error.length(), 500));
    }

    public UUID getId() {
        return id;
    }

    public UUID getTenantId() {
        return tenantId;
    }

    public String getType() {
        return type;
    }

    public UUID getReferenceId() {
        return referenceId;
    }

    public UUID getAssetId() {
        return assetId;
    }

    public String getChannel() {
        return channel;
    }

    public String getRecipient() {
        return recipient;
    }

    public String getSubject() {
        return subject;
    }

    public String getBody() {
        return body;
    }

    public NotificationStatus getStatus() {
        return status;
    }

    public int getAttempts() {
        return attempts;
    }

    public String getLastError() {
        return lastError;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }

    public Instant getSentAt() {
        return sentAt;
    }
}
