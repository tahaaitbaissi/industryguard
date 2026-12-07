package com.industryguard.maintenance.service;

import java.util.UUID;

/**
 * Alert view returned by the alert service.
 */
public record AlertDto(UUID id, UUID assetId, String status) {
}
