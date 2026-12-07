package com.industryguard.ingestion;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.industryguard.common.security.JwtService;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.util.UUID;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.get;
import static com.github.tomakehurst.wiremock.client.WireMock.notFound;
import static com.github.tomakehurst.wiremock.client.WireMock.post;
import static com.github.tomakehurst.wiremock.client.WireMock.postRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.serverError;
import static com.github.tomakehurst.wiremock.client.WireMock.urlEqualTo;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class IngestionIntegrationTest extends AbstractIntegrationTest {

    private static final UUID SENSOR_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");
    private static final UUID ASSET_ID = UUID.fromString("22222222-2222-2222-2222-222222222222");

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private JwtService jwtService;

    private String tokenFor(UUID tenantId) {
        return "Bearer " + jwtService.issue(UUID.randomUUID(), tenantId,
                "engineer@industryguard.ma", "ENGINEER", "Engineer");
    }

    @BeforeEach
    void resetStubs() {
        SERVICES.resetAll();
        SERVICES.stubFor(get(urlEqualTo("/api/v1/sensors/" + SENSOR_ID))
                .willReturn(aResponse()
                        .withHeader("Content-Type", "application/json")
                        .withBody("""
                                {"id":"%s","assetId":"%s","code":"VIB-01",
                                 "kind":"vibration","unit":"g","samplingRateHz":12000,"active":true}
                                """.formatted(SENSOR_ID, ASSET_ID))));
    }

    @AfterAll
    static void stopWireMock() {
        SERVICES.stop();
    }

    private String body(String capturedAt) {
        return """
                {"sensorId":"%s","capturedAt":"%s","window":[0.1,0.2,0.3],"samplingRateHz":12000}
                """.formatted(SENSOR_ID, capturedAt);
    }

    private JsonNode postMeasurement(String token, String capturedAt) throws Exception {
        String response = mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .post("/api/v1/measurements")
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body(capturedAt)))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        return objectMapper.readTree(response);
    }

    @Test
    void storesAPredictionAndIsIdempotent() throws Exception {
        SERVICES.stubFor(post(urlEqualTo("/api/v1/predictions"))
                .willReturn(aResponse()
                        .withHeader("Content-Type", "application/json")
                        .withBody("""
                                {"id":"33333333-3333-3333-3333-333333333333",
                                 "label":"CLASS_1","confidence":0.9,"scores":[0.1,0.9]}
                                """)));
        String token = tokenFor(UUID.randomUUID());

        JsonNode first = postMeasurement(token, "2026-12-07T10:00:00Z");
        JsonNode second = postMeasurement(token, "2026-12-07T10:00:00Z");

        org.assertj.core.api.Assertions.assertThat(first.get("status").asText()).isEqualTo("PREDICTED");
        org.assertj.core.api.Assertions.assertThat(first.get("duplicate").asBoolean()).isFalse();
        org.assertj.core.api.Assertions.assertThat(second.get("duplicate").asBoolean()).isTrue();
        org.assertj.core.api.Assertions.assertThat(second.get("id").asText())
                .isEqualTo(first.get("id").asText());
        SERVICES.verify(1, postRequestedFor(urlEqualTo("/api/v1/predictions")));
    }

    @Test
    void keepsTheMeasurementPendingWhenInferenceIsDown() throws Exception {
        SERVICES.stubFor(post(urlEqualTo("/api/v1/predictions")).willReturn(serverError()));
        JsonNode response = postMeasurement(tokenFor(UUID.randomUUID()), "2026-12-07T11:00:00Z");

        org.assertj.core.api.Assertions.assertThat(response.get("status").asText())
                .isEqualTo("PENDING_INFERENCE");
    }

    @Test
    void rejectsAnUnknownSensor() throws Exception {
        SERVICES.stubFor(get(urlEqualTo("/api/v1/sensors/" + SENSOR_ID)).willReturn(notFound()));
        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .post("/api/v1/measurements")
                        .header("Authorization", tokenFor(UUID.randomUUID()))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body("2026-12-07T12:00:00Z")))
                .andExpect(status().isNotFound());
    }

    @Test
    void listsOnlyTheCallersMeasurements() throws Exception {
        SERVICES.stubFor(post(urlEqualTo("/api/v1/predictions"))
                .willReturn(aResponse()
                        .withHeader("Content-Type", "application/json")
                        .withBody("""
                                {"id":"33333333-3333-3333-3333-333333333333",
                                 "label":"CLASS_1","confidence":0.9,"scores":[0.1,0.9]}
                                """)));
        postMeasurement(tokenFor(UUID.randomUUID()), "2026-12-07T13:00:00Z");

        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .get("/api/v1/measurements")
                        .header("Authorization", tokenFor(UUID.randomUUID())))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(0));
    }

    @Test
    void refusesAnonymousAccess() throws Exception {
        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .get("/api/v1/measurements"))
                .andExpect(status().isUnauthorized());
    }
}
