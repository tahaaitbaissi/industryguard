package com.industryguard.alert.api.dto;

import com.industryguard.alert.domain.Severity;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.util.UUID;

/**
 * Rule creation payload.
 */
public record CreateRuleRequest(@NotBlank String name,
                                @NotNull UUID assetId,
                                @NotNull Severity severity,
                                @Min(1) int consecutiveThreshold,
                                String anomalyLabel) {
}
