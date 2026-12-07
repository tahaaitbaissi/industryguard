package com.industryguard.asset;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Asset service: sites, machines and sensors.
 */
@SpringBootApplication(scanBasePackages = "com.industryguard")
public class AssetServiceApplication {

    public static void main(String[] args) {
        SpringApplication.run(AssetServiceApplication.class, args);
    }
}
