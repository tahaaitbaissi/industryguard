package com.industryguard.common.error;

import java.time.Instant;

/**
 * The single error body returned by every service.
 *
 * @param timestamp when the error happened
 * @param status    HTTP status code
 * @param error     short machine-readable label
 * @param message   human-readable explanation
 * @param path      request path
 */
public record ApiError(Instant timestamp, int status, String error, String message, String path) {

    public static ApiError of(int status, String error, String message, String path) {
        return new ApiError(Instant.now(), status, error, message, path);
    }
}
