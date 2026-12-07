package com.industryguard.asset;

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

class AssetApiIntegrationTest extends AbstractIntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @Autowired
    private JwtService jwtService;

    private String tokenFor(UUID tenantId) {
        return "Bearer " + jwtService.issue(UUID.randomUUID(), tenantId,
                "engineer@industryguard.ma", "ENGINEER", "Engineer");
    }

    private JsonNode postSite(String token, String name) throws Exception {
        String body = mockMvc.perform(post("/api/v1/sites")
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"name\":\"" + name + "\",\"country\":\"MA\"}"))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        return objectMapper.readTree(body);
    }

    @Test
    void createsAndListsSitesWithinTheTenant() throws Exception {
        UUID tenant = UUID.randomUUID();
        String token = tokenFor(tenant);

        JsonNode site = postSite(token, "Casablanca plant");
        mockMvc.perform(get("/api/v1/sites").header("Authorization", token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[?(@.id=='" + site.get("id").asText() + "')]").exists());
    }

    @Test
    void doesNotLeakSitesAcrossTenants() throws Exception {
        String tokenA = tokenFor(UUID.randomUUID());
        String tokenB = tokenFor(UUID.randomUUID());
        postSite(tokenA, "Tenant A plant");

        mockMvc.perform(get("/api/v1/sites").header("Authorization", tokenB))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(0));
    }

    @Test
    void createsAssetAndSensor() throws Exception {
        String token = tokenFor(UUID.randomUUID());
        JsonNode site = postSite(token, "Rabat plant");

        String assetBody = mockMvc.perform(post("/api/v1/assets")
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"siteId":"%s","code":"PMP-01","name":"Feed pump",
                                 "category":"pump","criticality":"HIGH"}
                                """.formatted(site.get("id").asText())))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        JsonNode asset = objectMapper.readTree(assetBody);

        mockMvc.perform(post("/api/v1/sensors")
                        .header("Authorization", token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"assetId":"%s","code":"VIB-01","kind":"vibration",
                                 "unit":"g","samplingRateHz":12000}
                                """.formatted(asset.get("id").asText())))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value("VIB-01"));
    }

    @Test
    void returnsSensorByIdAndHidesItFromOtherTenants() throws Exception {
        String tokenA = tokenFor(UUID.randomUUID());
        JsonNode site = postSite(tokenA, "Fes plant");
        String assetBody = mockMvc.perform(post("/api/v1/assets")
                        .header("Authorization", tokenA)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"siteId":"%s","code":"MTR-01","name":"Motor",
                                 "category":"motor","criticality":"MEDIUM"}
                                """.formatted(site.get("id").asText())))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        JsonNode asset = objectMapper.readTree(assetBody);
        String sensorBody = mockMvc.perform(post("/api/v1/sensors")
                        .header("Authorization", tokenA)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"assetId":"%s","code":"CUR-01","kind":"current",
                                 "unit":"A","samplingRateHz":1000}
                                """.formatted(asset.get("id").asText())))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        JsonNode sensor = objectMapper.readTree(sensorBody);

        mockMvc.perform(get("/api/v1/sensors/" + sensor.get("id").asText())
                        .header("Authorization", tokenA))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.assetId").value(asset.get("id").asText()));

        mockMvc.perform(get("/api/v1/sensors/" + sensor.get("id").asText())
                        .header("Authorization", tokenFor(UUID.randomUUID())))
                .andExpect(status().isNotFound());
    }

    @Test
    void refusesAnonymousAccess() throws Exception {
        mockMvc.perform(get("/api/v1/assets"))
                .andExpect(status().isUnauthorized());
    }
}
