package com.industryguard.inference;

import com.github.tomakehurst.wiremock.client.WireMock;
import com.industryguard.common.security.JwtService;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.util.UUID;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.equalTo;
import static com.github.tomakehurst.wiremock.client.WireMock.getRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.matchingJsonPath;
import static com.github.tomakehurst.wiremock.client.WireMock.postRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.serverError;
import static com.github.tomakehurst.wiremock.client.WireMock.urlEqualTo;
import static com.github.tomakehurst.wiremock.client.WireMock.urlPathEqualTo;
import static org.mockito.ArgumentMatchers.any;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class PredictionIntegrationTest extends AbstractIntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private JwtService jwtService;

    private String token() {
        return "Bearer " + jwtService.issue(UUID.randomUUID(), UUID.randomUUID(),
                "engineer@industryguard.ma", "ENGINEER", "Engineer");
    }

    private void stubProductionModel(String version) {
        REGISTRY.stubFor(WireMock.get(urlPathEqualTo("/api/v1/models/production"))
                .withQueryParam("name", equalTo("industryguard-cnn"))
                .willReturn(aResponse()
                        .withHeader("Content-Type", "application/json")
                        .withBody("""
                                {"id":"00000000-0000-0000-0000-000000000010",
                                 "name":"industryguard-cnn","version":"%s",
                                 "stage":"PRODUCTION",
                                 "artifactChecksum":"%s",
                                 "metrics":{"macroF1":0.94}}
                                """.formatted(version, "a".repeat(64)))));
    }

    @BeforeEach
    void resetStubs() {
        ML.resetAll();
        REGISTRY.resetAll();
    }

    @AfterAll
    static void stopWireMock() {
        ML.stop();
        REGISTRY.stop();
    }

    @Test
    void storesAPredictionWithTheProductionModelIdentity() throws Exception {
        stubProductionModel("1.2.0");
        ML.stubFor(WireMock.post(urlEqualTo("/predict")).willReturn(aResponse()
                .withHeader("Content-Type", "application/json")
                .withBody("{\"class\":1,\"scores\":[0.2,0.8]}")));
        String token = token();

        mockMvc.perform(post("/api/v1/predictions")
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"assetId":"00000000-0000-0000-0000-000000000001",
                                 "window":[0.1,0.2,0.3,0.4]}
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.label").value("CLASS_1"))
                .andExpect(jsonPath("$.confidence").value(0.8))
                .andExpect(jsonPath("$.modelName").value("industryguard-cnn"))
                .andExpect(jsonPath("$.modelVersion").value("1.2.0"));

        mockMvc.perform(get("/api/v1/predictions").header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].label").value("CLASS_1"))
                .andExpect(jsonPath("$[0].modelVersion").value("1.2.0"));

        // The ML service received the model identity resolved from the registry.
        ML.verify(postRequestedFor(urlEqualTo("/predict"))
                .withRequestBody(matchingJsonPath("$.model.name", equalTo("industryguard-cnn")))
                .withRequestBody(matchingJsonPath("$.model.version", equalTo("1.2.0"))));
        REGISTRY.verify(getRequestedFor(urlPathEqualTo("/api/v1/models/production"))
                .withQueryParam("name", equalTo("industryguard-cnn"))
                .withHeader("Authorization", equalTo(token)));
        org.mockito.Mockito.verify(predictionPublisher).publish(any());
    }

    @Test
    void followsPromotionWithoutRebuild() throws Exception {
        ML.stubFor(WireMock.post(urlEqualTo("/predict")).willReturn(aResponse()
                .withHeader("Content-Type", "application/json")
                .withBody("{\"class\":0,\"scores\":[0.9,0.1]}")));
        String token = token();

        stubProductionModel("1.0.0");
        mockMvc.perform(post("/api/v1/predictions")
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"assetId":"00000000-0000-0000-0000-000000000001",
                                 "window":[0.1,0.2]}
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.modelVersion").value("1.0.0"));

        REGISTRY.resetAll();
        stubProductionModel("2.0.0");
        mockMvc.perform(post("/api/v1/predictions")
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"assetId":"00000000-0000-0000-0000-000000000001",
                                 "window":[0.3,0.4]}
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.modelVersion").value("2.0.0"));
    }

    @Test
    void reports503WhenNoProductionModelIsRegistered() throws Exception {
        REGISTRY.stubFor(WireMock.get(urlPathEqualTo("/api/v1/models/production"))
                .willReturn(aResponse().withStatus(404)
                        .withHeader("Content-Type", "application/json")
                        .withBody("{\"title\":\"Not Found\"}")));

        mockMvc.perform(post("/api/v1/predictions")
                        .header("Authorization", token())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"assetId":"00000000-0000-0000-0000-000000000001",
                                 "window":[0.1,0.2]}
                                """))
                .andExpect(status().isServiceUnavailable());
    }

    @Test
    void reports503WhenTheRegistryIsDown() throws Exception {
        REGISTRY.stubFor(WireMock.get(urlPathEqualTo("/api/v1/models/production"))
                .willReturn(serverError()));

        mockMvc.perform(post("/api/v1/predictions")
                        .header("Authorization", token())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"assetId":"00000000-0000-0000-0000-000000000001",
                                 "window":[0.1,0.2]}
                                """))
                .andExpect(status().isServiceUnavailable());
    }

    @Test
    void reports503WhenTheModelIsDown() throws Exception {
        stubProductionModel("1.0.0");
        ML.stubFor(WireMock.post(urlEqualTo("/predict")).willReturn(serverError()));

        mockMvc.perform(post("/api/v1/predictions")
                        .header("Authorization", token())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"assetId":"00000000-0000-0000-0000-000000000001",
                                 "window":[0.1,0.2]}
                                """))
                .andExpect(status().isServiceUnavailable());
    }

    @Test
    void refusesAnonymousAccess() throws Exception {
        mockMvc.perform(get("/api/v1/predictions"))
                .andExpect(status().isUnauthorized());
    }
}
