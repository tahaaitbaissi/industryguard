package com.industryguard.drift.repository;

import com.industryguard.drift.domain.DriftReport;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

/**
 * Persisted drift reports, always filtered by tenant.
 */
public interface DriftReportRepository extends JpaRepository<DriftReport, UUID> {

    List<DriftReport> findByTenantIdOrderByGeneratedAtDesc(UUID tenantId);

    List<DriftReport> findByTenantIdAndAssetIdOrderByGeneratedAtDesc(UUID tenantId, UUID assetId);
}
