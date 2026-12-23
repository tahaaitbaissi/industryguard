package com.industryguard.inference.api.dto;

import com.industryguard.inference.domain.Prediction;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

/**
 * Stored prediction view.
 */
public record PredictionResponse(UUID id, UUID assetId, String label, double confidence,
                                 List<Double> scores, String modelName, String modelVersion,
                                 Instant createdAt) {

    public static PredictionResponse from(Prediction prediction, List<Double> scores) {
        return new PredictionResponse(prediction.getId(), prediction.getAssetId(),
                prediction.getLabel(), prediction.getConfidence(), scores,
                prediction.getModelName(), prediction.getModelVersion(),
                prediction.getCreatedAt());
    }
}
