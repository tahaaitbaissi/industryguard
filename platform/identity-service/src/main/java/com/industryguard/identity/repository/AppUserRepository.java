package com.industryguard.identity.repository;

import com.industryguard.identity.domain.AppUser;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

/**
 * Users, always filtered by tenant at the service layer.
 */
public interface AppUserRepository extends JpaRepository<AppUser, UUID> {

    Optional<AppUser> findByEmailIgnoreCase(String email);

    List<AppUser> findByTenantIdOrderByEmail(UUID tenantId);

    boolean existsByEmailIgnoreCase(String email);
}
