<template>
  <NotePaper :topic="form.topic" :nav="false">
    <!-- 토큰이 없으면 먼저 한 번 받는다 -->
    <form v-if="!authed" class="gate" @submit.prevent="submitToken">
      <h1 class="heading">글쓰기</h1>
      <p class="hint">관리자 토큰을 한 번 넣으면 이 브라우저에 저장돼요. 서버 <code>~/sublumen/api/.env</code> 의 ADMIN_TOKEN 값이에요.</p>
      <div class="gate-row">
        <input v-model.trim="tokenInput" type="password" class="token" placeholder="관리자 토큰" autocomplete="current-password" autofocus />
        <button type="submit" class="btn primary" :disabled="!tokenInput || busy">확인</button>
      </div>
      <p v-if="error" class="error">{{ error }}</p>
    </form>

    <form v-else class="write" @submit.prevent="publish" @keydown.ctrl.enter.prevent="publish" @keydown.meta.enter.prevent="publish">
      <p class="kind">{{ editId ? '글 고치기' : '새 글' }}</p>

      <div class="topics" role="radiogroup" aria-label="주제">
        <button
          v-for="t in topics"
          :key="t.slug"
          type="button"
          role="radio"
          class="topic"
          :class="{ on: form.topic === t.slug }"
          :aria-checked="form.topic === t.slug"
          @click="form.topic = t.slug"
        >{{ t.name }}</button>
      </div>

      <input v-model="form.title" class="title" placeholder="제목" maxlength="100" />
      <input v-model="form.tags" class="tags" placeholder="태그 (쉼표로 구분)" />

      <div class="modes">
        <button type="button" :class="{ on: mode === 'write' }" @click="mode = 'write'">쓰기</button>
        <button type="button" :class="{ on: mode === 'preview' }" @click="mode = 'preview'">미리보기</button>
        <span class="md-help">마크다운: **굵게** · # 제목 · &gt; 인용 · - 목록 · [링크](주소) · ```코드```</span>
      </div>

      <textarea
        v-show="mode === 'write'"
        ref="body"
        v-model="form.content"
        class="body-input"
        placeholder="여기에 쓰세요."
        @input="grow"
      ></textarea>
      <div v-show="mode === 'preview'" class="body preview" v-html="preview"></div>

      <footer class="actions">
        <span class="status">{{ status }}</span>
        <button v-if="editId && !confirmDelete" type="button" class="btn ghost danger" @click="confirmDelete = true">삭제</button>
        <template v-if="confirmDelete">
          <span class="ask">정말 지울까요?</span>
          <button type="button" class="btn ghost danger" :disabled="busy" @click="remove">지우기</button>
          <button type="button" class="btn ghost" @click="confirmDelete = false">아니요</button>
        </template>
        <button type="button" class="btn ghost" @click="cancel">취소</button>
        <button type="submit" class="btn primary" :disabled="!canPublish || busy">{{ editId ? '고치기' : '올리기' }}</button>
      </footer>
      <p v-if="error" class="error">{{ error }}</p>
    </form>
  </NotePaper>
</template>

<script>
import NotePaper from './NotePaper.vue';
import { fetchTopics } from '../../api/topics';
import { getPost } from '../../api/posts';
import { createPost, updatePost, deletePost, hasToken, login } from '../../api/admin';
import { renderMarkdown } from '../../utils/markdown';

const DRAFT_KEY = (id) => `sublumen.draft.${id || 'new'}`;

