package com.industryguard.common.security;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.UUID;

/**
 * Binds the tenant claim of the validated Keycloak token to {@link TenantContext} for
 * the duration of the request.
 *
 * <p>Runs after {@code BearerTokenAuthenticationFilter} (which decodes and validates the
 * JWT) and clears the context in a finally block. An absent token leaves the context
 * empty; the security chain then answers 401 for protected routes.</p>
 */
@Component
public class TenantContextFilter extends OncePerRequestFilter {

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response,
                                    FilterChain filterChain) throws ServletException, IOException {
        try {
            Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
            if (authentication != null && authentication.getPrincipal() instanceof Jwt jwt) {
                String tenant = jwt.getClaimAsString("tenant");
                if (tenant != null && !tenant.isBlank()) {
                    TenantContext.set(UUID.fromString(tenant));
                }
            }
            filterChain.doFilter(request, response);
        } finally {
            TenantContext.clear();
        }
    }
}
