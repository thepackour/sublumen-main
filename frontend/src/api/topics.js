// 블로그 주제. slug 는 URL·API 값, label 은 화면에 보이는 이름.
export const TOPICS = [
  { slug: 'monologue', label: '혼잣말' },
  { slug: 'diary', label: '일기' },
  { slug: 'society', label: '사회' },
];

export const topicLabel = (slug) => (TOPICS.find((t) => t.slug === slug) || {}).label;