export default {
  name: 'WriteView',
  components: { NotePaper },
  data() {
    return {
      authed: hasToken(),
      tokenInput: '',
      topics: [],
      form: { topic: '', title: '', tags: '', content: '' },
      mode: 'write',
      busy: false,
      error: '',
      status: '',
      confirmDelete: false,
    };
  },
  computed: {
    editId() {
      return this.$route.name === 'edit' ? Number(this.$route.params.id) : null;
    },
    preview() {
      return this.mode === 'preview' ? renderMarkdown(this.form.content || '*본문이 비어 있어요.*') : '';
    },
    canPublish() {
      return !!(this.form.topic && this.form.title.trim());
    },
  },
  watch: {
    form: {
      deep: true,
      handler() {
        // 불러온 그대로면 임시저장하지 않는다
        if (this.loading || JSON.stringify(this.form) === this.baseline) return;
        clearTimeout(this.saveTimer);
        this.saveTimer = setTimeout(this.saveDraft, 600);
      },
    },
  },
  async created() {
    this.loading = true;
    try {
      this.topics = await fetchTopics();
    } catch (e) {
      this.topics = [];
    }
    const draft = this.readDraft();
    if (this.editId) {
      try {
        const p = await getPost(this.editId);
        this.form = { topic: p.topic, title: p.title, tags: (p.tags || []).join(', '), content: p.content || '' };
      } catch (e) {
        this.error = '고칠 글을 불러오지 못했어요.';
      }
    } else if (draft) {
      this.form = draft;
    } else {
      const q = this.$route.query.topic;
      this.form.topic = this.topics.some((t) => t.slug === q) ? q : (this.topics[0] || {}).slug || '';
    }
    // 고치는 글에 저장 안 된 임시본이 있으면 그걸 이어서 쓴다
    if (this.editId && draft) {
      this.form = draft;
      this.status = '저장 안 된 임시본을 불러왔어요';
    } else if (draft) {
      this.status = '임시저장한 글을 불러왔어요';
    }
    this.baseline = JSON.stringify(this.form);
    this.$nextTick(() => {
      this.loading = false;
      this.grow();
    });
  },
  beforeUnmount() {
    clearTimeout(this.saveTimer);
  },
  methods: {
    async submitToken() {
      this.busy = true;
      this.error = '';
      try {
        await login(this.tokenInput);
        this.authed = true;
        this.$nextTick(this.grow);
      } catch (e) {
        this.error = e.status === 401 ? '토큰이 맞지 않아요.' : '서버에 연결하지 못했어요.';
      }
      this.busy = false;
    },
    grow() {
      const el = this.$refs.body;
      if (!el) return;
      el.style.height = 'auto';
      el.style.height = `${Math.max(el.scrollHeight, 32 * 14)}px`;
    },
    readDraft() {
      try {
        return JSON.parse(localStorage.getItem(DRAFT_KEY(this.editId)));
      } catch (e) {
        return null;
      }
    },
    saveDraft() {
      localStorage.setItem(DRAFT_KEY(this.editId), JSON.stringify(this.form));
      const d = new Date();
      this.status = `임시저장 ${d.getHours()}:${String(d.getMinutes()).padStart(2, '0')}`;
    },
    payload() {
      return {
        topic: this.form.topic,
        title: this.form.title.trim(),
        content: this.form.content,
        tags: this.form.tags.split(',').map((t) => t.trim()).filter(Boolean),
      };
    },
    async run(fn) {
      this.busy = true;
      this.error = '';
      try {
        await fn();
      } catch (e) {
        if (e.status === 401) {
          this.authed = false;
          this.error = '토큰이 맞지 않아요. 다시 넣어 주세요. 쓰던 글은 임시저장돼 있어요.';
        } else {
          this.error = e.message || '저장하지 못했어요.';
        }
      }
      this.busy = false;
    },
    publish() {
      if (!this.canPublish || this.busy) return;
      this.run(async () => {
        const post = this.editId ? await updatePost(this.editId, this.payload()) : await createPost(this.payload());
        clearTimeout(this.saveTimer);
        localStorage.removeItem(DRAFT_KEY(this.editId));
        this.$router.push(`/posts/${post.topic}/${post.id}`);
      });
    },
    remove() {
      this.run(async () => {
        await deletePost(this.editId);
        localStorage.removeItem(DRAFT_KEY(this.editId));
        this.$router.push(`/posts/${this.form.topic}`);
      });
    },
    cancel() {
      if (this.editId) this.$router.push(`/posts/${this.$route.params.topic}/${this.editId}`);
      else this.$router.push(this.form.topic ? `/posts/${this.form.topic}` : '/posts');
    },
  },
};
</script>

