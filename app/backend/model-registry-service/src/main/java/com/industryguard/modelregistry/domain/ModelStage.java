package com.industryguard.modelregistry.domain;

/**
 * Model lifecycle stage. Exactly one PRODUCTION version is allowed per model name.
 */
public enum ModelStage {
    STAGING,
    PRODUCTION,
    ARCHIVED
}
