<template>
  <section
    class="scene"
    :class="[`state-${state}`, { pointer: !!hover }]"
    ref="root"
    @pointermove="onPointer"
    @pointerleave="hover = null"
    @click="onClick"
  >
    <!-- 렌더 사진. 마우스에 따라 조금 움직인다 -->
    <div class="plate" ref="plate">
      <picture>
        <source :srcset="tall" media="(max-aspect-ratio: 4/5)" />
        <img ref="img" :src="wide" alt="" decoding="async" fetchpriority="high" @load="onImageLoad" />
      </picture>

      <!-- 클릭하면 재생하는 연출 영상 -->
      <video
        v-for="(src, key) in clips"
        :key="key"
        :ref="(el) => (videos[key] = el)"
        :class="['clip', { on: playing === key }]"
        :src="src"
        muted
        playsinline
        preload="none"
        @ended="finish(key)"
      ></video>

      <!-- 마우스 올림 글씨 -->
      <template v-if="interactive && labels">
        <span class="label" :class="{ on: hover === 'laptop' }" :style="labels.laptop">포트폴리오</span>
        <span class="label" :class="{ on: hover === 'notebook' }" :style="labels.notebook">개발 일지</span>
      </template>

      <!-- 렌더 위에 붙는 것들 (사진과 같이 움직인다). 좌표는 layout 이벤트의 toInner 로 계산 -->
      <slot name="plate" />
    </div>

    <!-- 빛 속에 떠 있는 문구 (먼지와 같은 깊이로 움직인다) -->
    <p v-if="phrase && phrasePos" class="phrase" ref="phrase" :style="phrasePos">{{ phrase }}</p>

    <canvas class="layer" ref="dust"></canvas>
    <canvas class="layer grain" ref="grain"></canvas>

    <!-- 왼쪽 끝: 블로그 -->
    <div v-if="interactive" class="edge" :class="{ on: hover === 'board' }">
      <span>블로그</span>
    </div>

    <div class="fade" :class="fadeClass"></div>
    <slot />
  </section>
</template>

<script>
const LUM_W = 128;
const PLATE_SCALE = 1.05;
const EDGE = 0.07; // 화면 왼쪽 7%가 블로그 영역

