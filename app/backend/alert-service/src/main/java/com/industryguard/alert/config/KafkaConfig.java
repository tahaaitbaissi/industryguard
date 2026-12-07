package com.industryguard.alert.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.kafka.annotation.EnableKafka;
import org.springframework.kafka.config.TopicBuilder;
import org.apache.kafka.clients.admin.NewTopic;
import org.springframework.beans.factory.annotation.Value;

/**
 * Enables Kafka listeners and creates the predictions topic when the broker allows it.
 */
@Configuration
@EnableKafka
public class KafkaConfig {

    @Bean
    public NewTopic predictionsTopic(
            @Value("${industryguard.kafka.predictions-topic:industryguard.predictions}") String topic) {
        return TopicBuilder.name(topic).partitions(1).replicas(1).build();
    }
}
