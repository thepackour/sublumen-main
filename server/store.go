package main

import (
	"database/sql"
	"errors"
	"fmt"
	"regexp"
	"strings"
	"time"
	"unicode/utf8"

	_ "modernc.org/sqlite"
)

const schema = `
CREATE TABLE IF NOT EXISTS topics (
  id         INTEGER PRIMARY KEY,
  slug       TEXT    NOT NULL UNIQUE,
  name       TEXT    NOT NULL,
  sort_order INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS posts (
  id         INTEGER PRIMARY KEY,
  topic_id   INTEGER NOT NULL REFERENCES topics(id),
  title      TEXT    NOT NULL,
  content    TEXT    NOT NULL DEFAULT '',
  views      INTEGER NOT NULL DEFAULT 0,
  created_at TEXT    NOT NULL,
  updated_at TEXT    NOT NULL,
  deleted_at TEXT
);
CREATE INDEX IF NOT EXISTS posts_topic_created ON posts(topic_id, created_at DESC);
CREATE TABLE IF NOT EXISTS tags (
  id   INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS post_tags (
  post_id INTEGER NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
  tag_id  INTEGER NOT NULL REFERENCES tags(id),
  PRIMARY KEY (post_id, tag_id)
);`

// 처음 띄울 때 넣는 주제. 앞의 세 개가 게시판 종이에 붙는다.
var defaultTopics = []Topic{
	{Slug: "monologue", Name: "혼잣말", SortOrder: 1},
	{Slug: "post-ai", Name: "포스트 AI", SortOrder: 2},
	{Slug: "society", Name: "사회", SortOrder: 3},
}

// /posts/write 처럼 프론트 주소에 쓰는 이름은 주제 slug 로 못 쓴다
var reservedSlugs = map[string]bool{"write": true, "edit": true, "new": true}

var slugRe = regexp.MustCompile(`^[a-z0-9]+(-[a-z0-9]+)*$`)

type Topic struct {
	Slug      string `json:"slug"`
	Name      string `json:"name"`
	SortOrder int    `json:"sortOrder"`
}

type Post struct {
	ID        int64    `json:"id"`
	Topic     string   `json:"topic"`
	Title     string   `json:"title"`
	Content   string   `json:"content"` // 마크다운 원문
	Views     int64    `json:"views"`
	Tags      []string `json:"tags"`
	CreatedAt string   `json:"createdAt"`
	UpdatedAt string   `json:"updatedAt"`
}

type PostSummary struct {
	ID        int64    `json:"id"`
	Topic     string   `json:"topic"`
	Title     string   `json:"title"`
	Excerpt   string   `json:"excerpt"`
	Views     int64    `json:"views"`
	Tags      []string `json:"tags"`
	CreatedAt string   `json:"createdAt"`
}

type Page struct {
	Content       []PostSummary `json:"content"`
	Number        int           `json:"number"`
	Size          int           `json:"size"`
	TotalElements int           `json:"totalElements"`
	TotalPages    int           `json:"totalPages"`
}

// 요청 본문. 포인터가 nil 이면 보내지 않은 필드(PATCH 에서 그대로 둔다).
type PostInput struct {
	Topic   *string   `json:"topic"`
	Title   *string   `json:"title"`
	Content *string   `json:"content"`
	Tags    *[]string `json:"tags"`
}

type TopicInput struct {
	Slug      *string `json:"slug"`
	Name      *string `json:"name"`
	SortOrder *int    `json:"sortOrder"`
}

// 상태 코드를 가진 오류. 핸들러가 { message, data: null } 로 바꾼다.
type apiError struct {
	status int
	msg    string
}

func (e *apiError) Error() string { return e.msg }

func badRequest(f string, a ...any) error { return &apiError{400, fmt.Sprintf(f, a...)} }
func notFound(f string, a ...any) error   { return &apiError{404, fmt.Sprintf(f, a...)} }
func conflict(f string, a ...any) error   { return &apiError{409, fmt.Sprintf(f, a...)} }

type Store struct{ db *sql.DB }

