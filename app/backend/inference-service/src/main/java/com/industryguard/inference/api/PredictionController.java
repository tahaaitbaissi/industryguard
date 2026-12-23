package com.industryguard.inference.api;

import com.industryguard.inference.api.dto.PredictRequest;
import com.industryguard.inference.api.dto.PredictionResponse;
import com.industryguard.inference.service.PredictionService;
import jakarta.validation.Valid;
import org.springframework.http.HttpHeaders;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.UUID;

/**
 * Prediction endpoints.
 */
@RestController
@RequestMapping("/api/v1/predictions")
public class PredictionController {

    private final PredictionService predictionService;

    public PredictionController(PredictionService predictionService) {
        this.predictionService = predictionService;
    }

    @PostMapping
    public PredictionResponse predict(@Valid @RequestBody PredictRequest request,
                                      @RequestHeader(HttpHeaders.AUTHORIZATION) String authorization) {
        return predictionService.predict(request.assetId(), request.window(), authorization);
    }

    @GetMapping
    public List<PredictionResponse> list(@RequestParam(required = false) UUID assetId) {
        return predictionService.list(assetId);
    }
}
