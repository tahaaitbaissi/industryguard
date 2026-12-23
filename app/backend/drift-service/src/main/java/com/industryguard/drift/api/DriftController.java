package com.industryguard.drift.api;

import com.industryguard.drift.api.dto.DriftResponse;
import com.industryguard.drift.service.DriftService;
import org.springframework.http.HttpHeaders;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.UUID;

/**
 * Drift endpoints: an on-demand assessment and the persisted report history.
 */
@RestController
@RequestMapping("/api/v1/drift")
public class DriftController {

    private final DriftService driftService;

    public DriftController(DriftService driftService) {
        this.driftService = driftService;
    }

    @GetMapping
    public DriftResponse evaluate(@RequestParam UUID assetId,
                                  @RequestHeader(HttpHeaders.AUTHORIZATION) String authorization) {
        return driftService.evaluate(assetId, authorization);
    }

    @GetMapping("/reports")
    public List<DriftResponse> reports(@RequestParam(required = false) UUID assetId) {
        return driftService.list(assetId);
    }
}
