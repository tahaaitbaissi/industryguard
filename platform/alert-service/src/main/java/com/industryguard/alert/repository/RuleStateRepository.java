package com.industryguard.alert.repository;

import com.industryguard.alert.domain.RuleState;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;
import java.util.UUID;

/**
 * Consecutive-anomaly counters.
 */
public interface RuleStateRepository extends JpaRepository<RuleState, UUID> {

    Optional<RuleState> findByTenantIdAndRuleIdAndAssetId(UUID tenantId, UUID ruleId, UUID assetId);
}
