package com.industryguard.inference.config;

import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

/**
 * HTTP client used to call the Python model.
 */
@Configuration
@EnableConfigurationProperties(MlProperties.class)
public class MlClientConfig {

    @Bean
    public RestClient mlRestClient(MlProperties properties) {
        SimpleClientHttpRequestFactory requestFactory = new SimpleClientHttpRequestFactory();
        requestFactory.setConnectTimeout(5_000);
        requestFactory.setReadTimeout(60_000);
        return RestClient.builder()
                .baseUrl(properties.baseUrl() == null ? "http://localhost:8123" : properties.baseUrl())
                .requestFactory(requestFactory)
                .build();
    }
}
