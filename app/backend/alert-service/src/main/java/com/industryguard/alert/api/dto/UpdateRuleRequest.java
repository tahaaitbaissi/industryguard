package com.industryguard.alert.api.dto;

import com.industryguard.alert.domain.Severity;
import jakarta.validation.constraints.Min;

/**
 * Partial rule update payload. Omitted (null) fields keep their current value.
 */
public record UpdateRuleRequest(String name,
                                Severity severity,
                                @Min(1) Integer consecutiveThreshold,
                                String anomalyLabel) {
}

