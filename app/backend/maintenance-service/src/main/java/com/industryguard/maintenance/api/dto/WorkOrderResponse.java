package com.industryguard.maintenance.api.dto;

import com.industryguard.maintenance.domain.WorkOrder;

import java.time.Instant;
import java.util.UUID;

/**
 * Work-order view.
 */
public record WorkOrderResponse(UUID id, UUID alertId, UUID assetId, String title,
                                String description, String assignee, String status,
                                String priority, Instant createdAt, Instant startedAt,
                                Instant completedAt) {

    public static WorkOrderResponse from(WorkOrder workOrder) {
        return new WorkOrderResponse(workOrder.getId(), workOrder.getAlertId(),
                workOrder.getAssetId(), workOrder.getTitle(), workOrder.getDescription(),
                workOrder.getAssignee(), workOrder.getStatus().name(),
                workOrder.getPriority().name(), workOrder.getCreatedAt(),
                workOrder.getStartedAt(), workOrder.getCompletedAt());
    }
}
