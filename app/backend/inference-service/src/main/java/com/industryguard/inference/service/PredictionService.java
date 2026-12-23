package com.industryguard.inference.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.industryguard.common.security.TenantContext;
import com.industryguard.inference.api.dto.PredictionResponse;
import com.industryguard.inference.domain.OutboxEvent;
import com.industryguard.inference.domain.Prediction;
import com.industryguard.inference.repository.OutboxRepository;
import com.industryguard.inference.repository.PredictionRepository;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

/**
 * Runs a prediction through the Python model and stores the result for the tenant.
 *
 * <p>The model identity (name and version) comes from the model registry's current
 * PRODUCTION version; it is sent to the ML service and stored with the prediction.</p>
 */
@Service
public class PredictionService {

    private final PredictionRepository predictions;
    private final RegistryClient registryClient;
    private final MlClient mlClient;
    private final OutboxRepository outbox;
    private final ObjectMapper objectMapper;
    private final String predictionsTopic;

    public PredictionService(PredictionRepository predictions, RegistryClient registryClient,
                             MlClient mlClient, OutboxRepository outbox, ObjectMapper objectMapper,
                             @Value("${industryguard.kafka.predictions-topic:industryguard.predictions}")
                             String predictionsTopic) {
        this.predictions = predictions;
        this.registryClient = registryClient;
        this.mlClient = mlClient;
        this.outbox = outbox;
        this.objectMapper = objectMapper;
        this.predictionsTopic = predictionsTopic;
    }

    @Transactional
    public PredictionResponse predict(UUID assetId, List<Double> window, String authorization) {
        UUID tenantId = TenantContext.require();
        RegistryClient.ProductionModel model = registryClient.production(authorization);
        MlClient.MlResult result = mlClient.predict(window, model);
        double confidence = result.scores().stream().mapToDouble(Double::doubleValue).max().orElse(0);
        String scoresJson;
        try {
            scoresJson = objectMapper.writeValueAsString(result.scores());
        } catch (JsonProcessingException impossible) {
            scoresJson = "[]";
        }
        Prediction prediction = predictions.save(new Prediction(UUID.randomUUID(), tenantId,
                assetId, "CLASS_" + result.cls(), confidence, scoresJson, model.name(),
                model.version()));
        PredictionEvent event = new PredictionEvent(tenantId, assetId, prediction.getId(),
                prediction.getLabel(), prediction.getConfidence(), Instant.now());
        outbox.save(new OutboxEvent(UUID.randomUUID(), tenantId, prediction.getId(),
                predictionsTopic, tenantId.toString(), serializeEvent(event)));
        return PredictionResponse.from(prediction, result.scores());
    }

    private String serializeEvent(PredictionEvent event) {
        try {
            return objectMapper.writeValueAsString(event);
        } catch (JsonProcessingException impossible) {
            throw new IllegalStateException("Cannot serialize the prediction event", impossible);
        }
    }

    @Transactional(readOnly = true)
    public List<PredictionResponse> list(UUID assetId) {
        UUID tenantId = TenantContext.require();
        List<Prediction> rows = assetId == null
                ? predictions.findByTenantIdOrderByCreatedAtDesc(tenantId)
                : predictions.findByTenantIdAndAssetIdOrderByCreatedAtDesc(tenantId, assetId);
        return rows.stream()
                .map(row -> PredictionResponse.from(row, parse(row.getScores())))
                .toList();
    }

    private List<Double> parse(String json) {
        try {
            return objectMapper.readValue(json, objectMapper.getTypeFactory()
                    .constructCollectionType(List.class, Double.class));
        } catch (JsonProcessingException malformed) {
            return List.of();
        }
    }
}
