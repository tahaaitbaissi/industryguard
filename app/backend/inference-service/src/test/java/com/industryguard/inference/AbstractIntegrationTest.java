package com.industryguard.inference;

import com.github.tomakehurst.wiremock.WireMockServer;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;

import com.industryguard.common.security.TestTokens;
import static com.github.tomakehurst.wiremock.core.WireMockConfiguration.options;

/**
 * Base for inference tests: PostgreSQL container, WindMock stand-ins for the Python model
 * and the model registry, and a mocked Kafka template used by the outbox relay tests.
 */
@SpringBootTest
@AutoConfigureMockMvc
@Testcontainers
abstract class AbstractIntegrationTest {


    static final WireMockServer ML = new WireMockServer(options().dynamicPort());

    static final WireMockServer REGISTRY = new WireMockServer(options().dynamicPort());

    @MockBean
    protected KafkaTemplate<Object, Object> kafka;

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
        registry.add("industryguard.security.public-key-location",
                () -> TestTokens.PUBLIC_KEY_LOCATION);
        registry.add("industryguard.ml.base-url", ML::baseUrl);
        registry.add("industryguard.registry.base-url", REGISTRY::baseUrl);
        registry.add("industryguard.registry.model-name", () -> "industryguard-cnn");
        // Keep the scheduled relay from firing during tests; tests call relayPending().
        registry.add("industryguard.outbox.poll-interval", () -> "3600000");
        registry.add("industryguard.outbox.initial-delay", () -> "3600000");
    }
}
