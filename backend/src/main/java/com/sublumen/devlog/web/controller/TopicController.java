package com.sublumen.devlog.web.controller;

import com.sublumen.devlog.common.ApiResponse;
import com.sublumen.devlog.service.TopicService;
import com.sublumen.devlog.web.dto.TopicRequest;
import com.sublumen.devlog.web.dto.TopicResponse;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.net.URI;
import java.util.List;

/**
 * GET    /api/topics          주제 목록 (순서대로)
 * POST   /api/topics          주제 추가   ┐
 * PATCH  /api/topics/{slug}   이름·순서 변경 ├ X-Admin-Token 필요
 * DELETE /api/topics/{slug}   삭제 (글이 없을 때만) ┘
 */
@RestController
@RequestMapping("/api/topics")
public class TopicController {

    private final TopicService topicService;

    public TopicController(TopicService topicService) {
        this.topicService = topicService;
    }

    @GetMapping({"", "/"})
    public ResponseEntity<ApiResponse<List<TopicResponse>>> getTopics() {
        List<TopicResponse> res = topicService.getTopics().stream().map(TopicResponse::from).toList();
        return ResponseEntity.ok(ApiResponse.of("조회에 성공했습니다.", res));
    }

    @PostMapping({"", "/"})
    public ResponseEntity<ApiResponse<TopicResponse>> createTopic(@RequestBody TopicRequest request) {
        TopicResponse res = TopicResponse.from(topicService.createTopic(request));
        return ResponseEntity.created(URI.create("/api/topics/" + res.slug()))
                .body(ApiResponse.of("성공적으로 생성했습니다.", res));
    }

    @PatchMapping("/{slug}")
    public ResponseEntity<ApiResponse<TopicResponse>> updateTopic(
            @PathVariable String slug, @RequestBody TopicRequest request) {
        TopicResponse res = TopicResponse.from(topicService.updateTopic(slug, request));
        return ResponseEntity.ok(ApiResponse.of("성공적으로 변경했습니다.", res));
    }

    @DeleteMapping("/{slug}")
    public ResponseEntity<Void> deleteTopic(@PathVariable String slug) {
        topicService.deleteTopic(slug);
        return ResponseEntity.noContent().build();
    }
}
