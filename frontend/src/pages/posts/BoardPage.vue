<template>
  <DeskScene :wide="wide" :tall="tall" :focus="focus" @layout="onLayout">
    <!-- 렌더 속 종이 세 장 위에 얹는 손글씨 -->
    <template #plate>
      <div
        v-for="s in sheets"
        :key="s.slug"
        class="sheet"
        :class="{ on: active === s.slug, off: !!topic }"
        :style="{ transform: s.matrix, width: `${SHEET_W}px`, height: `${SHEET_H}px` }"
        @pointerenter="onEnter(s.slug, $event)"
        @pointerleave="onLeave(s.slug, $event)"
        @click.stop="onSheet(s.slug)"
      >
        <div class="ink" :class="`ink-${s.slot}`">
          <template v-if="latest[s.slug]">
            <p class="date">{{ short(latest[s.slug].createdAt) }}</p>
            <p class="title">{{ latest[s.slug].title }}</p>
            <p class="excerpt">{{ latest[s.slug].excerpt }}</p>
          </template>
          <p v-else-if="loaded" class="empty">아직 비어 있음</p>
        </div>
      </div>

      <span
        v-for="s in sheets"
        :key="`label-${s.slug}`"
        class="topic-label"
        :class="{ on: active === s.slug && !topic }"
        :style="s.labelPos"
      >{{ s.label }}</span>
    </template>

    <router-link v-show="!topic" to="/" class="back">← 책상으로</router-link>

    <!-- 주제를 고르면 게시판이 어두워지고 줄 노트가 덮인다 -->
    <transition name="dim">
      <div v-if="topic" class="dim" @click.self="writing || close()">
        <router-view v-slot="{ Component, route }">
          <transition name="paper" mode="out-in">
            <component :is="Component" :key="route.fullPath" />
          </transition>
        </router-view>
      </div>
    </transition>
  </DeskScene>
</template>

<script>
import '@fontsource/nanum-pen-script/index.css';
import DeskScene from '../../components/DeskScene.vue';
import wide from '../../assets/hero/board-wide.webp';
import tall from '../../assets/hero/board-tall.webp';
import hits from '../../assets/hero/hits.json';
import { fetchTopics } from '../../api/topics';
import { latestByTopic } from '../../api/posts';
import { quadMatrix } from '../../utils/quad';

const SHEET_W = 300;
const SHEET_H = 402; // 렌더 속 종이 비율 0.175 : 0.235
// 렌더(hits.json)에 있는 큰 종이 세 장의 이름, 왼쪽부터
const SLOTS = ['monologue', 'diary', 'society'];

export default {
  name: 'BoardPage',
  components: { DeskScene },
  data() {
    return {
      wide,
      tall,
      focus: { wide: [0.5, 0.5], tall: [0.5, 0.5] },
      SHEET_W,
      SHEET_H,
      slots: [],
      topics: [],
      active: null,
      latest: {},
      loaded: false,
    };
  },
  computed: {
    // 앞의 주제 세 개가 렌더 속 큰 종이 세 장에 순서대로 붙는다
    sheets() {
      return this.topics
        .slice(0, SLOTS.length)
        .map((t, i) => ({ ...t, label: t.name, slot: i, ...this.slots[i] }))
        .filter((s) => s.matrix);
    },
    // 게시판 위에 노트가 열려 있으면 그 이름 (주제 slug, 또는 write/edit). 게시판만 볼 때는 null
    topic() {
      if (this.$route.name === 'board') return null;
      return this.$route.params.topic || this.$route.name;
    },
    // 글쓰기 중에는 바깥 클릭이나 Esc 로 닫지 않는다
    writing() {
      return this.$route.name === 'write' || this.$route.name === 'edit';
    },
  },
  async created() {
    // 마우스가 없는 기기: 첫 탭은 주제 이름, 두 번째 탭에 들어간다
    this.touch = window.matchMedia('(hover: none)').matches;
    try {
      this.topics = await fetchTopics();
    } catch (e) {
      this.topics = [];
    }
    this.latest = await latestByTopic(this.topics.slice(0, SLOTS.length).map((t) => t.slug));
    this.loaded = true;
  },
  mounted() {
    this.onKey = (e) => {
      if (e.key === 'Escape' && this.topic && !this.writing) this.close();
    };
    window.addEventListener('keydown', this.onKey);
  },
  beforeUnmount() {
    window.removeEventListener('keydown', this.onKey);
  },
  methods: {
    onLayout({ tall: isTall, toInner }) {
      const quads = (isTall ? hits.tall : hits.wide).board;
      if (!quads) return;
      this.slots = SLOTS.map((key) => {
        const pts = quads[key].map(toInner);
        const top = (pts[0][1] + pts[1][1]) / 2;
        const cx = (pts[0][0] + pts[1][0]) / 2;
        return {
          matrix: quadMatrix(SHEET_W, SHEET_H, pts),
          labelPos: { left: `${cx}px`, top: `${top}px` },
        };
      });
    },
    onEnter(slug, e) {
      if (e.pointerType === 'mouse') this.active = slug;
    },
    onLeave(slug, e) {
      if (e.pointerType === 'mouse' && this.active === slug) this.active = null;
    },
    onSheet(slug) {
      if (this.topic) return;
      if (this.touch && this.active !== slug) {
        this.active = slug;
        return;
      }
      this.active = null;
      this.$router.push(`/posts/${slug}`);
    },
    close() {
      this.$router.push('/posts');
    },
    short(iso) {
      const d = new Date(iso);
      return `${d.getMonth() + 1}/${d.getDate()}`;
    },
  },
};
</script>

