package com.industryguard.inference;

import com.github.tomakehurst.wiremock.WireMockServer;
import com.industryguard.inference.service.PredictionPublisher;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;

import static com.github.tomakehurst.wiremock.core.WireMockConfiguration.options;

/**
 * Base for inference tests: PostgreSQL container and a WireMock stand-in for the Python model.
 */
@SpringBootTest
@AutoConfigureMockMvc
@Testcontainers
abstract class AbstractIntegrationTest {

    static final String JWT_SECRET = "0123456789abcdef0123456789abcdef";

    static final WireMockServer ML = new WireMockServer(options().dynamicPort());

    static final WireMockServer REGISTRY = new WireMockServer(options().dynamicPort());

    @MockBean
    protected PredictionPublisher predictionPublisher;

    @Container
    @ServiceConnection
    static final PostgreSQLContainer<?> POSTGRES =
            new PostgreSQLContainer<>("postgres:16-alpine");

    @DynamicPropertySource
    static void properties(DynamicPropertyRegistry registry) {
        if (!ML.isRunning()) {
            ML.start();
        }
        if (!REGISTRY.isRunning()) {
            REGISTRY.start();
        }
        registry.add("industryguard.security.secret", () -> JWT_SECRET);
        registry.add("industryguard.ml.base-url", ML::baseUrl);
        registry.add("industryguard.registry.base-url", REGISTRY::baseUrl);
        registry.add("industryguard.registry.model-name", () -> "industryguard-cnn");
    }
}
