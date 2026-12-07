package com.industryguard.identity.api.dto;

import com.industryguard.identity.domain.AppUser;

import java.util.UUID;

/**
 * User view returned by the API.
 */
public record UserResponse(UUID id, UUID tenantId, String email, String fullName,
                           String role, boolean active) {

    public static UserResponse from(AppUser user) {
        return new UserResponse(user.getId(), user.getTenantId(), user.getEmail(),
                user.getFullName(), user.getRole().name(), user.isActive());
    }
}
