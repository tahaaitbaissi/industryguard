package com.industryguard.asset.api;

import com.industryguard.asset.api.dto.AssetResponse;
import com.industryguard.asset.api.dto.CreateAssetRequest;
import com.industryguard.asset.service.AssetService;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

/**
 * Asset endpoints.
 */
@RestController
@RequestMapping("/api/v1/assets")
public class AssetController {

    private final AssetService assetService;

    public AssetController(AssetService assetService) {
        this.assetService = assetService;
    }

    @GetMapping
    public List<AssetResponse> list() {
        return assetService.listAssets();
    }

    @PostMapping
    public AssetResponse create(@Valid @RequestBody CreateAssetRequest request) {
        return assetService.createAsset(request);
    }
}
