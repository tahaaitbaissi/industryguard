package com.industryguard.identity.api.dto;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;

/**
 * Login payload.
 */
public record LoginRequest(@Email @NotBlank String email, @NotBlank String password) {
}
