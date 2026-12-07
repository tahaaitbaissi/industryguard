package com.industryguard.asset.service;

import com.industryguard.asset.api.dto.AssetResponse;
import com.industryguard.asset.api.dto.CreateAssetRequest;
import com.industryguard.asset.api.dto.CreateSensorRequest;
import com.industryguard.asset.api.dto.CreateSiteRequest;
import com.industryguard.asset.api.dto.SensorResponse;
import com.industryguard.asset.api.dto.SiteResponse;
import com.industryguard.asset.domain.Asset;
import com.industryguard.asset.domain.Sensor;
import com.industryguard.asset.domain.Site;
import com.industryguard.asset.repository.AssetRepository;
import com.industryguard.asset.repository.SensorRepository;
import com.industryguard.asset.repository.SiteRepository;
import com.industryguard.common.security.TenantContext;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.NoSuchElementException;
import java.util.UUID;

/**
 * Asset catalogue: sites, machines and sensors.
 */
@Service
public class AssetService {

    private final SiteRepository sites;
    private final AssetRepository assets;
    private final SensorRepository sensors;

    public AssetService(SiteRepository sites, AssetRepository assets, SensorRepository sensors) {
        this.sites = sites;
        this.assets = assets;
        this.sensors = sensors;
    }

    @Transactional(readOnly = true)
    public List<SiteResponse> listSites() {
        return sites.findByTenantIdAndActiveTrueOrderByName(TenantContext.require()).stream()
                .map(SiteResponse::from).toList();
    }

    @Transactional
    public SiteResponse createSite(CreateSiteRequest request) {
        UUID tenantId = TenantContext.require();
        Site site = sites.save(new Site(UUID.randomUUID(), tenantId, request.name(), request.country()));
        return SiteResponse.from(site);
    }

    @Transactional(readOnly = true)
    public List<AssetResponse> listAssets() {
        return assets.findByTenantIdAndActiveTrueOrderByCode(TenantContext.require()).stream()
                .map(AssetResponse::from).toList();
    }

    @Transactional
    public AssetResponse createAsset(CreateAssetRequest request) {
        UUID tenantId = TenantContext.require();
        sites.findByIdAndTenantId(request.siteId(), tenantId)
                .orElseThrow(() -> new NoSuchElementException("Site not found"));
        if (assets.existsByTenantIdAndCodeIgnoreCase(tenantId, request.code())) {
            throw new IllegalStateException("Asset code already used");
        }
        Asset asset = assets.save(new Asset(UUID.randomUUID(), tenantId, request.siteId(),
                request.code(), request.name(), request.category(), request.criticality()));
        return AssetResponse.from(asset);
    }

    @Transactional(readOnly = true)
    public List<SensorResponse> listSensors() {
        return sensors.findByTenantIdAndActiveTrueOrderByCode(TenantContext.require()).stream()
                .map(SensorResponse::from).toList();
    }

    @Transactional(readOnly = true)
    public SensorResponse getSensor(UUID sensorId) {
        return sensors.findByIdAndTenantId(sensorId, TenantContext.require())
                .map(SensorResponse::from)
                .orElseThrow(() -> new NoSuchElementException("Sensor not found"));
    }

    @Transactional
    public SensorResponse createSensor(CreateSensorRequest request) {
        UUID tenantId = TenantContext.require();
        assets.findByIdAndTenantId(request.assetId(), tenantId)
                .orElseThrow(() -> new NoSuchElementException("Asset not found"));
        if (sensors.existsByTenantIdAndCodeIgnoreCase(tenantId, request.code())) {
            throw new IllegalStateException("Sensor code already used");
        }
        Sensor sensor = sensors.save(new Sensor(UUID.randomUUID(), tenantId, request.assetId(),
                request.code(), request.kind(), request.unit(), request.samplingRateHz()));
        return SensorResponse.from(sensor);
    }

    @Transactional(readOnly = true)
    public boolean belongsToTenant(UUID assetId, UUID tenantId) {
        return assets.findByIdAndTenantId(assetId, tenantId).isPresent();
    }
}
