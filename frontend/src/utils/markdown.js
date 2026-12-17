import MarkdownIt from 'markdown-it';

// 글 본문(마크다운) 렌더러. 글 안의 HTML 은 그대로 쓰지 않는다.
const md = new MarkdownIt({ html: false, linkify: true, breaks: true });

// 바깥 링크는 새 탭으로
const defaultOpen = md.renderer.rules.link_open || ((tokens, i, opts, env, self) => self.renderToken(tokens, i, opts));
md.renderer.rules.link_open = (tokens, i, opts, env, self) => {
  const href = tokens[i].attrGet('href') || '';
  if (/^https?:\/\//.test(href)) {
    tokens[i].attrSet('target', '_blank');
    tokens[i].attrSet('rel', 'noopener');
  }
  return defaultOpen(tokens, i, opts, env, self);
};

export function renderMarkdown(src) {
  return md.render(src);
}
