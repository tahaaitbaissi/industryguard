package com.industryguard.maintenance;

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
import static com.github.tomakehurst.wiremock.client.WireMock.urlEqualTo;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class WorkOrderIntegrationTest extends AbstractIntegrationTest {

    private static final UUID ALERT_ID = UUID.fromString("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa");
    private static final UUID ASSET_ID = UUID.fromString("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb");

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
    void stubAlert() {
        ALERTS.resetAll();
        ALERTS.stubFor(get(urlEqualTo("/api/v1/alerts/" + ALERT_ID))
                .willReturn(aResponse()
                        .withHeader("Content-Type", "application/json")
                        .withBody("""
                                {"id":"%s","assetId":"%s","status":"OPEN","severity":"HIGH",
                                 "message":"Rule matched","triggeredAt":"2026-12-07T10:00:00Z"}
                                """.formatted(ALERT_ID, ASSET_ID))));
    }

    @AfterAll
    static void stopWireMock() {
        ALERTS.stop();
    }

    private JsonNode createWorkOrder(String token) throws Exception {
        String response = mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .post("/api/v1/work-orders")
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"alertId":"%s","title":"Replace bearing","description":"Vibration",
                                 "assignee":"tech-1","priority":"HIGH"}
                                """.formatted(ALERT_ID)))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        return objectMapper.readTree(response);
    }

    @Test
    void createsAWorkOrderFromTheAlert() throws Exception {
        JsonNode workOrder = createWorkOrder(tokenFor(UUID.randomUUID()));

        org.assertj.core.api.Assertions.assertThat(workOrder.get("status").asText()).isEqualTo("OPEN");
        org.assertj.core.api.Assertions.assertThat(workOrder.get("assetId").asText())
                .isEqualTo(ASSET_ID.toString());
    }

    @Test
    void enforcesTheStatusTransitions() throws Exception {
        String token = tokenFor(UUID.randomUUID());
        String id = createWorkOrder(token).get("id").asText();

        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .post("/api/v1/work-orders/" + id + "/start").header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("IN_PROGRESS"));
        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .post("/api/v1/work-orders/" + id + "/complete")
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"verdict":"CONFIRMED","rootCause":"Bearing wear",
                                 "confirmedLabel":"CLASS_1","notes":"Replaced bearing",
                                 "spareParts":[{"sku":"BRG-6205","quantity":2}]}
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("DONE"))
                .andExpect(jsonPath("$.verdict").value("CONFIRMED"))
                .andExpect(jsonPath("$.rootCause").value("Bearing wear"))
                .andExpect(jsonPath("$.spareParts[0].sku").value("BRG-6205"))
                .andExpect(jsonPath("$.spareParts[0].quantity").value(2));
        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .post("/api/v1/work-orders/" + id + "/complete")
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"verdict":"CONFIRMED","rootCause":"Bearing wear",
                                 "confirmedLabel":"CLASS_1"}
                                """))
                .andExpect(status().isConflict());
    }

    @Test
    void requiresTechnicianFeedbackToComplete() throws Exception {
        String token = tokenFor(UUID.randomUUID());
        String id = createWorkOrder(token).get("id").asText();
        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .post("/api/v1/work-orders/" + id + "/start").header("Authorization", token))
                .andExpect(status().isOk());

        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .post("/api/v1/work-orders/" + id + "/complete")
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{}"))
                .andExpect(status().isBadRequest());
    }

    @Test
    void rejectsAnUnknownAlert() throws Exception {
        ALERTS.stubFor(get(urlEqualTo("/api/v1/alerts/" + ALERT_ID)).willReturn(notFound()));

        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .post("/api/v1/work-orders")
                        .header("Authorization", tokenFor(UUID.randomUUID()))
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"alertId":"%s","title":"Replace bearing","priority":"HIGH"}
                                """.formatted(ALERT_ID)))
                .andExpect(status().isNotFound());
    }

    @Test
    void listsOnlyTheCallersWorkOrders() throws Exception {
        createWorkOrder(tokenFor(UUID.randomUUID()));

        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .get("/api/v1/work-orders")
                        .header("Authorization", tokenFor(UUID.randomUUID())))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(0));
    }

    @Test
    void refusesAnonymousAccess() throws Exception {
        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .get("/api/v1/work-orders"))
                .andExpect(status().isUnauthorized());
    }
}
