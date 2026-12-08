package com.industryguard.reporting.service;

import com.fasterxml.jackson.databind.JsonNode;
import org.springframework.stereotype.Service;

import java.time.Duration;
import java.time.Instant;

/**
 * Builds the tenant operational KPI summary from real service data.
 */
@Service
public class ReportingService {

    private final ReportingClient reportingClient;

    public ReportingService(ReportingClient reportingClient) {
        this.reportingClient = reportingClient;
    }

    public ReportSummary summary(String authorization) {
        JsonNode alerts = reportingClient.alerts(authorization);
        JsonNode orders = reportingClient.workOrders(authorization);

        int openAlerts = 0;
        int acknowledgedAlerts = 0;
        int closedAlerts = 0;
        int slaBreachedAlerts = 0;
        Instant now = Instant.now();

        for (JsonNode alert : alerts) {
            String status = alert.path("status").asText();
            switch (status) {
                case "OPEN" -> openAlerts++;
                case "ACKNOWLEDGED" -> acknowledgedAlerts++;
                case "CLOSED" -> closedAlerts++;
                default -> {
                }
            }
            String due = alert.path("slaDueAt").asText(null);
            if (!"CLOSED".equals(status) && due != null && Instant.parse(due).isBefore(now)) {
                slaBreachedAlerts++;
            }
        }

        int completedOrders = 0;
        double repairHours = 0;
        int repaired = 0;
        for (JsonNode order : orders) {
            if (!"DONE".equals(order.path("status").asText())) {
                continue;
            }
            completedOrders++;
            String started = order.path("startedAt").asText(null);
            String completed = order.path("completedAt").asText(null);
            String created = order.path("createdAt").asText(null);
            String from = started != null ? started : created;
            if (from != null && completed != null) {
                repairHours += Duration.between(Instant.parse(from), Instant.parse(completed))
                        .toMinutes() / 60.0;
                repaired++;
            }
        }

        int totalAlerts = openAlerts + acknowledgedAlerts + closedAlerts;
        Double acknowledgementRate = totalAlerts == 0
                ? null
                : round((acknowledgedAlerts + closedAlerts) * 100.0 / totalAlerts);
        Double meanTimeToRepairHours = repaired == 0 ? null : round(repairHours / repaired);

        return new ReportSummary(
                openAlerts,
                acknowledgedAlerts,
                closedAlerts,
                slaBreachedAlerts,
                reportingClient.measurements(authorization),
                reportingClient.assets(authorization),
                orders.size(),
                completedOrders,
                acknowledgementRate,
                meanTimeToRepairHours,
                Instant.now());
    }

    private double round(double value) {
        return Math.round(value * 100.0) / 100.0;
    }

    /**
     * Tenant operational summary.
     */
    public record ReportSummary(int openAlerts, int acknowledgedAlerts, int closedAlerts,
                                int slaBreachedAlerts, int measurements, int assets,
                                int workOrders, int completedWorkOrders,
                                Double acknowledgementRate, Double meanTimeToRepairHours,
                                Instant generatedAt) {
    }
}
