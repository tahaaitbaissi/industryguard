package com.industryguard.inference.service;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.stereotype.Component;

/**
 * Publishes stored predictions to Kafka. The alert service consumes the topic.
 */
@Component
public class PredictionPublisher {

    private final KafkaTemplate<Object, Object> kafka;
    private final String topic;

    public PredictionPublisher(KafkaTemplate<Object, Object> kafka,
                               @Value("${industryguard.kafka.predictions-topic:industryguard.predictions}")
                               String topic) {
        this.kafka = kafka;
        this.topic = topic;
    }

    public void publish(PredictionEvent event) {
        kafka.send(topic, event.tenantId().toString(), event);
    }
}
