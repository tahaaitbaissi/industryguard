package com.industryguard.modelregistry.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.industryguard.common.security.TenantContext;
import com.industryguard.modelregistry.api.dto.CreateModelRequest;
import com.industryguard.modelregistry.api.dto.ModelVersionResponse;
import com.industryguard.modelregistry.domain.ModelStage;
import com.industryguard.modelregistry.domain.ModelVersion;
import com.industryguard.modelregistry.repository.ModelVersionRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.Map;
import java.util.NoSuchElementException;
import java.util.UUID;

/**
 * Model version registration, staging and production promotion.
 */
@Service
public class ModelRegistryService {

    private final ModelVersionRepository models;
    private final ObjectMapper objectMapper;

    public ModelRegistryService(ModelVersionRepository models, ObjectMapper objectMapper) {
        this.models = models;
        this.objectMapper = objectMapper;
    }

    @Transactional
    public ModelVersionResponse create(CreateModelRequest request) {
        UUID tenantId = TenantContext.require();
        if (models.existsByTenantIdAndNameIgnoreCaseAndVersionIgnoreCase(
                tenantId, request.name(), request.version())) {
            throw new IllegalStateException("Model version already registered");
        }
        ModelVersion model = models.save(new ModelVersion(UUID.randomUUID(), tenantId,
                request.name(), request.version(), request.artifactChecksum(),
                serialize(request.metrics())));
        return toResponse(model);
    }

    @Transactional(readOnly = true)
    public List<ModelVersionResponse> list() {
        return models.findByTenantIdOrderByCreatedAtDesc(TenantContext.require()).stream()
                .map(this::toResponse)
                .toList();
    }

    /**
     * Resolves the single PRODUCTION version of a model name for the calling tenant.
     *
     * @throws IllegalArgumentException when the name is blank
     * @throws NoSuchElementException   when no production version exists
     */
    @Transactional(readOnly = true)
    public ModelVersionResponse production(String name) {
        if (name == null || name.isBlank()) {
            throw new IllegalArgumentException("name is required");
        }
        UUID tenantId = TenantContext.require();
        return models.findFirstByTenantIdAndNameIgnoreCaseAndStage(
                        tenantId, name.trim(), ModelStage.PRODUCTION)
                .map(this::toResponse)
                .orElseThrow(() -> new NoSuchElementException(
                        "No PRODUCTION model registered for name " + name));
    }

    @Transactional
    public ModelVersionResponse promote(UUID id) {
        UUID tenantId = TenantContext.require();
        ModelVersion model = models.findByIdAndTenantId(id, tenantId)
                .orElseThrow(() -> new NoSuchElementException("Model version not found"));

        models.findFirstByTenantIdAndNameIgnoreCaseAndStage(
                        tenantId, model.getName(), ModelStage.PRODUCTION)
                .filter(current -> !current.getId().equals(model.getId()))
                .ifPresent(ModelVersion::archive);

        if (model.getStage() == ModelStage.PRODUCTION) {
            throw new IllegalStateException("Model version is already in production");
        }
        model.promote();
        return toResponse(model);
    }

    private ModelVersionResponse toResponse(ModelVersion model) {
        return ModelVersionResponse.from(model, deserialize(model.getMetrics()));
    }

    private String serialize(Map<String, Double> metrics) {
        if (metrics == null || metrics.isEmpty()) {
            return "{}";
        }
        try {
            return objectMapper.writeValueAsString(metrics);
        } catch (JsonProcessingException impossible) {
            throw new IllegalStateException("Cannot serialize model metrics", impossible);
        }
    }

    private Map<String, Double> deserialize(String json) {
        if (json == null || json.isBlank()) {
            return Map.of();
        }
        try {
            return objectMapper.readValue(json, new TypeReference<>() {
            });
        } catch (JsonProcessingException malformed) {
            return Map.of();
        }
    }
}
