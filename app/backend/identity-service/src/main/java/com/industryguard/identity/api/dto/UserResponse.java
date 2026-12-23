package com.industryguard.identity.api.dto;

import java.util.UUID;

/**
 * User view returned by the API.
 */
public record UserResponse(UUID id, UUID tenantId, String email, String fullName,
                           String role, boolean active) {
}
