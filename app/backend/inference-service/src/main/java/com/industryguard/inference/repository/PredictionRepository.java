package com.industryguard.inference.repository;

import com.industryguard.inference.domain.Prediction;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

/**
 * Predictions, always filtered by tenant.
 */
public interface PredictionRepository extends JpaRepository<Prediction, UUID> {

    List<Prediction> findByTenantIdOrderByCreatedAtDesc(UUID tenantId);

    List<Prediction> findByTenantIdAndAssetIdOrderByCreatedAtDesc(UUID tenantId, UUID assetId);
}
