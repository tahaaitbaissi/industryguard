package com.industryguard.alert;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.industryguard.alert.service.PredictionEvent;
import com.industryguard.common.security.JwtService;
import org.apache.kafka.clients.consumer.ConsumerConfig;
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.apache.kafka.clients.consumer.KafkaConsumer;
import org.apache.kafka.common.serialization.StringDeserializer;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.test.web.servlet.MockMvc;

import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.Properties;
import java.util.UUID;

import static org.awaitility.Awaitility.await;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class AlertIntegrationTest extends AbstractIntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private JwtService jwtService;

    @Autowired
    private KafkaTemplate<Object, Object> kafka;

    private String tokenFor(UUID tenantId) {
        return "Bearer " + jwtService.issue(UUID.randomUUID(), tenantId,
                "engineer@industryguard.ma", "ENGINEER", "Engineer");
    }

    private JsonNode createRule(String token, UUID assetId, int threshold) throws Exception {
        String response = mockMvc.perform(post("/api/v1/rules")
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"name":"Bearing anomaly","assetId":"%s","severity":"HIGH",
                                 "consecutiveThreshold":%d}
                                """.formatted(assetId, threshold)))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        return objectMapper.readTree(response);
    }

    private JsonNode evaluate(String token, UUID assetId, String label) throws Exception {
        return evaluate(token, assetId, label, UUID.randomUUID());
    }

    private JsonNode evaluate(String token, UUID assetId, String label, UUID predictionId)
            throws Exception {
        String response = mockMvc.perform(post("/api/v1/alerts/evaluate")
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"assetId":"%s","predictionId":"%s","label":"%s","confidence":0.9}
                                """.formatted(assetId, predictionId, label)))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        return objectMapper.readTree(response);
    }

    @Test
    void raisesOneAlertAfterTheThresholdAndDeduplicates() throws Exception {
        UUID tenant = UUID.randomUUID();
        UUID asset = UUID.randomUUID();
        String token = tokenFor(tenant);
        createRule(token, asset, 2);

        JsonNode first = evaluate(token, asset, "CLASS_1");
        JsonNode second = evaluate(token, asset, "CLASS_1");
        JsonNode third = evaluate(token, asset, "CLASS_1");

        org.assertj.core.api.Assertions.assertThat(first.get("alertCreated").asBoolean()).isFalse();
        org.assertj.core.api.Assertions.assertThat(second.get("alertCreated").asBoolean()).isTrue();
        org.assertj.core.api.Assertions.assertThat(third.get("alertCreated").asBoolean()).isFalse();

        mockMvc.perform(get("/api/v1/alerts?status=OPEN").header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(1))
                .andExpect(jsonPath("$[0].id").value(second.get("alertId").asText()));

        mockMvc.perform(get("/api/v1/alerts/" + second.get("alertId").asText())
                        .header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.faultClass").value("CLASS_1"))
                .andExpect(jsonPath("$.confidence").value(0.9))
                .andExpect(jsonPath("$.confirmations").value(2))
                .andExpect(jsonPath("$.slaDueAt").isNotEmpty());
    }

    @Test
    void acknowledgesAndClosesAnAlert() throws Exception {
        UUID asset = UUID.randomUUID();
        String token = tokenFor(UUID.randomUUID());
        createRule(token, asset, 1);
        String alertId = evaluate(token, asset, "CLASS_1").get("alertId").asText();

        mockMvc.perform(post("/api/v1/alerts/" + alertId + "/ack").header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("ACKNOWLEDGED"));
        mockMvc.perform(post("/api/v1/alerts/" + alertId + "/close").header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("CLOSED"));
        mockMvc.perform(post("/api/v1/alerts/" + alertId + "/ack").header("Authorization", token))
                .andExpect(status().isConflict());
    }

    @Test
    void aNormalPredictionResetsTheConsecutiveCounter() throws Exception {
        UUID asset = UUID.randomUUID();
        String token = tokenFor(UUID.randomUUID());
        createRule(token, asset, 2);

        evaluate(token, asset, "CLASS_1");
        evaluate(token, asset, "CLASS_0");
        JsonNode afterReset = evaluate(token, asset, "CLASS_1");

        org.assertj.core.api.Assertions.assertThat(afterReset.get("alertCreated").asBoolean()).isFalse();
        org.assertj.core.api.Assertions.assertThat(afterReset.get("consecutiveCount").asInt()).isEqualTo(1);
    }

    @Test
    void hidesAlertsFromOtherTenants() throws Exception {
        UUID asset = UUID.randomUUID();
        String tenantA = tokenFor(UUID.randomUUID());
        createRule(tenantA, asset, 1);
        evaluate(tenantA, asset, "CLASS_1");

        mockMvc.perform(get("/api/v1/alerts").header("Authorization", tokenFor(UUID.randomUUID())))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(0));
    }

    @Test
    void consumesPredictionEventsFromKafka() throws Exception {
        UUID tenant = UUID.randomUUID();
        UUID asset = UUID.randomUUID();
        String token = tokenFor(tenant);
        createRule(token, asset, 1);

        kafka.send("industryguard.predictions", tenant.toString(),
                new PredictionEvent(tenant, asset, UUID.randomUUID(), "CLASS_1", 0.9,
                        Instant.now()));

        await().atMost(Duration.ofSeconds(20)).untilAsserted(() ->
                mockMvc.perform(get("/api/v1/alerts?status=OPEN").header("Authorization", token))
                        .andExpect(status().isOk())
                        .andExpect(jsonPath("$.length()").value(1)));
    }

    @Test
    void ignoresADuplicatePredictionIdFromRest() throws Exception {
        UUID asset = UUID.randomUUID();
        String token = tokenFor(UUID.randomUUID());
        createRule(token, asset, 2);
        UUID predictionId = UUID.randomUUID();

        JsonNode first = evaluate(token, asset, "CLASS_1", predictionId);
        JsonNode duplicate = evaluate(token, asset, "CLASS_1", predictionId);
        JsonNode next = evaluate(token, asset, "CLASS_1", UUID.randomUUID());

        org.assertj.core.api.Assertions.assertThat(first.get("alertCreated").asBoolean()).isFalse();
        org.assertj.core.api.Assertions.assertThat(duplicate.get("alertCreated").asBoolean()).isFalse();
        org.assertj.core.api.Assertions.assertThat(next.get("alertCreated").asBoolean()).isTrue();
        mockMvc.perform(get("/api/v1/alerts").header("Authorization", token))
                .andExpect(jsonPath("$[0].confirmations").value(2));
    }

    @Test
    void ignoresARedeliveredPredictionEventAndDoesNotDoubleCount() throws Exception {
        UUID tenant = UUID.randomUUID();
        UUID asset = UUID.randomUUID();
        String token = tokenFor(tenant);
        createRule(token, asset, 2);
        UUID predictionId = UUID.randomUUID();
        PredictionEvent event = new PredictionEvent(tenant, asset, predictionId, "CLASS_1", 0.9,
                Instant.now());

        kafka.send("industryguard.predictions", tenant.toString(), event);
        kafka.send("industryguard.predictions", tenant.toString(), event);

        await().during(Duration.ofSeconds(2)).atMost(Duration.ofSeconds(5)).untilAsserted(() ->
                mockMvc.perform(get("/api/v1/alerts").header("Authorization", token))
                        .andExpect(status().isOk())
                        .andExpect(jsonPath("$.length()").value(0)));

        kafka.send("industryguard.predictions", tenant.toString(),
                new PredictionEvent(tenant, asset, UUID.randomUUID(), "CLASS_1", 0.9,
                        Instant.now()));
        await().atMost(Duration.ofSeconds(20)).untilAsserted(() ->
                mockMvc.perform(get("/api/v1/alerts?status=OPEN").header("Authorization", token))
                        .andExpect(status().isOk())
                        .andExpect(jsonPath("$.length()").value(1))
                        .andExpect(jsonPath("$[0].confirmations").value(2)));
    }

    @Test
    void deadLettersAPoisonMessageAfterRetries() throws Exception {
        kafka.send("industryguard.predictions", "poison-key", "not-a-prediction");

        Properties consumerProps = new Properties();
        consumerProps.put(ConsumerConfig.BOOTSTRAP_SERVERS_CONFIG, KAFKA.getBootstrapServers());
        consumerProps.put(ConsumerConfig.GROUP_ID_CONFIG, "dlt-reader-" + UUID.randomUUID());
        consumerProps.put(ConsumerConfig.AUTO_OFFSET_RESET_CONFIG, "earliest");
        consumerProps.put(ConsumerConfig.KEY_DESERIALIZER_CLASS_CONFIG,
                StringDeserializer.class.getName());
        consumerProps.put(ConsumerConfig.VALUE_DESERIALIZER_CLASS_CONFIG,
                StringDeserializer.class.getName());

        try (KafkaConsumer<String, String> consumer = new KafkaConsumer<>(consumerProps)) {
            consumer.subscribe(List.of("industryguard.predictions.DLT"));
            List<ConsumerRecord<String, String>> records = new ArrayList<>();
            await().atMost(Duration.ofSeconds(30)).until(() -> {
                consumer.poll(Duration.ofMillis(500)).forEach(records::add);
                return !records.isEmpty();
            });
            org.assertj.core.api.Assertions.assertThat(records).isNotEmpty();
            org.assertj.core.api.Assertions.assertThat(records.get(0).headers().toArray())
                    .anySatisfy(header -> org.assertj.core.api.Assertions
                            .assertThat(header.key()).contains("kafka_dlt"));
        }
    }

    @Test
    void refusesAnonymousAccess() throws Exception {
        mockMvc.perform(get("/api/v1/alerts"))
                .andExpect(status().isUnauthorized());
    }
}
