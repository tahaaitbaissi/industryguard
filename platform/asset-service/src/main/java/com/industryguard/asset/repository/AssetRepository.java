package com.industryguard.asset.repository;

import com.industryguard.asset.domain.Asset;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

/**
 * Assets, always filtered by tenant.
 */
public interface AssetRepository extends JpaRepository<Asset, UUID> {

    List<Asset> findByTenantIdAndActiveTrueOrderByCode(UUID tenantId);

    Optional<Asset> findByIdAndTenantId(UUID id, UUID tenantId);

    boolean existsByTenantIdAndCodeIgnoreCase(UUID tenantId, String code);
}
