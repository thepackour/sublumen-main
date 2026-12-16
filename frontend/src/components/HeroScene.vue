<template>
  <section class="hero" ref="root" aria-label="책상 위 노트북에 햇빛이 내려오는 장면">
    <div class="plate" ref="plate">
      <picture>
        <source :srcset="tall" media="(max-aspect-ratio: 4/5)" />
        <img ref="img" :src="wide" alt="" decoding="async" fetchpriority="high" @load="onImageLoad" />
      </picture>
    </div>
    <canvas class="layer" ref="dust"></canvas>
    <canvas class="layer grain" ref="grain"></canvas>
  </section>
</template>

<script>
import wide from '../assets/hero/hero-wide.webp';
import tall from '../assets/hero/hero-tall.webp';

// 가로형/세로형 렌더에서 화면을 어디 기준으로 자를지 (object-position 과 같은 값)
const FOCUS = { wide: [0.62, 0.5], tall: [0.5, 0.5] };
const LUM_W = 128;
const PLATE_SCALE = 1.05;

export default {
  name: 'HeroScene',
  data() {
    return { wide, tall };
  },
  mounted() {
    this.reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    this.mouse = { x: 0, y: 0, tx: 0, ty: 0 };
    this.lum = null;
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
    window.addEventListener('resize', this.onResize);
    window.addEventListener('pointermove', this.onMove);
    window.addEventListener('deviceorientation', this.onTilt);
    if (this.$refs.img.complete) this.onImageLoad();
    this.last = performance.now();
    this.grainClock = 0;
    this.raf = requestAnimationFrame(this.tick);
  },
  beforeUnmount() {
    cancelAnimationFrame(this.raf);
    window.removeEventListener('resize', this.onResize);
    window.removeEventListener('pointermove', this.onMove);
    window.removeEventListener('deviceorientation', this.onTilt);
  },
  methods: {
    // 렌더 이미지의 밝기 지도를 만든다. 먼지는 빛을 받는 곳(햇빛 기둥, 화면 앞)에서만 반짝인다.
    onImageLoad() {
      const img = this.$refs.img;
      if (!img.naturalWidth) return;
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
      this.lum = { data: lum, w, h, iw: img.naturalWidth, ih: img.naturalHeight, tall: img.currentSrc.includes('tall') };
      this.layout();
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

    // object-fit: cover 계산을 그대로 따라가서 화면 좌표 → 이미지 좌표 변환을 만든다.
    layout() {
      if (!this.lum || !this.view) return;
      const { W, H } = this.view;
      const { iw, ih } = this.lum;
      const tallImg = this.$refs.img.currentSrc.includes('tall');
      if (tallImg !== this.lum.tall) return this.onImageLoad();
      const [fx, fy] = tallImg ? FOCUS.tall : FOCUS.wide;
      const s0 = Math.max(W / iw, H / ih);
      const ox0 = (W - iw * s0) * fx;
      const oy0 = (H - ih * s0) * fy;
      // .plate 가 가운데 기준으로 PLATE_SCALE 만큼 커져 있다.
      this.map = {
        s: s0 * PLATE_SCALE,
        ox: W / 2 - (W / 2 - ox0) * PLATE_SCALE,
        oy: H / 2 - (H / 2 - oy0) * PLATE_SCALE,
      };
      this.$refs.img.style.objectPosition = `${fx * 100}% ${fy * 100}%`;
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

    tick(now) {
      const dt = Math.min((now - this.last) / 1000, 0.05);
      this.last = now;
      const m = this.mouse;
      m.x += (m.tx - m.x) * 0.035;
      m.y += (m.ty - m.y) * 0.035;

      // 사진 판은 조금만, 먼지는 깊이에 따라 더 크게 움직여서 공간감을 낸다.
      this.$refs.plate.style.transform =
        `translate3d(${(-m.x * 10).toFixed(2)}px, ${(-m.y * 6).toFixed(2)}px, 0) scale(${PLATE_SCALE})`;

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
        // 밝은 빛 속에서만 보이도록. 화면(거의 흰색) 앞은 너무 튀지 않게 눌러준다.
        let a = Math.max(0, L - 0.1) * 2.3;
        if (L > 0.85) a *= 0.35;
        a *= 0.7 + 0.3 * Math.sin(now / 700 + p.ph);
        if (p.big) a *= 0.09;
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
.hero {
  position: relative;
  width: 100%;
  height: 100vh;
  height: 100svh;
  overflow: hidden;
  background: #0b0a09;
}
.plate {
  position: absolute;
  inset: 0;
  will-change: transform;
}
.plate img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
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
</style>
