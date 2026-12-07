package com.industryguard.common.security;

import org.springframework.boot.context.properties.ConfigurationProperties;

import java.time.Duration;

/**
 * Security settings shared by every service.
 *
 * @param secret    HMAC secret, at least 32 characters
 * @param accessTtl access-token lifetime (default 15 minutes)
 */
@ConfigurationProperties(prefix = "industryguard.security")
public record JwtProperties(String secret, Duration accessTtl) {
}
