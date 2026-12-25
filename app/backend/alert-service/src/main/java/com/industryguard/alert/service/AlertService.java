package com.industryguard.alert.service;

import com.industryguard.alert.api.dto.AlertResponse;
import com.industryguard.alert.api.dto.CreateRuleRequest;
import com.industryguard.alert.api.dto.EvaluateRequest;
import com.industryguard.alert.api.dto.EvaluationResponse;
import com.industryguard.alert.api.dto.RuleResponse;
import com.industryguard.alert.api.dto.UpdateRuleRequest;
import com.industryguard.alert.domain.Alert;
import com.industryguard.alert.domain.AlertRule;
import com.industryguard.alert.domain.AlertStatus;
import com.industryguard.alert.domain.ProcessedPrediction;
import com.industryguard.alert.domain.RuleState;
import com.industryguard.alert.domain.Severity;
import com.industryguard.alert.repository.AlertRepository;
import com.industryguard.alert.repository.AlertRuleRepository;
import com.industryguard.alert.repository.ProcessedPredictionRepository;
import com.industryguard.alert.repository.RuleStateRepository;
import com.industryguard.common.security.TenantContext;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.NoSuchElementException;
import java.util.UUID;

/**
 * Rule evaluation and alert lifecycle.
 */
@Service
public class AlertService {

    private static final Logger log = LoggerFactory.getLogger(AlertService.class);

    private final AlertRuleRepository rules;
    private final AlertRepository alerts;
    private final RuleStateRepository states;
    private final ProcessedPredictionRepository processedPredictions;
    private final KafkaTemplate<Object, Object> kafka;
    private final String alertsTopic;

    public AlertService(AlertRuleRepository rules, AlertRepository alerts,
                        RuleStateRepository states,
                        ProcessedPredictionRepository processedPredictions,
                        KafkaTemplate<Object, Object> kafka,
                        @Value("${industryguard.kafka.alerts-topic:industryguard.alerts}") String alertsTopic) {
        this.rules = rules;
        this.alerts = alerts;
        this.states = states;
        this.processedPredictions = processedPredictions;
        this.kafka = kafka;
        this.alertsTopic = alertsTopic;
    }

    @Transactional
    public RuleResponse createRule(CreateRuleRequest request) {
        String anomalyLabel = request.anomalyLabel() == null || request.anomalyLabel().isBlank()
                ? "CLASS_1" : request.anomalyLabel();
        AlertRule rule = new AlertRule(UUID.randomUUID(), TenantContext.require(),
                request.name(), request.assetId(), request.severity(),
                request.consecutiveThreshold(), anomalyLabel);
        return RuleResponse.from(rules.save(rule));
    }

    @Transactional(readOnly = true)
    public List<RuleResponse> listRules() {
        return rules.findByTenantIdOrderByCreatedAtDesc(TenantContext.require()).stream()
                .map(RuleResponse::from)
                .toList();
    }

    @Transactional
    public RuleResponse updateRule(UUID ruleId, UpdateRuleRequest request) {
        AlertRule rule = requireRule(ruleId);
        rule.update(request.name(), request.severity(), request.consecutiveThreshold(), request.anomalyLabel());
        return RuleResponse.from(rules.save(rule));
    }

    @Transactional
    public RuleResponse deactivateRule(UUID ruleId) {
        AlertRule rule = requireRule(ruleId);
        rule.deactivate();
        return RuleResponse.from(rules.save(rule));
    }

    @Transactional
    public RuleResponse activateRule(UUID ruleId) {
        AlertRule rule = requireRule(ruleId);
        rule.activate();
        return RuleResponse.from(rules.save(rule));
    }

    private AlertRule requireRule(UUID ruleId) {
        return rules.findByIdAndTenantId(ruleId, TenantContext.require())
                .orElseThrow(() -> new NoSuchElementException("Rule not found"));
    }

