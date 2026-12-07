package com.industryguard.inference;

import com.industryguard.common.security.JwtService;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.util.UUID;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.post;
import static com.github.tomakehurst.wiremock.client.WireMock.postRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.serverError;
import static com.github.tomakehurst.wiremock.client.WireMock.urlEqualTo;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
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

    @BeforeEach
    void resetStubs() {
        ML.resetAll();
    }

    @AfterAll
    static void stopWireMock() {
        ML.stop();
    }

    @Test
    void storesAPredictionReturnedByTheModel() throws Exception {
        ML.stubFor(post(urlEqualTo("/predict")).willReturn(aResponse()
                .withHeader("Content-Type", "application/json")
                .withBody("{\"class\":1,\"scores\":[0.2,0.8]}")));
        ML.stubFor(post(urlEqualTo("/api/v1/alerts/evaluate"))
                .willReturn(aResponse().withStatus(200)));
        String token = token();

        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .post("/api/v1/predictions")
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"assetId":"00000000-0000-0000-0000-000000000001",
                                 "window":[0.1,0.2,0.3,0.4]}
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.label").value("CLASS_1"))
                .andExpect(jsonPath("$.confidence").value(0.8));

        mockMvc.perform(get("/api/v1/predictions").header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].label").value("CLASS_1"));

        ML.verify(1, postRequestedFor(urlEqualTo("/api/v1/alerts/evaluate")));
    }

    @Test
    void reports503WhenTheModelIsDown() throws Exception {
        ML.stubFor(post(urlEqualTo("/predict")).willReturn(serverError()));

        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .post("/api/v1/predictions")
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
