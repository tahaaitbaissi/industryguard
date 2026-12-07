package com.industryguard.inference.api.dto;

import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;

import java.util.List;
import java.util.UUID;

/**
 * Prediction request: one window for one asset.
 */
public record PredictRequest(@NotNull UUID assetId, @NotEmpty List<Double> window) {
}
