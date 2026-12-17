package com.sublumen.devlog.web.dto;

import com.sublumen.devlog.domain.Post;
import com.sublumen.devlog.domain.PostTag;
import lombok.AccessLevel;
import lombok.Builder;
import lombok.Getter;

import java.time.LocalDateTime;
import java.util.List;

/** 단일 글 응답: 마크다운 원문 포함. */
@Getter
@Builder(access = AccessLevel.PRIVATE)
public class PostResponse {

    private Integer id;
    private String topic;
    private String title;
    private String content;
    private Long views;
    private List<String> tags;
    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;

    public static PostResponse from(Post post) {
        return PostResponse.builder()
                .id(post.getId())
                .topic(post.getTopic().getSlug())
                .title(post.getTitle())
                .content(post.getContent())
                .views(post.getViews())
                .tags(post.getPostTags().stream()
                        .map(PostTag::getTag)
                        .map(t -> t.getName())
                        .toList())
                .createdAt(post.getCreatedAt())
                .updatedAt(post.getUpdatedAt())
                .build();
    }
}
