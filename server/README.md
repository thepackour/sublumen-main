# sublumen-api

sublumen.xyz 블로그 API. Go 표준 라이브러리 `net/http` 와 SQLite(`modernc.org/sqlite`, C 컴파일러가 필요 없는 순수 Go 버전)로 만들었다.
빌드하면 실행 파일 하나(약 10MB)가 나오고, 메모리는 대기 중 10~20MB 정도 쓴다.

## 실행

```bash
cd server
go test ./...                      # 테스트
ADMIN_TOKEN=dev go run .           # http://localhost:8080 , DB 는 ./data/sublumen.db
```

프론트를 로컬에서 붙여 볼 때는 `CORS_ORIGINS=http://localhost:8080 PORT=8081 ADMIN_TOKEN=dev go run .` 로 띄우고
프론트를 `VUE_APP_API_BASE=http://localhost:8081 npm run serve` 로 띄운다.

| 환경변수 | 기본값 | 뜻 |
|---|---|---|
| `PORT` | `8080` | 듣는 포트 |
| `DB_PATH` | `./data/sublumen.db` | SQLite 파일 |
| `ADMIN_TOKEN` | (없음) | 쓰기 요청에 필요한 `X-Admin-Token` 값. 비어 있으면 쓰기를 모두 막는다 |
| `CORS_ORIGINS` | (없음) | 다른 도메인에서 부를 때 허용할 출처, 쉼표로 구분 |

## API

응답은 모두 `{ "message": "...", "data": ... }` 모양이다. 쓰기 요청은 `X-Admin-Token` 헤더가 필요하다.

| 요청 | 하는 일 |
|---|---|
| `GET /api/posts/?topic=&page=&size=` | 글 목록 (최신순, page 는 0부터, size 최대 50). 본문 대신 `excerpt` |
| `GET /api/posts/{id}` | 글 하나 (마크다운 `content` 포함, 조회수 +1) |
| `POST /api/posts` | 글 쓰기 `{ "topic": "monologue", "title": "...", "content": "마크다운", "tags": ["..."] }` |
| `PATCH /api/posts/{id}` | 글 고치기 (보낸 필드만 바뀜) |
| `DELETE /api/posts/{id}` | 글 지우기 (소프트 삭제) |
| `GET /api/topics` | 주제 목록 `[{ "slug", "name", "sortOrder" }]` (앞의 세 개가 게시판 종이에 붙음) |
| `POST /api/topics` | 주제 추가 `{ "slug": "book", "name": "책" }` (slug 는 영문 소문자·숫자·하이픈) |
| `PATCH /api/topics/{slug}` | 이름·순서·slug 바꾸기 |
| `DELETE /api/topics/{slug}` | 주제 지우기 (글이 남아 있으면 409) |
| `GET /api/health` | 살아 있는지 |

예: 서버에서 글 쓰기

```bash
TOKEN=$(grep ADMIN_TOKEN ~/sublumen/api/.env | cut -d= -f2)
curl -X POST https://sublumen.xyz/api/posts \
  -H "X-Admin-Token: $TOKEN" -H 'Content-Type: application/json' \
  -d '{"topic":"monologue","title":"첫 글","content":"**안녕**"}'
```

## 파일

| 파일 | 내용 |
|---|---|
| `main.go` | 시작점. 환경변수를 읽고 DB 를 열고 서버를 띄운다. Ctrl+C 나 `docker stop` 이 오면 하던 요청을 끝내고 닫는다 |
| `api.go` | 주소와 처리 함수를 잇는 곳(Spring 의 Controller). 관리자 토큰 검사와 CORS 도 여기 |
| `store.go` | DB 테이블과 SQL (Spring 의 Service + Repository + Entity) |
| `excerpt.go` | 목록용 요약 만들기 |
| `api_test.go` | 테스트. 메모리 DB 로 실제 요청을 흉내 낸다 |
| `deploy/` | 서버에 올라가는 `Dockerfile`, `docker-compose.yml` |
| `Dockerfile` | 로컬에서 한 번에 이미지까지 빌드해 볼 때 |

배포는 `.github/workflows/backend-deploy.yml` 이 한다 (main 에 `server/` 가 바뀌면 자동).
