package com.industryguard.maintenance.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.time.Instant;
import java.util.UUID;

/**
 * A maintenance work order created from an alert. Transitions are OPEN -> IN_PROGRESS ->
 * DONE; DONE is final.
 */
@Entity
@Table(name = "work_orders")
public class WorkOrder {

    @Id
    private UUID id;

    @Column(name = "tenant_id", nullable = false)
    private UUID tenantId;

    @Column(name = "alert_id", nullable = false)
    private UUID alertId;

    @Column(name = "asset_id", nullable = false)
    private UUID assetId;

    @Column(nullable = false, length = 160)
    private String title;

    @Column(length = 1000)
    private String description;

    @Column(length = 160)
    private String assignee;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 32)
    private WorkOrderStatus status = WorkOrderStatus.OPEN;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 16)
    private Priority priority;

    @Column(name = "created_at", nullable = false)
    private Instant createdAt = Instant.now();

    @Column(name = "started_at")
    private Instant startedAt;

    @Column(name = "completed_at")
    private Instant completedAt;

    @Enumerated(EnumType.STRING)
    @Column(length = 24)
    private Verdict verdict;

    @Column(name = "root_cause", length = 160)
    private String rootCause;

    @Column(name = "confirmed_label", length = 64)
    private String confirmedLabel;

    @Column(name = "feedback_notes", length = 1000)
    private String feedbackNotes;

    @Column(name = "spare_parts", columnDefinition = "text")
    private String spareParts;

    protected WorkOrder() {
    }

    public WorkOrder(UUID id, UUID tenantId, UUID alertId, UUID assetId, String title,
                     String description, String assignee, Priority priority) {
        this.id = id;
        this.tenantId = tenantId;
        this.alertId = alertId;
        this.assetId = assetId;
        this.title = title;
        this.description = description;
        this.assignee = assignee;
        this.priority = priority;
    }

    public void start() {
        if (status != WorkOrderStatus.OPEN) {
            throw new IllegalStateException("Only an OPEN work order can be started");
        }
        status = WorkOrderStatus.IN_PROGRESS;
        startedAt = Instant.now();
    }

    public void complete(Verdict verdict, String rootCause, String confirmedLabel,
                         String feedbackNotes, String spareParts) {
        if (status != WorkOrderStatus.IN_PROGRESS) {
            throw new IllegalStateException("Only an IN_PROGRESS work order can be completed");
        }
        this.verdict = verdict;
        this.rootCause = rootCause;
        this.confirmedLabel = confirmedLabel;
        this.feedbackNotes = feedbackNotes;
        this.spareParts = spareParts;
        this.status = WorkOrderStatus.DONE;
        this.completedAt = Instant.now();
    }

    public UUID getId() {
        return id;
    }

    public UUID getTenantId() {
        return tenantId;
    }

    public UUID getAlertId() {
        return alertId;
    }

    public UUID getAssetId() {
        return assetId;
    }

    public String getTitle() {
        return title;
    }

    public String getDescription() {
        return description;
    }

    public String getAssignee() {
        return assignee;
    }

    public WorkOrderStatus getStatus() {
        return status;
    }

    public Priority getPriority() {
        return priority;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }

    public Instant getStartedAt() {
        return startedAt;
    }

    public Instant getCompletedAt() {
        return completedAt;
    }

    public Verdict getVerdict() {
        return verdict;
    }

    public String getRootCause() {
        return rootCause;
    }

    public String getConfirmedLabel() {
        return confirmedLabel;
    }

    public String getFeedbackNotes() {
        return feedbackNotes;
    }

    public String getSpareParts() {
        return spareParts;
    }
}
