package com.sublumen.devlog.domain;

import java.util.Arrays;
import java.util.NoSuchElementException;

/** 블로그 주제. URL과 API에서는 소문자 slug(monologue, diary, society)로 주고받는다. */
public enum Topic {
    MONOLOGUE("monologue", "혼잣말"),
    DIARY("diary", "일기"),
    SOCIETY("society", "사회");

    private final String slug;
    private final String label;

    Topic(String slug, String label) {
        this.slug = slug;
        this.label = label;
    }

    public String getSlug() {
        return slug;
    }

    public String getLabel() {
        return label;
    }

    public static Topic fromSlug(String slug) {
        return Arrays.stream(values())
                .filter(t -> t.slug.equalsIgnoreCase(slug) || t.name().equalsIgnoreCase(slug))
                .findFirst()
                .orElseThrow(() -> new IllegalArgumentException("알 수 없는 주제입니다: " + slug));
    }
}
