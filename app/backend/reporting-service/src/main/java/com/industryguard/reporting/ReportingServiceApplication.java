package com.industryguard.reporting;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Reporting service: read-only tenant summaries over the other services.
 */
@SpringBootApplication(scanBasePackages = "com.industryguard")
public class ReportingServiceApplication {

    public static void main(String[] args) {
        SpringApplication.run(ReportingServiceApplication.class, args);
    }
}
