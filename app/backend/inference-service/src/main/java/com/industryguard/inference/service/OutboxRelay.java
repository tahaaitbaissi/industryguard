package com.industryguard.inference.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.industryguard.inference.domain.OutboxEvent;
import com.industryguard.inference.repository.OutboxRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

/**
 * Relays pending outbox events to Kafka.
 *
 * <p>Delivery is at-least-once: an event is marked published only after the Kafka send
 * completes. If the broker is unavailable the row stays pending, its attempt counter is
 * incremented, and the next poll retries it. Consumers must therefore deduplicate by
 * event identity (the alert service deduplicates by prediction id).</p>
 */
@Component
public class OutboxRelay {

    private static final Logger log = LoggerFactory.getLogger(OutboxRelay.class);
    private static final long SEND_TIMEOUT_SECONDS = 10;

    private final OutboxRepository outbox;
    private final KafkaTemplate<Object, Object> kafka;
    private final ObjectMapper objectMapper;

    public OutboxRelay(OutboxRepository outbox, KafkaTemplate<Object, Object> kafka,
                       ObjectMapper objectMapper) {
        this.outbox = outbox;
        this.kafka = kafka;
        this.objectMapper = objectMapper;
    }

    /**
     * Publishes every pending outbox event once and returns how many succeeded.
     */
    @Scheduled(fixedDelayString = "${industryguard.outbox.poll-interval:2000}",
            initialDelayString = "${industryguard.outbox.initial-delay:5000}")
    @Transactional
    public int relayPending() {
        List<OutboxEvent> pending = outbox.findTop50ByPublishedAtIsNullOrderByCreatedAtAsc();
        int published = 0;
        for (OutboxEvent event : pending) {
            try {
                PredictionEvent payload = objectMapper.readValue(event.getPayload(),
                        PredictionEvent.class);
                CompletableFuture<?> send = kafka.send(event.getTopic(), event.getEventKey(),
                        payload);
                if (send == null) {
                    throw new IllegalStateException("Kafka producer returned no send future");
                }
                send.get(SEND_TIMEOUT_SECONDS, TimeUnit.SECONDS);
                event.markPublished();
                published++;
            } catch (InterruptedException interrupted) {
                Thread.currentThread().interrupt();
                event.recordAttempt();
                log.warn("Outbox relay interrupted for event {}", event.getId());
            } catch (Exception failure) {
                event.recordAttempt();
                log.warn("Outbox publish failed for event {} (attempt {}): {}",
                        event.getId(), event.getAttempts(), failure.toString());
            }
            outbox.save(event);
        }
        return published;
    }
}
