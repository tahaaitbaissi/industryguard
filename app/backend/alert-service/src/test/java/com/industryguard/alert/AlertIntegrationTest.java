package com.industryguard.alert;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.industryguard.alert.service.PredictionEvent;
import com.industryguard.common.security.TestTokens;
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
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class AlertIntegrationTest extends AbstractIntegrationTest {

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

    @Test
    void partiallyUpdatesRuleAndPreservesOmittedFields() throws Exception {
        UUID asset = UUID.randomUUID();
        String token = tokenFor(UUID.randomUUID());
        String ruleId = createRule(token, asset, 2).get("id").asText();

        mockMvc.perform(patch("/api/v1/rules/" + ruleId)
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"consecutiveThreshold":4}
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.id").value(ruleId))
                .andExpect(jsonPath("$.name").value("Bearing anomaly"))
                .andExpect(jsonPath("$.severity").value("HIGH"))
                .andExpect(jsonPath("$.consecutiveThreshold").value(4))
                .andExpect(jsonPath("$.anomalyLabel").value("CLASS_1"))
                .andExpect(jsonPath("$.active").value(true));

        mockMvc.perform(get("/api/v1/rules").header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].consecutiveThreshold").value(4))
                .andExpect(jsonPath("$[0].name").value("Bearing anomaly"));
    }

    @Test
    void updatesAllSupportedRuleFields() throws Exception {
        UUID asset = UUID.randomUUID();
        String token = tokenFor(UUID.randomUUID());
        String ruleId = createRule(token, asset, 2).get("id").asText();

        mockMvc.perform(patch("/api/v1/rules/" + ruleId)
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"name":"Outer race wear","severity":"CRITICAL",
                                 "consecutiveThreshold":5,"anomalyLabel":"OUTER_RACE"}
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.name").value("Outer race wear"))
                .andExpect(jsonPath("$.severity").value("CRITICAL"))
                .andExpect(jsonPath("$.consecutiveThreshold").value(5))
                .andExpect(jsonPath("$.anomalyLabel").value("OUTER_RACE"));

        mockMvc.perform(get("/api/v1/rules").header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].name").value("Outer race wear"))
                .andExpect(jsonPath("$[0].severity").value("CRITICAL"))
                .andExpect(jsonPath("$[0].consecutiveThreshold").value(5))
                .andExpect(jsonPath("$[0].anomalyLabel").value("OUTER_RACE"));
    }

    @Test
    void rejectsInvalidRuleUpdatePayloads() throws Exception {
        UUID asset = UUID.randomUUID();
        String token = tokenFor(UUID.randomUUID());
        String ruleId = createRule(token, asset, 2).get("id").asText();

        mockMvc.perform(patch("/api/v1/rules/" + ruleId)
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"consecutiveThreshold":0}
                                """))
                .andExpect(status().isBadRequest());

        mockMvc.perform(patch("/api/v1/rules/" + ruleId)
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"consecutiveThreshold":-2}
                                """))
                .andExpect(status().isBadRequest());

        mockMvc.perform(patch("/api/v1/rules/" + ruleId)
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"name":"   "}
                                """))
                .andExpect(status().isBadRequest());

        mockMvc.perform(patch("/api/v1/rules/" + ruleId)
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"anomalyLabel":""}
                                """))
                .andExpect(status().isBadRequest());

        mockMvc.perform(patch("/api/v1/rules/" + ruleId)
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"severity":"BOGUS"}
                                """))
                .andExpect(status().isBadRequest());

        mockMvc.perform(patch("/api/v1/rules/" + ruleId)
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"unknownField":"value","assetId":"%s"}
                                """.formatted(UUID.randomUUID())))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.assetId").value(asset.toString()))
                .andExpect(jsonPath("$.name").value("Bearing anomaly"));
    }

    @Test
    void deactivatesAndReactivatesRuleIdempotentlyAndControlsEvaluation() throws Exception {
        UUID asset = UUID.randomUUID();
        String token = tokenFor(UUID.randomUUID());
        String ruleId = createRule(token, asset, 1).get("id").asText();

        // Existing alert before deactivation remains untouched
        String existingAlertId = evaluate(token, asset, "CLASS_1").get("alertId").asText();

        // Deactivate (and repeat)
        mockMvc.perform(post("/api/v1/rules/" + ruleId + "/deactivate")
                        .header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.active").value(false));
        mockMvc.perform(post("/api/v1/rules/" + ruleId + "/deactivate")
                        .header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.active").value(false));

        // Close existing alert, then evaluate while deactivated -> no new alert
        mockMvc.perform(post("/api/v1/alerts/" + existingAlertId + "/close")
                        .header("Authorization", token))
                .andExpect(status().isOk());
        JsonNode whileInactive = evaluate(token, asset, "CLASS_1");
        org.assertj.core.api.Assertions.assertThat(whileInactive.get("alertCreated").asBoolean()).isFalse();

        // Reactivate (and repeat)
        mockMvc.perform(post("/api/v1/rules/" + ruleId + "/activate")
                        .header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.active").value(true));
        mockMvc.perform(post("/api/v1/rules/" + ruleId + "/activate")
                        .header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.active").value(true));

        // Verify persisted state and resumed evaluation
        mockMvc.perform(get("/api/v1/rules").header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].active").value(true));

        JsonNode afterReactivate = evaluate(token, asset, "CLASS_1");
        org.assertj.core.api.Assertions.assertThat(afterReactivate.get("alertCreated").asBoolean()).isTrue();
    }

    @Test
    void returnsNotFoundForUnknownAndForeignTenantRules() throws Exception {
        UUID asset = UUID.randomUUID();
        String tenantA = tokenFor(UUID.randomUUID());
        String tenantB = tokenFor(UUID.randomUUID());
        String ruleId = createRule(tenantA, asset, 2).get("id").asText();
        UUID unknownId = UUID.randomUUID();

        // Unknown ID -> 404 on PATCH, deactivate, activate
        mockMvc.perform(patch("/api/v1/rules/" + unknownId)
                        .header("Authorization", tenantA)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"name":"Nope"}
                                """))
                .andExpect(status().isNotFound());
        mockMvc.perform(post("/api/v1/rules/" + unknownId + "/deactivate")
                        .header("Authorization", tenantA))
                .andExpect(status().isNotFound());
        mockMvc.perform(post("/api/v1/rules/" + unknownId + "/activate")
                        .header("Authorization", tenantA))
                .andExpect(status().isNotFound());

        // Foreign tenant ID -> 404 on PATCH, deactivate, activate
        mockMvc.perform(patch("/api/v1/rules/" + ruleId)
                        .header("Authorization", tenantB)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"name":"Hijack"}
                                """))
                .andExpect(status().isNotFound());
        mockMvc.perform(post("/api/v1/rules/" + ruleId + "/deactivate")
                        .header("Authorization", tenantB))
                .andExpect(status().isNotFound());
        mockMvc.perform(post("/api/v1/rules/" + ruleId + "/activate")
                        .header("Authorization", tenantB))
                .andExpect(status().isNotFound());
    }

    @Test
    void publishesAlertCreatedEventOnlyWhenNewAlertIsSaved() throws Exception {
        UUID tenant = UUID.randomUUID();
        UUID asset = UUID.randomUUID();
        String token = tokenFor(tenant);
        String ruleId = createRule(token, asset, 2).get("id").asText();

        Properties consumerProps = new Properties();
        consumerProps.put(ConsumerConfig.BOOTSTRAP_SERVERS_CONFIG, KAFKA.getBootstrapServers());
        consumerProps.put(ConsumerConfig.GROUP_ID_CONFIG, "alert-events-" + UUID.randomUUID());
        consumerProps.put(ConsumerConfig.AUTO_OFFSET_RESET_CONFIG, "latest");
        consumerProps.put(ConsumerConfig.KEY_DESERIALIZER_CLASS_CONFIG,
                StringDeserializer.class.getName());
        consumerProps.put(ConsumerConfig.VALUE_DESERIALIZER_CLASS_CONFIG,
                StringDeserializer.class.getName());

        try (KafkaConsumer<String, String> consumer = new KafkaConsumer<>(consumerProps)) {
            consumer.subscribe(List.of("industryguard.alerts"));
            // Trigger partition assignment before sending
            consumer.poll(Duration.ofMillis(500));

            // Below threshold -> no event
            evaluate(token, asset, "CLASS_1");
            List<ConsumerRecord<String, String>> records = new ArrayList<>();
            consumer.poll(Duration.ofMillis(500)).forEach(records::add);
            org.assertj.core.api.Assertions.assertThat(records).isEmpty();

            // Threshold reached -> 1 AlertCreated event
            String alertId = evaluate(token, asset, "CLASS_1").get("alertId").asText();
            await().atMost(Duration.ofSeconds(15)).until(() -> {
                consumer.poll(Duration.ofMillis(300)).forEach(records::add);
                return records.stream().anyMatch(r -> r.value().contains(alertId));
            });

            List<ConsumerRecord<String, String>> matching = records.stream()
                    .filter(r -> r.value().contains(alertId))
                    .toList();
            org.assertj.core.api.Assertions.assertThat(matching).hasSize(1);
            JsonNode payload = objectMapper.readTree(matching.get(0).value());
            org.assertj.core.api.Assertions.assertThat(payload.get("alertId").asText()).isEqualTo(alertId);
            org.assertj.core.api.Assertions.assertThat(payload.get("tenantId").asText()).isEqualTo(tenant.toString());
            org.assertj.core.api.Assertions.assertThat(payload.get("assetId").asText()).isEqualTo(asset.toString());
            org.assertj.core.api.Assertions.assertThat(payload.get("ruleId").asText()).isEqualTo(ruleId);
            org.assertj.core.api.Assertions.assertThat(payload.get("severity").asText()).isEqualTo("HIGH");

            // Deduplicated evaluation -> no second event
            evaluate(token, asset, "CLASS_1");
            List<ConsumerRecord<String, String>> extra = new ArrayList<>();
            consumer.poll(Duration.ofMillis(800)).forEach(extra::add);
            org.assertj.core.api.Assertions.assertThat(extra)
                    .noneMatch(r -> r.value().contains(tenant.toString()));
        }
    }
}
