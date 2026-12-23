package com.industryguard.drift.config;

import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

/**
 * HTTP/1.1 client for reading measurement windows from ingestion-service.
 */
@Configuration
@EnableConfigurationProperties(DriftProperties.class)
public class ClientsConfig {

    @Bean
    @Qualifier("ingestionRestClient")
    public RestClient ingestionRestClient(DriftProperties properties) {
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(5_000);
        factory.setReadTimeout(10_000);
        return RestClient.builder()
                .baseUrl(properties.ingestionUrl())
                .requestFactory(factory)
                .build();
    }
}
