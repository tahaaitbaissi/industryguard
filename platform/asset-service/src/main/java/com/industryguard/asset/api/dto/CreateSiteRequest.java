package com.industryguard.asset.api.dto;

import jakarta.validation.constraints.NotBlank;

/**
 * Site creation payload.
 */
public record CreateSiteRequest(@NotBlank String name, String country) {
}
