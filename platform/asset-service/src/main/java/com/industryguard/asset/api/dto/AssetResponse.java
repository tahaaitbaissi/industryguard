package com.industryguard.asset.api.dto;

import com.industryguard.asset.domain.Asset;

import java.util.UUID;

/**
 * Asset view.
 */
public record AssetResponse(UUID id, UUID siteId, String code, String name,
                            String category, String criticality, boolean active) {

    public static AssetResponse from(Asset asset) {
        return new AssetResponse(asset.getId(), asset.getSiteId(), asset.getCode(),
                asset.getName(), asset.getCategory(), asset.getCriticality(), asset.isActive());
    }
}
