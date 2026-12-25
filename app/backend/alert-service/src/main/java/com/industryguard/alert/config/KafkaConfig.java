package com.industryguard.alert.config;

import org.apache.kafka.clients.admin.NewTopic;
import org.apache.kafka.common.TopicPartition;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.kafka.annotation.EnableKafka;
import org.springframework.kafka.config.TopicBuilder;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.kafka.listener.DeadLetterPublishingRecoverer;
import org.springframework.kafka.listener.DefaultErrorHandler;
import org.springframework.util.backoff.FixedBackOff;

/**
 * Enables Kafka listeners, creates the predictions and dead-letter topics, and routes
 * failed deliveries to the dead-letter topic after retries.
 */
@Configuration
@EnableKafka
public class KafkaConfig {

    public static final String DEAD_LETTER_SUFFIX = ".DLT";

    @Bean
    public NewTopic predictionsTopic(
            @Value("${industryguard.kafka.predictions-topic:industryguard.predictions}") String topic) {
        return TopicBuilder.name(topic).partitions(1).replicas(1).build();
    }

    @Bean
    public NewTopic alertsTopic(
            @Value("${industryguard.kafka.alerts-topic:industryguard.alerts}") String topic) {
        return TopicBuilder.name(topic).partitions(1).replicas(1).build();
    }

    @Bean
    public NewTopic predictionsDeadLetterTopic(
            @Value("${industryguard.kafka.predictions-topic:industryguard.predictions}") String topic) {
        return TopicBuilder.name(topic + DEAD_LETTER_SUFFIX).partitions(1).replicas(1).build();
    }

    /**
     * Retries a failing prediction event twice, then publishes it to
     * {@code industryguard.predictions.DLT} with the failure headers so it can be
     * inspected and replayed.
     */
    @Bean
    public DefaultErrorHandler kafkaErrorHandler(
            KafkaTemplate<Object, Object> kafka,
            @Value("${industryguard.kafka.predictions-topic:industryguard.predictions}") String topic) {
        DeadLetterPublishingRecoverer recoverer = new DeadLetterPublishingRecoverer(kafka,
                (record, failure) -> new TopicPartition(topic + DEAD_LETTER_SUFFIX,
                        record.partition()));
        return new DefaultErrorHandler(recoverer, new FixedBackOff(200L, 2L));
    }
}
