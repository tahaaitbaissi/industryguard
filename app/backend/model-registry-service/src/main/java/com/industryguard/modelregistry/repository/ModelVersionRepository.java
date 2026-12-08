package com.industryguard.modelregistry.repository;

import com.industryguard.modelregistry.domain.ModelStage;
import com.industryguard.modelregistry.domain.ModelVersion;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

/**
 * Model versions, always filtered by tenant.
 */
public interface ModelVersionRepository extends JpaRepository<ModelVersion, UUID> {

    List<ModelVersion> findByTenantIdOrderByCreatedAtDesc(UUID tenantId);

    Optional<ModelVersion> findByIdAndTenantId(UUID id, UUID tenantId);

    Optional<ModelVersion> findFirstByTenantIdAndNameIgnoreCaseAndStage(
            UUID tenantId, String name, ModelStage stage);

    boolean existsByTenantIdAndNameIgnoreCaseAndVersionIgnoreCase(
            UUID tenantId, String name, String version);
}
