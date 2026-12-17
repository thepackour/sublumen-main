// sublumen-api: sublumen.xyz 블로그 API (Go + SQLite).
//
// 환경변수
//
//	PORT          듣는 포트 (기본 8080)
//	DB_PATH       SQLite 파일 (기본 ./data/sublumen.db)
//	ADMIN_TOKEN   쓰기 요청에 필요한 X-Admin-Token 값. 비어 있으면 쓰기를 모두 막는다
//	CORS_ORIGINS  다른 도메인에서 부를 때 허용할 출처, 쉼표로 구분 (예: http://localhost:8080)
package main

import (
	"context"
	"errors"
	"log"
	"net/http"
	"os"
	"os/signal"
	"path/filepath"
	"syscall"
	"time"
)

func env(key, def string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return def
}

func main() {
	dbPath := env("DB_PATH", "./data/sublumen.db")
	if err := os.MkdirAll(filepath.Dir(dbPath), 0o755); err != nil {
		log.Fatal(err)
	}
	store, err := OpenStore(dbPath)
	if err != nil {
		log.Fatalf("open db: %v", err)
	}
	defer store.Close()

	cfg := Config{AdminToken: os.Getenv("ADMIN_TOKEN"), CORSOrigins: splitList(os.Getenv("CORS_ORIGINS"))}
	if cfg.AdminToken == "" {
		log.Print("ADMIN_TOKEN 이 비어 있어서 쓰기 요청(POST/PATCH/DELETE)을 모두 막습니다.")
	}

	srv := &http.Server{
		Addr:              ":" + env("PORT", "8080"),
		Handler:           NewHandler(store, cfg),
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       15 * time.Second,
		WriteTimeout:      15 * time.Second,
		IdleTimeout:       60 * time.Second,
	}

	go func() {
		log.Printf("sublumen-api listening on %s (db: %s)", srv.Addr, dbPath)
		if err := srv.ListenAndServe(); !errors.Is(err, http.ErrServerClosed) {
			log.Fatal(err)
		}
	}()

	stop := make(chan os.Signal, 1)
	signal.Notify(stop, syscall.SIGINT, syscall.SIGTERM)
	<-stop
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	srv.Shutdown(ctx)
}
