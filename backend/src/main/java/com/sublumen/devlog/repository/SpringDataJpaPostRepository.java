package com.sublumen.devlog.repository;

import com.sublumen.devlog.domain.Post;
import com.sublumen.devlog.domain.Topic;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
public interface SpringDataJpaPostRepository extends JpaRepository<Post, Integer> {
    Page<Post> findAllByDeletedAtIsNull(Pageable pageable);
    Page<Post> findAllByTopicAndDeletedAtIsNull(Topic topic, Pageable pageable);
    Optional<Post> findByIdAndDeletedAtIsNull(Integer id);
    boolean existsByTopicAndDeletedAtIsNull(Topic topic);
}
