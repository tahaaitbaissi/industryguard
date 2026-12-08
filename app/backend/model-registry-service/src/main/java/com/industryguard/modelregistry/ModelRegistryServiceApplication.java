package com.industryguard.modelregistry;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Model registry service: model versions, stages and promotion.
 */
@SpringBootApplication(scanBasePackages = "com.industryguard")
public class ModelRegistryServiceApplication {

    public static void main(String[] args) {
        SpringApplication.run(ModelRegistryServiceApplication.class, args);
    }
}
