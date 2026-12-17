<template>
  <NotePaper :topic="topic">
    <p class="count">{{ label }} <span>{{ total }}</span></p>

    <p v-if="error" class="state">글을 불러오지 못했어요. 잠시 후에 다시 와 주세요.</p>
    <p v-else-if="loaded && !posts.length" class="state">아직 꽂아둔 글이 없어요.</p>

    <ol class="list">
      <li v-for="p in posts" :key="p.id" class="item">
        <router-link :to="`/posts/${topic}/${p.id}`" class="link">
          <h2 class="title">{{ p.title }}</h2>
          <p class="excerpt">{{ p.excerpt }}</p>
          <p class="meta">
            <span>{{ date(p.createdAt) }}</span>
            <span v-for="t in p.tags" :key="t" class="tag">#{{ t }}</span>
          </p>
        </router-link>
      </li>
    </ol>

    <nav v-if="pages > 1" class="pages">
      <router-link
        v-for="n in pages"
        :key="n"
        :to="{ query: n > 1 ? { page: n } : {} }"
        :class="{ on: n - 1 === page }"
      >{{ n }}</router-link>
    </nav>
  </NotePaper>
</template>

<script>
import NotePaper from './NotePaper.vue';
import { listPosts } from '../../api/posts';
import { fetchTopics } from '../../api/topics';
import { formatDate } from '../../utils/quad';

export default {
  name: 'PostList',
  components: { NotePaper },
  data() {
    return { topics: [], posts: [], total: 0, pages: 1, loaded: false, error: false };
  },
  computed: {
    topic() {
      return this.$route.params.topic;
    },
    label() {
      const t = this.topics.find((x) => x.slug === this.topic);
      return t ? t.name : '';
    },
    page() {
      return Math.max(0, (parseInt(this.$route.query.page, 10) || 1) - 1);
    },
  },
  async created() {
    fetchTopics().then((t) => (this.topics = t), () => {});
    try {
      const res = await listPosts(this.topic, { page: this.page, size: 10 });
      this.posts = res.content;
      this.total = res.totalElements;
      this.pages = res.totalPages;
    } catch (e) {
      this.error = true;
    }
    this.loaded = true;
  },
  methods: {
    date: formatDate,
  },
};
</script>

<style scoped>
.count {
  margin: 0 0 var(--line);
  font-weight: 600;
  font-size: 17px;
}
.count span {
  margin-left: 6px;
  font-weight: 400;
  color: #a09684;
}
.state {
  margin: 0;
  color: #8c8272;
}
.list {
  list-style: none;
  margin: 0;
  padding: 0;
}
.item + .item {
  margin-top: var(--line);
}
.link {
  display: block;
  text-decoration: none;
}
.title {
  margin: 0;
  font-size: 19px;
  font-weight: 600;
  line-height: var(--line);
  color: #211e1a;
  transition: color 0.2s ease;
}
.link:hover .title {
  color: #1f4b8f;
}
.excerpt {
  margin: 0;
  color: #5e574c;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.meta {
  margin: 0;
  font-size: 13px;
  color: #a09684;
}
.tag {
  margin-left: 10px;
}
.pages {
  display: flex;
  justify-content: center;
  gap: 4px;
  margin-top: calc(var(--line) * 2);
}
.pages a {
  min-width: 32px;
  text-align: center;
  text-decoration: none;
  color: #a09684;
}
.pages a.on {
  color: #211e1a;
  font-weight: 600;
}
</style>
