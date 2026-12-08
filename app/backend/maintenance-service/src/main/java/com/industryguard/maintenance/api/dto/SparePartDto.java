package com.industryguard.maintenance.api.dto;

/**
 * Spare part returned by the API.
 */
public record SparePartDto(String sku, int quantity) {
}
