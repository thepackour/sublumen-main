<template>
  <article class="paper">
    <div class="holes" aria-hidden="true"><i v-for="n in 3" :key="n"></i></div>

    <header class="head">
      <router-link to="/posts" class="brand">sublumen · 블로그</router-link>
      <router-link to="/posts" class="close" aria-label="게시판으로">✕</router-link>
      <router-link v-if="canWrite" :to="writeLink" class="write-link">+ 새 글</router-link>
      <nav v-if="nav" class="tabs">
        <router-link
          v-for="t in topics"
          :key="t.slug"
          :to="`/posts/${t.slug}`"
          class="tab"
          :class="{ on: t.slug === topic }"
        >{{ t.name }}</router-link>
      </nav>
    </header>

    <slot />
  </article>
</template>

<script>
import { fetchTopics } from '../../api/topics';
import { hasToken } from '../../api/admin';

export default {
  name: 'NotePaper',
  props: {
    topic: { type: String, default: '' },
    nav: { type: Boolean, default: true }, // 주제 탭
  },
  data() {
    return { topics: [], canWrite: hasToken() };
  },
  computed: {
    writeLink() {
      return this.topic ? { path: '/posts/write', query: { topic: this.topic } } : '/posts/write';
    },
  },
  async created() {
    try {
      this.topics = await fetchTopics();
    } catch (e) {
      this.topics = [];
    }
  },
};
</script>

<style>
/* 줄 노트: 32px 줄 간격에 글줄을 맞춘다 */
.paper {
  --line: 32px;
  --margin: 76px;
  position: relative;
  width: min(1000px, calc(100% - 32px));
  min-height: calc(100% - 9vh);
  margin: 6vh auto 3vh;
  padding: calc(var(--line) * 2) 48px calc(var(--line) * 3) calc(var(--margin) + 28px);
  box-sizing: border-box;
  color: #2a2722;
  background-color: #f6f1e5;
  background-image:
    linear-gradient(to right, transparent calc(var(--margin) - 1px), rgba(204, 78, 70, 0.6) calc(var(--margin) - 1px), rgba(204, 78, 70, 0.6) var(--margin), transparent var(--margin)),
    url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='6' height='32'%3E%3Crect y='31' width='3' height='1' fill='%23566fa0' fill-opacity='0.16'/%3E%3C/svg%3E"),
    radial-gradient(120% 80% at 30% 0%, rgba(255, 255, 255, 0.5), transparent 60%);
  background-position: 0 0, 0 0, 0 0;
  background-repeat: no-repeat, repeat, no-repeat;
  background-size: 100% 100%, 6px var(--line), 100% 100%;
  border-radius: 3px;
  box-shadow: 0 30px 80px rgba(0, 0, 0, 0.55), 0 2px 6px rgba(0, 0, 0, 0.3);
  font-size: 16px;
  line-height: var(--line);
  word-break: keep-all;
  overflow-wrap: anywhere;
}
.paper .holes {
  position: absolute;
  left: 22px;
  top: 0;
  bottom: 0;
  display: flex;
  flex-direction: column;
  justify-content: space-around;
  pointer-events: none;
}
.paper .holes i {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: rgba(14, 12, 10, 0.82);
  box-shadow: inset 0 2px 3px rgba(0, 0, 0, 0.6);
}
.paper a {
  color: inherit;
}
.paper .head {
  position: relative;
  margin-top: calc(var(--line) * -1);
  margin-bottom: var(--line);
}
.paper .brand {
  display: block;
  height: var(--line);
  font-size: 13px;
  letter-spacing: 0.16em;
  color: #8c8272;
  text-decoration: none;
}
.paper .close {
  position: absolute;
  right: -20px;
  top: -6px;
  width: 40px;
  height: 40px;
  line-height: 40px;
  text-align: center;
  color: #8c8272;
  text-decoration: none;
  font-size: 18px;
}
.paper .write-link {
  position: absolute;
  right: 36px;
  top: 0;
  height: var(--line);
  font-size: 13px;
  color: #8c8272;
  text-decoration: none;
}
.paper .write-link:hover {
  color: #1f4b8f;
}
.paper .close:hover {
  color: #2a2722;
}
.paper .tabs {
  display: flex;
  gap: 28px;
  height: var(--line);
  margin-top: var(--line);
  align-items: flex-end;
}
.paper .tab {
  font-family: 'Nanum Pen Script', cursive;
  font-size: 34px;
  line-height: 1;
  padding-bottom: 3px;
  color: #a09684;
  text-decoration: none;
  transition: color 0.2s ease;
}
.paper .tab:hover {
  color: #5a5246;
}
.paper .tab.on {
  color: #1f2a44;
  background: linear-gradient(transparent 62%, rgba(255, 214, 92, 0.55) 62%, rgba(255, 214, 92, 0.55) 90%, transparent 90%);
}

@media (max-width: 600px) {
  .paper {
    --margin: 40px;
    width: calc(100% - 16px);
    margin-top: 8px;
    padding-left: calc(var(--margin) + 16px);
    padding-right: 20px;
    font-size: 15px;
  }
  .paper .holes {
    left: 10px;
  }
  .paper .holes i {
    width: 12px;
    height: 12px;
  }
  .paper .close {
    right: -12px;
  }
  .paper .tabs {
    gap: 20px;
  }
  .paper .tab {
    font-size: 30px;
  }
}
</style>
