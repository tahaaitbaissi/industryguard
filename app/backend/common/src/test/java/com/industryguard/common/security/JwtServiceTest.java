package com.industryguard.common.security;

import org.junit.jupiter.api.Test;

import java.time.Duration;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class JwtServiceTest {

    private static final String SECRET = "0123456789abcdef0123456789abcdef";

    private final JwtService service = new JwtService(new JwtProperties(SECRET, Duration.ofMinutes(15)));

    @Test
    void issuesAndVerifiesTenantAndRole() {
        UUID userId = UUID.randomUUID();
        UUID tenantId = UUID.randomUUID();

        String token = service.issue(userId, tenantId, "admin@industryguard.ma", "ADMIN", "Admin");

        var claims = service.verify(token);
        assertThat(claims.getSubject()).isEqualTo(userId.toString());
        assertThat(claims.get("tenant", String.class)).isEqualTo(tenantId.toString());
        assertThat(claims.get("role", String.class)).isEqualTo("ADMIN");
    }

    @Test
    void rejectsATamperedToken() {
        String token = service.issue(UUID.randomUUID(), UUID.randomUUID(),
                "a@b.ma", "OPERATOR", "A");
        String tampered = token.substring(0, token.length() - 2) + "xx";

        assertThatThrownBy(() -> service.verify(tampered)).isInstanceOf(RuntimeException.class);
    }

    @Test
    void refusesAShortSecret() {
        assertThatThrownBy(() -> new JwtService(new JwtProperties("short", Duration.ofMinutes(1))))
                .isInstanceOf(IllegalStateException.class);
    }
}
