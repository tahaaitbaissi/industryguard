package com.industryguard.drift;

import com.industryguard.common.security.JwtService;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.web.servlet.MockMvc;

import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import java.util.UUID;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.equalTo;
import static com.github.tomakehurst.wiremock.client.WireMock.getRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.serverError;
import static com.github.tomakehurst.wiremock.client.WireMock.urlEqualTo;
import static org.hamcrest.Matchers.nullValue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class DriftIntegrationTest extends AbstractIntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private JwtService jwtService;

    private record StubMeasurement(UUID id, UUID assetId, Instant capturedAt, List<Double> window) {
    }

    private String tokenFor(UUID tenantId) {
        return "Bearer " + jwtService.issue(UUID.randomUUID(), tenantId,
                "engineer@industryguard.ma", "ENGINEER", "Engineer");
    }

    @BeforeEach
    void resetStubs() {
        INGESTION.resetAll();
    }

    @AfterAll
    static void stopWireMock() {
        INGESTION.stop();
    }

    private void stubMeasurements(List<StubMeasurement> measurements) {
        StringBuilder body = new StringBuilder("[");
        for (int i = 0; i < measurements.size(); i++) {
            StubMeasurement measurement = measurements.get(i);
            if (i > 0) {
                body.append(',');
            }
            body.append("""
                    {"id":"%s","assetId":"%s","capturedAt":"%s","status":"PREDICTED"}
                    """.formatted(measurement.id(), measurement.assetId(),
                    measurement.capturedAt()));
            INGESTION.stubFor(com.github.tomakehurst.wiremock.client.WireMock
                    .get(urlEqualTo("/api/v1/measurements/" + measurement.id() + "/window"))
                    .willReturn(aResponse().withHeader("Content-Type", "application/json")
                            .withBody(windowJson(measurement.window()))));
        }
        body.append(']');
        INGESTION.stubFor(com.github.tomakehurst.wiremock.client.WireMock
                .get(urlEqualTo("/api/v1/measurements"))
                .willReturn(aResponse().withHeader("Content-Type", "application/json")
                        .withBody(body.toString())));
    }

    private String windowJson(List<Double> window) {
        StringBuilder json = new StringBuilder("{\"window\":[");
        for (int i = 0; i < window.size(); i++) {
            if (i > 0) {
                json.append(',');
            }
            json.append(window.get(i));
        }
        return json.append("]}").toString();
    }

    private List<Double> sineWindow(int length, double amplitude, double cycles, double phase) {
        List<Double> values = new ArrayList<>();
        for (int i = 0; i < length; i++) {
            values.add(amplitude * Math.sin(2 * Math.PI * cycles * i / length + phase));
        }
        return values;
    }

    private List<Double> noisySineWindow(long seed) {
        Random random = new Random(seed);
        List<Double> base = sineWindow(64, 1.0, 2.0, 0.0);
        List<Double> values = new ArrayList<>();
        for (double value : base) {
            values.add(value + random.nextGaussian() * 0.03);
        }
        return values;
    }

    private List<Double> alternatingWindow(double amplitude) {
        List<Double> values = new ArrayList<>();
        for (int i = 0; i < 64; i++) {
            double sign = (i % 2 == 0) ? 1 : -1;
            values.add(sign * amplitude);
        }
        return values;
    }

    private List<StubMeasurement> measurements(UUID assetId, int count,
                                                java.util.function.IntFunction<List<Double>> generator) {
        List<StubMeasurement> list = new ArrayList<>();
        Instant start = Instant.parse("2026-12-01T10:00:00Z");
        for (int i = 0; i < count; i++) {
            list.add(new StubMeasurement(UUID.randomUUID(), assetId, start.plusSeconds(60L * i),
                    generator.apply(i)));
        }
        return list;
    }

    @Test
    void reportsHealthyWhenTheRecentWindowsMatchTheReference() throws Exception {
        UUID assetId = UUID.randomUUID();
        stubMeasurements(measurements(assetId, 8, i -> noisySineWindow(100 + i)));

        mockMvc.perform(get("/api/v1/drift").param("assetId", assetId.toString())
                        .header("Authorization", tokenFor(UUID.randomUUID())))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("HEALTHY"))
                .andExpect(jsonPath("$.score").isNumber())
                .andExpect(jsonPath("$.referenceWindows").value(4))
                .andExpect(jsonPath("$.currentWindows").value(4))
                .andExpect(jsonPath("$.featureScores.amplitude").isNumber())
                .andExpect(jsonPath("$.featureScores.spectrum").isNumber())
                .andExpect(jsonPath("$.generatedAt").isNotEmpty());
    }

    @Test
    void detectsDriftWhenTheSignalChanges() throws Exception {
        UUID assetId = UUID.randomUUID();
        List<StubMeasurement> list = new ArrayList<>();
        Instant start = Instant.parse("2026-12-01T10:00:00Z");
        for (int i = 0; i < 4; i++) {
            list.add(new StubMeasurement(UUID.randomUUID(), assetId, start.plusSeconds(60L * i),
                    noisySineWindow(200 + i)));
        }
        for (int i = 0; i < 4; i++) {
            list.add(new StubMeasurement(UUID.randomUUID(), assetId,
                    start.plusSeconds(60L * (4 + i)), alternatingWindow(4.0)));
        }
        stubMeasurements(list);

        mockMvc.perform(get("/api/v1/drift").param("assetId", assetId.toString())
                        .header("Authorization", tokenFor(UUID.randomUUID())))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("DRIFT_DETECTED"))
                .andExpect(jsonPath("$.score").value(org.hamcrest.Matchers.greaterThanOrEqualTo(0.2)))
                .andExpect(jsonPath("$.threshold").value(0.2));
    }

    @Test
    void reportsInsufficientDataWithoutInventingAScore() throws Exception {
        UUID assetId = UUID.randomUUID();
        stubMeasurements(measurements(assetId, 2, i -> noisySineWindow(300 + i)));

        mockMvc.perform(get("/api/v1/drift").param("assetId", assetId.toString())
                        .header("Authorization", tokenFor(UUID.randomUUID())))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("INSUFFICIENT_DATA"))
                .andExpect(jsonPath("$.score").value(nullValue()))
                .andExpect(jsonPath("$.featureScores").isEmpty());
    }

    @Test
    void persistsReportsAndKeepsThemTenantScoped() throws Exception {
        UUID assetId = UUID.randomUUID();
        UUID tenant = UUID.randomUUID();
        String token = tokenFor(tenant);
        stubMeasurements(measurements(assetId, 8, i -> noisySineWindow(400 + i)));

        mockMvc.perform(get("/api/v1/drift").param("assetId", assetId.toString())
                        .header("Authorization", token))
                .andExpect(status().isOk());
        INGESTION.verify(getRequestedFor(urlEqualTo("/api/v1/measurements"))
                .withHeader("Authorization", equalTo(token)));

        mockMvc.perform(get("/api/v1/drift/reports").param("assetId", assetId.toString())
                        .header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(1))
                .andExpect(jsonPath("$[0].status").exists());
        mockMvc.perform(get("/api/v1/drift/reports").header("Authorization",
                        tokenFor(UUID.randomUUID())))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(0));
    }

    @Test
    void returns503WhenIngestionIsUnavailable() throws Exception {
        UUID assetId = UUID.randomUUID();
        INGESTION.stubFor(com.github.tomakehurst.wiremock.client.WireMock
                .get(urlEqualTo("/api/v1/measurements")).willReturn(serverError()));

        mockMvc.perform(get("/api/v1/drift").param("assetId", assetId.toString())
                        .header("Authorization", tokenFor(UUID.randomUUID())))
                .andExpect(status().isServiceUnavailable());
    }

    @Test
    void refusesAnonymousAccess() throws Exception {
        mockMvc.perform(get("/api/v1/drift").param("assetId", UUID.randomUUID().toString()))
                .andExpect(status().isUnauthorized());
    }
}
