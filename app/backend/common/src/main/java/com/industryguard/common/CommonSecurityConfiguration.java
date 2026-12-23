package com.industryguard.common;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnMissingBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.io.ResourceLoader;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.jwt.JwtValidators;
import org.springframework.security.oauth2.jwt.NimbusJwtDecoder;
import org.springframework.util.StringUtils;

import java.nio.charset.StandardCharsets;
import java.security.KeyFactory;
import java.security.interfaces.RSAPublicKey;
import java.security.spec.X509EncodedKeySpec;
import java.util.Base64;

/**
 * Builds the shared {@link JwtDecoder} used by every service.
 *
 * <p>Production validates Keycloak-issued RS256 tokens against the realm JWK set
 * ({@code industryguard.security.jwk-set-uri}, optionally enforcing the issuer via
 * {@code industryguard.security.issuer}). Tests point
 * {@code industryguard.security.public-key-location} at a local PEM public key instead,
 * so the same decoder bean is exercised without a running Keycloak.</p>
 */
@Configuration
public class CommonSecurityConfiguration {

    @Bean
    @ConditionalOnMissingBean(JwtDecoder.class)
    public JwtDecoder jwtDecoder(
            @Value("${industryguard.security.jwk-set-uri:http://localhost:8090/realms/industryguard/protocol/openid-connect/certs}")
            String jwkSetUri,
            @Value("${industryguard.security.public-key-location:}") String publicKeyLocation,
            @Value("${industryguard.security.issuer:}") String issuer,
            ResourceLoader resourceLoader) {
        NimbusJwtDecoder decoder;
        if (StringUtils.hasText(publicKeyLocation)) {
            try (var stream = resourceLoader.getResource(publicKeyLocation).getInputStream()) {
                String pem = new String(stream.readAllBytes(), StandardCharsets.UTF_8);
                String base64 = pem
                        .replaceAll("-----BEGIN (.*)-----", "")
                        .replaceAll("-----END (.*)-----", "")
                        .replaceAll("\\s", "");
                byte[] der = Base64.getDecoder().decode(base64);
                RSAPublicKey key = (RSAPublicKey) KeyFactory.getInstance("RSA")
                        .generatePublic(new X509EncodedKeySpec(der));
                decoder = NimbusJwtDecoder.withPublicKey(key).build();
            } catch (Exception failure) {
                throw new IllegalStateException(
                        "Cannot load public key " + publicKeyLocation, failure);
            }
        } else {
            decoder = NimbusJwtDecoder.withJwkSetUri(jwkSetUri).build();
        }
        if (StringUtils.hasText(issuer)) {
            decoder.setJwtValidator(JwtValidators.createDefaultWithIssuer(issuer));
        }
        return decoder;
    }
}
