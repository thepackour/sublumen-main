package com.sublumen.devlog.repository;

import com.sublumen.devlog.domain.Topic;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface SpringDataJpaTopicRepository extends JpaRepository<Topic, Integer> {
    Optional<Topic> findBySlug(String slug);
    boolean existsBySlug(String slug);
    List<Topic> findAllByOrderBySortOrderAscIdAsc();
}
