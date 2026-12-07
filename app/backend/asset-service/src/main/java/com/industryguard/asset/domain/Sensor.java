package com.industryguard.asset.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.util.UUID;

/**
 * A sensor attached to an asset.
 */
@Entity
@Table(name = "sensors")
public class Sensor {

    @Id
    private UUID id;

    @Column(name = "tenant_id", nullable = false)
    private UUID tenantId;

    @Column(name = "asset_id", nullable = false)
    private UUID assetId;

    @Column(nullable = false, length = 64)
    private String code;

    @Column(nullable = false, length = 32)
    private String kind;

    @Column(length = 32)
    private String unit;

    @Column(name = "sampling_rate_hz")
    private Integer samplingRateHz;

    @Column(nullable = false)
    private boolean active = true;

    protected Sensor() {
    }

    public Sensor(UUID id, UUID tenantId, UUID assetId, String code, String kind,
                  String unit, Integer samplingRateHz) {
        this.id = id;
        this.tenantId = tenantId;
        this.assetId = assetId;
        this.code = code;
        this.kind = kind;
        this.unit = unit;
        this.samplingRateHz = samplingRateHz;
    }

    public UUID getId() {
        return id;
    }

    public UUID getTenantId() {
        return tenantId;
    }

    public UUID getAssetId() {
        return assetId;
    }

    public String getCode() {
        return code;
    }

    public String getKind() {
        return kind;
    }

    public String getUnit() {
        return unit;
    }

    public Integer getSamplingRateHz() {
        return samplingRateHz;
    }

    public boolean isActive() {
        return active;
    }
}
