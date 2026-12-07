package com.industryguard.ingestion;

import com.github.tomakehurst.wiremock.WireMockServer;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;

import static com.github.tomakehurst.wiremock.core.WireMockConfiguration.options;

/**
 * Base for ingestion tests: PostgreSQL and one WireMock server standing in for the asset
 * and inference services.
 */
@SpringBootTest
@AutoConfigureMockMvc
@Testcontainers
abstract class AbstractIntegrationTest {

    static final String JWT_SECRET = "0123456789abcdef0123456789abcdef";

    static final WireMockServer SERVICES = new WireMockServer(options().dynamicPort());

    @Container
    @ServiceConnection
    static final PostgreSQLContainer<?> POSTGRES =
            new PostgreSQLContainer<>("postgres:16-alpine");

    @DynamicPropertySource
    static void properties(DynamicPropertyRegistry registry) {
        if (!SERVICES.isRunning()) {
            SERVICES.start();
        }
        registry.add("industryguard.security.secret", () -> JWT_SECRET);
        registry.add("industryguard.services.asset-url", SERVICES::baseUrl);
        registry.add("industryguard.services.inference-url", SERVICES::baseUrl);
    }
}
