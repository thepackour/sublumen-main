package com.sublumen.devlog.web;

import com.sublumen.devlog.service.PostService;
import com.sublumen.devlog.web.controller.PostController;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.data.domain.Page;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(PostController.class)
@TestPropertySource(properties = "sublumen.admin-token=test-token")
class PostControllerTest {

    @Autowired MockMvc mvc;
    @MockitoBean PostService postService;

    @Test
    void listByTopicWithTrailingSlash() throws Exception {
        when(postService.getPosts(eq("diary"), any())).thenReturn(Page.empty());
        mvc.perform(get("/api/posts/").param("topic", "diary"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.data.content").isArray());
    }

    @Test
    void writeWithoutTokenIsRejected() throws Exception {
        mvc.perform(delete("/api/posts/1")).andExpect(status().isUnauthorized());
        mvc.perform(delete("/api/posts/1").header("X-Admin-Token", "wrong")).andExpect(status().isUnauthorized());
        verify(postService, never()).deletePost(any());
    }

    @Test
    void deleteWithToken() throws Exception {
        mvc.perform(delete("/api/posts/1").header("X-Admin-Token", "test-token"))
                .andExpect(status().isNoContent());
        verify(postService).deletePost(1);
    }
}
