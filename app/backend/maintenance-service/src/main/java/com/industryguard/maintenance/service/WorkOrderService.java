package com.industryguard.maintenance.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.industryguard.common.security.TenantContext;
import com.industryguard.maintenance.api.dto.CompleteWorkOrderRequest;
import com.industryguard.maintenance.api.dto.CreateWorkOrderRequest;
import com.industryguard.maintenance.api.dto.SparePartDto;
import com.industryguard.maintenance.api.dto.SparePartRequest;
import com.industryguard.maintenance.api.dto.WorkOrderResponse;
import com.industryguard.maintenance.domain.WorkOrder;
import com.industryguard.maintenance.repository.WorkOrderRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.NoSuchElementException;
import java.util.UUID;

/**
 * Work-order creation, lifecycle and technician feedback.
 */
@Service
public class WorkOrderService {

    private final WorkOrderRepository workOrders;
    private final AlertClient alertClient;
    private final ObjectMapper objectMapper;

    public WorkOrderService(WorkOrderRepository workOrders, AlertClient alertClient,
                            ObjectMapper objectMapper) {
        this.workOrders = workOrders;
        this.alertClient = alertClient;
        this.objectMapper = objectMapper;
    }

    @Transactional
    public WorkOrderResponse create(CreateWorkOrderRequest request, String authorization) {
        UUID tenantId = TenantContext.require();
        AlertDto alert = alertClient.alert(request.alertId(), authorization);
        WorkOrder workOrder = new WorkOrder(UUID.randomUUID(), tenantId, alert.id(),
                alert.assetId(), request.title(), request.description(), request.assignee(),
                request.priority());
        return toResponse(workOrders.save(workOrder));
    }

    @Transactional(readOnly = true)
    public List<WorkOrderResponse> list() {
        return workOrders.findByTenantIdOrderByCreatedAtDesc(TenantContext.require()).stream()
                .map(this::toResponse)
                .toList();
    }

    @Transactional
    public WorkOrderResponse start(UUID id) {
        WorkOrder workOrder = find(id);
        workOrder.start();
        return toResponse(workOrder);
    }

    @Transactional
    public WorkOrderResponse complete(UUID id, CompleteWorkOrderRequest request) {
        WorkOrder workOrder = find(id);
        workOrder.complete(request.verdict(), request.rootCause(), request.confirmedLabel(),
                request.notes(), serialize(request.spareParts()));
        return toResponse(workOrder);
    }

    private WorkOrder find(UUID id) {
        return workOrders.findByIdAndTenantId(id, TenantContext.require())
                .orElseThrow(() -> new NoSuchElementException("Work order not found"));
    }

    private WorkOrderResponse toResponse(WorkOrder workOrder) {
        return WorkOrderResponse.from(workOrder, deserialize(workOrder.getSpareParts()));
    }

    private String serialize(List<SparePartRequest> spareParts) {
        if (spareParts == null || spareParts.isEmpty()) {
            return null;
        }
        try {
            return objectMapper.writeValueAsString(spareParts);
        } catch (JsonProcessingException impossible) {
            throw new IllegalStateException("Cannot serialize spare parts", impossible);
        }
    }

    private List<SparePartDto> deserialize(String json) {
        if (json == null || json.isBlank()) {
            return List.of();
        }
        try {
            return objectMapper.readValue(json, new TypeReference<>() {
            });
        } catch (JsonProcessingException malformed) {
            return List.of();
        }
    }
}
