package com.industryguard.identity;

import com.industryguard.common.security.TestTokens;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.util.UUID;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.containing;
import static com.github.tomakehurst.wiremock.client.WireMock.equalTo;
import static com.github.tomakehurst.wiremock.client.WireMock.getRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.postRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.urlEqualTo;
import static com.github.tomakehurst.wiremock.client.WireMock.urlPathEqualTo;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class AuthControllerIntegrationTest extends AbstractIntegrationTest {

    private static final UUID USER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");
    private static final UUID TENANT_ID = UUID.fromString("22222222-2222-2222-2222-222222222222");
    private static final String TOKEN_PATH =
            "/realms/industryguard/protocol/openid-connect/token";
    private static final String ADMIN_TOKEN_PATH =
            "/realms/master/protocol/openid-connect/token";
    private static final String ADMIN_TOKEN = TestTokens.issue(USER_ID, TENANT_ID,
            "admin@industryguard.ma", "ADMIN", "Platform Admin");

    @Autowired
    private MockMvc mockMvc;

    @BeforeEach
    void resetStubs() {
        KEYCLOAK.resetAll();
    }

    @AfterAll
    static void stopWireMock() {
        KEYCLOAK.stop();
    }

    private void stubPasswordGrant(String accessToken) {
        KEYCLOAK.stubFor(com.github.tomakehurst.wiremock.client.WireMock.post(urlEqualTo(TOKEN_PATH))
                .withRequestBody(containing("client_id=industryguard-api"))
                .willReturn(aResponse()
                        .withHeader("Content-Type", "application/json")
                        .withBody("""
                                {"access_token":"%s","expires_in":900,"token_type":"Bearer"}
                                """.formatted(accessToken))));
    }

    private void stubAdminToken() {
        KEYCLOAK.stubFor(com.github.tomakehurst.wiremock.client.WireMock
                .post(urlEqualTo(ADMIN_TOKEN_PATH))
                .withRequestBody(containing("client_id=admin-cli"))
                .willReturn(aResponse()
                        .withHeader("Content-Type", "application/json")
                        .withBody("{\"access_token\":\"admin-access-token\"}")));
    }

    @Test
    void logsInThroughKeycloak() throws Exception {
        stubPasswordGrant(ADMIN_TOKEN);

        mockMvc.perform(post("/api/v1/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"email":"admin@industryguard.ma","password":"Password123!"}
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.accessToken").value(ADMIN_TOKEN))
                .andExpect(jsonPath("$.role").value("ADMIN"))
                .andExpect(jsonPath("$.userId").value(USER_ID.toString()))
                .andExpect(jsonPath("$.tenantId").value(TENANT_ID.toString()))
                .andExpect(jsonPath("$.fullName").value("Platform Admin"));

        KEYCLOAK.verify(postRequestedFor(urlEqualTo(TOKEN_PATH))
                .withRequestBody(containing("grant_type=password")));
    }

    @Test
    void rejectsAWrongPasswordFromKeycloak() throws Exception {
        KEYCLOAK.stubFor(com.github.tomakehurst.wiremock.client.WireMock.post(urlEqualTo(TOKEN_PATH))
                .willReturn(aResponse().withStatus(401)
                        .withHeader("Content-Type", "application/json")
                        .withBody("{\"error\":\"invalid_grant\"}")));

        mockMvc.perform(post("/api/v1/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"email":"admin@industryguard.ma","password":"wrong"}
                                """))
                .andExpect(status().isBadRequest());
    }

    @Test
    void returnsTheCallerFromTokenClaims() throws Exception {
        mockMvc.perform(get("/api/v1/auth/me")
                        .header("Authorization", "Bearer " + ADMIN_TOKEN))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.email").value("admin@industryguard.ma"))
                .andExpect(jsonPath("$.fullName").value("Platform Admin"))
                .andExpect(jsonPath("$.role").value("ADMIN"))
                .andExpect(jsonPath("$.tenantId").value(TENANT_ID.toString()));
    }

    @Test
    void refusesAnonymousAccess() throws Exception {
        mockMvc.perform(get("/api/v1/auth/me"))
                .andExpect(status().isUnauthorized());
        mockMvc.perform(post("/api/v1/users")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"email":"x@y.ma","password":"Password123!",
                                 "fullName":"X","role":"VIEWER"}
                                """))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void listsTenantUsersFromKeycloakAdminApi() throws Exception {
        stubAdminToken();
        UUID otherUser = UUID.fromString("33333333-3333-3333-3333-333333333333");
        KEYCLOAK.stubFor(com.github.tomakehurst.wiremock.client.WireMock.get(urlPathEqualTo("/admin/realms/industryguard/users"))
                .withHeader("Authorization", equalTo("Bearer admin-access-token"))
                .willReturn(aResponse()
                        .withHeader("Content-Type", "application/json")
                        .withBody("""
                                [{"id":"%s","email":"admin@industryguard.ma",
                                  "firstName":"Platform","lastName":"Admin","enabled":true,
                                  "attributes":{"tenantId":["%s"]}},
                                 {"id":"44444444-4444-4444-4444-444444444444",
                                  "email":"foreign@other.ma","enabled":true,
                                  "attributes":{"tenantId":["55555555-5555-5555-5555-555555555555"]}}]
                                """.formatted(USER_ID, TENANT_ID))));
        KEYCLOAK.stubFor(com.github.tomakehurst.wiremock.client.WireMock.get(urlPathEqualTo(
                "/admin/realms/industryguard/users/" + USER_ID + "/role-mappings/realm"))
                .willReturn(aResponse()
                        .withHeader("Content-Type", "application/json")
                        .withBody("[{\"name\":\"ADMIN\"}]")));

        mockMvc.perform(get("/api/v1/users")
                        .header("Authorization", "Bearer " + ADMIN_TOKEN))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(1))
                .andExpect(jsonPath("$[0].email").value("admin@industryguard.ma"))
                .andExpect(jsonPath("$[0].role").value("ADMIN"));

        KEYCLOAK.verify(getRequestedFor(urlPathEqualTo("/admin/realms/industryguard/users")));
    }

    @Test
    void createsAUserThroughKeycloakAdminApi() throws Exception {
        stubAdminToken();
        UUID newUserId = UUID.fromString("66666666-6666-6666-6666-666666666666");
        KEYCLOAK.stubFor(com.github.tomakehurst.wiremock.client.WireMock
                .get(urlPathEqualTo("/admin/realms/industryguard/users/profile"))
                .willReturn(aResponse()
                        .withHeader("Content-Type", "application/json")
                        .withBody("{\"attributes\":[{\"name\":\"email\"}]}")));
        KEYCLOAK.stubFor(com.github.tomakehurst.wiremock.client.WireMock
                .put(urlPathEqualTo("/admin/realms/industryguard/users/profile"))
                .withRequestBody(containing("\"unmanagedAttributePolicy\":\"ENABLED\""))
                .willReturn(aResponse().withStatus(200)));
        KEYCLOAK.stubFor(com.github.tomakehurst.wiremock.client.WireMock.post(urlPathEqualTo("/admin/realms/industryguard/users"))
                .willReturn(aResponse().withStatus(201)
                        .withHeader("Location",
                                "http://localhost:8090/admin/realms/industryguard/users/"
                                        + newUserId)));
        KEYCLOAK.stubFor(com.github.tomakehurst.wiremock.client.WireMock.get(urlPathEqualTo("/admin/realms/industryguard/roles/OPERATOR"))
                .willReturn(aResponse()
                        .withHeader("Content-Type", "application/json")
                        .withBody("{\"id\":\"role-operator-id\",\"name\":\"OPERATOR\"}")));
        KEYCLOAK.stubFor(com.github.tomakehurst.wiremock.client.WireMock.post(urlPathEqualTo("/admin/realms/industryguard/users/"
                + newUserId + "/role-mappings/realm"))
                .willReturn(aResponse().withStatus(204)));

        mockMvc.perform(post("/api/v1/users")
                        .header("Authorization", "Bearer " + ADMIN_TOKEN)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"email":"operator@industryguard.ma","password":"Password123!",
                                 "fullName":"Shift Operator","role":"OPERATOR"}
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.email").value("operator@industryguard.ma"))
                .andExpect(jsonPath("$.role").value("OPERATOR"))
                .andExpect(jsonPath("$.tenantId").value(TENANT_ID.toString()));

        KEYCLOAK.verify(postRequestedFor(urlPathEqualTo("/admin/realms/industryguard/users"))
                .withRequestBody(containing("operator@industryguard.ma")));
        KEYCLOAK.verify(com.github.tomakehurst.wiremock.client.WireMock
                .putRequestedFor(urlPathEqualTo("/admin/realms/industryguard/users/profile")));
    }

    @Test
    void refusesUserAdministrationForNonAdmins() throws Exception {
        String engineerToken = TestTokens.issue(UUID.randomUUID(), TENANT_ID,
                "engineer@industryguard.ma", "ENGINEER", "Engineer");

        mockMvc.perform(get("/api/v1/users")
                        .header("Authorization", "Bearer " + engineerToken))
                .andExpect(status().isForbidden());
        mockMvc.perform(post("/api/v1/users")
                        .header("Authorization", "Bearer " + engineerToken)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"email":"x@y.ma","password":"Password123!",
                                 "fullName":"X","role":"VIEWER"}
                                """))
                .andExpect(status().isForbidden());
    }
}
