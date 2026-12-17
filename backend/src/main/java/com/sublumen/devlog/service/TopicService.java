package com.sublumen.devlog.service;

import com.sublumen.devlog.domain.Topic;
import com.sublumen.devlog.repository.SpringDataJpaPostRepository;
import com.sublumen.devlog.repository.SpringDataJpaTopicRepository;
import com.sublumen.devlog.web.dto.TopicRequest;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.NoSuchElementException;
import java.util.regex.Pattern;

@Service
@Transactional
public class TopicService {

    /** URL 에 들어가는 값(/posts/{slug}): 영문 소문자·숫자·하이픈만. 화면 이름은 name 에 한글로. */
    private static final Pattern SLUG = Pattern.compile("^[a-z0-9]+(-[a-z0-9]+)*$");

    private final SpringDataJpaTopicRepository topicRepository;
    private final SpringDataJpaPostRepository postRepository;

    public TopicService(SpringDataJpaTopicRepository topicRepository,
                        SpringDataJpaPostRepository postRepository) {
        this.topicRepository = topicRepository;
        this.postRepository = postRepository;
    }

    @Transactional(readOnly = true)
    public List<Topic> getTopics() {
        return topicRepository.findAllByOrderBySortOrderAscIdAsc();
    }

    public Topic createTopic(TopicRequest request) {
        String slug = checkSlug(request.getSlug());
        String name = checkName(request.getName());
        if (topicRepository.existsBySlug(slug)) {
            throw new IllegalStateException("이미 있는 주제입니다: " + slug);
        }
        int order = request.getSortOrder() != null ? request.getSortOrder()
                : getTopics().stream().mapToInt(Topic::getSortOrder).max().orElse(0) + 1;
        return topicRepository.save(new Topic(slug, name, order));
    }

    public Topic updateTopic(String slug, TopicRequest request) {
        Topic topic = find(slug);
        if (request.getSlug() != null && !request.getSlug().equals(topic.getSlug())) {
            String next = checkSlug(request.getSlug());
            if (topicRepository.existsBySlug(next)) {
                throw new IllegalStateException("이미 있는 주제입니다: " + next);
            }
            topic.changeSlug(next);
        }
        if (request.getName() != null) topic.rename(checkName(request.getName()));
        if (request.getSortOrder() != null) topic.reorder(request.getSortOrder());
        return topic;
    }

    /** 글이 남아 있는 주제는 지우지 않는다. */
    public void deleteTopic(String slug) {
        Topic topic = find(slug);
        if (postRepository.existsByTopicAndDeletedAtIsNull(topic)) {
            throw new IllegalStateException("글이 남아 있는 주제는 지울 수 없습니다.");
        }
        topicRepository.delete(topic);
    }

    private Topic find(String slug) {
        return topicRepository.findBySlug(slug).orElseThrow(
                () -> new NoSuchElementException("존재하지 않는 주제입니다: " + slug));
    }

    private static String checkSlug(String slug) {
        String s = slug == null ? "" : slug.trim().toLowerCase();
        if (s.length() > 40 || !SLUG.matcher(s).matches()) {
            throw new IllegalArgumentException("slug 는 영문 소문자, 숫자, 하이픈으로 40자 이하여야 합니다.");
        }
        return s;
    }

    private static String checkName(String name) {
        String n = name == null ? "" : name.trim();
        if (n.isEmpty() || n.length() > 30) {
            throw new IllegalArgumentException("name 은 1~30자여야 합니다.");
        }
        return n;
    }
}
