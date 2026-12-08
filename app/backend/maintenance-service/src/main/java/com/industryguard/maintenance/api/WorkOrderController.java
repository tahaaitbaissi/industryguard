package com.industryguard.maintenance.api;

import com.industryguard.maintenance.api.dto.CreateWorkOrderRequest;
import com.industryguard.maintenance.api.dto.CompleteWorkOrderRequest;
import com.industryguard.maintenance.api.dto.WorkOrderResponse;
import com.industryguard.maintenance.service.WorkOrderService;
import jakarta.validation.Valid;
import org.springframework.http.HttpHeaders;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.UUID;

/**
 * Work-order endpoints.
 */
@RestController
@RequestMapping("/api/v1/work-orders")
public class WorkOrderController {

    private final WorkOrderService workOrderService;

    public WorkOrderController(WorkOrderService workOrderService) {
        this.workOrderService = workOrderService;
    }

    @PostMapping
    public WorkOrderResponse create(@Valid @RequestBody CreateWorkOrderRequest request,
                                    @RequestHeader(HttpHeaders.AUTHORIZATION) String authorization) {
        return workOrderService.create(request, authorization);
    }

    @GetMapping
    public List<WorkOrderResponse> list() {
        return workOrderService.list();
    }

    @PostMapping("/{id}/start")
    public WorkOrderResponse start(@PathVariable UUID id) {
        return workOrderService.start(id);
    }

    @PostMapping("/{id}/complete")
    public WorkOrderResponse complete(@PathVariable UUID id,
                                      @Valid @RequestBody CompleteWorkOrderRequest request) {
        return workOrderService.complete(id, request);
    }
}
