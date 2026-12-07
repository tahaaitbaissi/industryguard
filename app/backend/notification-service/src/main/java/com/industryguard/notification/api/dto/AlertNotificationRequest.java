package com.industryguard.notification.api.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.util.UUID;

/**
 * Alert fan-out payload.
 */
public record AlertNotificationRequest(@NotNull UUID alertId,
                                      UUID assetId,
                                      @NotBlank String severity,
                                      @NotBlank String message) {
}
