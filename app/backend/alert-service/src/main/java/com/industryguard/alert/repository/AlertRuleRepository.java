package com.industryguard.alert.repository;

import com.industryguard.alert.domain.AlertRule;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

/**
 * Alert rules, always filtered by tenant.
 */
public interface AlertRuleRepository extends JpaRepository<AlertRule, UUID> {

    List<AlertRule> findByTenantIdOrderByCreatedAtDesc(UUID tenantId);

    List<AlertRule> findByTenantIdAndAssetIdAndActiveTrue(UUID tenantId, UUID assetId);

    Optional<AlertRule> findByIdAndTenantId(UUID id, UUID tenantId);
}
