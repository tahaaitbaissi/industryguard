package com.industryguard.inference.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * URLs of the services called by inference.
 *
 * @param alertUrl alert service base URL
 */
@ConfigurationProperties(prefix = "industryguard.services")
public record AlertProperties(String alertUrl) {
}