    /**
     * Applies every active rule of the asset to one prediction.
     *
     * <p>An alert is created when the consecutive-anomaly counter reaches the rule
     * threshold, unless an OPEN or ACKNOWLEDGED alert already exists for the same rule and
     * asset. That is the deduplication rule.</p>
     *
     * <p>The evaluation is idempotent per prediction id: a redelivered prediction event
     * is ignored and neither advances counters nor creates another alert.</p>
     */
    @Transactional
    public EvaluationResponse evaluateForTenant(UUID tenantId, EvaluateRequest request) {
        if (request.predictionId() == null) {
            throw new IllegalArgumentException("predictionId is required");
        }
        if (processedPredictions.existsById(request.predictionId())) {
            return new EvaluationResponse(false, null, 0);
        }
        List<AlertRule> activeRules =
                rules.findByTenantIdAndAssetIdAndActiveTrue(tenantId, request.assetId());
        UUID createdAlertId = null;
        int highestCount = 0;

        for (AlertRule rule : activeRules) {
            RuleState state = states
                    .findByTenantIdAndRuleIdAndAssetId(tenantId, rule.getId(), request.assetId())
                    .orElseGet(() -> new RuleState(UUID.randomUUID(), tenantId,
                            rule.getId(), request.assetId()));

            boolean anomaly = rule.getAnomalyLabel().equalsIgnoreCase(request.label());
            int count = anomaly ? state.getConsecutiveAnomalies() + 1 : 0;
            state.update(count, request.predictionId());
            states.save(state);
            highestCount = Math.max(highestCount, count);

            boolean alreadyOpen = alerts.existsByTenantIdAndRuleIdAndAssetIdAndStatusIn(
                    tenantId, rule.getId(), request.assetId(),
                    List.of(AlertStatus.OPEN, AlertStatus.ACKNOWLEDGED));
            if (count >= rule.getConsecutiveThreshold() && !alreadyOpen) {
                Instant now = Instant.now();
                Alert alert = alerts.save(new Alert(UUID.randomUUID(), tenantId, rule.getId(),
                        request.assetId(), rule.getSeverity(),
                        "Rule '" + rule.getName() + "' matched " + count
                                + " consecutive '" + rule.getAnomalyLabel() + "' predictions",
                        request.predictionId(), request.label(), request.confidence(), count,
                        now.plus(slaFor(rule.getSeverity()))));
                publishAlertCreated(alert, rule);
                if (createdAlertId == null) {
                    createdAlertId = alert.getId();
                }
            }
        }
        processedPredictions.save(new ProcessedPrediction(request.predictionId(), tenantId,
                Instant.now()));
        return new EvaluationResponse(createdAlertId != null, createdAlertId, highestCount);
    }

    private void publishAlertCreated(Alert alert, AlertRule rule) {
        AlertCreatedEvent event = new AlertCreatedEvent(
                alert.getId(),
                alert.getTenantId(),
                alert.getAssetId(),
                rule.getId(),
                rule.getName(),
                alert.getSeverity().name(),
                alert.getFaultClass(),
                alert.getConfidence() == null ? 0.0 : alert.getConfidence(),
                alert.getConfirmations(),
                alert.getTriggeredAt(),
                alert.getMessage());
        try {
            kafka.send(alertsTopic, alert.getTenantId().toString(), event);
        } catch (RuntimeException failure) {
            log.warn("Failed to publish AlertCreated event for alert {}", alert.getId(), failure);
        }
    }

    private Duration slaFor(Severity severity) {
        return switch (severity) {
            case CRITICAL -> Duration.ofMinutes(15);
            case HIGH -> Duration.ofMinutes(30);
            case MEDIUM -> Duration.ofHours(2);
            case LOW -> Duration.ofHours(8);
        };
    }

    @Transactional(readOnly = true)
    public List<AlertResponse> listAlerts(AlertStatus status) {
        UUID tenantId = TenantContext.require();
        List<Alert> rows = status == null
                ? alerts.findByTenantIdOrderByTriggeredAtDesc(tenantId)
                : alerts.findByTenantIdAndStatusOrderByTriggeredAtDesc(tenantId, status);
        return rows.stream().map(AlertResponse::from).toList();
    }

    @Transactional(readOnly = true)
    public AlertResponse get(UUID alertId) {
        return alerts.findByIdAndTenantId(alertId, TenantContext.require())
                .map(AlertResponse::from)
                .orElseThrow(() -> new NoSuchElementException("Alert not found"));
    }

    @Transactional
    public AlertResponse acknowledge(UUID alertId) {
        Alert alert = alerts.findByIdAndTenantId(alertId, TenantContext.require())
                .orElseThrow(() -> new NoSuchElementException("Alert not found"));
        alert.acknowledge();
        return AlertResponse.from(alert);
    }

    @Transactional
    public AlertResponse close(UUID alertId) {
        Alert alert = alerts.findByIdAndTenantId(alertId, TenantContext.require())
                .orElseThrow(() -> new NoSuchElementException("Alert not found"));
        alert.close();
        return AlertResponse.from(alert);
    }
}
