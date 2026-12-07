package com.industryguard.maintenance.service;

import com.industryguard.common.security.TenantContext;
import com.industryguard.maintenance.api.dto.CreateWorkOrderRequest;
import com.industryguard.maintenance.api.dto.WorkOrderResponse;
import com.industryguard.maintenance.domain.WorkOrder;
import com.industryguard.maintenance.repository.WorkOrderRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.NoSuchElementException;
import java.util.UUID;

/**
 * Work-order creation and lifecycle.
 */
@Service
public class WorkOrderService {

    private final WorkOrderRepository workOrders;
    private final AlertClient alertClient;

    public WorkOrderService(WorkOrderRepository workOrders, AlertClient alertClient) {
        this.workOrders = workOrders;
        this.alertClient = alertClient;
    }

    @Transactional
    public WorkOrderResponse create(CreateWorkOrderRequest request, String authorization) {
        UUID tenantId = TenantContext.require();
        AlertDto alert = alertClient.alert(request.alertId(), authorization);
        WorkOrder workOrder = new WorkOrder(UUID.randomUUID(), tenantId, alert.id(),
                alert.assetId(), request.title(), request.description(), request.assignee(),
                request.priority());
        return WorkOrderResponse.from(workOrders.save(workOrder));
    }

    @Transactional(readOnly = true)
    public List<WorkOrderResponse> list() {
        return workOrders.findByTenantIdOrderByCreatedAtDesc(TenantContext.require()).stream()
                .map(WorkOrderResponse::from)
                .toList();
    }

    @Transactional
    public WorkOrderResponse start(UUID id) {
        WorkOrder workOrder = find(id);
        workOrder.start();
        return WorkOrderResponse.from(workOrder);
    }

    @Transactional
    public WorkOrderResponse complete(UUID id) {
        WorkOrder workOrder = find(id);
        workOrder.complete();
        return WorkOrderResponse.from(workOrder);
    }

    private WorkOrder find(UUID id) {
        return workOrders.findByIdAndTenantId(id, TenantContext.require())
                .orElseThrow(() -> new NoSuchElementException("Work order not found"));
    }
}
