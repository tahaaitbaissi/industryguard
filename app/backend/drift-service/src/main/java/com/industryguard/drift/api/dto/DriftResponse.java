package com.industryguard.drift.api.dto;

import com.industryguard.drift.domain.DriftReport;

import java.time.Instant;
import java.util.Map;
import java.util.UUID;

/**
 * Drift assessment view. {@code score} and {@code featureScores} are null/empty when
 * history is insufficient; no value is synthesized.
 */
public record DriftResponse(UUID assetId, String status, Double score, double threshold,
                            int referenceWindows, int currentWindows, Instant generatedAt,
                            Map<String, Double> featureScores) {

    public static DriftResponse from(DriftReport report, Map<String, Double> featureScores) {
        return new DriftResponse(report.getAssetId(), report.getStatus(), report.getScore(),
                report.getThreshold(), report.getReferenceWindows(), report.getCurrentWindows(),
                report.getGeneratedAt(), featureScores == null ? Map.of() : featureScores);
    }
}
