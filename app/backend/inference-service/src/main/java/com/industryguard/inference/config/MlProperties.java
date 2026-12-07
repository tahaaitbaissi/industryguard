package com.industryguard.inference.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Python model endpoint.
 *
 * @param baseUrl base URL of the FastAPI service (for example http://localhost:8123)
 */
@ConfigurationProperties(prefix = "industryguard.ml")
public record MlProperties(String baseUrl) {
}
