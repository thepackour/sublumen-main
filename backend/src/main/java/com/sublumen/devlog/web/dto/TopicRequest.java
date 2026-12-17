package com.sublumen.devlog.web.dto;

import lombok.*;

/** 주제 추가/수정 요청. PATCH 에서는 null 인 필드는 바꾸지 않는다. */
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
public class TopicRequest {
    String slug;
    String name;
    Integer sortOrder;
}
