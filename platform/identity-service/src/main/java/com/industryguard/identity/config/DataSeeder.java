package com.industryguard.identity.config;

import com.industryguard.identity.domain.AppUser;
import com.industryguard.identity.domain.Role;
import com.industryguard.identity.domain.Tenant;
import com.industryguard.identity.repository.AppUserRepository;
import com.industryguard.identity.repository.TenantRepository;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;

/**
 * Seeds a demo tenant and two accounts on an empty database.
 *
 * <p>Passwords come from {@code INDUSTRYGUARD_SEED_PASSWORD} and default to
 * {@code Password123!} for the local demo only. Nothing is seeded when a tenant already
 * exists.</p>
 */
@Component
public class DataSeeder implements ApplicationRunner {

    private final TenantRepository tenants;
    private final AppUserRepository users;
    private final PasswordEncoder passwordEncoder;

    public DataSeeder(TenantRepository tenants, AppUserRepository users,
                      PasswordEncoder passwordEncoder) {
        this.tenants = tenants;
        this.users = users;
        this.passwordEncoder = passwordEncoder;
    }

    @Override
    @Transactional
    public void run(ApplicationArguments args) {
        if (tenants.count() > 0) {
            return;
        }
        String password = System.getenv().getOrDefault("INDUSTRYGUARD_SEED_PASSWORD", "Password123!");
        Tenant tenant = tenants.save(new Tenant(UUID.randomUUID(), "demo", "Demo manufacturer"));
        users.save(new AppUser(UUID.randomUUID(), tenant.getId(), "admin@industryguard.ma",
                passwordEncoder.encode(password), "Platform Admin", Role.ADMIN));
        users.save(new AppUser(UUID.randomUUID(), tenant.getId(), "engineer@industryguard.ma",
                passwordEncoder.encode(password), "Reliability Engineer", Role.ENGINEER));
    }
}
