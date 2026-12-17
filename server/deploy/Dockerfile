# 서버에서 쓰는 실행 이미지. 바이너리는 GitHub Actions 가 미리 빌드해서 같은 폴더에 올린다
# (서버에서 Go 를 컴파일하지 않으려고).
FROM alpine:3.22
RUN apk add --no-cache ca-certificates tzdata \
 && adduser -D -H -u 10001 api \
 && mkdir /data && chown api /data
COPY sublumen-api /usr/local/bin/sublumen-api
USER api
ENV PORT=8080 DB_PATH=/data/sublumen.db
EXPOSE 8080
VOLUME /data
ENTRYPOINT ["sublumen-api"]
