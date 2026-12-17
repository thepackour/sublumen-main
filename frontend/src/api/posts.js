// 블로그 글 API. 백엔드: GET /api/posts/?topic=, GET /api/posts/{id}
// VUE_APP_API_BASE 가 없으면 같은 도메인의 /api 를 부른다.
// VUE_APP_MOCK=1 로 빌드하면 백엔드 없이 예시 글로 화면을 볼 수 있다.
const BASE = (process.env.VUE_APP_API_BASE || '').replace(/\/$/, '');

async function request(path) {
  const res = await fetch(`${BASE}/api/posts${path}`, { headers: { Accept: 'application/json' } });
  if (!res.ok) {
    const err = new Error(`HTTP ${res.status}`);
    err.status = res.status;
    throw err;
  }
  return (await res.json()).data;
}

// { content: [{ id, topic, title, excerpt, views, tags, createdAt }], totalPages, number, totalElements }
export async function listPosts(topic, { page = 0, size = 10 } = {}) {
  if (process.env.VUE_APP_MOCK === '1') return (await import('./mock')).listPosts(topic, { page, size });
  const q = new URLSearchParams({ page, size });
  if (topic) q.set('topic', topic);
  return request(`/?${q}`);
}

// { id, topic, title, content(마크다운), views, tags, createdAt, updatedAt }
export async function getPost(id) {
  if (process.env.VUE_APP_MOCK === '1') return (await import('./mock')).getPost(id);
  return request(`/${encodeURIComponent(id)}`);
}

// 게시판 종이에 적을 주제별 최신 글 하나씩
export async function latestByTopic(topics) {
  const entries = await Promise.all(
    topics.map(async (t) => {
      try {
        const page = await listPosts(t, { page: 0, size: 1 });
        return [t, page.content[0] || null];
      } catch (e) {
        return [t, null];
      }
    }),
  );
  return Object.fromEntries(entries);
}
