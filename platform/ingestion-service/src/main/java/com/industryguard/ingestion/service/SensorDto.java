package com.industryguard.ingestion.service;

import java.util.UUID;

/**
 * Sensor view returned by the asset service.
 */
public record SensorDto(UUID id, UUID assetId, String code) {
}
