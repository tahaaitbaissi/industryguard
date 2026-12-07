package com.industryguard.alert.api;

import com.industryguard.alert.api.dto.AlertResponse;
import com.industryguard.alert.api.dto.CreateRuleRequest;
import com.industryguard.alert.api.dto.EvaluateRequest;
import com.industryguard.alert.api.dto.EvaluationResponse;
import com.industryguard.alert.api.dto.RuleResponse;
import com.industryguard.alert.domain.AlertStatus;
import com.industryguard.alert.service.AlertService;
import com.industryguard.common.security.TenantContext;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.UUID;

/**
 * Rule and alert endpoints.
 */
@RestController
@RequestMapping("/api/v1")
public class AlertController {

    private final AlertService alertService;

    public AlertController(AlertService alertService) {
        this.alertService = alertService;
    }

    @PostMapping("/rules")
    public RuleResponse createRule(@Valid @RequestBody CreateRuleRequest request) {
        return alertService.createRule(request);
    }

    @GetMapping("/rules")
    public List<RuleResponse> listRules() {
        return alertService.listRules();
    }

    @PostMapping("/alerts/evaluate")
    public EvaluationResponse evaluate(@Valid @RequestBody EvaluateRequest request) {
        return alertService.evaluateForTenant(TenantContext.require(), request);
    }

    @GetMapping("/alerts")
    public List<AlertResponse> listAlerts(@RequestParam(required = false) AlertStatus status) {
        return alertService.listAlerts(status);
    }

    @GetMapping("/alerts/{id}")
    public AlertResponse getAlert(@PathVariable UUID id) {
        return alertService.get(id);
    }

    @PostMapping("/alerts/{id}/ack")
    public AlertResponse acknowledge(@PathVariable UUID id) {
        return alertService.acknowledge(id);
    }

    @PostMapping("/alerts/{id}/close")
    public AlertResponse close(@PathVariable UUID id) {
        return alertService.close(id);
    }
}
