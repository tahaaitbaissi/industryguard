package com.industryguard.maintenance.api.dto;

import com.industryguard.maintenance.domain.WorkOrder;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

/**
 * Work-order view, including the technician feedback when completed.
 */
public record WorkOrderResponse(UUID id, UUID alertId, UUID assetId, String title,
                                String description, String assignee, String status,
                                String priority, String verdict, String rootCause,
                                String confirmedLabel, String notes, List<SparePartDto> spareParts,
                                Instant createdAt, Instant startedAt, Instant completedAt) {

    public static WorkOrderResponse from(WorkOrder workOrder, List<SparePartDto> spareParts) {
        return new WorkOrderResponse(workOrder.getId(), workOrder.getAlertId(),
                workOrder.getAssetId(), workOrder.getTitle(), workOrder.getDescription(),
                workOrder.getAssignee(), workOrder.getStatus().name(),
                workOrder.getPriority().name(),
                workOrder.getVerdict() == null ? null : workOrder.getVerdict().name(),
                workOrder.getRootCause(), workOrder.getConfirmedLabel(),
                workOrder.getFeedbackNotes(), spareParts, workOrder.getCreatedAt(),
                workOrder.getStartedAt(), workOrder.getCompletedAt());
    }
}
