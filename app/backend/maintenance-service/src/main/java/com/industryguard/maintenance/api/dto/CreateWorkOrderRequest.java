package com.industryguard.maintenance.api.dto;

import com.industryguard.maintenance.domain.Priority;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.util.UUID;

/**
 * Work-order creation payload.
 */
public record CreateWorkOrderRequest(@NotNull UUID alertId,
                                    @NotBlank String title,
                                    String description,
                                    String assignee,
                                    @NotNull Priority priority) {
}
