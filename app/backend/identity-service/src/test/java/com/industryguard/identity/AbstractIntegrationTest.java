package com.industryguard.identity;

import com.github.tomakehurst.wiremock.WireMockServer;
import com.industryguard.common.security.TestTokens;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

import static com.github.tomakehurst.wiremock.core.WireMockConfiguration.options;

/**
 * Base for identity tests: Keycloak is a WireMock stand-in and tokens are validated with
 * the test RSA public key (no local self-signed token is accepted by production code).
 */
@SpringBootTest
@AutoConfigureMockMvc
abstract class AbstractIntegrationTest {

    static final WireMockServer KEYCLOAK = new WireMockServer(options().dynamicPort());

    @DynamicPropertySource
    static void properties(DynamicPropertyRegistry registry) {
        if (!KEYCLOAK.isRunning()) {
            KEYCLOAK.start();
        }
        registry.add("industryguard.security.public-key-location",
                () -> TestTokens.PUBLIC_KEY_LOCATION);
        registry.add("industryguard.keycloak.base-url", KEYCLOAK::baseUrl);
        registry.add("industryguard.keycloak.realm", () -> "industryguard");
        registry.add("industryguard.keycloak.client-id", () -> "industryguard-api");
        registry.add("industryguard.keycloak.admin-username", () -> "admin");
        registry.add("industryguard.keycloak.admin-password", () -> "admin");
    }
}
