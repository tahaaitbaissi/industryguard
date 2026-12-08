package com.industryguard.maintenance.api.dto;

import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;

/**
 * Spare part consumed by a work order.
 */
public record SparePartRequest(@NotBlank String sku, @Min(1) int quantity) {
}
