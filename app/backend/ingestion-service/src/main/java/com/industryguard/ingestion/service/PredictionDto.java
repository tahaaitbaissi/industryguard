package com.industryguard.ingestion.service;

import java.util.UUID;

/**
 * Prediction view returned by the inference service.
 */
public record PredictionDto(UUID id, String label, double confidence) {
}
