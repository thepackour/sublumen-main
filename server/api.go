package main

import (
	"crypto/subtle"
	"encoding/json"
	"errors"
	"io"
	"log"
	"net/http"
	"slices"
	"strconv"
	"strings"
)

type Config struct {
	AdminToken  string   // 비어 있으면 쓰기 요청을 모두 막는다
	CORSOrigins []string // 다른 도메인에서 부를 때만. 같은 도메인(nginx /api)이면 비워 둔다
}

type envelope struct {
	Message string `json:"message"`
	Data    any    `json:"data"`
}

func writeJSON(w http.ResponseWriter, status int, msg string, data any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(status)
	json.NewEncoder(w).Encode(envelope{msg, data})
}

func writeErr(w http.ResponseWriter, err error) {
	var ae *apiError
	if errors.As(err, &ae) {
		writeJSON(w, ae.status, ae.msg, nil)
		return
	}
	log.Printf("error: %v", err)
	writeJSON(w, http.StatusInternalServerError, "서버 오류가 났습니다.", nil)
}

func decode(r *http.Request, v any) error {
	dec := json.NewDecoder(io.LimitReader(r.Body, 2<<20)) // 글 하나 2MB 까지
	if err := dec.Decode(v); err != nil {
		return badRequest("요청 본문은 JSON 객체여야 합니다.")
	}
	return nil
}

func pathID(r *http.Request) (int64, error) {
	id, err := strconv.ParseInt(r.PathValue("id"), 10, 64)
	if err != nil || id < 1 {
		return 0, badRequest("글 번호가 올바르지 않습니다.")
	}
	return id, nil
}

