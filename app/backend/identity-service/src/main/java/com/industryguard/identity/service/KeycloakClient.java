package com.industryguard.identity.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.industryguard.identity.api.dto.CreateUserRequest;
import com.industryguard.identity.api.dto.LoginRequest;
import com.industryguard.identity.api.dto.TokenResponse;
import com.industryguard.identity.api.dto.UserResponse;
import com.industryguard.identity.config.KeycloakProperties;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.stereotype.Component;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

import java.io.IOException;
import java.util.ArrayList;
import java.util.Base64;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Thin bridge over Keycloak: password-grant login for the console, claim extraction for
 * {@code /me}, and Admin REST API calls for tenant-scoped user administration.
 *
 * <p>No password is stored or verified here: Keycloak is the identity provider and the
 * only issuer of access tokens accepted by the platform services.</p>
 */
@Component
public class KeycloakClient {

    private static final List<String> PLATFORM_ROLES =
            List.of("ADMIN", "ENGINEER", "OPERATOR", "VIEWER");

    private final RestClient client;
    private final KeycloakProperties properties;
    private final ObjectMapper objectMapper;

    public KeycloakClient(RestClient keycloakRestClient, KeycloakProperties properties,
                          ObjectMapper objectMapper) {
        this.client = keycloakRestClient;
        this.properties = properties;
        this.objectMapper = objectMapper;
    }

