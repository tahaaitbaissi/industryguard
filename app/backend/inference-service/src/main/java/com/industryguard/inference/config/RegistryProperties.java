package com.industryguard.inference.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Model registry endpoint and the logical model name served by this deployment.
 *
 * @param baseUrl   base URL of the model-registry service
 * @param modelName logical model name whose PRODUCTION version is served
 */
@ConfigurationProperties(prefix = "industryguard.registry")
public record RegistryProperties(String baseUrl, String modelName) {

    public static final String DEFAULT_MODEL_NAME = "industryguard-cnn";
    public static final String DEFAULT_BASE_URL = "http://localhost:9089";

    public RegistryProperties {
        if (baseUrl == null || baseUrl.isBlank()) {
            baseUrl = DEFAULT_BASE_URL;
        }
        if (modelName == null || modelName.isBlank()) {
            modelName = DEFAULT_MODEL_NAME;
        }
    }
}
