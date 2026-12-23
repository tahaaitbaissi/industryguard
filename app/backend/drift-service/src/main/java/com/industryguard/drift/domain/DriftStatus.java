package com.industryguard.drift.domain;

/**
 * Drift report state. {@code INSUFFICIENT_DATA} means no score is computed; no value is
 * invented when history is too short.
 */
public enum DriftStatus {
    HEALTHY,
    DRIFT_DETECTED,
    INSUFFICIENT_DATA
}
