// 블로그 주제. 백엔드 GET /api/topics 에서 받아온다: [{ slug, name, sortOrder }]
// slug 는 URL·API 값, name 은 화면에 보이는 이름. 앞의 세 개가 게시판 종이에 붙는다.
const BASE = (process.env.VUE_APP_API_BASE || '').replace(/\/$/, '');
const MOCK = process.env.VUE_APP_MOCK === '1';

let cache = null;

export function fetchTopics() {
  if (!cache) {
    cache = (async () => {
      if (MOCK) return (await import('./mock')).TOPICS;
      const res = await fetch(`${BASE}/api/topics`, { headers: { Accept: 'application/json' } });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return (await res.json()).data;
    })().catch((e) => {
      cache = null;
      throw e;
    });
  }
  return cache;
}
