package com.industryguard.identity.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Keycloak realm settings used by the identity service.
 *
 * @param baseUrl       Keycloak base URL, for example http://localhost:8090
 * @param realm         realm name
 * @param clientId      public OIDC client with direct access grants enabled
 * @param adminUsername bootstrap admin used for the Admin REST API (local demo only)
 * @param adminPassword bootstrap admin password (local demo only)
 */
@ConfigurationProperties(prefix = "industryguard.keycloak")
public record KeycloakProperties(String baseUrl, String realm, String clientId,
                                 String adminUsername, String adminPassword) {

    public KeycloakProperties {
        if (baseUrl == null || baseUrl.isBlank()) {
            baseUrl = "http://localhost:8090";
        }
        if (realm == null || realm.isBlank()) {
            realm = "industryguard";
        }
        if (clientId == null || clientId.isBlank()) {
            clientId = "industryguard-api";
        }
        if (adminUsername == null || adminUsername.isBlank()) {
            adminUsername = "admin";
        }
        if (adminPassword == null || adminPassword.isBlank()) {
            adminPassword = "admin";
        }
    }

    public String tokenUri() {
        return baseUrl + "/realms/" + realm + "/protocol/openid-connect/token";
    }

    public String adminTokenUri() {
        return baseUrl + "/realms/master/protocol/openid-connect/token";
    }

    public String adminRealmUrl() {
        return baseUrl + "/admin/realms/" + realm;
    }
}
