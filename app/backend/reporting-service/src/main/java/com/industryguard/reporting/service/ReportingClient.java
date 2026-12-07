package com.industryguard.reporting.service;

import com.fasterxml.jackson.databind.JsonNode;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

/**
 * Counts rows exposed by the downstream services, forwarding the caller's token.
 */
@Component
public class ReportingClient {

    private final RestClient alerts;
    private final RestClient measurements;
    private final RestClient assets;

    public ReportingClient(@Qualifier("alertRestClient") RestClient alerts,
                           @Qualifier("ingestionRestClient") RestClient measurements,
                           @Qualifier("assetRestClient") RestClient assets) {
        this.alerts = alerts;
        this.measurements = measurements;
        this.assets = assets;
    }

    public int openAlerts(String authorization) {
        return count(alerts, "/api/v1/alerts?status=OPEN", authorization);
    }

    public int measurements(String authorization) {
        return count(measurements, "/api/v1/measurements", authorization);
    }

    public int assets(String authorization) {
        return count(assets, "/api/v1/assets", authorization);
    }

    private int count(RestClient client, String uri, String authorization) {
        try {
            JsonNode body = client.get()
                    .uri(uri)
                    .header(HttpHeaders.AUTHORIZATION, authorization)
                    .retrieve()
                    .body(JsonNode.class);
            return body == null ? 0 : body.size();
        } catch (RestClientException failure) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "Reporting dependency unavailable", failure);
        }
    }
}
