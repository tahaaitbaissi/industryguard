package com.industryguard.alert;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Alert service: rules over predictions and the alert lifecycle.
 */
@SpringBootApplication(scanBasePackages = "com.industryguard")
public class AlertServiceApplication {

    public static void main(String[] args) {
        SpringApplication.run(AlertServiceApplication.class, args);
    }
}
