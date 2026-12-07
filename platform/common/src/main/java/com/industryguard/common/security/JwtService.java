package com.industryguard.common.security;

import io.jsonwebtoken.Claims;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import org.springframework.stereotype.Component;

import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.Instant;
import java.util.Date;
import java.util.UUID;

/**
 * Issues and verifies the platform JWT.
 *
 * <p>The token carries the user id ({@code sub}), the tenant id ({@code tenant}), the
 * email, the role and the display name. Every service verifies it locally with the shared
 * secret, so no network call is needed to authorise a request.</p>
 */
@Component
public class JwtService {

    private final SecretKey key;
    private final Duration accessTtl;

    public JwtService(JwtProperties properties) {
        if (properties.secret() == null || properties.secret().length() < 32) {
            throw new IllegalStateException(
                    "industryguard.security.secret must contain at least 32 characters");
        }
        this.key = Keys.hmacShaKeyFor(properties.secret().getBytes(StandardCharsets.UTF_8));
        this.accessTtl = properties.accessTtl() == null ? Duration.ofMinutes(15) : properties.accessTtl();
    }

    /**
     * Builds a signed access token.
     *
     * @return the compact JWT
     */
    public String issue(UUID userId, UUID tenantId, String email, String role, String fullName) {
        Instant now = Instant.now();
        return Jwts.builder()
                .subject(userId.toString())
                .claim("tenant", tenantId.toString())
                .claim("email", email)
                .claim("role", role)
                .claim("name", fullName)
                .issuedAt(Date.from(now))
                .expiration(Date.from(now.plus(accessTtl)))
                .signWith(key)
                .compact();
    }

    /**
     * Verifies the signature and the expiry.
     *
     * @throws io.jsonwebtoken.JwtException when the token is invalid or expired
     */
    public Claims verify(String token) {
        return Jwts.parser()
                .verifyWith(key)
                .build()
                .parseSignedClaims(token)
                .getPayload();
    }

    /** Token lifetime in seconds, used by the login response. */
    public long accessTtlSeconds() {
        return accessTtl.toSeconds();
    }
}
