package com.industryguard.reporting;

import com.industryguard.common.security.TestTokens;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.web.servlet.MockMvc;

import java.util.UUID;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.equalTo;
import static com.github.tomakehurst.wiremock.client.WireMock.get;
import static com.github.tomakehurst.wiremock.client.WireMock.getRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.serverError;
import static com.github.tomakehurst.wiremock.client.WireMock.urlEqualTo;
import static org.hamcrest.Matchers.nullValue;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class ReportingIntegrationTest extends AbstractIntegrationTest {

    @Autowired
    private MockMvc mockMvc;


    private String token() {
        return "Bearer " + TestTokens.issue(UUID.randomUUID(), UUID.randomUUID(),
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

    @Test
    void scopesSummaryToRequestedSiteWithoutMixingOtherSites() throws Exception {
        UUID siteA = UUID.randomUUID();
        UUID siteB = UUID.randomUUID();
        UUID assetA1 = UUID.randomUUID();
        UUID assetA2 = UUID.randomUUID();
        UUID assetB1 = UUID.randomUUID();

        SERVICES.stubFor(get(urlEqualTo("/api/v1/assets"))
                .willReturn(aResponse().withHeader("Content-Type", "application/json")
                        .withBody("""
                                [{"id":"%s","siteId":"%s"},
                                 {"id":"%s","siteId":"%s"},
                                 {"id":"%s","siteId":"%s"}]
                                """.formatted(assetA1, siteA, assetA2, siteA, assetB1, siteB))));
        SERVICES.stubFor(get(urlEqualTo("/api/v1/alerts"))
                .willReturn(aResponse().withHeader("Content-Type", "application/json")
                        .withBody("""
                                [{"assetId":"%s","status":"OPEN","slaDueAt":"2000-01-01T00:00:00Z"},
                                 {"assetId":"%s","status":"CLOSED"},
                                 {"assetId":"%s","status":"ACKNOWLEDGED","slaDueAt":"2000-01-01T00:00:00Z"}]
                                """.formatted(assetA1, assetA2, assetB1))));
        SERVICES.stubFor(get(urlEqualTo("/api/v1/measurements"))
                .willReturn(aResponse().withHeader("Content-Type", "application/json")
                        .withBody("""
                                [{"assetId":"%s"},
                                 {"assetId":"%s"},
                                 {"assetId":"%s"},
                                 {"assetId":"%s"}]
                                """.formatted(assetA1, assetA2, assetB1, assetB1))));
        SERVICES.stubFor(get(urlEqualTo("/api/v1/work-orders"))
                .willReturn(aResponse().withHeader("Content-Type", "application/json")
                        .withBody("""
                                [{"assetId":"%s","status":"DONE","startedAt":"2026-12-08T10:00:00Z",
                                  "completedAt":"2026-12-08T11:00:00Z"},
                                 {"assetId":"%s","status":"DONE","startedAt":"2026-12-08T10:00:00Z",
                                  "completedAt":"2026-12-08T14:00:00Z"}]
                                """.formatted(assetA1, assetB1))));

        String auth = token();

        // Site A: 2 assets, 2 alerts (1 OPEN breached, 1 CLOSED -> ackRate 50%), 2 measurements, 1 DONE order (1.0h)
        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .get("/api/v1/reports/summary").param("siteId", siteA.toString())
                        .header("Authorization", auth))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.openAlerts").value(1))
                .andExpect(jsonPath("$.acknowledgedAlerts").value(0))
                .andExpect(jsonPath("$.closedAlerts").value(1))
                .andExpect(jsonPath("$.slaBreachedAlerts").value(1))
                .andExpect(jsonPath("$.measurements").value(2))
                .andExpect(jsonPath("$.assets").value(2))
                .andExpect(jsonPath("$.workOrders").value(1))
                .andExpect(jsonPath("$.completedWorkOrders").value(1))
                .andExpect(jsonPath("$.acknowledgementRate").value(50.0))
                .andExpect(jsonPath("$.meanTimeToRepairHours").value(1.0));

        // Site B: 1 asset, 1 alert (ACKNOWLEDGED breached -> ackRate 100%), 2 measurements, 1 DONE order (4.0h)
        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .get("/api/v1/reports/summary").param("siteId", siteB.toString())
                        .header("Authorization", auth))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.openAlerts").value(0))
                .andExpect(jsonPath("$.acknowledgedAlerts").value(1))
                .andExpect(jsonPath("$.closedAlerts").value(0))
                .andExpect(jsonPath("$.slaBreachedAlerts").value(1))
                .andExpect(jsonPath("$.measurements").value(2))
                .andExpect(jsonPath("$.assets").value(1))
                .andExpect(jsonPath("$.workOrders").value(1))
                .andExpect(jsonPath("$.completedWorkOrders").value(1))
                .andExpect(jsonPath("$.acknowledgementRate").value(100.0))
                .andExpect(jsonPath("$.meanTimeToRepairHours").value(4.0));

        // Tenant token forwarded to every downstream service
        SERVICES.verify(getRequestedFor(urlEqualTo("/api/v1/assets"))
                .withHeader("Authorization", equalTo(auth)));
        SERVICES.verify(getRequestedFor(urlEqualTo("/api/v1/alerts"))
                .withHeader("Authorization", equalTo(auth)));
        SERVICES.verify(getRequestedFor(urlEqualTo("/api/v1/measurements"))
                .withHeader("Authorization", equalTo(auth)));
        SERVICES.verify(getRequestedFor(urlEqualTo("/api/v1/work-orders"))
                .withHeader("Authorization", equalTo(auth)));
    }

    @Test
    void returnsZeroedSummaryForEmptyUnknownOrForeignSite() throws Exception {
        UUID unknownOrForeignSite = UUID.randomUUID();
        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .get("/api/v1/reports/summary").param("siteId", unknownOrForeignSite.toString())
                        .header("Authorization", token()))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.openAlerts").value(0))
                .andExpect(jsonPath("$.acknowledgedAlerts").value(0))
                .andExpect(jsonPath("$.closedAlerts").value(0))
                .andExpect(jsonPath("$.slaBreachedAlerts").value(0))
                .andExpect(jsonPath("$.measurements").value(0))
                .andExpect(jsonPath("$.assets").value(0))
                .andExpect(jsonPath("$.workOrders").value(0))
                .andExpect(jsonPath("$.completedWorkOrders").value(0))
                .andExpect(jsonPath("$.acknowledgementRate").value(nullValue()))
                .andExpect(jsonPath("$.meanTimeToRepairHours").value(nullValue()));
    }

    @Test
    void rejectsInvalidSiteIdWith400AndPropagates503OnDownstreamFailure() throws Exception {
        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .get("/api/v1/reports/summary").param("siteId", "not-a-uuid")
                        .header("Authorization", token()))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.error").value("invalid-request"));

        SERVICES.stubFor(get(urlEqualTo("/api/v1/assets")).willReturn(serverError()));
        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .get("/api/v1/reports/summary").param("siteId", UUID.randomUUID().toString())
                        .header("Authorization", token()))
                .andExpect(status().isServiceUnavailable());
    }
}
