package com.sublumen.devlog.web.dto;

import com.sublumen.devlog.domain.Post;
import com.sublumen.devlog.domain.PostTag;
import lombok.AccessLevel;
import lombok.Builder;
import lombok.Getter;

import java.time.LocalDateTime;
import java.util.List;

/** 목록용 응답: 본문 대신 마크다운 기호를 걷어낸 짧은 요약(excerpt)을 준다. */
@Getter
@Builder(access = AccessLevel.PRIVATE)
public class PostSummary {

    private static final int EXCERPT_LENGTH = 140;

    private Integer id;
    private String topic;
    private String title;
    private String excerpt;
    private Long views;
    private List<String> tags;
    private LocalDateTime createdAt;

    public static PostSummary from(Post post) {
        return PostSummary.builder()
                .id(post.getId())
                .topic(post.getTopic().getSlug())
                .title(post.getTitle())
                .excerpt(excerpt(post.getContent()))
                .views(post.getViews())
                .tags(post.getPostTags().stream()
                        .map(PostTag::getTag)
                        .map(t -> t.getName())
                        .toList())
                .createdAt(post.getCreatedAt())
                .build();
    }

    static String excerpt(String markdown) {
        if (markdown == null) return "";
        String text = markdown
                .replaceAll("(?s)```.*?```", " ")          // 코드 블록
                .replaceAll("!\\[[^\\]]*]\\([^)]*\\)", " ")   // 이미지
                .replaceAll("\\[([^\\]]*)]\\([^)]*\\)", "$1") // 링크는 글자만
                .replaceAll("(?m)^\\s{0,3}(#{1,6}|>|[-*+]|\\d+\\.)\\s+", "") // 제목·인용·목록 기호
                .replaceAll("[*_`~]", "")
                .replaceAll("\\s+", " ")
                .trim();
        if (text.length() <= EXCERPT_LENGTH) return text;
        return text.substring(0, EXCERPT_LENGTH).trim() + "…";
    }
}
