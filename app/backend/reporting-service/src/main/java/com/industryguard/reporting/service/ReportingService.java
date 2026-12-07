package com.industryguard.reporting.service;

import org.springframework.stereotype.Service;

import java.time.Instant;

/**
 * Builds the tenant summary.
 */
@Service
public class ReportingService {

    private final ReportingClient reportingClient;

    public ReportingService(ReportingClient reportingClient) {
        this.reportingClient = reportingClient;
    }

    public ReportSummary summary(String authorization) {
        return new ReportSummary(
                reportingClient.openAlerts(authorization),
                reportingClient.measurements(authorization),
                reportingClient.assets(authorization),
                Instant.now());
    }

    /**
     * Tenant summary.
     */
    public record ReportSummary(int openAlerts, int measurements, int assets,
                                Instant generatedAt) {
    }
}
