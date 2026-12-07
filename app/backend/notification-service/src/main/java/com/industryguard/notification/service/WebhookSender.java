package com.industryguard.notification.service;

import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

/**
 * Sends the JSON payload to a configured webhook.
 */
@Component
public class WebhookSender {

    private final RestClient client;

    public WebhookSender(RestClient webhookRestClient) {
        this.client = webhookRestClient;
    }

    public void send(String url, String jsonPayload) {
        client.post()
                .uri(url)
                .contentType(MediaType.APPLICATION_JSON)
                .body(jsonPayload)
                .retrieve()
                .toBodilessEntity();
    }
}
