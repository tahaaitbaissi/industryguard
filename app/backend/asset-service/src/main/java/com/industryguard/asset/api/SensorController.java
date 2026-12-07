package com.industryguard.asset.api;

import com.industryguard.asset.api.dto.CreateSensorRequest;
import com.industryguard.asset.api.dto.SensorResponse;
import com.industryguard.asset.service.AssetService;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.UUID;

/**
 * Sensor endpoints.
 */
@RestController
@RequestMapping("/api/v1/sensors")
public class SensorController {

    private final AssetService assetService;

    public SensorController(AssetService assetService) {
        this.assetService = assetService;
    }

    @GetMapping
    public List<SensorResponse> list() {
        return assetService.listSensors();
    }

    @GetMapping("/{id}")
    public SensorResponse get(@PathVariable UUID id) {
        return assetService.getSensor(id);
    }

    @PostMapping
    public SensorResponse create(@Valid @RequestBody CreateSensorRequest request) {
        return assetService.createSensor(request);
    }
}