func OpenStore(path string) (*Store, error) {
	dsn := path + "?_pragma=foreign_keys(1)&_pragma=journal_mode(WAL)&_pragma=busy_timeout(5000)"
	if path == ":memory:" {
		dsn = "file::memory:?_pragma=foreign_keys(1)"
	}
	db, err := sql.Open("sqlite", dsn)
	if err != nil {
		return nil, err
	}
	db.SetMaxOpenConns(1) // SQLite 는 쓰기가 하나씩이라 연결 하나면 충분하다
	if _, err := db.Exec(schema); err != nil {
		return nil, err
	}
	var n int
	if err := db.QueryRow(`SELECT COUNT(*) FROM topics`).Scan(&n); err != nil {
		return nil, err
	}
	if n == 0 {
		for _, t := range defaultTopics {
			if _, err := db.Exec(`INSERT INTO topics (slug, name, sort_order) VALUES (?, ?, ?)`, t.Slug, t.Name, t.SortOrder); err != nil {
				return nil, err
			}
		}
	}
	return &Store{db}, nil
}

func (s *Store) Close() error { return s.db.Close() }

func now() string { return time.Now().UTC().Format(time.RFC3339) }

func cleanText(v *string, field string, max int) (string, error) {
	if v == nil || strings.TrimSpace(*v) == "" {
		return "", badRequest("%s는 비어 있을 수 없습니다.", field)
	}
	t := strings.TrimSpace(*v)
	if utf8.RuneCountInString(t) > max {
		return "", badRequest("%s는 %d자 이하여야 합니다.", field, max)
	}
	return t, nil
}

func cleanSlug(v *string) (string, error) {
	s := ""
	if v != nil {
		s = strings.ToLower(strings.TrimSpace(*v))
	}
	if len(s) > 40 || !slugRe.MatchString(s) {
		return "", badRequest("slug 는 영문 소문자, 숫자, 하이픈으로 40자 이하여야 합니다.")
	}
	if reservedSlugs[s] {
		return "", badRequest("%s 는 사이트 주소에 쓰여서 주제 이름으로 쓸 수 없습니다.", s)
	}
	return s, nil
}

// ---- 트랜잭션 도우미 ----

type querier interface {
	Exec(string, ...any) (sql.Result, error)
	Query(string, ...any) (*sql.Rows, error)
	QueryRow(string, ...any) *sql.Row
}

func (s *Store) tx(fn func(q *sql.Tx) error) error {
	t, err := s.db.Begin()
	if err != nil {
		return err
	}
	if err := fn(t); err != nil {
		t.Rollback()
		return err
	}
	return t.Commit()
}

func topicByslug(q querier, slug string) (id int64, t Topic, err error) {
	err = q.QueryRow(`SELECT id, slug, name, sort_order FROM topics WHERE slug = ?`, strings.TrimSpace(slug)).
		Scan(&id, &t.Slug, &t.Name, &t.SortOrder)
	if errors.Is(err, sql.ErrNoRows) {
		err = notFound("존재하지 않는 주제입니다: %s", slug)
	}
	return
}

func tagsOf(q querier, postID int64) ([]string, error) {
	rows, err := q.Query(`SELECT g.name FROM post_tags pt JOIN tags g ON g.id = pt.tag_id WHERE pt.post_id = ? ORDER BY g.name`, postID)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	tags := []string{}
	for rows.Next() {
		var n string
		if err := rows.Scan(&n); err != nil {
			return nil, err
		}
		tags = append(tags, n)
	}
	return tags, rows.Err()
}

func setTags(q querier, postID int64, tags []string) error {
	if _, err := q.Exec(`DELETE FROM post_tags WHERE post_id = ?`, postID); err != nil {
		return err
	}
	seen := map[string]bool{}
	for _, raw := range tags {
		name := strings.TrimSpace(raw)
		if name == "" || seen[name] {
			continue
		}
		seen[name] = true
		if utf8.RuneCountInString(name) > 20 {
			return badRequest("태그는 20자 이하여야 합니다.")
		}
		if _, err := q.Exec(`INSERT OR IGNORE INTO tags (name) VALUES (?)`, name); err != nil {
			return err
		}
		if _, err := q.Exec(`INSERT OR IGNORE INTO post_tags (post_id, tag_id) SELECT ?, id FROM tags WHERE name = ?`, postID, name); err != nil {
			return err
		}
	}
	return nil
}

// ---- 주제 ----

func (s *Store) ListTopics() ([]Topic, error) {
	rows, err := s.db.Query(`SELECT slug, name, sort_order FROM topics ORDER BY sort_order, id`)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	out := []Topic{}
	for rows.Next() {
		var t Topic
		if err := rows.Scan(&t.Slug, &t.Name, &t.SortOrder); err != nil {
			return nil, err
		}
		out = append(out, t)
	}
	return out, rows.Err()
}

