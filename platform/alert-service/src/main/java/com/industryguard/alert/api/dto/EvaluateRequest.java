package com.industryguard.alert.api.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.util.UUID;

/**
 * Prediction evaluation payload, posted by the inference service.
 */
public record EvaluateRequest(@NotNull UUID assetId,
                              @NotNull UUID predictionId,
                              @NotBlank String label,
                              double confidence) {
}
