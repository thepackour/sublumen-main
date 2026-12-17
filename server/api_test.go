package main

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

const testToken = "test-token"

type resp struct {
	status int
	body   struct {
		Message string          `json:"message"`
		Data    json.RawMessage `json:"data"`
	}
}

func newTestServer(t *testing.T, token string) http.Handler {
	t.Helper()
	s, err := OpenStore(":memory:")
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { s.Close() })
	return NewHandler(s, Config{AdminToken: token})
}

func call(t *testing.T, h http.Handler, method, path, body, token string) resp {
	t.Helper()
	req := httptest.NewRequest(method, path, strings.NewReader(body))
	req.Header.Set("Content-Type", "application/json")
	if token != "" {
		req.Header.Set("X-Admin-Token", token)
	}
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)
	var r resp
	r.status = rec.Code
	if rec.Body.Len() > 0 {
		if err := json.Unmarshal(rec.Body.Bytes(), &r.body); err != nil {
			t.Fatalf("%s %s: bad json %q", method, path, rec.Body.String())
		}
	}
	return r
}

func data[T any](t *testing.T, r resp) T {
	t.Helper()
	var v T
	if err := json.Unmarshal(r.body.Data, &v); err != nil {
		t.Fatalf("decode data: %v (%s)", err, r.body.Data)
	}
	return v
}

func want(t *testing.T, r resp, status int) {
	t.Helper()
	if r.status != status {
		t.Fatalf("status = %d, want %d (%s)", r.status, status, r.body.Message)
	}
}

func TestDefaultTopics(t *testing.T) {
	h := newTestServer(t, testToken)
	r := call(t, h, "GET", "/api/topics", "", "")
	want(t, r, 200)
	ts := data[[]Topic](t, r)
	if len(ts) != 3 || ts[0].Slug != "monologue" || ts[1].Slug != "post-ai" || ts[1].Name != "포스트 AI" || ts[2].Slug != "society" {
		t.Fatalf("topics = %+v", ts)
	}
}

func TestWritesNeedToken(t *testing.T) {
	h := newTestServer(t, testToken)
	body := `{"topic":"monologue","title":"a"}`
	want(t, call(t, h, "POST", "/api/posts", body, ""), 401)
	want(t, call(t, h, "POST", "/api/posts", body, "wrong"), 401)
	want(t, call(t, h, "DELETE", "/api/posts/1", "", ""), 401)

	want(t, call(t, h, "POST", "/api/auth/check", "", "wrong"), 401)
	want(t, call(t, h, "POST", "/api/auth/check", "", testToken), 204)

	open := newTestServer(t, "") // 토큰을 설정하지 않으면 쓰기를 모두 막는다
	want(t, call(t, open, "POST", "/api/topics", `{"slug":"x","name":"x"}`, ""), 401)
}

