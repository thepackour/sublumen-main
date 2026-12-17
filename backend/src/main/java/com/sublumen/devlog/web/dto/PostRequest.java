package com.sublumen.devlog.web.dto;

import lombok.*;

import java.util.List;

/**
 * 글 생성/수정 요청. PATCH에서는 null인 필드는 바꾸지 않는다.
 * topic은 monologue | diary | society, content는 마크다운 원문.
 */
@Getter
@Setter
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class PostRequest {
    String title;
    String topic;
    String content;
    List<String> tags;
}
