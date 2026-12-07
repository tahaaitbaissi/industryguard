package com.industryguard.asset.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.util.UUID;

/**
 * A monitored machine inside a site.
 */
@Entity
@Table(name = "assets")
public class Asset {

    @Id
    private UUID id;

    @Column(name = "tenant_id", nullable = false)
    private UUID tenantId;

    @Column(name = "site_id", nullable = false)
    private UUID siteId;

    @Column(nullable = false, length = 64)
    private String code;

    @Column(nullable = false, length = 160)
    private String name;

    @Column(length = 64)
    private String category;

    @Column(length = 32)
    private String criticality;

    @Column(nullable = false)
    private boolean active = true;

    protected Asset() {
    }

    public Asset(UUID id, UUID tenantId, UUID siteId, String code, String name,
                 String category, String criticality) {
        this.id = id;
        this.tenantId = tenantId;
        this.siteId = siteId;
        this.code = code;
        this.name = name;
        this.category = category;
        this.criticality = criticality;
    }

    public UUID getId() {
        return id;
    }

    public UUID getTenantId() {
        return tenantId;
    }

    public UUID getSiteId() {
        return siteId;
    }

    public String getCode() {
        return code;
    }

    public String getName() {
        return name;
    }

    public String getCategory() {
        return category;
    }

    public String getCriticality() {
        return criticality;
    }

    public boolean isActive() {
        return active;
    }
}
