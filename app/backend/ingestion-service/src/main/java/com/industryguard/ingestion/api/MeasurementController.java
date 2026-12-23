package com.industryguard.ingestion.api;

import com.industryguard.ingestion.api.dto.CreateMeasurementRequest;
import com.industryguard.ingestion.api.dto.MeasurementResponse;
import com.industryguard.ingestion.api.dto.MeasurementWindowResponse;
import com.industryguard.ingestion.service.MeasurementService;
import jakarta.validation.Valid;
import org.springframework.http.HttpHeaders;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.UUID;

/**
 * Measurement endpoints.
 */
@RestController
@RequestMapping("/api/v1/measurements")
public class MeasurementController {

    private final MeasurementService measurementService;

    public MeasurementController(MeasurementService measurementService) {
        this.measurementService = measurementService;
    }

    @PostMapping
    public MeasurementResponse ingest(@Valid @RequestBody CreateMeasurementRequest request,
                                      @RequestHeader(HttpHeaders.AUTHORIZATION) String authorization) {
        return measurementService.ingest(request, authorization);
    }

    @GetMapping
    public List<MeasurementResponse> list() {
        return measurementService.list();
    }

    @GetMapping("/{id}")
    public MeasurementResponse get(@PathVariable UUID id) {
        return measurementService.get(id);
    }

    @GetMapping("/{id}/window")
    public MeasurementWindowResponse getWindow(@PathVariable UUID id) {
        return measurementService.getWindow(id);
    }
}
