package com.industryguard.identity.domain;

/**
 * Platform roles. The prefix {@code ROLE_} is added when the JWT is turned into
 * authorities.
 */
public enum Role {
    ADMIN,
    ENGINEER,
    OPERATOR,
    VIEWER
}
