package com.industryguard.reporting;

import com.github.tomakehurst.wiremock.WireMockServer;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

import com.industryguard.common.security.TestTokens;
import static com.github.tomakehurst.wiremock.core.WireMockConfiguration.options;

/**
 * Base for reporting tests: the downstream services are WireMock.
 */
@SpringBootTest
@AutoConfigureMockMvc
abstract class AbstractIntegrationTest {


    static final WireMockServer SERVICES = new WireMockServer(options().dynamicPort());

    @DynamicPropertySource
    static void properties(DynamicPropertyRegistry registry) {
        if (!SERVICES.isRunning()) {
            SERVICES.start();
        }
        registry.add("industryguard.security.public-key-location",
                () -> TestTokens.PUBLIC_KEY_LOCATION);
        registry.add("industryguard.services.alert-url", SERVICES::baseUrl);
        registry.add("industryguard.services.ingestion-url", SERVICES::baseUrl);
        registry.add("industryguard.services.asset-url", SERVICES::baseUrl);
        registry.add("industryguard.services.maintenance-url", SERVICES::baseUrl);
    }
}
