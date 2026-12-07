package com.industryguard.notification;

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
import static com.github.tomakehurst.wiremock.client.WireMock.post;
import static com.github.tomakehurst.wiremock.client.WireMock.postRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.serverError;
import static com.github.tomakehurst.wiremock.client.WireMock.urlEqualTo;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class NotificationIntegrationTest extends AbstractIntegrationTest {

    private static final UUID ALERT_ID = UUID.fromString("cccccccc-cccc-cccc-cccc-cccccccccccc");
    private static final UUID ASSET_ID = UUID.fromString("dddddddd-dddd-dddd-dddd-dddddddddddd");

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
        WEBHOOKS.resetAll();
    }

    @AfterAll
    static void stopWireMock() {
        WEBHOOKS.stop();
    }

    private String body() {
        return """
                {"alertId":"%s","assetId":"%s","severity":"HIGH",
                 "message":"Rule matched 2 consecutive anomalies"}
                """.formatted(ALERT_ID, ASSET_ID);
    }

    private JsonNode fanout(String token) throws Exception {
        String response = mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .post("/api/v1/notifications/alert")
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body()))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        return objectMapper.readTree(response);
    }

    @Test
    void createsOneNotificationPerConfiguredChannel() throws Exception {
        WEBHOOKS.stubFor(post(urlEqualTo("/hook-a")).willReturn(aResponse().withStatus(200)));
        WEBHOOKS.stubFor(post(urlEqualTo("/hook-b")).willReturn(aResponse().withStatus(200)));
        String token = tokenFor(UUID.randomUUID());

        JsonNode created = fanout(token);

        org.assertj.core.api.Assertions.assertThat(created.size()).isEqualTo(2);
        org.assertj.core.api.Assertions.assertThat(created.get(0).get("status").asText()).isEqualTo("SENT");
        org.assertj.core.api.Assertions.assertThat(created.get(1).get("status").asText()).isEqualTo("SENT");
        WEBHOOKS.verify(1, postRequestedFor(urlEqualTo("/hook-a")));
        WEBHOOKS.verify(1, postRequestedFor(urlEqualTo("/hook-b")));

        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .get("/api/v1/notifications").header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(2));
    }

    @Test
    void retriesAFailedNotification() throws Exception {
        WEBHOOKS.stubFor(post(urlEqualTo("/hook-a")).willReturn(serverError()));
        WEBHOOKS.stubFor(post(urlEqualTo("/hook-b")).willReturn(serverError()));
        String token = tokenFor(UUID.randomUUID());
        JsonNode created = fanout(token);
        String id = created.get(0).get("id").asText();
        org.assertj.core.api.Assertions.assertThat(created.get(0).get("status").asText()).isEqualTo("FAILED");

        WEBHOOKS.stubFor(post(urlEqualTo("/hook-a")).willReturn(aResponse().withStatus(200)));
        WEBHOOKS.stubFor(post(urlEqualTo("/hook-b")).willReturn(aResponse().withStatus(200)));
        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .post("/api/v1/notifications/" + id + "/retry").header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("SENT"))
                .andExpect(jsonPath("$.attempts").value(2));
    }

    @Test
    void listsOnlyTheCallersNotifications() throws Exception {
        WEBHOOKS.stubFor(post(urlEqualTo("/hook-a")).willReturn(aResponse().withStatus(200)));
        WEBHOOKS.stubFor(post(urlEqualTo("/hook-b")).willReturn(aResponse().withStatus(200)));
        fanout(tokenFor(UUID.randomUUID()));

        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .get("/api/v1/notifications")
                        .header("Authorization", tokenFor(UUID.randomUUID())))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(0));
    }

    @Test
    void refusesAnonymousAccess() throws Exception {
        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .get("/api/v1/notifications"))
                .andExpect(status().isUnauthorized());
    }
}
