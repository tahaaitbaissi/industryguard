package com.industryguard.identity.api.dto;

import com.industryguard.identity.domain.Role;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

/**
 * User creation payload (ADMIN only).
 */
public record CreateUserRequest(@Email @NotBlank String email,
                                @NotBlank @Size(min = 8, max = 100) String password,
                                @NotBlank String fullName,
                                @NotNull Role role) {
}
