# 로컬에서 한 번에 빌드해 볼 때: docker build -t sublumen-api server/
FROM golang:1.26-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY *.go ./
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /out/sublumen-api .

FROM alpine:3.22
RUN apk add --no-cache ca-certificates tzdata \
 && adduser -D -H -u 10001 api \
 && mkdir /data && chown api /data
COPY --from=build /out/sublumen-api /usr/local/bin/sublumen-api
USER api
ENV PORT=8080 DB_PATH=/data/sublumen.db
EXPOSE 8080
VOLUME /data
ENTRYPOINT ["sublumen-api"]
