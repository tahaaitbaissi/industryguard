package com.industryguard.asset.api.dto;

import com.industryguard.asset.domain.Sensor;

import java.util.UUID;

/**
 * Sensor view.
 */
public record SensorResponse(UUID id, UUID assetId, String code, String kind,
                             String unit, Integer samplingRateHz, boolean active) {

    public static SensorResponse from(Sensor sensor) {
        return new SensorResponse(sensor.getId(), sensor.getAssetId(), sensor.getCode(),
                sensor.getKind(), sensor.getUnit(), sensor.getSamplingRateHz(), sensor.isActive());
    }
}
