package com.industryguard.alert.service;

import com.industryguard.alert.api.dto.EvaluateRequest;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;

/**
 * Consumes stored predictions and feeds the rule engine.
 */
@Component
public class PredictionListener {

    private final AlertService alertService;

    public PredictionListener(AlertService alertService) {
        this.alertService = alertService;
    }

    @KafkaListener(
            topics = "${industryguard.kafka.predictions-topic:industryguard.predictions}",
            groupId = "alert-service")
    public void onPrediction(PredictionEvent event) {
        alertService.evaluateForTenant(event.tenantId(),
                new EvaluateRequest(event.assetId(), event.predictionId(), event.label(),
                        event.confidence()));
    }
}
