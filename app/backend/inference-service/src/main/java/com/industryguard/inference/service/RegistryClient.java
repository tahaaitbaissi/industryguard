package com.industryguard.inference.service;

import com.industryguard.inference.config.RegistryProperties;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

/**
 * Resolves the model identity that serves predictions from the model registry.
 *
 * <p>The registry is the single source of truth for which version is in
 * {@code PRODUCTION}. The caller's bearer token is forwarded so the lookup stays
 * tenant-scoped. A missing production version or an unreachable registry is reported as
 * 503: there is no silent fallback to a hard-coded model version.</p>
 */
@Component
public class RegistryClient {

    private static final Logger log = LoggerFactory.getLogger(RegistryClient.class);

    private final RestClient client;
    private final RegistryProperties properties;

    public RegistryClient(@Qualifier("registryRestClient") RestClient registryRestClient,
                          RegistryProperties properties) {
        this.client = registryRestClient;
        this.properties = properties;
    }

    /**
     * @throws ResponseStatusException 503 when no PRODUCTION version exists or the
     *                                 registry cannot be reached
     */
    public ProductionModel production(String authorization) {
        String name = properties.modelName();
        try {
            RegistryModel response = client.get()
                    .uri(uriBuilder -> uriBuilder.path("/api/v1/models/production")
                            .queryParam("name", name)
                            .build())
                    .header(HttpHeaders.AUTHORIZATION, authorization)
                    .retrieve()
                    .body(RegistryModel.class);
            if (response == null || response.name() == null || response.version() == null
                    || response.version().isBlank()) {
                throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                        "Model registry returned no PRODUCTION version for " + name);
            }
            return new ProductionModel(response.name(), response.version(),
                    response.artifactChecksum());
        } catch (HttpClientErrorException.NotFound missing) {
            log.warn("No PRODUCTION model named {} in registry {}", name, properties.baseUrl());
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "No PRODUCTION model registered for " + name, missing);
        } catch (RestClientException failure) {
            log.warn("Model registry call to {} failed", properties.baseUrl(), failure);
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "Model registry unavailable: " + properties.baseUrl(), failure);
        }
    }

    record RegistryModel(String id, String name, String version, String stage,
                         String artifactChecksum) {
    }

    /**
     * Model identity resolved from the registry; sent to the ML service and stored with
     * the prediction.
     */
    public record ProductionModel(String name, String version, String artifactChecksum) {
    }
}
