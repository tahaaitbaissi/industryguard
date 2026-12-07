package com.industryguard.asset.api.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.util.UUID;

/**
 * Sensor creation payload.
 */
public record CreateSensorRequest(@NotNull UUID assetId, @NotBlank String code,
                                  @NotBlank String kind, String unit,
                                  Integer samplingRateHz) {
}
