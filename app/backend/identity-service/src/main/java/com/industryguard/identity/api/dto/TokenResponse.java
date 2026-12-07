package com.industryguard.identity.api.dto;

import java.util.UUID;

/**
 * Login response: the signed token and the caller identity.
 */
public record TokenResponse(String accessToken, String tokenType, long expiresIn,
                            UUID userId, UUID tenantId, String role, String fullName) {
}
