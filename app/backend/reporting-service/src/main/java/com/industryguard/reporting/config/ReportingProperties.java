package com.industryguard.reporting.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Downstream service URLs used by the report.
 *
 * @param alertUrl       alert service
 * @param ingestionUrl   ingestion service
 * @param assetUrl       asset service
 * @param maintenanceUrl maintenance service
 */
@ConfigurationProperties(prefix = "industryguard.services")
public record ReportingProperties(String alertUrl, String ingestionUrl, String assetUrl,
                                  String maintenanceUrl) {
}
