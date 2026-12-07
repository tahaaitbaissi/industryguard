package com.industryguard.reporting;

import com.industryguard.common.security.JwtService;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.web.servlet.MockMvc;

import java.util.UUID;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.get;
import static com.github.tomakehurst.wiremock.client.WireMock.serverError;
import static com.github.tomakehurst.wiremock.client.WireMock.urlEqualTo;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class ReportingIntegrationTest extends AbstractIntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private JwtService jwtService;

    private String token() {
        return "Bearer " + jwtService.issue(UUID.randomUUID(), UUID.randomUUID(),
                "engineer@industryguard.ma", "ENGINEER", "Engineer");
    }

    @BeforeEach
    void stubDownstreams() {
        SERVICES.resetAll();
        SERVICES.stubFor(get(urlEqualTo("/api/v1/alerts?status=OPEN"))
                .willReturn(aResponse().withHeader("Content-Type", "application/json")
                        .withBody("[{},{}]")));
        SERVICES.stubFor(get(urlEqualTo("/api/v1/measurements"))
                .willReturn(aResponse().withHeader("Content-Type", "application/json")
                        .withBody("[{},{},{}]")));
        SERVICES.stubFor(get(urlEqualTo("/api/v1/assets"))
                .willReturn(aResponse().withHeader("Content-Type", "application/json")
                        .withBody("[{},{},{},{}]")));
    }

    @AfterAll
    static void stopWireMock() {
        SERVICES.stop();
    }

    @Test
    void aggregatesTheTenantSummary() throws Exception {
        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .get("/api/v1/reports/summary").header("Authorization", token()))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.openAlerts").value(2))
                .andExpect(jsonPath("$.measurements").value(3))
                .andExpect(jsonPath("$.assets").value(4));
    }

    @Test
    void reports503WhenADependencyFails() throws Exception {
        SERVICES.stubFor(get(urlEqualTo("/api/v1/measurements")).willReturn(serverError()));

        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .get("/api/v1/reports/summary").header("Authorization", token()))
                .andExpect(status().isServiceUnavailable());
    }

    @Test
    void refusesAnonymousAccess() throws Exception {
        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .get("/api/v1/reports/summary"))
                .andExpect(status().isUnauthorized());
    }
}
