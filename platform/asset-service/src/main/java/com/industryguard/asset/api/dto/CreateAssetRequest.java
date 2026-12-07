package com.industryguard.asset.api.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.util.UUID;

/**
 * Asset creation payload.
 */
public record CreateAssetRequest(@NotNull UUID siteId, @NotBlank String code,
                                 @NotBlank String name, String category,
                                 String criticality) {
}
