package com.industryguard.modelregistry.api.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;

import java.util.Map;

/**
 * Model version registration payload.
 */
public record CreateModelRequest(
        @NotBlank String name,
        @NotBlank String version,
        @NotBlank
        @Pattern(regexp = "^[a-fA-F0-9]{64}$", message = "must be a 64-character SHA-256 digest")
        String artifactChecksum,
        Map<String, Double> metrics) {
}
