package com.industryguard.reporting.config;

import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

/**
 * HTTP/1.1 clients for the services aggregated by the report.
 */
@Configuration
@EnableConfigurationProperties(ReportingProperties.class)
public class ClientsConfig {

    @Bean
    @Qualifier("alertRestClient")
    public RestClient alertRestClient(ReportingProperties properties) {
        return client(properties.alertUrl() == null ? "http://localhost:9085" : properties.alertUrl());
    }

    @Bean
    @Qualifier("ingestionRestClient")
    public RestClient ingestionRestClient(ReportingProperties properties) {
        return client(properties.ingestionUrl() == null ? "http://localhost:9083" : properties.ingestionUrl());
    }

    @Bean
    @Qualifier("assetRestClient")
    public RestClient assetRestClient(ReportingProperties properties) {
        return client(properties.assetUrl() == null ? "http://localhost:9082" : properties.assetUrl());
    }

    @Bean
    @Qualifier("maintenanceRestClient")
    public RestClient maintenanceRestClient(ReportingProperties properties) {
        return client(properties.maintenanceUrl() == null ? "http://localhost:9086" : properties.maintenanceUrl());
    }

    private RestClient client(String baseUrl) {
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(5_000);
        factory.setReadTimeout(10_000);
        return RestClient.builder().baseUrl(baseUrl).requestFactory(factory).build();
    }
}
