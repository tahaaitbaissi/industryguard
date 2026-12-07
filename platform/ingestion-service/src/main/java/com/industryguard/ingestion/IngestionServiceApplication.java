package com.industryguard.ingestion;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Ingestion service: validates measurements and forwards windows to inference.
 */
@SpringBootApplication(scanBasePackages = "com.industryguard")
public class IngestionServiceApplication {

    public static void main(String[] args) {
        SpringApplication.run(IngestionServiceApplication.class, args);
    }
}
