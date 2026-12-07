package com.industryguard.inference.service;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import java.util.UUID;

/**
 * Sends each stored prediction to the alert engine. Alerting is best-effort: a failure
 * must never lose a prediction.
 */
@Component
public class AlertClient {

    private static final Logger log = LoggerFactory.getLogger(AlertClient.class);

    private final RestClient client;

    public AlertClient(@Qualifier("alertRestClient") RestClient client) {
        this.client = client;
    }

    public void evaluate(UUID assetId, UUID predictionId, String label, double confidence,
                         String authorization) {
        try {
            client.post()
                    .uri("/api/v1/alerts/evaluate")
                    .header(HttpHeaders.AUTHORIZATION, authorization)
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(new EvaluateBody(assetId, predictionId, label, confidence))
                    .retrieve()
                    .toBodilessEntity();
        } catch (RestClientException failure) {
            log.warn("Alert evaluation failed for prediction {}", predictionId, failure);
        }
    }

    record EvaluateBody(UUID assetId, UUID predictionId, String label, double confidence) {
    }
}
