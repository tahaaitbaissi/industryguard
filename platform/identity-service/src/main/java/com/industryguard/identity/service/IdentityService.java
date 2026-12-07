package com.industryguard.identity.service;

import com.industryguard.common.security.JwtService;
import com.industryguard.common.security.TenantContext;
import com.industryguard.identity.api.dto.CreateUserRequest;
import com.industryguard.identity.api.dto.LoginRequest;
import com.industryguard.identity.api.dto.TokenResponse;
import com.industryguard.identity.api.dto.UserResponse;
import com.industryguard.identity.domain.AppUser;
import com.industryguard.identity.domain.Tenant;
import com.industryguard.identity.repository.AppUserRepository;
import com.industryguard.identity.repository.TenantRepository;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.NoSuchElementException;
import java.util.UUID;

/**
 * Authentication and user administration.
 */
@Service
public class IdentityService {

    private final AppUserRepository users;
    private final TenantRepository tenants;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;

    public IdentityService(AppUserRepository users, TenantRepository tenants,
                           PasswordEncoder passwordEncoder, JwtService jwtService) {
        this.users = users;
        this.tenants = tenants;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
    }

    /**
     * Verifies the credentials and issues a tenant-scoped token.
     *
     * @throws IllegalArgumentException when the email or password is wrong
     */
    @Transactional(readOnly = true)
    public TokenResponse login(LoginRequest request) {
        AppUser user = users.findByEmailIgnoreCase(request.email())
                .orElseThrow(() -> new IllegalArgumentException("Invalid credentials"));
        if (!user.isActive() || !passwordEncoder.matches(request.password(), user.getPasswordHash())) {
            throw new IllegalArgumentException("Invalid credentials");
        }
        String token = jwtService.issue(user.getId(), user.getTenantId(), user.getEmail(),
                user.getRole().name(), user.getFullName());
        return new TokenResponse(token, "Bearer", jwtService.accessTtlSeconds(),
                user.getId(), user.getTenantId(), user.getRole().name(), user.getFullName());
    }

    @Transactional(readOnly = true)
    public UserResponse me(UUID userId) {
        return UserResponse.from(users.findById(userId)
                .orElseThrow(() -> new NoSuchElementException("User not found")));
    }

    @Transactional
    public UserResponse create(CreateUserRequest request) {
        UUID tenantId = TenantContext.require();
        Tenant tenant = tenants.findById(tenantId)
                .orElseThrow(() -> new NoSuchElementException("Tenant not found"));
        if (!tenant.isActive()) {
            throw new IllegalStateException("Tenant is disabled");
        }
        if (users.existsByEmailIgnoreCase(request.email())) {
            throw new IllegalStateException("Email already registered");
        }
        AppUser user = new AppUser(UUID.randomUUID(), tenantId, request.email(),
                passwordEncoder.encode(request.password()), request.fullName(), request.role());
        return UserResponse.from(users.save(user));
    }

    @Transactional(readOnly = true)
    public List<UserResponse> list() {
        return users.findByTenantIdOrderByEmail(TenantContext.require()).stream()
                .map(UserResponse::from)
                .toList();
    }
}
