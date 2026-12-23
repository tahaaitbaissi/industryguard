package com.industryguard.drift;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Drift service: population-stability reports over stored measurement windows.
 */
@SpringBootApplication(scanBasePackages = "com.industryguard")
public class DriftServiceApplication {

    public static void main(String[] args) {
        SpringApplication.run(DriftServiceApplication.class, args);
    }
}
