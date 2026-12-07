package com.industryguard.inference.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.industryguard.common.security.TenantContext;
import com.industryguard.inference.api.dto.PredictionResponse;
import com.industryguard.inference.domain.Prediction;
import com.industryguard.inference.repository.PredictionRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

/**
 * Runs a prediction through the Python model and stores the result for the tenant.
 */
@Service
public class PredictionService {

    private final PredictionRepository predictions;
    private final MlClient mlClient;
    private final PredictionPublisher predictionPublisher;
    private final ObjectMapper objectMapper;

    public PredictionService(PredictionRepository predictions, MlClient mlClient,
                             PredictionPublisher predictionPublisher, ObjectMapper objectMapper) {
        this.predictions = predictions;
        this.mlClient = mlClient;
        this.predictionPublisher = predictionPublisher;
        this.objectMapper = objectMapper;
    }

    @Transactional
    public PredictionResponse predict(UUID assetId, List<Double> window) {
        UUID tenantId = TenantContext.require();
        MlClient.MlResult result = mlClient.predict(window);
        double confidence = result.scores().stream().mapToDouble(Double::doubleValue).max().orElse(0);
        String scoresJson;
        try {
            scoresJson = objectMapper.writeValueAsString(result.scores());
        } catch (JsonProcessingException impossible) {
            scoresJson = "[]";
        }
        Prediction prediction = predictions.save(new Prediction(UUID.randomUUID(), tenantId,
                assetId, "CLASS_" + result.cls(), confidence, scoresJson, "industryguard-cnn"));
        predictionPublisher.publish(new PredictionEvent(tenantId, assetId, prediction.getId(),
                prediction.getLabel(), prediction.getConfidence(), Instant.now()));
        return PredictionResponse.from(prediction, result.scores());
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
