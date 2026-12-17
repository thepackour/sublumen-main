<template>
  <NotePaper :topic="topic">
    <p v-if="error" class="state">{{ error }}</p>

    <template v-if="post">
      <router-link :to="`/posts/${topic}`" class="category">{{ label }}</router-link>
      <h1 class="title">{{ post.title }}</h1>
      <p class="meta">
        <span>{{ date(post.createdAt) }}</span>
        <span>조회 {{ post.views }}</span>
        <router-link v-if="canWrite" :to="`/posts/${topic}/${post.id}/edit`" class="edit">수정</router-link>
      </p>

      <div class="body" v-html="html"></div>

      <p v-if="post.tags && post.tags.length" class="tags">
        <span v-for="t in post.tags" :key="t">#{{ t }}</span>
      </p>

      <section v-if="others.length" class="others">
        <h2>'{{ label }}'의 다른 글</h2>
        <ul>
          <li v-for="o in others" :key="o.id">
            <router-link :to="`/posts/${topic}/${o.id}`">{{ o.title }}</router-link>
            <span>{{ date(o.createdAt) }}</span>
          </li>
        </ul>
      </section>
    </template>
  </NotePaper>
</template>

<script>
import NotePaper from './NotePaper.vue';
import { getPost, listPosts } from '../../api/posts';
import { fetchTopics } from '../../api/topics';
import { formatDate } from '../../utils/quad';
import { hasToken } from '../../api/admin';
import { renderMarkdown } from '../../utils/markdown';

export default {
  name: 'PostView',
  components: { NotePaper },
  data() {
    return { topics: [], post: null, others: [], error: '', canWrite: hasToken() };
  },
  computed: {
    topic() {
      return this.$route.params.topic;
    },
    label() {
      const t = this.topics.find((x) => x.slug === this.topic);
      return t ? t.name : '';
    },
    html() {
      return this.post ? renderMarkdown(this.post.content || '') : '';
    },
  },
  async created() {
    fetchTopics().then((t) => (this.topics = t), () => {});
    const id = this.$route.params.id;
    try {
      this.post = await getPost(id);
      if (this.post.topic !== this.topic) {
        this.$router.replace(`/posts/${this.post.topic}/${this.post.id}`);
        return;
      }
      document.title = `${this.post.title} · sublumen`;
    } catch (e) {
      this.error = e.status === 404 ? '없는 글이에요.' : '글을 불러오지 못했어요.';
      return;
    }
    try {
      const res = await listPosts(this.topic, { page: 0, size: 6 });
      this.others = res.content.filter((p) => String(p.id) !== String(id)).slice(0, 5);
    } catch (e) {
      this.others = [];
    }
  },
  beforeUnmount() {
    document.title = 'sublumen';
  },
  methods: {
    date: formatDate,
  },
};
</script>

<style scoped>
.state {
  margin: 0;
  color: #8c8272;
}
.category {
  display: inline-block;
  margin-top: var(--line);
  font-size: 14px;
  color: #8c8272;
  text-decoration: none;
}
.title {
  margin: 0;
  font-size: 28px;
  line-height: calc(var(--line) * 2);
  font-weight: 700;
  color: #1c1915;
}
.meta {
  margin: 0 0 var(--line);
  font-size: 13px;
  color: #a09684;
}
.meta span + span::before {
  content: '·';
  margin: 0 8px;
}
.meta .edit {
  margin-left: 14px;
  color: #8c8272;
  text-decoration: none;
}
.meta .edit:hover {
  color: #1f4b8f;
}
.tags {
  margin: var(--line) 0 0;
  font-size: 14px;
  color: #6d7f9e;
}
.tags span + span {
  margin-left: 10px;
}
.others {
  margin-top: calc(var(--line) * 2);
}
.others h2 {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  line-height: var(--line);
}
.others ul {
  list-style: none;
  margin: 0;
  padding: 0;
}
.others li {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  font-size: 15px;
}
.others a {
  text-decoration: none;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.others a:hover {
  color: #1f4b8f;
}
.others span {
  flex: none;
  font-size: 13px;
  color: #a09684;
}

/* 마크다운 본문 */
.body :deep(p),
.body :deep(ul),
.body :deep(ol),
.body :deep(blockquote),
.body :deep(pre) {
  margin: 0 0 var(--line);
}
.body :deep(h1),
.body :deep(h2),
.body :deep(h3) {
  margin: var(--line) 0 0;
  line-height: var(--line);
  font-size: 20px;
}
.body :deep(h1) {
  font-size: 23px;
}
.body :deep(h3) {
  font-size: 17px;
}
.body :deep(a) {
  color: #1f4b8f;
}
.body :deep(blockquote) {
  padding-left: 16px;
  border-left: 3px solid rgba(196, 84, 78, 0.45);
  color: #5e574c;
}
.body :deep(code) {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.88em;
  padding: 1px 5px;
  background: rgba(60, 50, 30, 0.07);
  border-radius: 3px;
}
.body :deep(pre) {
  padding: 16px 18px;
  overflow-x: auto;
  line-height: 1.6;
  background: rgba(255, 255, 255, 0.75);
  border: 1px solid rgba(60, 50, 30, 0.1);
  border-radius: 4px;
}
.body :deep(pre code) {
  padding: 0;
  background: none;
}
.body :deep(img) {
  max-width: 100%;
  height: auto;
  display: block;
}
.body :deep(hr) {
  border: 0;
  height: var(--line);
  margin: 0;
}
</style>
