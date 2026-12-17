// 초안 확인용 예시 글 (VUE_APP_MOCK=1 일 때만 번들에 들어간다)
const day = (d) => `2026-12-${String(d).padStart(2, '0')}T21:${String(10 + d).padStart(2, '0')}:00`;

const POSTS = [
  {
    id: 12, topic: 'monologue', title: '불 꺼진 방에서 먼지를 봤다', views: 31, tags: ['밤', '생각'], createdAt: day(16),
    content: `창문으로 들어온 빛 한 줄기에 먼지가 떠다니는 걸 오래 봤다.\n\n평소에도 늘 거기 있었을 텐데, **빛이 들어야** 비로소 보인다는 게 이상하게 위로가 됐다.\n\n> 보이지 않는다고 없는 건 아니니까.\n\n그래서 이 사이트 이름을 sublumen 으로 지었다. 빛 아래, 혹은 빛이 닿기 직전.\n\n- 오늘 한 일: 책상 렌더 다시 굽기\n- 내일 할 일: 글 목록 만들기\n\n\`\`\`js\nconst dust = particles.filter((p) => p.lit);\n\`\`\`\n`,
  },
  { id: 9, topic: 'monologue', title: '좋아하는 것을 좋아한다고 말하기', views: 18, tags: ['생각'], createdAt: day(11),
    content: '어릴 때는 좋아하는 걸 들키는 게 부끄러웠다. 지금은 그 반대가 더 부끄럽다.' },
  { id: 6, topic: 'monologue', title: '산책하다 든 생각 세 가지', views: 22, tags: [], createdAt: day(4),
    content: '하나, 겨울 공기는 냄새가 없다. 둘, 걷는 속도는 생각의 속도와 같다. 셋, 이어폰을 빼면 세상이 조금 넓어진다.' },
  { id: 11, topic: 'diary', title: '12월 15일, 첫눈', views: 14, tags: ['일상'], createdAt: day(15),
    content: '아침에 눈이 왔다. 출근길 버스가 20분 늦었는데 아무도 화내지 않았다. 다들 창밖만 보고 있었다.' },
  { id: 8, topic: 'diary', title: '서버를 처음 세운 날', views: 40, tags: ['개발', '일상'], createdAt: day(9),
    content: 'nginx 설정 하나 때문에 세 시간을 날렸다. reload 한 줄이면 되는 거였다. 그래도 https 자물쇠가 뜨는 순간은 좋았다.' },
  { id: 5, topic: 'diary', title: '이사 준비', views: 9, tags: ['일상'], createdAt: day(2),
    content: '박스 열두 개. 책이 절반이다. 읽지 않은 책도 절반이다.' },
  { id: 10, topic: 'society', title: '알고리즘이 고른 뉴스만 읽는다는 것', views: 57, tags: ['미디어'], createdAt: day(13),
    content: '추천 피드는 내가 이미 동의하는 것만 보여준다. 편하지만, 편한 만큼 좁아진다. 일주일 동안 피드를 끄고 종이 신문을 읽어 봤다.' },
  { id: 7, topic: 'society', title: '동네 서점이 문을 닫았다', views: 33, tags: ['도시'], createdAt: day(7),
    content: '십 년 넘게 있던 서점이 문을 닫았다. 마지막 날 산 책은 아이러니하게도 도시 재생에 관한 책이었다.' },
];

const summary = ({ content, ...p }) => ({
  ...p,
  excerpt: content.replace(/```[\s\S]*?```/g, ' ').replace(/[#>*`_-]/g, '').replace(/\s+/g, ' ').trim().slice(0, 140),
});

const wait = () => new Promise((r) => setTimeout(r, 120));

export async function listPosts(topic, { page = 0, size = 10 } = {}) {
  await wait();
  const all = POSTS.filter((p) => !topic || p.topic === topic).sort((a, b) => b.createdAt.localeCompare(a.createdAt));
  const content = all.slice(page * size, page * size + size).map(summary);
  return { content, number: page, totalElements: all.length, totalPages: Math.max(1, Math.ceil(all.length / size)) };
}

export async function getPost(id) {
  await wait();
  const p = POSTS.find((x) => String(x.id) === String(id));
  if (!p) {
    const err = new Error('HTTP 404');
    err.status = 404;
    throw err;
  }
  return { ...p, updatedAt: p.createdAt };
}
