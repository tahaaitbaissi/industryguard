package com.industryguard.modelregistry.api.dto;

import com.industryguard.modelregistry.domain.ModelVersion;

import java.time.Instant;
import java.util.Map;
import java.util.UUID;

/**
 * Model version view.
 */
public record ModelVersionResponse(UUID id, String name, String version, String stage,
                                   String artifactChecksum, Map<String, Double> metrics,
                                   Instant createdAt, Instant promotedAt) {

    public static ModelVersionResponse from(ModelVersion model, Map<String, Double> metrics) {
        return new ModelVersionResponse(model.getId(), model.getName(), model.getVersion(),
                model.getStage().name(), model.getArtifactChecksum(), metrics,
                model.getCreatedAt(), model.getPromotedAt());
    }
}
