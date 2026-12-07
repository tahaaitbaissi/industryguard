package com.industryguard.asset.api.dto;

import com.industryguard.asset.domain.Site;

import java.util.UUID;

/**
 * Site view.
 */
public record SiteResponse(UUID id, String name, String country, boolean active) {

    public static SiteResponse from(Site site) {
        return new SiteResponse(site.getId(), site.getName(), site.getCountry(), site.isActive());
    }
}
