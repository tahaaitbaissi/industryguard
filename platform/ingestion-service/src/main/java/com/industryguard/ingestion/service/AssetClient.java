package com.industryguard.ingestion.service;

import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

import java.util.NoSuchElementException;
import java.util.UUID;

/**
 * Validates a sensor against the asset service, forwarding the caller's token so the
 * asset service applies the same tenant check.
 */
@Component
public class AssetClient {

    private final RestClient client;

    public AssetClient(@Qualifier("assetRestClient") RestClient client) {
        this.client = client;
    }

    /**
     * @throws NoSuchElementException  when the sensor does not exist for this tenant
     * @throws ResponseStatusException 503 when the asset service is unavailable
     */
    public SensorDto sensor(UUID sensorId, String authorization) {
        try {
            SensorDto sensor = client.get()
                    .uri("/api/v1/sensors/{id}", sensorId)
                    .header(HttpHeaders.AUTHORIZATION, authorization)
                    .retrieve()
                    .body(SensorDto.class);
            if (sensor == null) {
                throw new NoSuchElementException("Sensor not found");
            }
            return sensor;
        } catch (HttpClientErrorException.NotFound notFound) {
            throw new NoSuchElementException("Sensor not found");
        } catch (RestClientException failure) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "Asset service unavailable", failure);
        }
    }
}
