package com.industryguard.drift.service;

import com.fasterxml.jackson.databind.JsonNode;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/**
 * Reads tenant measurements and their raw windows from ingestion-service, forwarding the
 * caller's token so tenant isolation is enforced downstream.
 */
@Component
public class IngestionClient {

    private final RestClient client;

    public IngestionClient(@Qualifier("ingestionRestClient") RestClient ingestionRestClient) {
        this.client = ingestionRestClient;
    }

    public JsonNode measurements(String authorization) {
        return get("/api/v1/measurements", authorization);
    }

    public List<Double> window(UUID measurementId, String authorization) {
        JsonNode body = get("/api/v1/measurements/" + measurementId + "/window", authorization);
        JsonNode array = body.path("window");
        if (!array.isArray()) {
            return List.of();
        }
        List<Double> values = new ArrayList<>();
        for (JsonNode value : array) {
            if (value.isNumber()) {
                values.add(value.asDouble());
            }
        }
        return values;
    }

    private JsonNode get(String uri, String authorization) {
        try {
            JsonNode body = client.get()
                    .uri(uri)
                    .header(HttpHeaders.AUTHORIZATION, authorization)
                    .retrieve()
                    .body(JsonNode.class);
            return body == null
                    ? com.fasterxml.jackson.databind.node.JsonNodeFactory.instance.arrayNode()
                    : body;
        } catch (RestClientException failure) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "Ingestion service unavailable", failure);
        }
    }
}
