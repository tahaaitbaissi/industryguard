package com.industryguard.ingestion.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * URLs of the services called by ingestion.
 *
 * @param assetUrl     asset service base URL
 * @param inferenceUrl inference service base URL
 */
@ConfigurationProperties(prefix = "industryguard.services")
public record IngestionProperties(String assetUrl, String inferenceUrl) {
}
