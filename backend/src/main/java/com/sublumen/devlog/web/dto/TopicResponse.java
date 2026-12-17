package com.sublumen.devlog.web.dto;

import com.sublumen.devlog.domain.Topic;

public record TopicResponse(String slug, String name, Integer sortOrder) {
    public static TopicResponse from(Topic t) {
        return new TopicResponse(t.getSlug(), t.getName(), t.getSortOrder());
    }
}
