package com.industryguard.ingestion.service;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

/**
 * Sends a window to the inference service. A failure is not fatal: the measurement is
 * stored as {@code PENDING_INFERENCE} and can be replayed later.
 */
@Component
public class InferenceClient {

    private static final Logger log = LoggerFactory.getLogger(InferenceClient.class);

    private final RestClient client;

    public InferenceClient(@Qualifier("inferenceRestClient") RestClient client) {
        this.client = client;
    }

    public Optional<PredictionDto> predict(UUID assetId, List<Double> window, String authorization) {
        try {
            PredictionDto prediction = client.post()
                    .uri("/api/v1/predictions")
                    .header(HttpHeaders.AUTHORIZATION, authorization)
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(new PredictBody(assetId, window))
                    .retrieve()
                    .body(PredictionDto.class);
            return Optional.ofNullable(prediction);
        } catch (RestClientException failure) {
            log.warn("Inference unavailable, measurement kept as pending", failure);
            return Optional.empty();
        }
    }

    record PredictBody(UUID assetId, List<Double> window) {
    }
}
