package com.industryguard.drift.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.industryguard.common.security.TenantContext;
import com.industryguard.drift.api.dto.DriftResponse;
import com.industryguard.drift.config.DriftProperties;
import com.industryguard.drift.domain.DriftReport;
import com.industryguard.drift.repository.DriftReportRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Computes drift reports for an asset from the tenant's stored measurements and persists
 * every assessment. History shorter than the configured minimum yields
 * {@code INSUFFICIENT_DATA} with no score.
 */
@Service
public class DriftService {

    private final IngestionClient ingestionClient;
    private final DriftCalculator calculator;
    private final DriftReportRepository reports;
    private final DriftProperties properties;

    public DriftService(IngestionClient ingestionClient, DriftCalculator calculator,
                        DriftReportRepository reports, DriftProperties properties) {
        this.ingestionClient = ingestionClient;
        this.calculator = calculator;
        this.reports = reports;
        this.properties = properties;
    }

    @Transactional
    public DriftResponse evaluate(UUID assetId, String authorization) {
        UUID tenantId = TenantContext.require();
        JsonNode measurements = ingestionClient.measurements(authorization);

        List<Entry> entries = new ArrayList<>();
        for (JsonNode measurement : measurements) {
            if (!assetId.toString().equals(measurement.path("assetId").asText())) {
                continue;
            }
            String id = measurement.path("id").asText(null);
            String capturedAt = measurement.path("capturedAt").asText(null);
            if (id == null || capturedAt == null) {
                continue;
            }
            try {
                entries.add(new Entry(UUID.fromString(id), Instant.parse(capturedAt)));
            } catch (RuntimeException ignored) {
                // Malformed row from downstream is skipped; nothing is synthesized.
            }
        }
        entries.sort(Comparator.comparing(Entry::capturedAt));

        int keep = Math.min(entries.size(), properties.referenceLimit() * 2);
        List<Entry> retained = entries.subList(entries.size() - keep, entries.size());
        List<List<Double>> windows = new ArrayList<>();
        for (Entry entry : retained) {
            List<Double> window = ingestionClient.window(entry.id(), authorization);
            if (window != null && !window.isEmpty()) {
                windows.add(window);
            }
        }

        DriftCalculator.Assessment assessment = calculator.assess(windows,
                properties.threshold(), properties.referenceLimit(),
                properties.minimumWindows());
        DriftReport saved = reports.save(new DriftReport(UUID.randomUUID(), tenantId, assetId,
                assessment.status().name(), assessment.score(), assessment.referenceWindows(),
                assessment.currentWindows(), properties.threshold(), Instant.now()));
        return DriftResponse.from(saved, assessment.featureScores());
    }

    @Transactional(readOnly = true)
    public List<DriftResponse> list(UUID assetId) {
        UUID tenantId = TenantContext.require();
        List<DriftReport> rows = assetId == null
                ? reports.findByTenantIdOrderByGeneratedAtDesc(tenantId)
                : reports.findByTenantIdAndAssetIdOrderByGeneratedAtDesc(tenantId, assetId);
        return rows.stream()
                .map(report -> DriftResponse.from(report, Map.of()))
                .toList();
    }

    private record Entry(UUID id, Instant capturedAt) {
    }
}
