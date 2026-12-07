package com.industryguard.maintenance.repository;

import com.industryguard.maintenance.domain.WorkOrder;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

/**
 * Work orders, always filtered by tenant.
 */
public interface WorkOrderRepository extends JpaRepository<WorkOrder, UUID> {

    List<WorkOrder> findByTenantIdOrderByCreatedAtDesc(UUID tenantId);

    Optional<WorkOrder> findByIdAndTenantId(UUID id, UUID tenantId);
}
