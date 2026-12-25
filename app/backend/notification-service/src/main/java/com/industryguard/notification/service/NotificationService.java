package com.industryguard.notification.service;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.industryguard.common.security.TenantContext;
import com.industryguard.notification.api.dto.AlertNotificationRequest;
import com.industryguard.notification.api.dto.NotificationResponse;
import com.industryguard.notification.config.NotificationProperties;
import com.industryguard.notification.domain.Notification;
import com.industryguard.notification.repository.NotificationRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.client.RestClientException;

import java.util.ArrayList;
import java.util.List;
import java.util.NoSuchElementException;
import java.util.UUID;

/**
 * Creates one notification per configured webhook and delivers it.
 */
@Service
public class NotificationService {

    private static final int MAX_ATTEMPTS = 3;

    private final NotificationRepository notifications;
    private final NotificationProperties properties;
    private final WebhookSender webhookSender;
    private final ObjectMapper objectMapper;

    public NotificationService(NotificationRepository notifications,
                               NotificationProperties properties,
                               WebhookSender webhookSender,
                               ObjectMapper objectMapper) {
        this.notifications = notifications;
        this.properties = properties;
        this.webhookSender = webhookSender;
        this.objectMapper = objectMapper;
    }

    @Transactional
    public List<NotificationResponse> fanout(AlertNotificationRequest request) {
        return fanoutForTenant(TenantContext.require(), request);
    }

    @Transactional
    public List<NotificationResponse> fanoutForTenant(UUID tenantId, AlertNotificationRequest request) {
        List<Notification> created = new ArrayList<>();
        for (String url : properties.webhookUrls()) {
            created.add(new Notification(UUID.randomUUID(), tenantId, "ALERT", request.alertId(),
                    request.assetId(), "WEBHOOK", url,
                    "IndustryGuard alert " + request.severity(),
                    request.message()));
        }
        List<Notification> saved = notifications.saveAll(created);
        saved.forEach(this::deliver);
        return saved.stream().map(NotificationResponse::from).toList();
    }

    @Transactional
    public void onAlertCreated(AlertCreatedEvent event) {
        if (event.alertId() == null || event.tenantId() == null) {
            return;
        }
        if (notifications.existsByTenantIdAndTypeAndReferenceId(event.tenantId(), "ALERT", event.alertId())) {
            return;
        }
        fanoutForTenant(event.tenantId(), new AlertNotificationRequest(
                event.alertId(), event.assetId(), event.severity(), event.message()));
    }

    @Transactional(readOnly = true)
    public List<NotificationResponse> list() {
        return notifications.findByTenantIdOrderByCreatedAtDesc(TenantContext.require()).stream()
                .map(NotificationResponse::from)
                .toList();
    }

    @Transactional
    public NotificationResponse retry(UUID id) {
        Notification notification = notifications.findByIdAndTenantId(id, TenantContext.require())
                .orElseThrow(() -> new NoSuchElementException("Notification not found"));
        if (notification.getAttempts() >= MAX_ATTEMPTS) {
            throw new IllegalStateException("Notification retry limit reached");
        }
        deliver(notification);
        return NotificationResponse.from(notification);
    }

    private void deliver(Notification notification) {
        try {
            webhookSender.send(notification.getRecipient(), payload(notification));
            notification.markSent();
        } catch (RestClientException failure) {
            notification.markFailed(failure.getMessage());
        }
    }

    private String payload(Notification notification) {
        try {
            return objectMapper.writeValueAsString(new WebhookPayload(
                    notification.getReferenceId(), notification.getAssetId(),
                    notification.getSubject(), notification.getBody()));
        } catch (JsonProcessingException impossible) {
            throw new IllegalStateException("Cannot serialize the webhook payload", impossible);
        }
    }

    record WebhookPayload(UUID alertId, UUID assetId, String subject, String message) {
    }
}
