package com.industryguard.notification;

import com.github.tomakehurst.wiremock.WireMockServer;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.kafka.KafkaContainer;
import org.testcontainers.utility.DockerImageName;

import com.industryguard.common.security.TestTokens;
import static com.github.tomakehurst.wiremock.core.WireMockConfiguration.options;

/**
 * Base for notification tests: PostgreSQL, Kafka, and a WireMock webhook receiver.
 */
@SpringBootTest
@AutoConfigureMockMvc
@Testcontainers
abstract class AbstractIntegrationTest {


    static final WireMockServer WEBHOOKS = new WireMockServer(options().dynamicPort());

    @Container
    @ServiceConnection
    static final PostgreSQLContainer<?> POSTGRES =
            new PostgreSQLContainer<>("postgres:16-alpine");

    @Container
    static final KafkaContainer KAFKA =
            new KafkaContainer(DockerImageName.parse("apache/kafka:3.8.0"));

    @DynamicPropertySource
    static void properties(DynamicPropertyRegistry registry) {
        if (!WEBHOOKS.isRunning()) {
            WEBHOOKS.start();
        }
        if (!KAFKA.isRunning()) {
            KAFKA.start();
        }
        registry.add("industryguard.security.public-key-location",
                () -> TestTokens.PUBLIC_KEY_LOCATION);
        registry.add("industryguard.notifications.webhook-urls[0]",
                () -> WEBHOOKS.baseUrl() + "/hook-a");
        registry.add("industryguard.notifications.webhook-urls[1]",
                () -> WEBHOOKS.baseUrl() + "/hook-b");
        registry.add("spring.kafka.bootstrap-servers", KAFKA::getBootstrapServers);
        registry.add("spring.kafka.producer.value-serializer",
                () -> "org.springframework.kafka.support.serializer.JsonSerializer");
    }
}
