// 글쓰기용 API. 관리자 토큰은 이 브라우저(localStorage)에만 저장한다.
// 토큰이 틀리면(401) 지우고 다시 물어본다.
const BASE = (process.env.VUE_APP_API_BASE || '').replace(/\/$/, '');
const KEY = 'sublumen.adminToken';

export const getToken = () => localStorage.getItem(KEY) || '';
export const setToken = (t) => localStorage.setItem(KEY, t);
export const clearToken = () => localStorage.removeItem(KEY);
export const hasToken = () => !!getToken();

async function send(method, path, body, token = getToken()) {
  if (process.env.VUE_APP_MOCK === '1') return (await import('./mock')).adminSend(method, path, body, token);
  const res = await fetch(`${BASE}/api${path}`, {
    method,
    headers: { 'Content-Type': 'application/json', 'X-Admin-Token': token },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (res.status === 401) clearToken();
  if (!res.ok) {
    let message = `HTTP ${res.status}`;
    try {
      message = (await res.json()).message || message;
    } catch (e) {
      // 본문 없음
    }
    const err = new Error(message);
    err.status = res.status;
    throw err;
  }
  return res.status === 204 ? null : (await res.json()).data;
}

// 토큰이 맞으면 저장한다
export async function login(token) {
  await send('POST', '/auth/check', null, token);
  setToken(token);
}

// { topic, title, content, tags }
export const createPost = (post) => send('POST', '/posts', post);
export const updatePost = (id, post) => send('PATCH', `/posts/${id}`, post);
export const deletePost = (id) => send('DELETE', `/posts/${id}`);