    /**
     * Exchanges credentials at the Keycloak token endpoint (direct access grant).
     *
     * @throws IllegalArgumentException invalid credentials
     * @throws ResponseStatusException  503 when Keycloak is unreachable
     */
    public TokenResponse login(LoginRequest request) {
        MultiValueMap<String, String> form = new LinkedMultiValueMap<>();
        form.add("grant_type", "password");
        form.add("client_id", properties.clientId());
        form.add("username", request.email());
        form.add("password", request.password());
        form.add("scope", "openid");
        try {
            JsonNode response = client.post()
                    .uri(properties.tokenUri())
                    .contentType(MediaType.APPLICATION_FORM_URLENCODED)
                    .body(form)
                    .retrieve()
                    .body(JsonNode.class);
            String accessToken = response == null ? "" : response.path("access_token").asText("");
            if (accessToken.isBlank()) {
                throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,
                        "Keycloak returned no access token");
            }
            long expiresIn = response.path("expires_in").asLong(900);
            Claims claims = decodeClaims(accessToken);
            return new TokenResponse(accessToken, "Bearer", expiresIn, claims.userId(),
                    claims.tenantId(), claims.role(), claims.fullName());
        } catch (HttpClientErrorException.Unauthorized | HttpClientErrorException.BadRequest invalid) {
            throw new IllegalArgumentException("Invalid credentials");
        } catch (RestClientException failure) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "Keycloak unavailable", failure);
        }
    }

    /**
     * Builds the caller profile from the validated JWT claims.
     */
    public UserResponse me(Jwt jwt) {
        UUID userId = UUID.fromString(jwt.getSubject());
        UUID tenantId = UUID.fromString(jwt.getClaimAsString("tenant"));
        String email = jwt.getClaimAsString("email");
        String fullName = jwt.getClaimAsString("name");
        if (fullName == null || fullName.isBlank()) {
            fullName = email;
        }
        String role = roleFromClaim(jwt.getClaim("realm_access"));
        return new UserResponse(userId, tenantId, email, fullName, role, true);
    }

    /**
     * Lists the tenant's users from Keycloak (attributes.tenantId == caller tenant).
     */
    public List<UserResponse> listUsers(UUID tenantId) {
        String adminToken = adminToken();
        try {
            JsonNode users = client.get()
                    .uri(properties.adminRealmUrl() + "/users?briefRepresentation=false&max=500")
                    .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken)
                    .retrieve()
                    .body(JsonNode.class);
            List<UserResponse> result = new ArrayList<>();
            if (users == null || !users.isArray()) {
                return result;
            }
            for (JsonNode user : users) {
                String tenantAttribute = user.path("attributes").path("tenantId").path(0).asText("");
                if (!tenantId.toString().equals(tenantAttribute)) {
                    continue;
                }
                String id = user.path("id").asText();
                String email = user.path("email").asText(user.path("username").asText(""));
                String fullName = (user.path("firstName").asText("") + " "
                        + user.path("lastName").asText("")).trim();
                if (fullName.isEmpty()) {
                    fullName = email;
                }
                result.add(new UserResponse(UUID.fromString(id), tenantId, email, fullName,
                        fetchRole(adminToken, id), user.path("enabled").asBoolean(true)));
            }
            return result;
        } catch (RestClientException failure) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "Keycloak unavailable", failure);
        }
    }

    /**
     * Creates a Keycloak user in the caller's tenant with the requested realm role.
     */
    public UserResponse createUser(CreateUserRequest request, UUID tenantId) {
        String adminToken = adminToken();
        ensureTenantAttributeWritable(adminToken);
        String[] name = splitName(request.fullName());
        ObjectNode body = objectMapper.createObjectNode();
        body.put("username", request.email());
        body.put("email", request.email());
        body.put("firstName", name[0]);
        body.put("lastName", name[1]);
        body.put("enabled", true);
        body.put("emailVerified", true);
        ArrayNode tenantValues = body.putObject("attributes").putArray("tenantId");
        tenantValues.add(tenantId.toString());
        ObjectNode credential = body.putArray("credentials").addObject();
        credential.put("type", "password");
        credential.put("value", request.password());
        credential.put("temporary", false);

        try {
            ResponseEntity<Void> created = client.post()
                    .uri(properties.adminRealmUrl() + "/users")
                    .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken)
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(body)
                    .retrieve()
                    .toBodilessEntity();
            String location = created.getHeaders().getFirst(HttpHeaders.LOCATION);
            if (location == null || !location.contains("/")) {
                throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,
                        "Keycloak did not return the created user location");
            }
            String userId = location.substring(location.lastIndexOf('/') + 1);

            JsonNode roleNode = client.get()
                    .uri(properties.adminRealmUrl() + "/roles/" + request.role().name())
                    .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken)
                    .retrieve()
                    .body(JsonNode.class);
            String roleId = roleNode == null ? "" : roleNode.path("id").asText("");
            ArrayNode mapping = objectMapper.createArrayNode();
            ObjectNode role = mapping.addObject();
            role.put("id", roleId);
            role.put("name", request.role().name());
            client.post()
                    .uri(properties.adminRealmUrl() + "/users/" + userId + "/role-mappings/realm")
                    .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken)
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(mapping)
                    .retrieve()
                    .toBodilessEntity();

            return new UserResponse(UUID.fromString(userId), tenantId, request.email(),
                    request.fullName(), request.role().name(), true);
        } catch (HttpClientErrorException.Conflict conflict) {
            throw new IllegalStateException("Email already registered");
        } catch (RestClientException failure) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "Keycloak unavailable", failure);
        }
    }

    /**
     * Keycloak 24+ strips custom attributes written through the Admin API unless the
     * realm user profile allows unmanaged attributes. The tenant is carried by the custom
     * attribute {@code tenantId}, so the proxy enables that policy once before creating a
     * user (idempotent).
     */
    private void ensureTenantAttributeWritable(String adminToken) {
        try {
            JsonNode profile = client.get()
                    .uri(properties.adminRealmUrl() + "/users/profile")
                    .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken)
                    .retrieve()
                    .body(JsonNode.class);
            if (profile instanceof ObjectNode node
                    && !"ENABLED".equals(node.path("unmanagedAttributePolicy").asText())) {
                node.put("unmanagedAttributePolicy", "ENABLED");
                client.put()
                        .uri(properties.adminRealmUrl() + "/users/profile")
                        .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .body(node)
                        .retrieve()
                        .toBodilessEntity();
            }
        } catch (RestClientException failure) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "Keycloak unavailable", failure);
        }
    }

    private String adminToken() {
        MultiValueMap<String, String> form = new LinkedMultiValueMap<>();
        form.add("grant_type", "password");
        form.add("client_id", "admin-cli");
        form.add("username", properties.adminUsername());
        form.add("password", properties.adminPassword());
        try {
            JsonNode response = client.post()
                    .uri(properties.adminTokenUri())
                    .contentType(MediaType.APPLICATION_FORM_URLENCODED)
                    .body(form)
                    .retrieve()
                    .body(JsonNode.class);
            String token = response == null ? "" : response.path("access_token").asText("");
            if (token.isBlank()) {
                throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,
                        "Keycloak admin token unavailable");
            }
            return token;
        } catch (RestClientException failure) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "Keycloak unavailable", failure);
        }
    }

    private String fetchRole(String adminToken, String userId) {
        try {
            JsonNode roles = client.get()
                    .uri(properties.adminRealmUrl() + "/users/" + userId + "/role-mappings/realm")
                    .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken)
                    .retrieve()
                    .body(JsonNode.class);
            if (roles != null && roles.isArray()) {
                for (JsonNode role : roles) {
                    String name = role.path("name").asText("").toUpperCase();
                    if (PLATFORM_ROLES.contains(name)) {
                        return name;
                    }
                }
            }
            return "VIEWER";
        } catch (RestClientException failure) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "Keycloak unavailable", failure);
        }
    }

    private Claims decodeClaims(String token) {
        try {
            String[] parts = token.split("\\.");
            if (parts.length < 2) {
                throw new IllegalArgumentException("Malformed JWT");
            }
            JsonNode claims = objectMapper.readTree(Base64.getUrlDecoder().decode(parts[1]));
            UUID userId = UUID.fromString(claims.path("sub").asText());
            UUID tenantId = UUID.fromString(claims.path("tenant").asText());
            String email = claims.path("email").asText(
                    claims.path("preferred_username").asText(""));
            String fullName = claims.path("name").asText(email);
            String role = roleFromJson(claims.path("realm_access"));
            return new Claims(userId, tenantId, email, fullName, role);
        } catch (IOException | IllegalArgumentException malformed) {
            throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,
                    "Keycloak access token could not be read", malformed);
        }
    }

    private String roleFromJson(JsonNode realmAccess) {
        JsonNode roles = realmAccess.path("roles");
        if (roles.isArray()) {
            for (JsonNode role : roles) {
                String name = role.asText("").toUpperCase();
                if (PLATFORM_ROLES.contains(name)) {
                    return name;
                }
            }
        }
        return "VIEWER";
    }

    private String roleFromClaim(Object realmAccess) {
        if (realmAccess instanceof Map<?, ?> map) {
            Object roles = map.get("roles");
            if (roles instanceof List<?> list) {
                for (Object role : list) {
                    String name = role == null ? "" : role.toString().toUpperCase();
                    if (PLATFORM_ROLES.contains(name)) {
                        return name;
                    }
                }
            }
        }
        return "VIEWER";
    }

    private String[] splitName(String fullName) {
        String trimmed = fullName == null ? "" : fullName.trim();
        int space = trimmed.indexOf(' ');
        if (space < 0) {
            return new String[]{trimmed, ""};
        }
        return new String[]{trimmed.substring(0, space), trimmed.substring(space + 1).trim()};
    }

    private record Claims(UUID userId, UUID tenantId, String email, String fullName, String role) {
    }
}
