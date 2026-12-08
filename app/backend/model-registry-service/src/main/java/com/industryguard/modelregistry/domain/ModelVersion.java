package com.industryguard.modelregistry.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.time.Instant;
import java.util.UUID;

/**
 * One version of a model artifact, with its evaluation metrics and SHA-256 checksum.
 */
@Entity
@Table(name = "model_versions")
public class ModelVersion {

    @Id
    private UUID id;

    @Column(name = "tenant_id", nullable = false)
    private UUID tenantId;

    @Column(nullable = false, length = 160)
    private String name;

    @Column(nullable = false, length = 64)
    private String version;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 24)
    private ModelStage stage = ModelStage.STAGING;

    @Column(name = "artifact_checksum", nullable = false, length = 64)
    private String artifactChecksum;

    @Column(columnDefinition = "text")
    private String metrics;

    @Column(name = "created_at", nullable = false)
    private Instant createdAt = Instant.now();

    @Column(name = "promoted_at")
    private Instant promotedAt;

    protected ModelVersion() {
    }

    public ModelVersion(UUID id, UUID tenantId, String name, String version,
                        String artifactChecksum, String metrics) {
        this.id = id;
        this.tenantId = tenantId;
        this.name = name;
        this.version = version;
        this.artifactChecksum = artifactChecksum;
        this.metrics = metrics;
    }

    public void promote() {
        if (stage == ModelStage.PRODUCTION) {
            throw new IllegalStateException("Model version is already in production");
        }
        stage = ModelStage.PRODUCTION;
        promotedAt = Instant.now();
    }

    public void archive() {
        if (stage == ModelStage.ARCHIVED) {
            return;
        }
        stage = ModelStage.ARCHIVED;
    }

    public UUID getId() {
        return id;
    }

    public UUID getTenantId() {
        return tenantId;
    }

    public String getName() {
        return name;
    }

    public String getVersion() {
        return version;
    }

    public ModelStage getStage() {
        return stage;
    }

    public String getArtifactChecksum() {
        return artifactChecksum;
    }

    public String getMetrics() {
        return metrics;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }

    public Instant getPromotedAt() {
        return promotedAt;
    }
}