func (s *Store) CreateTopic(in TopicInput) (t Topic, err error) {
	err = s.tx(func(q *sql.Tx) error {
		if t.Slug, err = cleanSlug(in.Slug); err != nil {
			return err
		}
		if t.Name, err = cleanText(in.Name, "name", 30); err != nil {
			return err
		}
		if _, _, e := topicByslug(q, t.Slug); e == nil {
			return conflict("이미 있는 주제입니다: %s", t.Slug)
		}
		if in.SortOrder != nil {
			t.SortOrder = *in.SortOrder
		} else if err := q.QueryRow(`SELECT COALESCE(MAX(sort_order), 0) + 1 FROM topics`).Scan(&t.SortOrder); err != nil {
			return err
		}
		_, err := q.Exec(`INSERT INTO topics (slug, name, sort_order) VALUES (?, ?, ?)`, t.Slug, t.Name, t.SortOrder)
		return err
	})
	return
}

func (s *Store) UpdateTopic(slug string, in TopicInput) (t Topic, err error) {
	err = s.tx(func(q *sql.Tx) error {
		id, cur, err := topicByslug(q, slug)
		if err != nil {
			return err
		}
		t = cur
		if in.Slug != nil && *in.Slug != cur.Slug {
			if t.Slug, err = cleanSlug(in.Slug); err != nil {
				return err
			}
			if _, _, e := topicByslug(q, t.Slug); e == nil {
				return conflict("이미 있는 주제입니다: %s", t.Slug)
			}
		}
		if in.Name != nil {
			if t.Name, err = cleanText(in.Name, "name", 30); err != nil {
				return err
			}
		}
		if in.SortOrder != nil {
			t.SortOrder = *in.SortOrder
		}
		_, err = q.Exec(`UPDATE topics SET slug = ?, name = ?, sort_order = ? WHERE id = ?`, t.Slug, t.Name, t.SortOrder, id)
		return err
	})
	return
}

// 글이 남아 있는 주제는 지우지 않는다.
func (s *Store) DeleteTopic(slug string) error {
	return s.tx(func(q *sql.Tx) error {
		id, _, err := topicByslug(q, slug)
		if err != nil {
			return err
		}
		var n int
		if err := q.QueryRow(`SELECT COUNT(*) FROM posts WHERE topic_id = ? AND deleted_at IS NULL`, id).Scan(&n); err != nil {
			return err
		}
		if n > 0 {
			return conflict("글이 남아 있는 주제는 지울 수 없습니다.")
		}
		// 지운 글이 남긴 줄까지 함께 정리한다
		if _, err := q.Exec(`DELETE FROM posts WHERE topic_id = ?`, id); err != nil {
			return err
		}
		_, err = q.Exec(`DELETE FROM topics WHERE id = ?`, id)
		return err
	})
}

// ---- 글 ----

const postCols = `p.id, t.slug, p.title, p.content, p.views, p.created_at, p.updated_at
  FROM posts p JOIN topics t ON t.id = p.topic_id`

func getPost(q querier, id int64) (Post, error) {
	var p Post
	err := q.QueryRow(`SELECT `+postCols+` WHERE p.id = ? AND p.deleted_at IS NULL`, id).
		Scan(&p.ID, &p.Topic, &p.Title, &p.Content, &p.Views, &p.CreatedAt, &p.UpdatedAt)
	if errors.Is(err, sql.ErrNoRows) {
		return p, notFound("존재하지 않는 글입니다.")
	}
	if err != nil {
		return p, err
	}
	p.Tags, err = tagsOf(q, id)
	return p, err
}

