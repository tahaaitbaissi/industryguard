package com.industryguard.notification.api;

import com.industryguard.notification.api.dto.AlertNotificationRequest;
import com.industryguard.notification.api.dto.NotificationResponse;
import com.industryguard.notification.service.NotificationService;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.UUID;

/**
 * Notification endpoints.
 */
@RestController
@RequestMapping("/api/v1/notifications")
public class NotificationController {

    private final NotificationService notificationService;

    public NotificationController(NotificationService notificationService) {
        this.notificationService = notificationService;
    }

    @PostMapping("/alert")
    public List<NotificationResponse> fanout(@Valid @RequestBody AlertNotificationRequest request) {
        return notificationService.fanout(request);
    }

    @GetMapping
    public List<NotificationResponse> list() {
        return notificationService.list();
    }

    @PostMapping("/{id}/retry")
    public NotificationResponse retry(@PathVariable UUID id) {
        return notificationService.retry(id);
    }
}