<style scoped>
.sheet {
  position: absolute;
  left: 0;
  top: 0;
  transform-origin: 0 0;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}
.sheet.off {
  pointer-events: none;
}

/* 손글씨: 종이에 스며든 잉크처럼 */
.ink {
  position: absolute;
  inset: 0;
  padding: 58px 30px 30px 34px;
  font-family: 'Nanum Pen Script', cursive;
  color: #1f2a44;
  mix-blend-mode: multiply;
  opacity: 0.86;
  overflow: hidden;
  pointer-events: none;
}
.ink p {
  margin: 0;
}
.ink-0 { color: #23283a; transform: rotate(-0.6deg); }
.ink-1 { color: #1d2f52; transform: rotate(0.5deg); }
.ink-2 { color: #3a2420; transform: rotate(-0.3deg); }
.date {
  font-size: 26px;
  line-height: 1;
  opacity: 0.7;
}
.title {
  margin-top: 14px !important;
  font-size: 40px;
  line-height: 1.08;
  word-break: keep-all;
}
.excerpt {
  margin-top: 16px !important;
  font-size: 27px;
  line-height: 1.22;
  opacity: 0.8;
  display: -webkit-box;
  -webkit-line-clamp: 4;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.empty {
  margin-top: 110px !important;
  text-align: center;
  font-size: 32px;
  opacity: 0.5;
}

/* 마우스를 올리면 주제 이름 */
.topic-label {
  position: absolute;
  transform: translate(-50%, calc(-100% - 2px));
  font-weight: 300;
  font-size: clamp(20px, 2vw, 32px);
  letter-spacing: 0.3em;
  padding-left: 0.3em;
  color: rgba(255, 250, 240, 0.96);
  text-shadow: 0 2px 6px rgba(0, 0, 0, 0.75), 0 0 28px rgba(0, 0, 0, 0.65);
  white-space: nowrap;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.4s ease, transform 0.4s ease;
}
.topic-label.on {
  opacity: 1;
  transform: translate(-50%, calc(-100% - 12px));
}

.back {
  position: absolute;
  top: 28px;
  left: 32px;
  z-index: 2;
  font-weight: 200;
  font-size: 15px;
  letter-spacing: 0.2em;
  color: rgba(255, 250, 240, 0.85);
  text-shadow: 0 0 16px rgba(0, 0, 0, 0.7);
  text-decoration: none;
}

.dim {
  position: absolute;
  inset: 0;
  z-index: 3;
  overflow-y: auto;
  overscroll-behavior: contain;
  background: rgba(6, 5, 4, 0.58);
  backdrop-filter: blur(2px);
  -webkit-backdrop-filter: blur(2px);
}
.dim-enter-active,
.dim-leave-active {
  transition: opacity 0.45s ease;
}
.dim-enter-from,
.dim-leave-to {
  opacity: 0;
}
.paper-enter-active {
  transition: opacity 0.45s ease, transform 0.55s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.paper-leave-active {
  transition: opacity 0.2s ease;
}
.paper-enter-from {
  opacity: 0;
  transform: translateY(40px);
}
.paper-leave-to {
  opacity: 0;
}
</style>
