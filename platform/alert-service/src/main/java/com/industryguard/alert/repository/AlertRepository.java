package com.industryguard.alert.repository;

import com.industryguard.alert.domain.Alert;
import com.industryguard.alert.domain.AlertStatus;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Collection;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

/**
 * Alerts, always filtered by tenant.
 */
public interface AlertRepository extends JpaRepository<Alert, UUID> {

    List<Alert> findByTenantIdOrderByTriggeredAtDesc(UUID tenantId);

    List<Alert> findByTenantIdAndStatusOrderByTriggeredAtDesc(UUID tenantId, AlertStatus status);

    boolean existsByTenantIdAndRuleIdAndAssetIdAndStatusIn(
            UUID tenantId, UUID ruleId, UUID assetId, Collection<AlertStatus> statuses);

    Optional<Alert> findByIdAndTenantId(UUID id, UUID tenantId);
}
