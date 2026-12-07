package com.industryguard.maintenance.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Alert service endpoint used to validate work-order creation.
 *
 * @param alertUrl alert service base URL
 */
@ConfigurationProperties(prefix = "industryguard.services")
public record MaintenanceProperties(String alertUrl) {
}
