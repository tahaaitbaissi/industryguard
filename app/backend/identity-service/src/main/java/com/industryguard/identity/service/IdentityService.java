package com.industryguard.identity.service;

import com.industryguard.common.security.TenantContext;
import com.industryguard.identity.api.dto.CreateUserRequest;
import com.industryguard.identity.api.dto.LoginRequest;
import com.industryguard.identity.api.dto.TokenResponse;
import com.industryguard.identity.api.dto.UserResponse;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.stereotype.Service;

import java.util.List;

/**
 * Identity bridge: Keycloak owns credentials and tokens; this service adapts the console
 * API ({@code /auth/login}, {@code /auth/me}, {@code /users}) to it.
 */
@Service
public class IdentityService {

    private final KeycloakClient keycloakClient;

    public IdentityService(KeycloakClient keycloakClient) {
        this.keycloakClient = keycloakClient;
    }

    public TokenResponse login(LoginRequest request) {
        return keycloakClient.login(request);
    }

    public UserResponse me(Jwt jwt) {
        return keycloakClient.me(jwt);
    }

    public UserResponse create(CreateUserRequest request) {
        return keycloakClient.createUser(request, TenantContext.require());
    }

    public List<UserResponse> list() {
        return keycloakClient.listUsers(TenantContext.require());
    }
}
