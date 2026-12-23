package com.industryguard.drift;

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
 * Base for drift tests: PostgreSQL container and a WireMock stand-in for ingestion.
 */
@SpringBootTest
@AutoConfigureMockMvc
@Testcontainers
abstract class AbstractIntegrationTest {

    static final String JWT_SECRET = "0123456789abcdef0123456789abcdef";

    static final WireMockServer INGESTION = new WireMockServer(options().dynamicPort());

    @Container
    @ServiceConnection
    static final PostgreSQLContainer<?> POSTGRES =
            new PostgreSQLContainer<>("postgres:16-alpine");

    @DynamicPropertySource
    static void properties(DynamicPropertyRegistry registry) {
        if (!INGESTION.isRunning()) {
            INGESTION.start();
        }
        registry.add("industryguard.security.secret", () -> JWT_SECRET);
        registry.add("industryguard.drift.ingestion-url", INGESTION::baseUrl);
    }
}
