package com.industryguard.asset.repository;

import com.industryguard.asset.domain.Sensor;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

/**
 * Sensors, always filtered by tenant.
 */
public interface SensorRepository extends JpaRepository<Sensor, UUID> {

    List<Sensor> findByTenantIdAndActiveTrueOrderByCode(UUID tenantId);

    Optional<Sensor> findByIdAndTenantId(UUID id, UUID tenantId);

    boolean existsByTenantIdAndCodeIgnoreCase(UUID tenantId, String code);
}
