package main

import (
	"regexp"
	"strings"
	"unicode/utf8"
)

const excerptLength = 140

var excerptSteps = []struct {
	re   *regexp.Regexp
	with string
}{
	{regexp.MustCompile("(?s)```.*?```"), " "},                        // 코드 블록
	{regexp.MustCompile(`!\[[^\]]*\]\([^)]*\)`), " "},                 // 이미지
	{regexp.MustCompile(`\[([^\]]*)\]\([^)]*\)`), "$1"},               // 링크는 글자만
	{regexp.MustCompile(`(?m)^\s{0,3}(#{1,6}|>|[-*+]|\d+\.)\s+`), ""}, // 제목·인용·목록 기호
	{regexp.MustCompile("[*_`~]"), ""},
	{regexp.MustCompile(`\s+`), " "},
}

// Excerpt 는 목록에 보일 요약: 마크다운 기호를 걷어낸 앞부분.
func Excerpt(md string) string {
	t := md
	for _, s := range excerptSteps {
		t = s.re.ReplaceAllString(t, s.with)
	}
	t = strings.TrimSpace(t)
	if utf8.RuneCountInString(t) <= excerptLength {
		return t
	}
	return strings.TrimSpace(string([]rune(t)[:excerptLength])) + "…"
}
