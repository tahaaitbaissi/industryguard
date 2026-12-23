package com.industryguard.modelregistry;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.industryguard.common.security.JwtService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.util.UUID;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class ModelRegistryIntegrationTest extends AbstractIntegrationTest {

    private static final String CHECKSUM =
            "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private JwtService jwtService;

    private String tokenFor(UUID tenantId, String role) {
        return "Bearer " + jwtService.issue(UUID.randomUUID(), tenantId,
                "models@industryguard.ma", role, "Model Owner");
    }

    private JsonNode register(String token, String name, String version) throws Exception {
        String response = mockMvc.perform(post("/api/v1/models")
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"name":"%s","version":"%s","artifactChecksum":"%s",
                                 "metrics":{"macroF1":0.94,"latencyP99Ms":42.0}}
                                """.formatted(name, version, CHECKSUM)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.stage").value("STAGING"))
                .andReturn().getResponse().getContentAsString();
        return objectMapper.readTree(response);
    }

    @Test
    void registersAndListsModelVersions() throws Exception {
        String token = tokenFor(UUID.randomUUID(), "ENGINEER");
        JsonNode model = register(token, "forda-cnn", "1.0.0");

        org.assertj.core.api.Assertions.assertThat(model.get("metrics").get("macroF1").asDouble())
                .isEqualTo(0.94);
        mockMvc.perform(get("/api/v1/models").header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].name").value("forda-cnn"))
                .andExpect(jsonPath("$[0].stage").value("STAGING"));
    }

    @Test
    void promotionArchivesThePreviousProductionVersion() throws Exception {
        UUID tenant = UUID.randomUUID();
        String admin = tokenFor(tenant, "ADMIN");
        String first = register(admin, "forda-cnn", "1.0.0").get("id").asText();
        String second = register(admin, "forda-cnn", "1.1.0").get("id").asText();

        mockMvc.perform(post("/api/v1/models/" + first + "/promote")
                        .header("Authorization", admin))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.stage").value("PRODUCTION"));
        mockMvc.perform(post("/api/v1/models/" + second + "/promote")
                        .header("Authorization", admin))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.stage").value("PRODUCTION"));

        mockMvc.perform(get("/api/v1/models").header("Authorization", admin))
                .andExpect(jsonPath("$[0].stage").value("PRODUCTION"))
                .andExpect(jsonPath("$[1].stage").value("ARCHIVED"));
    }

    @Test
    void rejectsAnUnauthorisedPromotion() throws Exception {
        String engineer = tokenFor(UUID.randomUUID(), "ENGINEER");
        String id = register(engineer, "wafer-cnn", "1.0.0").get("id").asText();

        mockMvc.perform(post("/api/v1/models/" + id + "/promote")
                        .header("Authorization", engineer))
                .andExpect(status().isForbidden());
    }

    @Test
    void rejectsDuplicateNameAndVersion() throws Exception {
        String token = tokenFor(UUID.randomUUID(), "ENGINEER");
        register(token, "wafer-cnn", "1.0.0");

        mockMvc.perform(post("/api/v1/models")
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"name":"wafer-cnn","version":"1.0.0",
                                 "artifactChecksum":"%s"}
                                """.formatted(CHECKSUM)))
                .andExpect(status().isConflict());
    }

    @Test
    void hidesModelsFromOtherTenants() throws Exception {
        register(tokenFor(UUID.randomUUID(), "ENGINEER"), "cwru-tcn", "1.0.0");

        mockMvc.perform(get("/api/v1/models")
                        .header("Authorization", tokenFor(UUID.randomUUID(), "ENGINEER")))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(0));
    }

    @Test
    void resolvesTheProductionVersionOfAModel() throws Exception {
        UUID tenant = UUID.randomUUID();
        String admin = tokenFor(tenant, "ADMIN");
        String first = register(admin, "industryguard-cnn", "1.0.0").get("id").asText();
        String second = register(admin, "industryguard-cnn", "1.1.0").get("id").asText();

        mockMvc.perform(post("/api/v1/models/" + first + "/promote").header("Authorization", admin))
                .andExpect(status().isOk());
        mockMvc.perform(get("/api/v1/models/production")
                        .param("name", "industryguard-cnn")
                        .header("Authorization", admin))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.version").value("1.0.0"))
                .andExpect(jsonPath("$.stage").value("PRODUCTION"));

        mockMvc.perform(post("/api/v1/models/" + second + "/promote").header("Authorization", admin))
                .andExpect(status().isOk());
        mockMvc.perform(get("/api/v1/models/production")
                        .param("name", "industryguard-cnn")
                        .header("Authorization", admin))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.version").value("1.1.0"))
                .andExpect(jsonPath("$.stage").value("PRODUCTION"));
    }

    @Test
    void reports404WhenNoProductionVersionExists() throws Exception {
        String token = tokenFor(UUID.randomUUID(), "ENGINEER");
        register(token, "forda-cnn", "1.0.0");

        mockMvc.perform(get("/api/v1/models/production")
                        .param("name", "forda-cnn")
                        .header("Authorization", token))
                .andExpect(status().isNotFound());
        mockMvc.perform(get("/api/v1/models/production")
                        .param("name", "unknown-model")
                        .header("Authorization", token))
                .andExpect(status().isNotFound());
    }

    @Test
    void keepsProductionVersionsTenantScoped() throws Exception {
        UUID owner = UUID.randomUUID();
        String admin = tokenFor(owner, "ADMIN");
        String id = register(admin, "forda-cnn", "1.0.0").get("id").asText();
        mockMvc.perform(post("/api/v1/models/" + id + "/promote").header("Authorization", admin))
                .andExpect(status().isOk());

        mockMvc.perform(get("/api/v1/models/production")
                        .param("name", "forda-cnn")
                        .header("Authorization", tokenFor(UUID.randomUUID(), "ENGINEER")))
                .andExpect(status().isNotFound());
    }

    @Test
    void refusesAnonymousAccess() throws Exception {
        mockMvc.perform(get("/api/v1/models"))
                .andExpect(status().isUnauthorized());
        mockMvc.perform(get("/api/v1/models/production").param("name", "forda-cnn"))
                .andExpect(status().isUnauthorized());
    }
}
