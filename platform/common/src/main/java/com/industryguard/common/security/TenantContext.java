package com.industryguard.common.security;

import java.util.UUID;

/**
 * Holds the tenant of the current request.
 *
 * <p>The JWT filter sets it before the controller runs and clears it in a {@code finally}
 * block. Repositories must filter by {@link #require()} so a request can never read
 * another tenant's rows.</p>
 */
public final class TenantContext {

    private static final ThreadLocal<UUID> CURRENT = new ThreadLocal<>();

    private TenantContext() {
    }

    public static void set(UUID tenantId) {
        CURRENT.set(tenantId);
    }

    public static UUID get() {
        return CURRENT.get();
    }

    /**
     * @throws IllegalStateException when no tenant is bound to the request
     */
    public static UUID require() {
        UUID tenantId = CURRENT.get();
        if (tenantId == null) {
            throw new IllegalStateException("No tenant in the current security context");
        }
        return tenantId;
    }

    public static void clear() {
        CURRENT.remove();
    }
}
