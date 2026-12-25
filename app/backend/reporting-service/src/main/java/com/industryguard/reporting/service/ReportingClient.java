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
 * Reads the tenant data exposed by the downstream services, forwarding the caller's token.
 */
@Component
public class ReportingClient {

    private final RestClient alerts;
    private final RestClient measurements;
    private final RestClient assets;
    private final RestClient workOrders;

    public ReportingClient(@Qualifier("alertRestClient") RestClient alerts,
                           @Qualifier("ingestionRestClient") RestClient measurements,
                           @Qualifier("assetRestClient") RestClient assets,
                           @Qualifier("maintenanceRestClient") RestClient workOrders) {
        this.alerts = alerts;
        this.measurements = measurements;
        this.assets = assets;
        this.workOrders = workOrders;
    }

    public JsonNode alerts(String authorization) {
        return get(alerts, "/api/v1/alerts", authorization);
    }

    public JsonNode measurementRows(String authorization) {
        return get(measurements, "/api/v1/measurements", authorization);
    }

    public int measurements(String authorization) {
        return measurementRows(authorization).size();
    }

    public JsonNode assetRows(String authorization) {
        return get(assets, "/api/v1/assets", authorization);
    }

    public int assets(String authorization) {
        return assetRows(authorization).size();
    }

    public JsonNode workOrders(String authorization) {
        return get(workOrders, "/api/v1/work-orders", authorization);
    }

    private JsonNode get(RestClient client, String uri, String authorization) {
        try {
            JsonNode body = client.get()
                    .uri(uri)
                    .header(HttpHeaders.AUTHORIZATION, authorization)
                    .retrieve()
                    .body(JsonNode.class);
            return body == null ? com.fasterxml.jackson.databind.node.JsonNodeFactory.instance.arrayNode() : body;
        } catch (RestClientException failure) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "Reporting dependency unavailable", failure);
        }
    }
}