function inPoly(x, y, pts) {
  let inside = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const [xi, yi] = pts[i];
    const [xj, yj] = pts[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

export default {
  name: 'DeskScene',
  props: {
    wide: { type: String, required: true },
    tall: { type: String, required: true },
    // 가로/세로 렌더를 어디 기준으로 자를지 (object-position)
    focus: { type: Object, default: () => ({ wide: [0.62, 0.5], tall: [0.5, 0.5] }) },
    interactive: { type: Boolean, default: false },
    hits: { type: Object, default: null },
    clips: { type: Object, default: () => ({}) },
    phrase: { type: String, default: '' },
  },
  emits: ['go', 'layout'],
  data() {
    return { hover: null, state: 'idle', playing: null, labels: null, phrasePos: null, fadeClass: '' };
  },
  created() {
    this.videos = {};
  },
  mounted() {
    this.reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    this.mouse = { x: 0, y: 0, tx: 0, ty: 0 };
    this.lum = null;
    this.dustAlpha = 1;
    this.makeGrainTiles();
    this.resize();
    this.onResize = () => this.resize();
    this.onMove = (e) => {
      this.mouse.tx = (e.clientX / window.innerWidth) * 2 - 1;
      this.mouse.ty = (e.clientY / window.innerHeight) * 2 - 1;
    };
    this.onTilt = (e) => {
      if (e.gamma == null) return;
      this.mouse.tx = Math.max(-1, Math.min(1, e.gamma / 25));
      this.mouse.ty = Math.max(-1, Math.min(1, (e.beta - 45) / 25));
    };
    // 뒤로 가기로 돌아왔을 때 연출이 끝난 상태로 남지 않게 한다
    this.onShow = (e) => {
      if (e.persisted) this.reset();
    };
    window.addEventListener('resize', this.onResize);
    window.addEventListener('pointermove', this.onMove);
    window.addEventListener('deviceorientation', this.onTilt);
    window.addEventListener('pageshow', this.onShow);
    if (this.$refs.img.complete) this.onImageLoad();
    this.last = performance.now();
    this.grainClock = 0;
    this.raf = requestAnimationFrame(this.tick);
  },
  beforeUnmount() {
    cancelAnimationFrame(this.raf);
    clearTimeout(this.preloadTimer);
    window.removeEventListener('resize', this.onResize);
    window.removeEventListener('pointermove', this.onMove);
    window.removeEventListener('deviceorientation', this.onTilt);
    window.removeEventListener('pageshow', this.onShow);
  },
  methods: {
    isTall() {
      return this.$refs.img.currentSrc ? this.$refs.img.currentSrc.includes('tall') : false;
    },

    reset() {
      this.state = 'idle';
      this.playing = null;
      this.fadeClass = '';
    },

    // 렌더 사진의 밝기 지도. 먼지는 빛을 받는 곳에서만 보인다.
    onImageLoad() {
      const img = this.$refs.img;
      if (!img || !img.naturalWidth) return;
      const w = LUM_W;
      const h = Math.round((w * img.naturalHeight) / img.naturalWidth);
      const c = document.createElement('canvas');
      c.width = w;
      c.height = h;
      const ctx = c.getContext('2d', { willReadFrequently: true });
      ctx.drawImage(img, 0, 0, w, h);
      const data = ctx.getImageData(0, 0, w, h).data;
      const lum = new Float32Array(w * h);
      for (let i = 0; i < w * h; i++) {
        lum[i] = (0.2126 * data[i * 4] + 0.7152 * data[i * 4 + 1] + 0.0722 * data[i * 4 + 2]) / 255;
      }
      this.lum = { data: lum, w, h, iw: img.naturalWidth, ih: img.naturalHeight, tall: this.isTall() };
      this.layout();
      // 첫 화면이 뜬 뒤 연출 영상을 미리 받아둔다
      if (this.interactive) {
        clearTimeout(this.preloadTimer);
        this.preloadTimer = setTimeout(() => {
          Object.values(this.videos).forEach((v) => {
            if (v && v.preload !== 'auto') {
              v.preload = 'auto';
              v.load();
            }
          });
        }, 1500);
      }
    },

    resize() {
      const W = this.$refs.root.clientWidth;
      const H = this.$refs.root.clientHeight;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      this.view = { W, H, dpr };
      const d = this.$refs.dust;
      d.width = Math.round(W * dpr);
      d.height = Math.round(H * dpr);
      const g = this.$refs.grain;
      g.width = W;
      g.height = H;
      this.makeDust();
      this.layout();
      if (this.reduce) this.tick(performance.now());
    },

    // object-fit: cover 를 그대로 따라가서 렌더 이미지 좌표(0~1) → 화면 좌표 변환을 만든다.
    layout() {
      if (!this.lum || !this.view) return;
      const { W, H } = this.view;
      const { iw, ih } = this.lum;
      const tall = this.isTall();
      if (tall !== this.lum.tall) return this.onImageLoad();
      const [fx, fy] = tall ? this.focus.tall : this.focus.wide;
      const s0 = Math.max(W / iw, H / ih);
      const ox0 = (W - iw * s0) * fx;
      const oy0 = (H - ih * s0) * fy;
      // plate 안쪽(배율 적용 전) 좌표
      this.inner = { s: s0, ox: ox0, oy: oy0, iw, ih };
      // 화면 좌표 (plate 가 가운데 기준 PLATE_SCALE 배)
      this.map = {
        s: s0 * PLATE_SCALE,
        ox: W / 2 - (W / 2 - ox0) * PLATE_SCALE,
        oy: H / 2 - (H / 2 - oy0) * PLATE_SCALE,
      };
      const pos = `${fx * 100}% ${fy * 100}%`;
      this.$refs.img.style.objectPosition = pos;
      Object.values(this.videos).forEach((v) => v && (v.style.objectPosition = pos));
      this.placeOverlays();
      this.$emit('layout', { tall, toInner: this.toInner, view: this.view });
    },

    // 렌더 좌표(0~1) → 화면 좌표 / plate 안쪽 좌표
    toScreen([u, v]) {
      const m = this.map;
      return [m.ox + u * this.lum.iw * m.s, m.oy + v * this.lum.ih * m.s];
    },
    toInner([u, v]) {
      const m = this.inner;
      return [m.ox + u * m.iw * m.s, m.oy + v * m.ih * m.s];
    },

    placeOverlays() {
      if (!this.hits) return;
      const set = this.isTall() ? this.hits.tall : this.hits.wide;
      const bounds = (pts) => {
        const xs = pts.map((p) => p[0]);
        const ys = pts.map((p) => p[1]);
        return { x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys) };
      };
      const lb = bounds(set.laptop.map(this.toInner));
      const nb = bounds(set.notebook.map(this.toInner));
      const { W, H } = this.view;
      this.labels = {
        // 노트북 덮개 왼쪽 위 모서리 바로 위
        laptop: { left: `${Math.max(lb.x0, 16)}px`, top: `${Math.max(lb.y0 - 14, 48)}px` },
        // 공책 더미 왼쪽 끝, 공책 바로 위
        notebook: { left: `${Math.max(nb.x0, 16)}px`, top: `${nb.y0 - 12}px` },
      };
      // 문구: 공책 위 허공, 빛 기둥 속
      const ns = bounds(set.notebook.map(this.toScreen));
      const cx = Math.min(Math.max((ns.x0 + ns.x1) / 2, 160), W - 160);
      const top = Math.max(ns.y0 - H * 0.3, H * 0.14);
      this.phrasePos = { left: `${cx}px`, top: `${top}px` };
    },

    hitTest(clientX, clientY) {
      if (!this.interactive || !this.lum || !this.hits || this.state !== 'idle') return null;
      const r = this.$refs.root.getBoundingClientRect();
      const x = clientX - r.left;
      const y = clientY - r.top;
      if (x < Math.max(this.view.W * EDGE, 44)) return 'board';
      // 화면 좌표 → 렌더 좌표 (패럴랙스 이동은 몇 px 라 무시)
      const m = this.map;
      const u = (x - m.ox) / m.s / this.lum.iw;
      const v = (y - m.oy) / m.s / this.lum.ih;
      const set = this.isTall() ? this.hits.tall : this.hits.wide;
      if (inPoly(u, v, set.laptop)) return 'laptop';
      if (inPoly(u, v, set.notebook)) return 'notebook';
      return null;
    },

    onPointer(e) {
      this.hover = this.hitTest(e.clientX, e.clientY);
    },

    onClick(e) {
      const target = this.hitTest(e.clientX, e.clientY);
      if (!target) return;
      this.hover = null;
      this.state = 'playing';
      const v = this.videos[target];
      if (!v || this.reduce) {
        this.finish(target);
        return;
      }
      this.playing = target;
      v.currentTime = 0;
      const p = v.play();
      if (p && p.catch) p.catch(() => this.finish(target));
    },

    finish(key) {
      // 게시판은 영상 마지막 장면이 블로그 화면과 같아서 바로 넘어간다
      if (key === 'board') return this.$emit('go', key);
      this.fadeClass = key === 'laptop' ? 'white' : 'black';
      setTimeout(() => this.$emit('go', key), 450);
    },

    makeDust() {
      const { W, H } = this.view;
      const count = Math.round(Math.min(1600, Math.max(350, (W * H) / 1100)));
      const p = [];
      for (let i = 0; i < count; i++) {
        const big = i < 18;
        p.push({
          x: Math.random() * W,
          y: Math.random() * H,
          vx: 0,
          vy: 0,
          z: big ? 1.8 + Math.random() * 0.8 : 0.25 + Math.random(),
          r: big ? 2.5 + Math.random() * 3.5 : 0.35 + Math.random() * 0.85,
          ph: Math.random() * Math.PI * 2,
          big,
        });
      }
      this.particles = p;
    },

    makeGrainTiles() {
      this.grainTiles = [];
      for (let k = 0; k < 6; k++) {
        const c = document.createElement('canvas');
        c.width = c.height = 192;
        const ctx = c.getContext('2d');
        const img = ctx.createImageData(192, 192);
        for (let i = 0; i < img.data.length; i += 4) {
          const v = Math.random() * 255;
          img.data[i] = img.data[i + 1] = img.data[i + 2] = v;
          img.data[i + 3] = 255;
        }
        ctx.putImageData(img, 0, 0);
        this.grainTiles.push(c);
      }
    },

    lumAt(x, y) {
      const L = this.lum;
      const m = this.map;
      if (!L || !m) return 0;
      const u = ((x - m.ox) / m.s / L.iw) * L.w;
      const v = ((y - m.oy) / m.s / L.ih) * L.h;
      if (u < 0 || v < 0 || u >= L.w - 1 || v >= L.h - 1) return 0;
      const x0 = u | 0;
      const y0 = v | 0;
      const fx = u - x0;
      const fy = v - y0;
      const i = y0 * L.w + x0;
      const a = L.data[i] * (1 - fx) + L.data[i + 1] * fx;
      const b = L.data[i + L.w] * (1 - fx) + L.data[i + L.w + 1] * fx;
      return a * (1 - fy) + b * fy;
    },

    tick(now) {
      const dt = Math.min((now - this.last) / 1000, 0.05);
      this.last = now;
      const m = this.mouse;
      const still = this.state !== 'idle';
      if (!still) {
        m.x += (m.tx - m.x) * 0.035;
        m.y += (m.ty - m.y) * 0.035;
      }
      // 영상이 재생되는 동안에는 먼지(정지 화면 기준)를 걷어낸다
      this.dustAlpha += ((still ? 0 : 1) - this.dustAlpha) * Math.min(1, dt * 6);

      this.$refs.plate.style.transform =
        `translate3d(${(-m.x * 10).toFixed(2)}px, ${(-m.y * 6).toFixed(2)}px, 0) scale(${PLATE_SCALE})`;
      if (this.$refs.phrase) {
        this.$refs.phrase.style.transform =
          `translate3d(calc(-50% + ${(-m.x * 22).toFixed(2)}px), ${(-m.y * 12 + Math.sin(now / 2400) * 4).toFixed(2)}px, 0)`;
      }

      this.drawDust(dt, now);
      this.drawGrain(dt);
      if (!this.reduce) this.raf = requestAnimationFrame(this.tick);
    },

    drawDust(dt, now) {
      const c = this.$refs.dust;
      const ctx = c.getContext('2d');
      const { W, H, dpr } = this.view;
      const m = this.mouse;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, c.width, c.height);
      if (this.dustAlpha < 0.02) return;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.globalCompositeOperation = 'lighter';

      for (const p of this.particles) {
        // 브라운 운동: 무작위로 툭툭 밀리고, 공기 저항으로 느려진다. 아주 약하게 가라앉는다.
        p.vx += (Math.random() - 0.5) * 70 * dt;
        p.vy += (Math.random() - 0.5) * 70 * dt + 2 * dt;
        p.vx *= 0.965;
        p.vy *= 0.965;
        p.x += p.vx * dt * p.z;
        p.y += p.vy * dt * p.z;
        if (p.x < -10) p.x = W + 10;
        if (p.x > W + 10) p.x = -10;
        if (p.y < -10) p.y = H + 10;
        if (p.y > H + 10) p.y = -10;

        const px = p.x - m.x * 16 * p.z;
        const py = p.y - m.y * 9 * p.z;
        const L = this.lumAt(px, py);
        let a = Math.max(0, L - 0.1) * 2.3;
        if (L > 0.85) a *= 0.35;
        a *= 0.7 + 0.3 * Math.sin(now / 700 + p.ph);
        if (p.big) a *= 0.09;
        a *= this.dustAlpha;
        if (a < 0.015) continue;

        ctx.fillStyle = `rgba(255, 244, 222, ${Math.min(a, 0.95).toFixed(3)})`;
        ctx.beginPath();
        ctx.arc(px, py, p.r, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalCompositeOperation = 'source-over';
    },

    drawGrain(dt) {
      this.grainClock += dt;
      if (this.grainClock < 1 / 24 && !this.reduce) return;
      this.grainClock = 0;
      const c = this.$refs.grain;
      const ctx = c.getContext('2d');
      const tile = this.grainTiles[(Math.random() * this.grainTiles.length) | 0];
      const ox = (Math.random() * 192) | 0;
      const oy = (Math.random() * 192) | 0;
      for (let y = -oy; y < c.height; y += 192) {
        for (let x = -ox; x < c.width; x += 192) ctx.drawImage(tile, x, y);
      }
    },
  },
};
</script>

<style scoped>
.scene {
  position: relative;
  width: 100%;
  height: 100vh;
  height: 100svh;
  overflow: hidden;
  background: #0b0a09;
  user-select: none;
  -webkit-tap-highlight-color: transparent;
}
.scene.pointer {
  cursor: pointer;
}
.plate {
  position: absolute;
  inset: 0;
  will-change: transform;
}
.plate img,
.clip {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.clip {
  opacity: 0;
  transition: opacity 0.15s linear;
}
.clip.on {
  opacity: 1;
}
.layer {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  display: block;
  pointer-events: none;
}
.grain {
  mix-blend-mode: overlay;
  opacity: 0.08;
}

/* 마우스 올림 글씨: 얇게, 살짝 떠오르며 나타난다 */
.label {
  position: absolute;
  transform: translateY(calc(-100% + 6px));
  font-weight: 200;
  font-size: clamp(15px, 1.35vw, 22px);
  letter-spacing: 0.28em;
  color: rgba(255, 250, 240, 0.92);
  text-shadow: 0 0 18px rgba(0, 0, 0, 0.6);
  white-space: nowrap;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.45s ease, transform 0.45s ease;
}
.label.on {
  opacity: 1;
  transform: translateY(-100%);
}

/* 빛 속에 떠 있는 문구 */
.phrase {
  position: absolute;
  margin: 0;
  transform: translateX(-50%);
  font-weight: 200;
  font-size: clamp(16px, 1.55vw, 26px);
  letter-spacing: 0.3em;
  color: rgba(255, 247, 232, 0.85);
  text-shadow: 0 0 22px rgba(255, 240, 214, 0.35);
  white-space: nowrap;
  pointer-events: none;
  transition: opacity 0.5s ease;
  animation: appear 2.4s ease 0.6s both;
}
@keyframes appear {
  from { opacity: 0; filter: blur(6px); }
  to { opacity: 1; filter: blur(0); }
}
.state-playing .phrase,
.state-playing .label {
  opacity: 0 !important;
}

/* 왼쪽 끝 블로그 */
.edge {
  position: absolute;
  inset: 0 auto 0 0;
  width: 42%;
  pointer-events: none;
  background: linear-gradient(to right, rgba(0, 0, 0, 0.9) 0%, rgba(0, 0, 0, 0.55) 35%, transparent 100%);
  opacity: 0;
  transition: opacity 0.5s ease;
  display: flex;
  align-items: center;
}
.edge span {
  margin-left: clamp(28px, 5vw, 72px);
  font-weight: 200;
  font-size: clamp(18px, 1.6vw, 26px);
  letter-spacing: 0.3em;
  color: rgba(255, 250, 240, 0.92);
  transform: translateX(-10px);
  transition: transform 0.5s ease;
}
.edge.on {
  opacity: 1;
}
.edge.on span {
  transform: none;
}
.state-playing .edge {
  opacity: 0;
}

.fade {
  position: absolute;
  inset: 0;
  pointer-events: none;
  opacity: 0;
  transition: opacity 0.4s ease;
}
.fade.white {
  background: #fff;
  opacity: 1;
}
.fade.black {
  background: #000;
  opacity: 1;
}

@media (prefers-reduced-motion: reduce) {
  .phrase { animation: none; }
}
</style>
