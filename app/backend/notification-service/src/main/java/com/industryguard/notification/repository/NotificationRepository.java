package com.industryguard.notification.repository;

import com.industryguard.notification.domain.Notification;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

/**
 * Notifications, always filtered by tenant.
 */
public interface NotificationRepository extends JpaRepository<Notification, UUID> {

    List<Notification> findByTenantIdOrderByCreatedAtDesc(UUID tenantId);

    Optional<Notification> findByIdAndTenantId(UUID id, UUID tenantId);

    boolean existsByTenantIdAndTypeAndReferenceId(UUID tenantId, String type, UUID referenceId);
}
