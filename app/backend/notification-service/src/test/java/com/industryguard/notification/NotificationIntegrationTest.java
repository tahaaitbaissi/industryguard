package com.industryguard.notification;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.industryguard.common.security.TestTokens;
import com.industryguard.notification.service.AlertCreatedEvent;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.test.web.servlet.MockMvc;

import java.time.Duration;
import java.time.Instant;
import java.util.UUID;

import static org.awaitility.Awaitility.await;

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
    private KafkaTemplate<Object, Object> kafka;


    private String tokenFor(UUID tenantId) {
        return "Bearer " + TestTokens.issue(UUID.randomUUID(), tenantId,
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

    @Test
    void consumesAlertCreatedEventAndFansOutIdempotently() throws Exception {
        WEBHOOKS.stubFor(post(urlEqualTo("/hook-a")).willReturn(aResponse().withStatus(200)));
        WEBHOOKS.stubFor(post(urlEqualTo("/hook-b")).willReturn(aResponse().withStatus(200)));

        UUID tenant = UUID.randomUUID();
        UUID alertId = UUID.randomUUID();
        UUID assetId = UUID.randomUUID();
        String token = tokenFor(tenant);
        AlertCreatedEvent event = new AlertCreatedEvent(
                alertId, tenant, assetId, UUID.randomUUID(), "Bearing anomaly",
                "HIGH", "CLASS_1", 0.92, 2, Instant.now(),
                "Rule 'Bearing anomaly' matched 2 consecutive 'CLASS_1' predictions");

        kafka.send("industryguard.alerts", tenant.toString(), event);

        await().atMost(Duration.ofSeconds(20)).untilAsserted(() ->
                mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                                .get("/api/v1/notifications").header("Authorization", token))
                        .andExpect(status().isOk())
                        .andExpect(jsonPath("$.length()").value(2))
                        .andExpect(jsonPath("$[0].type").value("ALERT"))
                        .andExpect(jsonPath("$[0].status").value("SENT")));

        // Re-deliver same AlertCreatedEvent -> idempotent, no duplicate notifications or webhook calls
        kafka.send("industryguard.alerts", tenant.toString(), event);
        await().during(Duration.ofSeconds(2)).atMost(Duration.ofSeconds(5)).untilAsserted(() ->
                mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                                .get("/api/v1/notifications").header("Authorization", token))
                        .andExpect(status().isOk())
                        .andExpect(jsonPath("$.length()").value(2)));
        WEBHOOKS.verify(1, postRequestedFor(urlEqualTo("/hook-a")));
        WEBHOOKS.verify(1, postRequestedFor(urlEqualTo("/hook-b")));
    }

    @Test
    void recordsFailedKafkaNotificationAndAllowsManualRetry() throws Exception {
        WEBHOOKS.stubFor(post(urlEqualTo("/hook-a")).willReturn(serverError()));
        WEBHOOKS.stubFor(post(urlEqualTo("/hook-b")).willReturn(serverError()));

        UUID tenant = UUID.randomUUID();
        UUID alertId = UUID.randomUUID();
        String token = tokenFor(tenant);
        AlertCreatedEvent event = new AlertCreatedEvent(
                alertId, tenant, UUID.randomUUID(), UUID.randomUUID(), "Bearing anomaly",
                "CRITICAL", "CLASS_1", 0.95, 3, Instant.now(),
                "Rule matched 3 consecutive anomalies");

        kafka.send("industryguard.alerts", tenant.toString(), event);

        await().atMost(Duration.ofSeconds(20)).untilAsserted(() ->
                mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                                .get("/api/v1/notifications").header("Authorization", token))
                        .andExpect(status().isOk())
                        .andExpect(jsonPath("$.length()").value(2))
                        .andExpect(jsonPath("$[0].status").value("FAILED"))
                        .andExpect(jsonPath("$[0].attempts").value(1)));

        String listJson = mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .get("/api/v1/notifications").header("Authorization", token))
                .andReturn().getResponse().getContentAsString();
        String id = objectMapper.readTree(listJson).get(0).get("id").asText();

        WEBHOOKS.stubFor(post(urlEqualTo("/hook-a")).willReturn(aResponse().withStatus(200)));
        WEBHOOKS.stubFor(post(urlEqualTo("/hook-b")).willReturn(aResponse().withStatus(200)));

        mockMvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .post("/api/v1/notifications/" + id + "/retry").header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("SENT"))
                .andExpect(jsonPath("$.attempts").value(2));
    }
}
