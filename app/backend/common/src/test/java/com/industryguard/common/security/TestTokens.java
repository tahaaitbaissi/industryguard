package com.industryguard.common.security;

import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.JWSHeader;
import com.nimbusds.jose.crypto.RSASSASigner;
import com.nimbusds.jwt.JWTClaimsSet;
import com.nimbusds.jwt.SignedJWT;

import java.nio.charset.StandardCharsets;
import java.security.KeyFactory;
import java.security.PrivateKey;
import java.security.spec.PKCS8EncodedKeySpec;
import java.time.Instant;
import java.util.Base64;
import java.util.Date;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Test-only RS256 token issuer matching the Keycloak claim layout.
 *
 * <p>Services under test validate tokens with
 * {@code classpath:industryguard-test-public.pem} (configured through
 * {@code industryguard.security.public-key-location}); the matching
 * private key ships only in the common test-jar. No production artifact contains it.</p>
 */
public final class TestTokens {

    public static final String PUBLIC_KEY_LOCATION = "classpath:industryguard-test-public.pem";

    private static final RSASSASigner SIGNER = new RSASSASigner(loadPrivateKey());

    private TestTokens() {
    }

    /**
     * Issues a short-lived RS256 access token carrying a tenant claim and Keycloak realm
     * roles, mirroring what the Keycloak realm emits for the platform.
     */
    public static String issue(UUID userId, UUID tenantId, String email, String role,
                               String fullName) {
        try {
            Instant now = Instant.now();
            JWTClaimsSet claims = new JWTClaimsSet.Builder()
                    .subject(userId.toString())
                    .claim("tenant", tenantId.toString())
                    .claim("email", email)
                    .claim("name", fullName)
                    .claim("realm_access", Map.of("roles",
                            List.of("default-roles-industryguard", role)))
                    .issueTime(Date.from(now))
                    .expirationTime(Date.from(now.plusSeconds(900)))
                    .build();
            SignedJWT jwt = new SignedJWT(new JWSHeader(JWSAlgorithm.RS256), claims);
            jwt.sign(SIGNER);
            return jwt.serialize();
        } catch (Exception failure) {
            throw new IllegalStateException("Cannot issue test token", failure);
        }
    }

    private static PrivateKey loadPrivateKey() {
        try (var stream = TestTokens.class
                .getResourceAsStream("/industryguard-test-private.pem")) {
            if (stream == null) {
                throw new IllegalStateException("Missing industryguard-test-private.pem");
            }
            String pem = new String(stream.readAllBytes(), StandardCharsets.UTF_8);
            String base64 = pem
                    .replaceAll("-----BEGIN (.*)-----", "")
                    .replaceAll("-----END (.*)-----", "")
                    .replaceAll("\\s", "");
            byte[] der = Base64.getDecoder().decode(base64);
            return KeyFactory.getInstance("RSA")
                    .generatePrivate(new PKCS8EncodedKeySpec(der));
        } catch (Exception failure) {
            throw new IllegalStateException("Cannot load test signing key", failure);
        }
    }
}
