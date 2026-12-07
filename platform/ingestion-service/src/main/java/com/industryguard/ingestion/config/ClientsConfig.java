package com.industryguard.ingestion.config;

import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

/**
 * HTTP/1.1 clients for the asset and inference services.
 */
@Configuration
@EnableConfigurationProperties(IngestionProperties.class)
public class ClientsConfig {

    @Bean
    @Qualifier("assetRestClient")
    public RestClient assetRestClient(IngestionProperties properties) {
        return client(properties.assetUrl() == null ? "http://localhost:9082" : properties.assetUrl());
    }

    @Bean
    @Qualifier("inferenceRestClient")
    public RestClient inferenceRestClient(IngestionProperties properties) {
        return client(properties.inferenceUrl() == null ? "http://localhost:9084" : properties.inferenceUrl());
    }

    private RestClient client(String baseUrl) {
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(5_000);
        factory.setReadTimeout(60_000);
        return RestClient.builder().baseUrl(baseUrl).requestFactory(factory).build();
    }
}
