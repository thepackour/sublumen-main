package com.sublumen.devlog.web.controller;

import com.sublumen.devlog.common.ApiResponse;
import com.sublumen.devlog.domain.Post;
import com.sublumen.devlog.service.PostService;
import com.sublumen.devlog.web.dto.PostRequest;
import com.sublumen.devlog.web.dto.PostResponse;
import com.sublumen.devlog.web.dto.PostSummary;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.data.web.PageableDefault;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.net.URI;

/**
 * GET    /api/posts/?topic=   목록 (최신순, 페이지: page, size)
 * GET    /api/posts/{id}      단일 글 (조회수 +1)
 * POST   /api/posts           작성   ┐
 * PATCH  /api/posts/{id}      수정   ├ X-Admin-Token 필요 (AdminTokenInterceptor)
 * DELETE /api/posts/{id}      삭제   ┘
 */
@RestController
@RequestMapping("/api/posts")
public class PostController {

    private final PostService postService;

    public PostController(PostService postService) {
        this.postService = postService;
    }

    @GetMapping({"", "/"})
    public ResponseEntity<ApiResponse<Page<PostSummary>>> getPosts(
            @RequestParam(required = false) String topic,
            @PageableDefault(size = 10, sort = "createdAt", direction = Sort.Direction.DESC) Pageable pageable) {
        Page<PostSummary> res = postService.getPosts(topic, pageable).map(PostSummary::from);
        return ResponseEntity.ok(ApiResponse.of("조회에 성공했습니다.", res));
    }

    @GetMapping("/{id}")
    public ResponseEntity<ApiResponse<PostResponse>> getPost(@PathVariable Integer id) {
        Post res = postService.readPost(id);
        return ResponseEntity.ok(ApiResponse.of("조회에 성공했습니다.", PostResponse.from(res)));
    }

    @PostMapping({"", "/"})
    public ResponseEntity<ApiResponse<PostResponse>> createPost(@RequestBody PostRequest request) {
        Post res = postService.createPost(request);
        URI location = URI.create("/api/posts/" + res.getId());
        return ResponseEntity.created(location)
                .body(ApiResponse.of("성공적으로 생성했습니다.", PostResponse.from(res)));
    }

    @PatchMapping("/{id}")
    public ResponseEntity<ApiResponse<PostResponse>> updatePost(
            @PathVariable Integer id,
            @RequestBody PostRequest request) {
        Post res = postService.updatePost(id, request);
        return ResponseEntity.ok(ApiResponse.of("성공적으로 변경했습니다.", PostResponse.from(res)));
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> deletePost(@PathVariable Integer id) {
        postService.deletePost(id);
        return ResponseEntity.noContent().build();
    }
}
