package com.industryguard.asset.repository;

import com.industryguard.asset.domain.Site;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

/**
 * Sites, always filtered by tenant.
 */
public interface SiteRepository extends JpaRepository<Site, UUID> {

    List<Site> findByTenantIdAndActiveTrueOrderByName(UUID tenantId);

    Optional<Site> findByIdAndTenantId(UUID id, UUID tenantId);
}
