package com.industryguard.reporting.service;

import com.fasterxml.jackson.databind.JsonNode;
import org.springframework.stereotype.Service;

import java.time.Duration;
import java.time.Instant;
import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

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
        return summary(authorization, null);
    }

    public ReportSummary summary(String authorization, UUID siteId) {
        JsonNode assets = reportingClient.assetRows(authorization);
        JsonNode alerts = reportingClient.alerts(authorization);
        JsonNode orders = reportingClient.workOrders(authorization);
        JsonNode measurements = reportingClient.measurementRows(authorization);

        Set<String> siteAssetIds = siteId == null ? null : assetIdsForSite(assets, siteId);

        int openAlerts = 0;
        int acknowledgedAlerts = 0;
        int closedAlerts = 0;
        int slaBreachedAlerts = 0;
        Instant now = Instant.now();

        for (JsonNode alert : alerts) {
            if (!matchesSite(alert, siteAssetIds)) {
                continue;
            }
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

        int totalOrders = 0;
        int completedOrders = 0;
        double repairHours = 0;
        int repaired = 0;
        for (JsonNode order : orders) {
            if (!matchesSite(order, siteAssetIds)) {
                continue;
            }
            totalOrders++;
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

        int measurementCount = 0;
        for (JsonNode measurement : measurements) {
            if (matchesSite(measurement, siteAssetIds)) {
                measurementCount++;
            }
        }

        int assetCount = siteAssetIds == null ? assets.size() : siteAssetIds.size();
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
                measurementCount,
                assetCount,
                totalOrders,
                completedOrders,
                acknowledgementRate,
                meanTimeToRepairHours,
                Instant.now());
    }

    private Set<String> assetIdsForSite(JsonNode assets, UUID siteId) {
        String targetSite = siteId.toString();
        Set<String> ids = new HashSet<>();
        for (JsonNode asset : assets) {
            if (targetSite.equals(asset.path("siteId").asText(null))) {
                String id = asset.path("id").asText(null);
                if (id != null && !id.isBlank()) {
                    ids.add(id);
                }
            }
        }
        return ids;
    }

    private boolean matchesSite(JsonNode item, Set<String> siteAssetIds) {
        if (siteAssetIds == null) {
            return true;
        }
        String assetId = item.path("assetId").asText(null);
        return assetId != null && siteAssetIds.contains(assetId);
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
