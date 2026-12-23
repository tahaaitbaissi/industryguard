package com.industryguard.inference;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableScheduling;

/**
 * Inference service: bridges the platform to the Python ML service.
 */
@SpringBootApplication(scanBasePackages = "com.industryguard")
@EnableScheduling
public class InferenceServiceApplication {

    public static void main(String[] args) {
        SpringApplication.run(InferenceServiceApplication.class, args);
    }
}
