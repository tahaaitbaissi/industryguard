package com.industryguard.common.security;

import org.springframework.core.convert.converter.Converter;
import org.springframework.security.authentication.AbstractAuthenticationToken;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Map;

/**
 * Maps a Keycloak access token to Spring authorities.
 *
 * <p>Keycloak puts realm roles in the {@code realm_access.roles} claim. Every role is
 * exposed as {@code ROLE_<NAME>} so {@code hasRole('ADMIN')} works unchanged. The token is
 * validated (signature, expiry, issuer key) by Spring Security's resource-server support
 * against the Keycloak JWK set before this converter runs.</p>
 */
@Component
public class KeycloakJwtAuthenticationConverter
        implements Converter<Jwt, AbstractAuthenticationToken> {

    @Override
    public AbstractAuthenticationToken convert(Jwt jwt) {
        Collection<GrantedAuthority> authorities = new ArrayList<>();
        Object realmAccess = jwt.getClaim("realm_access");
        if (realmAccess instanceof Map<?, ?> map) {
            Object roles = map.get("roles");
            if (roles instanceof Collection<?> list) {
                for (Object role : list) {
                    if (role != null && !role.toString().isBlank()) {
                        authorities.add(new SimpleGrantedAuthority(
                                "ROLE_" + role.toString().toUpperCase()));
                    }
                }
            }
        }
        return new JwtAuthenticationToken(jwt, authorities, jwt.getSubject());
    }
}
