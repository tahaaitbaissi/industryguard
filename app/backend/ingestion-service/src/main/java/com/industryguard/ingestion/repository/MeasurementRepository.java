package com.industryguard.ingestion.repository;

import com.industryguard.ingestion.domain.Measurement;
import org.springframework.data.jpa.repository.JpaRepository;

import java.time.Instant;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

/**
 * Measurements, always filtered by tenant at the service layer.
 */
public interface MeasurementRepository extends JpaRepository<Measurement, UUID> {

    Optional<Measurement> findByTenantIdAndSensorIdAndCapturedAtAndChecksum(
            UUID tenantId, UUID sensorId, Instant capturedAt, String checksum);

    Optional<Measurement> findByIdAndTenantId(UUID id, UUID tenantId);

    List<Measurement> findByTenantIdOrderByCreatedAtDesc(UUID tenantId);
}
