# sublumen.xyz

대충 이것저것 해서 쌓아두는 개발 웹사이트 (메인 레포)

직접 만든 프로젝트, 블로그 글, 실험을 모아두는 메인 사이트다. 개별 프로젝트는 각자 레포를 갖고 `<project>.sublumen.xyz` 서브도메인으로 붙는다.
**서브도메인에 붙을 프로젝트에서 이 문서를 보고 있다면 [서브도메인으로 붙기](#서브도메인으로-붙기)부터 읽으면 된다.**

## 전체 구조

서비스들은 Oracle Cloud 서버의 `~/sublumen/` 아래에 있고, 공용 nginx 하나가 80/443을 받아 도메인별로 나눠 준다.

```
브라우저 ─ HTTPS ─ nginx (proxy-nginx, 인증서도 여기서 처리)
                    ├─ sublumen.xyz            → 정적 파일 ~/sublumen/main
                    ├─ sublumen.xyz/api/       → sublumen-api:8080
                    └─ <project>.sublumen.xyz  → 각 프로젝트의 컨테이너 또는 정적 폴더
```

서버 폴더:

```
~/sublumen/
├── proxy/       # 공용 nginx + certbot (독립 compose, 이 레포에는 없음)
├── main/        # 메인 사이트 빌드 결과물 (이 레포가 배포)
├── api/         # 블로그 API (이 레포가 배포)
└── <project>/   # 각 프로젝트의 compose 또는 정적 파일
```

## 서브도메인으로 붙기

### 지킬 것

- 서버 폴더는 `~/sublumen/<project>/` 하나만 쓴다. `proxy`, `main`, `api`는 이미 쓰는 이름이다.
- 80/443은 공용 nginx가 쓴다. 프로젝트 안에 바깥용 nginx나 certbot을 따로 두지 않고, 호스트에 `ports:`도 열지 않는다.
- 외부 도커 네트워크 `web`에 붙는다. nginx가 이 네트워크에서 컨테이너 이름으로 찾아온다.
- `web`은 모든 프로젝트가 같이 쓰므로 컨테이너 이름과 서비스 이름에 프로젝트 이름을 붙인다 (`myapp-api`). 서비스 이름이 그냥 `api`나 `db`면 다른 프로젝트와 겹칠 수 있다.
- DB처럼 밖에서 부를 일이 없는 컨테이너는 `web`에 붙이지 않는다.
- 서버가 1 CPU, 메모리 1GB다. `mem_limit`을 걸고, 빌드는 서버 말고 GitHub Actions에서 한다. CPU는 x86_64(`linux/amd64`)다.
- HTTPS는 nginx에서 끝나고 컨테이너에는 HTTP로 들어온다. 원래 프로토콜과 IP는 `X-Forwarded-Proto`, `X-Forwarded-For` 헤더로 본다.

### 1. 프로젝트 쪽 compose

`~/sublumen/myapp/docker-compose.yml` 예시. `myapp`과 포트만 바꾸면 된다.

```yaml
services:
  myapp-web:
    image: myapp-web:latest
    container_name: myapp-web
    restart: unless-stopped
    mem_limit: 128m
    networks: [web, default]

  myapp-db:                 # 필요할 때만. web 에 붙이지 않는다
    image: postgres:17-alpine
    container_name: myapp-db
    restart: unless-stopped
    env_file: .env          # 비밀값은 서버의 .env 에만 둔다
    mem_limit: 128m
    networks: [default]

networks:
  web:
    external: true
```

### 2. 서버의 프록시 쪽

프록시 설정은 이 레포가 아니라 서버 `~/sublumen/proxy/`에 있다. 순서대로 한다.

1. DNS에 `myapp.sublumen.xyz` A 레코드를 추가한다 (`sublumen.xyz`와 같은 IP).
2. 인증서를 받는다. 인증서 파일이 있어야 다음 단계의 설정이 통과한다.
   ```bash
   cd ~/sublumen/proxy
   docker compose run --rm --entrypoint certbot certbot \
     certonly --webroot -w /var/www/certbot -d myapp.sublumen.xyz
   ```
   갱신은 자동이다.
3. `nginx/conf.d/myapp.sublumen.xyz.conf`를 만든다.
   ```nginx
   server {
       listen 80;
       server_name myapp.sublumen.xyz;

       location /.well-known/acme-challenge/ {
           root /var/www/certbot;
       }
       location / {
           return 301 https://$host$request_uri;
       }
   }

   server {
       listen 443 ssl;
       http2 on;
       server_name myapp.sublumen.xyz;

       ssl_certificate     /etc/letsencrypt/live/myapp.sublumen.xyz/fullchain.pem;
       ssl_certificate_key /etc/letsencrypt/live/myapp.sublumen.xyz/privkey.pem;
       ssl_protocols TLSv1.2 TLSv1.3;

       location / {
           # 변수로 넘겨야 컨테이너가 꺼져 있어도 nginx 가 뜬다
           resolver 127.0.0.11 valid=30s ipv6=off;
           set $myapp_upstream http://myapp-web:3000;
           proxy_pass $myapp_upstream;

           proxy_http_version 1.1;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
           # WebSocket 을 쓸 때만
           # proxy_set_header Upgrade $http_upgrade;
           # proxy_set_header Connection "upgrade";
       }
   }
   ```
4. 검사하고 반영한다. reload를 빼먹으면 새 서브도메인이 열리지 않는다.
   ```bash
   docker compose exec nginx nginx -t && docker compose exec nginx nginx -s reload
   ```

**정적 사이트라면** 컨테이너가 필요 없다. 파일을 `~/sublumen/myapp/`에 두고, 프록시 `docker-compose.yml`의 nginx `volumes`에 `- ../myapp:/srv/sites/myapp:ro`를 추가한다. 443 블록의 `location /`는 아래로 바꾸고, 마운트가 늘었으니 reload 대신 `docker compose up -d nginx`로 다시 만든다.

```nginx
root /srv/sites/myapp;
index index.html;
location / {
    try_files $uri $uri/ =404;      # SPA 면 =404 대신 /index.html
}
```

### 안 열릴 때

| 증상 | 먼저 볼 것 |
|---|---|
| 502 | 컨테이너가 떠 있는지, `web`에 붙었는지(`docker network inspect web`), conf의 이름과 포트가 맞는지. 원인은 `docker logs proxy-nginx`에 나온다 |
| TLS 오류 (`unrecognized name`) | conf를 넣고 reload 했는지, `server_name`이 맞는지 |
| 인증서 발급 실패 | DNS가 서버 IP를 가리키는지 |

### 메인 사이트와 엮기

- 메인 사이트로 돌아가는 링크는 `https://sublumen.xyz`, 블로그는 `https://sublumen.xyz/posts`다.
- 블로그 글은 로그인 없이 읽을 수 있다: `GET https://sublumen.xyz/api/posts/?topic=&page=0&size=10`. 브라우저에서 바로 부르려면 그 서브도메인을 API의 `CORS_ORIGINS`에 넣어야 한다. API 설명은 [server/README.md](server/README.md)에 있다.

## 이 레포

| 폴더 | 내용 |
|---|---|
| `frontend/` | 메인 사이트 (Vue). `main`에 머지하면 `~/sublumen/main`으로 배포 |
| `server/` | 블로그 API (Go + SQLite). `main`에 머지하면 `~/sublumen/api`로 배포 |
| `render/` | 메인 화면 3D 장면 스크립트 |
| `backend/` | 예전 Spring Boot 백엔드. 지금은 쓰지 않는다 |
