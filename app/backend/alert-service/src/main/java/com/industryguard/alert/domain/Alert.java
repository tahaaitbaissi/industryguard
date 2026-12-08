package com.industryguard.alert.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.time.Instant;
import java.util.UUID;

/**
 * A raised alert. Transitions are OPEN -> ACKNOWLEDGED -> CLOSED; CLOSED is final.
 */
@Entity
@Table(name = "alerts")
public class Alert {

    @Id
    private UUID id;

    @Column(name = "tenant_id", nullable = false)
    private UUID tenantId;

    @Column(name = "rule_id", nullable = false)
    private UUID ruleId;

    @Column(name = "asset_id", nullable = false)
    private UUID assetId;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 32)
    private AlertStatus status = AlertStatus.OPEN;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 16)
    private Severity severity;

    @Column(nullable = false, length = 400)
    private String message;

    @Column(name = "triggered_at", nullable = false)
    private Instant triggeredAt = Instant.now();

    @Column(name = "acknowledged_at")
    private Instant acknowledgedAt;

    @Column(name = "closed_at")
    private Instant closedAt;

    @Column(name = "last_prediction_id")
    private UUID lastPredictionId;

    @Column(name = "fault_class", length = 64)
    private String faultClass;

    @Column
    private Double confidence;

    @Column(nullable = false)
    private int confirmations;

    @Column(name = "sla_due_at")
    private Instant slaDueAt;

    protected Alert() {
    }

    public Alert(UUID id, UUID tenantId, UUID ruleId, UUID assetId, Severity severity,
                 String message, UUID lastPredictionId, String faultClass, double confidence,
                 int confirmations, Instant slaDueAt) {
        this.id = id;
        this.tenantId = tenantId;
        this.ruleId = ruleId;
        this.assetId = assetId;
        this.severity = severity;
        this.message = message;
        this.lastPredictionId = lastPredictionId;
        this.faultClass = faultClass;
        this.confidence = confidence;
        this.confirmations = confirmations;
        this.slaDueAt = slaDueAt;
    }

    public void acknowledge() {
        if (status != AlertStatus.OPEN) {
            throw new IllegalStateException("Only an OPEN alert can be acknowledged");
        }
        status = AlertStatus.ACKNOWLEDGED;
        acknowledgedAt = Instant.now();
    }

    public void close() {
        if (status == AlertStatus.CLOSED) {
            throw new IllegalStateException("Alert is already closed");
        }
        status = AlertStatus.CLOSED;
        closedAt = Instant.now();
    }

    public UUID getId() {
        return id;
    }

    public UUID getTenantId() {
        return tenantId;
    }

    public UUID getRuleId() {
        return ruleId;
    }

    public UUID getAssetId() {
        return assetId;
    }

    public AlertStatus getStatus() {
        return status;
    }

    public Severity getSeverity() {
        return severity;
    }

    public String getMessage() {
        return message;
    }

    public Instant getTriggeredAt() {
        return triggeredAt;
    }

    public Instant getAcknowledgedAt() {
        return acknowledgedAt;
    }

    public Instant getClosedAt() {
        return closedAt;
    }

    public UUID getLastPredictionId() {
        return lastPredictionId;
    }

    public String getFaultClass() {
        return faultClass;
    }

    public Double getConfidence() {
        return confidence;
    }

    public int getConfirmations() {
        return confirmations;
    }

    public Instant getSlaDueAt() {
        return slaDueAt;
    }
}
