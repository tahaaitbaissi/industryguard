package com.industryguard.maintenance.config;

import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

/**
 * HTTP/1.1 client for the alert service.
 */
@Configuration
@EnableConfigurationProperties(MaintenanceProperties.class)
public class ClientsConfig {

    @Bean
    @Qualifier("alertRestClient")
    public RestClient alertRestClient(MaintenanceProperties properties) {
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(5_000);
        factory.setReadTimeout(10_000);
        return RestClient.builder()
                .baseUrl(properties.alertUrl() == null ? "http://localhost:9085" : properties.alertUrl())
                .requestFactory(factory)
                .build();
    }
}
