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
        SERVICES.stubFor(get(urlEqualTo("/api/v1/alerts"))
                .willReturn(aResponse().withHeader("Content-Type", "application/json")
                        .withBody("""
                                [{"status":"OPEN","slaDueAt":"2000-01-01T00:00:00Z"},
                                 {"status":"ACKNOWLEDGED","slaDueAt":"2099-01-01T00:00:00Z"},
                                 {"status":"CLOSED"}]
                                """)));
        SERVICES.stubFor(get(urlEqualTo("/api/v1/measurements"))
                .willReturn(aResponse().withHeader("Content-Type", "application/json")
                        .withBody("[{},{},{}]")));
        SERVICES.stubFor(get(urlEqualTo("/api/v1/assets"))
                .willReturn(aResponse().withHeader("Content-Type", "application/json")
                        .withBody("[{},{},{},{}]")));
        SERVICES.stubFor(get(urlEqualTo("/api/v1/work-orders"))
                .willReturn(aResponse().withHeader("Content-Type", "application/json")
                        .withBody("""
                                [{"status":"DONE","startedAt":"2026-12-08T10:00:00Z",
                                  "completedAt":"2026-12-08T12:00:00Z"},
                                 {"status":"IN_PROGRESS"}]
                                """)));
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
                .andExpect(jsonPath("$.openAlerts").value(1))
                .andExpect(jsonPath("$.acknowledgedAlerts").value(1))
                .andExpect(jsonPath("$.closedAlerts").value(1))
                .andExpect(jsonPath("$.slaBreachedAlerts").value(1))
                .andExpect(jsonPath("$.measurements").value(3))
                .andExpect(jsonPath("$.assets").value(4))
                .andExpect(jsonPath("$.workOrders").value(2))
                .andExpect(jsonPath("$.completedWorkOrders").value(1))
                .andExpect(jsonPath("$.acknowledgementRate").value(66.67))
                .andExpect(jsonPath("$.meanTimeToRepairHours").value(2.0));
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
