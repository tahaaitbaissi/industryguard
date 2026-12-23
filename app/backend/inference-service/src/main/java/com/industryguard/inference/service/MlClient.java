package com.industryguard.inference.service;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.industryguard.inference.config.MlProperties;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;

/**
 * Calls the Python model served by {@code ig4/service.py}.
 *
 * <p>Contract: {@code POST /predict {"window":[...], "model":{"name","version","checksum"}}}
 * returns {@code {"class":<int>,"scores":[...]}}. The model identity comes from the
 * model registry and is forwarded as metadata so the model service knows which version
 * the platform expects. A missing model or an unreachable service is reported as 503
 * to the caller.</p>
 */
@Component
public class MlClient {

    private static final Logger log = LoggerFactory.getLogger(MlClient.class);

    private final RestClient client;
    private final MlProperties properties;

    public MlClient(@Qualifier("mlRestClient") RestClient mlRestClient, MlProperties properties) {
        this.client = mlRestClient;
        this.properties = properties;
    }

    /**
     * @throws ResponseStatusException 503 when the model service is unavailable
     */
    public MlResult predict(List<Double> window, RegistryClient.ProductionModel model) {
        try {
            MlResponse response = client.post()
                    .uri("/predict")
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(new MlRequest(window,
                            new ModelRef(model.name(), model.version(), model.artifactChecksum())))
                    .retrieve()
                    .body(MlResponse.class);
            if (response == null || response.scores() == null || response.scores().isEmpty()) {
                throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                        "ML service returned an empty prediction");
            }
            return new MlResult(response.cls(), response.scores());
        } catch (RestClientException failure) {
            log.warn("ML call to {} failed", properties.baseUrl(), failure);
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "ML service unavailable: " + properties.baseUrl(), failure);
        }
    }

    record MlRequest(List<Double> window, ModelRef model) {
    }

    record ModelRef(String name, String version, String checksum) {
    }

    record MlResponse(@JsonProperty("class") int cls, List<Double> scores) {
    }

    /**
     * Model output.
     */
    public record MlResult(int cls, List<Double> scores) {
    }
}
