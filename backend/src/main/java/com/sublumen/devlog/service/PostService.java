package com.sublumen.devlog.service;

import com.sublumen.devlog.domain.Post;
import com.sublumen.devlog.domain.Tag;
import com.sublumen.devlog.domain.Topic;
import com.sublumen.devlog.repository.SpringDataJpaPostRepository;
import com.sublumen.devlog.repository.SpringDataJpaTagRepository;
import com.sublumen.devlog.repository.SpringDataJpaTopicRepository;
import com.sublumen.devlog.web.dto.PostRequest;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;
import java.util.NoSuchElementException;

@Service
@Transactional
public class PostService {

    private final SpringDataJpaPostRepository postRepository;
    private final SpringDataJpaTagRepository tagRepository;
    private final SpringDataJpaTopicRepository topicRepository;

    public PostService(SpringDataJpaPostRepository postRepository,
                       SpringDataJpaTagRepository tagRepository,
                       SpringDataJpaTopicRepository topicRepository) {
        this.postRepository = postRepository;
        this.tagRepository = tagRepository;
        this.topicRepository = topicRepository;
    }

    @Transactional(readOnly = true)
    public Page<Post> getPosts(String topic, Pageable pageable) {
        if (topic == null || topic.isBlank()) {
            return postRepository.findAllByDeletedAtIsNull(pageable);
        }
        return postRepository.findAllByTopicAndDeletedAtIsNull(topic(topic), pageable);
    }

    /** 글을 읽으면 조회수를 하나 올린다. */
    public Post readPost(Integer id) {
        Post post = find(id);
        post.increaseViews();
        return post;
    }

    public Post createPost(PostRequest request) {
        requireText(request.getTitle(), "title");
        requireText(request.getTopic(), "topic");
        Post post = Post.builder()
                .title(request.getTitle().trim())
                .topic(topic(request.getTopic()))
                .content(request.getContent() == null ? "" : request.getContent())
                .build();
        post.replaceTags(resolveTags(request.getTags()));
        return postRepository.save(post);
    }

    public Post updatePost(Integer id, PostRequest request) {
        Post post = find(id);
        if (request.getTitle() != null) {
            requireText(request.getTitle(), "title");
            post.updateTitle(request.getTitle().trim());
        }
        if (request.getTopic() != null) post.updateTopic(topic(request.getTopic()));
        if (request.getContent() != null) post.updateContent(request.getContent());
        if (request.getTags() != null) post.replaceTags(resolveTags(request.getTags()));
        return post;
    }

    /** 소프트 삭제: deleted_at만 채우고 목록·조회에서 뺀다. */
    public void deletePost(Integer id) {
        find(id).setDeletedAt(LocalDateTime.now());
    }

    private Topic topic(String slug) {
        return topicRepository.findBySlug(slug.trim()).orElseThrow(
                () -> new NoSuchElementException("존재하지 않는 주제입니다: " + slug));
    }

    private Post find(Integer id) {
        return postRepository.findByIdAndDeletedAtIsNull(id).orElseThrow(
                () -> new NoSuchElementException("존재하지 않는 글입니다."));
    }

    private List<Tag> resolveTags(List<String> names) {
        if (names == null) return List.of();
        return names.stream()
                .map(String::trim)
                .filter(n -> !n.isEmpty())
                .distinct()
                .map(n -> tagRepository.getTagByName(n).orElseGet(() -> tagRepository.save(new Tag(n))))
                .toList();
    }

    private static void requireText(String value, String field) {
        if (value == null || value.isBlank()) {
            throw new IllegalArgumentException(field + "는 비어 있을 수 없습니다.");
        }
    }
}
