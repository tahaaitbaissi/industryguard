package com.industryguard.asset.api;

import com.industryguard.asset.api.dto.CreateSiteRequest;
import com.industryguard.asset.api.dto.SiteResponse;
import com.industryguard.asset.service.AssetService;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

/**
 * Site endpoints.
 */
@RestController
@RequestMapping("/api/v1/sites")
public class SiteController {

    private final AssetService assetService;

    public SiteController(AssetService assetService) {
        this.assetService = assetService;
    }

    @GetMapping
    public List<SiteResponse> list() {
        return assetService.listSites();
    }

    @PostMapping
    public SiteResponse create(@Valid @RequestBody CreateSiteRequest request) {
        return assetService.createSite(request);
    }
}
