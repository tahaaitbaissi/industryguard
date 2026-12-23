package com.industryguard.drift.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Drift detection settings.
 *
 * @param ingestionUrl    base URL of ingestion-service
 * @param threshold       PSI threshold at or above which a report is DRIFT_DETECTED
 * @param referenceLimit  maximum windows kept on each side (reference and current)
 * @param minimumWindows  minimum retained windows before a report can be computed
 */
@ConfigurationProperties(prefix = "industryguard.drift")
public record DriftProperties(String ingestionUrl, Double threshold, Integer referenceLimit,
                              Integer minimumWindows) {

    public static final double DEFAULT_THRESHOLD = 0.2;
    public static final int DEFAULT_REFERENCE_LIMIT = 10;
    public static final int DEFAULT_MINIMUM_WINDOWS = 4;

    public DriftProperties {
        if (ingestionUrl == null || ingestionUrl.isBlank()) {
            ingestionUrl = "http://localhost:9083";
        }
        if (threshold == null || threshold <= 0) {
            threshold = DEFAULT_THRESHOLD;
        }
        if (referenceLimit == null || referenceLimit < 2) {
            referenceLimit = DEFAULT_REFERENCE_LIMIT;
        }
        if (minimumWindows == null || minimumWindows < 4) {
            minimumWindows = DEFAULT_MINIMUM_WINDOWS;
        }
    }
}
