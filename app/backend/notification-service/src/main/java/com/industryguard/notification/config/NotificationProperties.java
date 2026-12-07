package com.industryguard.notification.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

import java.util.List;

/**
 * Configured delivery channels.
 *
 * @param webhookUrls webhook endpoints receiving one notification per alert
 */
@ConfigurationProperties(prefix = "industryguard.notifications")
public record NotificationProperties(List<String> webhookUrls) {

    public NotificationProperties {
        webhookUrls = webhookUrls == null ? List.of() : List.copyOf(webhookUrls);
    }
}