<style scoped>
.heading {
  margin: 0;
  font-size: 22px;
  line-height: calc(var(--line) * 2);
}
.hint {
  margin: 0;
  color: #6d665a;
}
.hint code,
.md-help {
  font-size: 13px;
}
.gate-row {
  display: flex;
  gap: 12px;
  margin-top: var(--line);
  max-width: 520px;
}
.token {
  flex: 1;
}
input,
textarea {
  font: inherit;
  color: inherit;
  background: transparent;
  border: 0;
  outline: none;
  width: 100%;
  box-sizing: border-box;
  padding: 0;
}
.token,
.tags {
  height: var(--line);
  border-bottom: 1px solid rgba(60, 50, 30, 0.25);
}
.token:focus,
.tags:focus {
  border-bottom-color: #1f4b8f;
}
.kind {
  margin: 0;
  font-size: 13px;
  color: #8c8272;
}
.topics {
  display: flex;
  gap: 24px;
  height: var(--line);
  align-items: flex-end;
}
.topic {
  border: 0;
  background: none;
  padding: 0 0 3px;
  cursor: pointer;
  font-family: 'Nanum Pen Script', cursive;
  font-size: 30px;
  line-height: 1;
  color: #a09684;
}
.topic:hover {
  color: #5a5246;
}
.topic.on {
  color: #1f2a44;
  background: linear-gradient(transparent 62%, rgba(255, 214, 92, 0.55) 62%, rgba(255, 214, 92, 0.55) 90%, transparent 90%);
}
.title {
  margin-top: var(--line);
  height: calc(var(--line) * 2);
  font-size: 28px;
  font-weight: 700;
  color: #1c1915;
}
.title::placeholder,
textarea::placeholder,
.tags::placeholder,
.token::placeholder {
  color: #b8ae9c;
}
.tags {
  font-size: 14px;
  color: #6d7f9e;
}
.modes {
  display: flex;
  align-items: flex-end;
  gap: 18px;
  height: calc(var(--line) * 2);
}
.modes button {
  border: 0;
  background: none;
  padding: 0;
  font: inherit;
  font-size: 14px;
  line-height: var(--line);
  color: #a09684;
  cursor: pointer;
}
.modes button.on {
  color: #211e1a;
  font-weight: 600;
}
.md-help {
  margin-left: auto;
  color: #b0a692;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.body-input {
  display: block;
  min-height: calc(var(--line) * 14);
  line-height: var(--line);
  resize: none;
  overflow: hidden;
}
.preview {
  min-height: calc(var(--line) * 14);
}
.actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
  margin-top: var(--line);
  min-height: calc(var(--line) * 1.5);
}
.status {
  margin-right: auto;
  font-size: 13px;
  color: #a09684;
}
.ask {
  font-size: 14px;
  color: #a33a32;
}
.btn {
  font: inherit;
  font-size: 14px;
  padding: 6px 16px;
  border-radius: 3px;
  border: 1px solid transparent;
  cursor: pointer;
}
.btn:disabled {
  opacity: 0.4;
  cursor: default;
}
.btn.primary {
  background: #1f2a44;
  color: #f6f1e5;
}
.btn.ghost {
  background: transparent;
  color: #6d665a;
  border-color: rgba(60, 50, 30, 0.2);
}
.btn.danger {
  color: #a33a32;
}
.error {
  margin: 8px 0 0;
  font-size: 14px;
  color: #a33a32;
}

/* 미리보기는 글 페이지 본문과 같은 모양 */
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
}

@media (max-width: 600px) {
  .md-help {
    display: none;
  }
  .gate-row {
    flex-direction: column;
  }
}
</style>