func TestPostLifecycle(t *testing.T) {
	h := newTestServer(t, testToken)
	r := call(t, h, "POST", "/api/posts", `{"topic":"monologue","title":"첫 글","content":"# 제목\n\n**굵게** [링크](https://x.y)","tags":["밤","밤"," 생각 "]}`, testToken)
	want(t, r, 201)
	first := data[Post](t, r)
	if strings.Join(first.Tags, ",") != "밤,생각" {
		t.Fatalf("tags = %v", first.Tags)
	}
	want(t, call(t, h, "POST", "/api/posts/", `{"topic":"monologue","title":"둘째 글","content":"본문"}`, testToken), 201)
	want(t, call(t, h, "POST", "/api/posts", `{"topic":"society","title":"사회 글"}`, testToken), 201)

	// 주제별 목록, 최신순, 페이지
	pg := data[Page](t, call(t, h, "GET", "/api/posts/?topic=monologue&size=1", "", ""))
	if pg.TotalElements != 2 || pg.TotalPages != 2 || len(pg.Content) != 1 {
		t.Fatalf("page = %+v", pg)
	}
	pg2 := data[Page](t, call(t, h, "GET", "/api/posts?topic=monologue&size=1&page=1", "", ""))
	if pg2.Content[0].Excerpt != "제목 굵게 링크" {
		t.Fatalf("excerpt = %q", pg2.Content[0].Excerpt)
	}
	all := data[Page](t, call(t, h, "GET", "/api/posts", "", ""))
	if all.TotalElements != 3 {
		t.Fatalf("all = %d", all.TotalElements)
	}

	// 조회수
	path := "/api/posts/" + itoa(first.ID)
	call(t, h, "GET", path, "", "")
	p := data[Post](t, call(t, h, "GET", path, "", ""))
	if p.Views != 2 || p.Topic != "monologue" {
		t.Fatalf("post = %+v", p)
	}

	// PATCH 는 보낸 필드만
	u := data[Post](t, call(t, h, "PATCH", path, `{"topic":"post-ai","tags":[]}`, testToken))
	if u.Topic != "post-ai" || u.Title != "첫 글" || len(u.Tags) != 0 {
		t.Fatalf("updated = %+v", u)
	}

	want(t, call(t, h, "DELETE", path, "", testToken), 204)
	want(t, call(t, h, "GET", path, "", ""), 404)
	want(t, call(t, h, "DELETE", path, "", testToken), 404)
	if n := data[Page](t, call(t, h, "GET", "/api/posts?topic=post-ai", "", "")).TotalElements; n != 0 {
		t.Fatalf("post-ai count = %d", n)
	}
}

func TestBadRequests(t *testing.T) {
	h := newTestServer(t, testToken)
	want(t, call(t, h, "POST", "/api/posts", `{"topic":"monologue","title":"  "}`, testToken), 400)
	want(t, call(t, h, "POST", "/api/posts", `not json`, testToken), 400)
	want(t, call(t, h, "POST", "/api/posts", `{"topic":"nope","title":"a"}`, testToken), 404)
	want(t, call(t, h, "GET", "/api/posts?topic=nope", "", ""), 404)
	want(t, call(t, h, "GET", "/api/posts/abc", "", ""), 400)
	want(t, call(t, h, "GET", "/api/nothing", "", ""), 404)
}

func TestTopics(t *testing.T) {
	h := newTestServer(t, testToken)
	want(t, call(t, h, "POST", "/api/topics", `{"slug":"책","name":"책"}`, testToken), 400)
	want(t, call(t, h, "POST", "/api/topics", `{"slug":"write","name":"글쓰기"}`, testToken), 400)
	c := call(t, h, "POST", "/api/topics", `{"slug":"book","name":"책"}`, testToken)
	want(t, c, 201)
	if data[Topic](t, c).SortOrder != 4 {
		t.Fatalf("sortOrder = %+v", data[Topic](t, c))
	}
	want(t, call(t, h, "POST", "/api/topics", `{"slug":"book","name":"또 책"}`, testToken), 409)

	u := data[Topic](t, call(t, h, "PATCH", "/api/topics/book", `{"name":"읽은 책","sortOrder":0}`, testToken))
	if u.Name != "읽은 책" {
		t.Fatalf("updated = %+v", u)
	}
	if ts := data[[]Topic](t, call(t, h, "GET", "/api/topics", "", "")); ts[0].Slug != "book" {
		t.Fatalf("order = %+v", ts)
	}

	want(t, call(t, h, "POST", "/api/posts", `{"topic":"book","title":"글"}`, testToken), 201)
	want(t, call(t, h, "DELETE", "/api/topics/book", "", testToken), 409)
	want(t, call(t, h, "DELETE", "/api/topics/society", "", testToken), 204)
}

func TestExcerptCutsLongText(t *testing.T) {
	got := Excerpt(strings.Repeat("가", 200))
	if !strings.HasSuffix(got, "…") || len([]rune(got)) != excerptLength+1 {
		t.Fatalf("excerpt = %q", got)
	}
}

func itoa(n int64) string { b, _ := json.Marshal(n); return string(b) }
