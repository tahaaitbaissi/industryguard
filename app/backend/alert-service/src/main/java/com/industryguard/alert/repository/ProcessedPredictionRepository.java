package com.industryguard.alert.repository;

import com.industryguard.alert.domain.ProcessedPrediction;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.UUID;

/**
 * Idempotency markers for consumed prediction events.
 */
public interface ProcessedPredictionRepository extends JpaRepository<ProcessedPrediction, UUID> {
}
