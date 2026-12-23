package com.industryguard.inference.repository;

import com.industryguard.inference.domain.OutboxEvent;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

/**
 * Pending outbox events, oldest first.
 */
public interface OutboxRepository extends JpaRepository<OutboxEvent, UUID> {

    List<OutboxEvent> findTop50ByPublishedAtIsNullOrderByCreatedAtAsc();

    List<OutboxEvent> findByTenantIdOrderByCreatedAtDesc(UUID tenantId);

    long countByPublishedAtIsNull();
}
