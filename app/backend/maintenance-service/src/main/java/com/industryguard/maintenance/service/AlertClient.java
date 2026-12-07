package com.industryguard.maintenance.service;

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
 * Validates that the alert exists for the caller's tenant before creating a work order.
 */
@Component
public class AlertClient {

    private final RestClient client;

    public AlertClient(@Qualifier("alertRestClient") RestClient client) {
        this.client = client;
    }

    public AlertDto alert(UUID alertId, String authorization) {
        try {
            AlertDto alert = client.get()
                    .uri("/api/v1/alerts/{id}", alertId)
                    .header(HttpHeaders.AUTHORIZATION, authorization)
                    .retrieve()
                    .body(AlertDto.class);
            if (alert == null) {
                throw new NoSuchElementException("Alert not found");
            }
            return alert;
        } catch (HttpClientErrorException.NotFound notFound) {
            throw new NoSuchElementException("Alert not found");
        } catch (RestClientException failure) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "Alert service unavailable", failure);
        }
    }
}
