package com.industryguard.maintenance.api.dto;

import com.industryguard.maintenance.domain.Verdict;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.util.List;

/**
 * Required technician feedback when closing a work order.
 */
public record CompleteWorkOrderRequest(@NotNull Verdict verdict,
                                       @NotBlank String rootCause,
                                       @NotBlank String confirmedLabel,
                                       String notes,
                                       List<@Valid SparePartRequest> spareParts) {
}