func (s *Store) ListPosts(topic string, page, size int) (Page, error) {
	if page < 0 {
		page = 0
	}
	if size < 1 || size > 50 {
		size = 10
	}
	where, args := `p.deleted_at IS NULL`, []any{}
	if topic != "" {
		id, _, err := topicByslug(s.db, topic)
		if err != nil {
			return Page{}, err
		}
		where += ` AND p.topic_id = ?`
		args = append(args, id)
	}
	res := Page{Content: []PostSummary{}, Number: page, Size: size}
	if err := s.db.QueryRow(`SELECT COUNT(*) FROM posts p WHERE `+where, args...).Scan(&res.TotalElements); err != nil {
		return res, err
	}
	res.TotalPages = (res.TotalElements + size - 1) / size

	rows, err := s.db.Query(`SELECT `+postCols+` WHERE `+where+` ORDER BY p.created_at DESC, p.id DESC LIMIT ? OFFSET ?`,
		append(args, size, page*size)...)
	if err != nil {
		return res, err
	}
	var posts []Post
	for rows.Next() {
		var p Post
		if err := rows.Scan(&p.ID, &p.Topic, &p.Title, &p.Content, &p.Views, &p.CreatedAt, &p.UpdatedAt); err != nil {
			rows.Close()
			return res, err
		}
		posts = append(posts, p)
	}
	rows.Close()
	for _, p := range posts {
		tags, err := tagsOf(s.db, p.ID)
		if err != nil {
			return res, err
		}
		res.Content = append(res.Content, PostSummary{
			ID: p.ID, Topic: p.Topic, Title: p.Title, Excerpt: Excerpt(p.Content),
			Views: p.Views, Tags: tags, CreatedAt: p.CreatedAt,
		})
	}
	return res, nil
}

// 글을 읽으면 조회수를 하나 올린다.
func (s *Store) ReadPost(id int64) (p Post, err error) {
	err = s.tx(func(q *sql.Tx) error {
		r, err := q.Exec(`UPDATE posts SET views = views + 1 WHERE id = ? AND deleted_at IS NULL`, id)
		if err != nil {
			return err
		}
		if n, _ := r.RowsAffected(); n == 0 {
			return notFound("존재하지 않는 글입니다.")
		}
		p, err = getPost(q, id)
		return err
	})
	return
}

func (s *Store) CreatePost(in PostInput) (p Post, err error) {
	err = s.tx(func(q *sql.Tx) error {
		slug, err := cleanText(in.Topic, "topic", 40)
		if err != nil {
			return err
		}
		topicID, _, err := topicByslug(q, slug)
		if err != nil {
			return err
		}
		title, err := cleanText(in.Title, "title", 100)
		if err != nil {
			return err
		}
		content := ""
		if in.Content != nil {
			content = *in.Content
		}
		ts := now()
		r, err := q.Exec(`INSERT INTO posts (topic_id, title, content, created_at, updated_at) VALUES (?, ?, ?, ?, ?)`,
			topicID, title, content, ts, ts)
		if err != nil {
			return err
		}
		id, _ := r.LastInsertId()
		if in.Tags != nil {
			if err := setTags(q, id, *in.Tags); err != nil {
				return err
			}
		}
		p, err = getPost(q, id)
		return err
	})
	return
}

// PATCH: 보낸 필드만 바꾼다.
func (s *Store) UpdatePost(id int64, in PostInput) (p Post, err error) {
	err = s.tx(func(q *sql.Tx) error {
		var topicID int64
		var title, content string
		err := q.QueryRow(`SELECT topic_id, title, content FROM posts WHERE id = ? AND deleted_at IS NULL`, id).
			Scan(&topicID, &title, &content)
		if errors.Is(err, sql.ErrNoRows) {
			return notFound("존재하지 않는 글입니다.")
		}
		if err != nil {
			return err
		}
		if in.Topic != nil {
			if topicID, _, err = topicByslug(q, *in.Topic); err != nil {
				return err
			}
		}
		if in.Title != nil {
			if title, err = cleanText(in.Title, "title", 100); err != nil {
				return err
			}
		}
		if in.Content != nil {
			content = *in.Content
		}
		if _, err := q.Exec(`UPDATE posts SET topic_id = ?, title = ?, content = ?, updated_at = ? WHERE id = ?`,
			topicID, title, content, now(), id); err != nil {
			return err
		}
		if in.Tags != nil {
			if err := setTags(q, id, *in.Tags); err != nil {
				return err
			}
		}
		p, err = getPost(q, id)
		return err
	})
	return
}

// 소프트 삭제: deleted_at 만 채우고 목록·조회에서 뺀다.
func (s *Store) DeletePost(id int64) error {
	r, err := s.db.Exec(`UPDATE posts SET deleted_at = ? WHERE id = ? AND deleted_at IS NULL`, now(), id)
	if err != nil {
		return err
	}
	if n, _ := r.RowsAffected(); n == 0 {
		return notFound("존재하지 않는 글입니다.")
	}
	return nil
}
