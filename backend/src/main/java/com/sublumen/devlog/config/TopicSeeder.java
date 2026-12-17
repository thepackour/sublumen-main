package com.sublumen.devlog.config;

import com.sublumen.devlog.domain.Topic;
import com.sublumen.devlog.repository.SpringDataJpaTopicRepository;
import org.springframework.boot.ApplicationRunner;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/** 주제 테이블이 비어 있으면 처음 주제 세 개를 넣는다. */
@Configuration
public class TopicSeeder {

    @Bean
    ApplicationRunner seedTopics(SpringDataJpaTopicRepository topics) {
        return args -> {
            if (topics.count() > 0) return;
            topics.save(new Topic("monologue", "혼잣말", 1));
            topics.save(new Topic("post-ai", "포스트 AI", 2));
            topics.save(new Topic("society", "사회", 3));
        };
    }
}
