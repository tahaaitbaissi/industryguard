package com.industryguard.common;

import com.industryguard.common.security.TenantContextFilter;
import org.springframework.boot.web.servlet.FilterRegistrationBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * Shared configuration for every service that scans {@code com.industryguard}.
 */
@Configuration
public class CommonConfiguration {

    /**
     * Prevents Boot from registering the tenant filter as a plain servlet filter, where it
     * would run before the security chain has validated the bearer token. Each service adds
     * it explicitly after {@code BearerTokenAuthenticationFilter}.
     */
    @Bean
    public FilterRegistrationBean<TenantContextFilter> tenantFilterRegistration(
            TenantContextFilter filter) {
        FilterRegistrationBean<TenantContextFilter> registration =
                new FilterRegistrationBean<>(filter);
        registration.setEnabled(false);
        return registration;
    }
}
