package com.industryguard.notification.config;

import org.apache.kafka.clients.admin.NewTopic;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.kafka.annotation.EnableKafka;
import org.springframework.kafka.config.TopicBuilder;

/**
 * Enables Kafka listeners and declares the alerts topic for notification fan-out.
 */
@Configuration
@EnableKafka
public class KafkaConfig {

    @Bean
    public NewTopic alertsTopic(
            @Value("${industryguard.kafka.alerts-topic:industryguard.alerts}") String topic) {
        return TopicBuilder.name(topic).partitions(1).replicas(1).build();
    }
}
