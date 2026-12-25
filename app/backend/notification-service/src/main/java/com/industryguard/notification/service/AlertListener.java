package com.industryguard.notification.service;

import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;

/**
 * Consumes alert-created events from Kafka and fans out notifications.
 */
@Component
public class AlertListener {

    private final NotificationService notificationService;

    public AlertListener(NotificationService notificationService) {
        this.notificationService = notificationService;
    }

    @KafkaListener(
            topics = "${industryguard.kafka.alerts-topic:industryguard.alerts}",
            groupId = "notification-service")
    public void onAlertCreated(AlertCreatedEvent event) {
        notificationService.onAlertCreated(event);
    }
}
