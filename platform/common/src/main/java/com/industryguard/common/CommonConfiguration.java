package com.industryguard.common;

import com.industryguard.common.security.JwtAuthenticationFilter;
import com.industryguard.common.security.JwtProperties;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.boot.web.servlet.FilterRegistrationBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * Enables the shared configuration properties for every service that scans
 * {@code com.industryguard}.
 */
@Configuration
@EnableConfigurationProperties(JwtProperties.class)
public class CommonConfiguration {

    /**
     * Prevents Boot from registering the JWT filter as a plain servlet filter, where it
     * would run after the security chain. Each service adds it explicitly with
     * {@code addFilterBefore}.
     */
    @Bean
    public FilterRegistrationBean<JwtAuthenticationFilter> jwtFilterRegistration(
            JwtAuthenticationFilter filter) {
        FilterRegistrationBean<JwtAuthenticationFilter> registration =
                new FilterRegistrationBean<>(filter);
        registration.setEnabled(false);
        return registration;
    }
}