/*
NewHandler 가 만드는 API. 응답은 모두 { "message": "...", "data": ... }.

	GET    /api/posts/?topic=&page=&size=   목록 (최신순, page 는 0부터)
	GET    /api/posts/{id}                  글 하나 (조회수 +1)
	POST   /api/posts                       작성   ┐
	PATCH  /api/posts/{id}                  수정   │
	DELETE /api/posts/{id}                  삭제   ├ X-Admin-Token 필요
	POST   /api/auth/check                  토큰 확인 (204)
	GET    /api/topics                      주제 목록
	POST   /api/topics                      주제 추가
	PATCH  /api/topics/{slug}               이름·순서·slug 변경
	DELETE /api/topics/{slug}               삭제 (글이 없을 때만) ┘
*/
func NewHandler(s *Store, cfg Config) http.Handler {
	mux := http.NewServeMux()

	listPosts := func(w http.ResponseWriter, r *http.Request) {
		q := r.URL.Query()
		page, _ := strconv.Atoi(q.Get("page"))
		size, _ := strconv.Atoi(q.Get("size"))
		res, err := s.ListPosts(q.Get("topic"), page, size)
		if err != nil {
			writeErr(w, err)
			return
		}
		writeJSON(w, 200, "조회에 성공했습니다.", res)
	}
	createPost := func(w http.ResponseWriter, r *http.Request) {
		var in PostInput
		if err := decode(r, &in); err != nil {
			writeErr(w, err)
			return
		}
		p, err := s.CreatePost(in)
		if err != nil {
			writeErr(w, err)
			return
		}
		w.Header().Set("Location", "/api/posts/"+strconv.FormatInt(p.ID, 10))
		writeJSON(w, 201, "성공적으로 생성했습니다.", p)
	}
	mux.HandleFunc("GET /api/posts", listPosts)
	mux.HandleFunc("GET /api/posts/{$}", listPosts)
	mux.HandleFunc("POST /api/posts", createPost)
	mux.HandleFunc("POST /api/posts/{$}", createPost)

	mux.HandleFunc("GET /api/posts/{id}", func(w http.ResponseWriter, r *http.Request) {
		id, err := pathID(r)
		if err == nil {
			var p Post
			if p, err = s.ReadPost(id); err == nil {
				writeJSON(w, 200, "조회에 성공했습니다.", p)
				return
			}
		}
		writeErr(w, err)
	})
	mux.HandleFunc("PATCH /api/posts/{id}", func(w http.ResponseWriter, r *http.Request) {
		var in PostInput
		id, err := pathID(r)
		if err == nil {
			err = decode(r, &in)
		}
		if err == nil {
			var p Post
			if p, err = s.UpdatePost(id, in); err == nil {
				writeJSON(w, 200, "성공적으로 변경했습니다.", p)
				return
			}
		}
		writeErr(w, err)
	})
	mux.HandleFunc("DELETE /api/posts/{id}", func(w http.ResponseWriter, r *http.Request) {
		id, err := pathID(r)
		if err == nil {
			err = s.DeletePost(id)
		}
		if err != nil {
			writeErr(w, err)
			return
		}
		w.WriteHeader(http.StatusNoContent)
	})

	listTopics := func(w http.ResponseWriter, r *http.Request) {
		ts, err := s.ListTopics()
		if err != nil {
			writeErr(w, err)
			return
		}
		writeJSON(w, 200, "조회에 성공했습니다.", ts)
	}
	createTopic := func(w http.ResponseWriter, r *http.Request) {
		var in TopicInput
		if err := decode(r, &in); err != nil {
			writeErr(w, err)
			return
		}
		t, err := s.CreateTopic(in)
		if err != nil {
			writeErr(w, err)
			return
		}
		w.Header().Set("Location", "/api/topics/"+t.Slug)
		writeJSON(w, 201, "성공적으로 생성했습니다.", t)
	}
	mux.HandleFunc("GET /api/topics", listTopics)
	mux.HandleFunc("GET /api/topics/{$}", listTopics)
	mux.HandleFunc("POST /api/topics", createTopic)
	mux.HandleFunc("POST /api/topics/{$}", createTopic)
	mux.HandleFunc("PATCH /api/topics/{slug}", func(w http.ResponseWriter, r *http.Request) {
		var in TopicInput
		if err := decode(r, &in); err != nil {
			writeErr(w, err)
			return
		}
		t, err := s.UpdateTopic(r.PathValue("slug"), in)
		if err != nil {
			writeErr(w, err)
			return
		}
		writeJSON(w, 200, "성공적으로 변경했습니다.", t)
	})
	mux.HandleFunc("DELETE /api/topics/{slug}", func(w http.ResponseWriter, r *http.Request) {
		if err := s.DeleteTopic(r.PathValue("slug")); err != nil {
			writeErr(w, err)
			return
		}
		w.WriteHeader(http.StatusNoContent)
	})

	// 토큰이 맞는지만 확인 (글쓰기 화면이 처음 토큰을 받을 때). withAdmin 을 통과하면 204.
	mux.HandleFunc("POST /api/auth/check", func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusNoContent)
	})
	mux.HandleFunc("GET /api/health", func(w http.ResponseWriter, r *http.Request) {
		writeJSON(w, 200, "ok", nil)
	})
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		writeJSON(w, 404, "없는 주소입니다.", nil)
	})

	return withCORS(cfg.CORSOrigins, withAdmin(cfg.AdminToken, mux))
}

// 쓰기 요청(POST/PATCH/PUT/DELETE)은 X-Admin-Token 이 맞을 때만 통과시킨다.
func withAdmin(token string, next http.Handler) http.Handler {
	want := []byte(token)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.Method {
		case http.MethodGet, http.MethodHead, http.MethodOptions:
			next.ServeHTTP(w, r)
			return
		}
		got := []byte(r.Header.Get("X-Admin-Token"))
		if len(want) == 0 || subtle.ConstantTimeCompare(got, want) != 1 {
			writeJSON(w, http.StatusUnauthorized, "권한이 없습니다.", nil)
			return
		}
		next.ServeHTTP(w, r)
	})
}

func withCORS(origins []string, next http.Handler) http.Handler {
	if len(origins) == 0 {
		return next
	}
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		origin := r.Header.Get("Origin")
		if origin != "" && slices.Contains(origins, origin) {
			h := w.Header()
			h.Set("Access-Control-Allow-Origin", origin)
			h.Add("Vary", "Origin")
			if r.Method == http.MethodOptions {
				h.Set("Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE")
				h.Set("Access-Control-Allow-Headers", "Content-Type, X-Admin-Token")
				w.WriteHeader(http.StatusNoContent)
				return
			}
		}
		next.ServeHTTP(w, r)
	})
}

func splitList(s string) []string {
	var out []string
	for _, p := range strings.Split(s, ",") {
		if p = strings.TrimSpace(p); p != "" {
			out = append(out, p)
		}
	}
	return out
}
