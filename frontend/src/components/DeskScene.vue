<template>
  <div class="desk-scene" ref="root" aria-hidden="true">
    <!-- 뿌연 공기 + 빛 + 책상 + 노트북 (viewBox 1600x900 기준 좌표) -->
    <svg class="layer" ref="svg" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <radialGradient id="haze" cx="0.6" cy="0.05" r="0.9">
          <stop offset="0" stop-color="#55514a" />
          <stop offset="0.5" stop-color="#2f2d29" />
          <stop offset="1" stop-color="#1a1917" />
        </radialGradient>

        <linearGradient id="beam" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#fff4dc" stop-opacity="0.55" />
          <stop offset="0.55" stop-color="#fff1d4" stop-opacity="0.18" />
          <stop offset="1" stop-color="#fff1d4" stop-opacity="0" />
        </linearGradient>

        <linearGradient id="desk" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#2b2925" />
          <stop offset="1" stop-color="#0f0e0d" />
        </linearGradient>

        <radialGradient id="deskLight" cx="0.5" cy="0" r="0.6">
          <stop offset="0" stop-color="#fff2d8" stop-opacity="0.28" />
          <stop offset="1" stop-color="#fff2d8" stop-opacity="0" />
        </radialGradient>

        <linearGradient id="screen" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#ffffff" />
          <stop offset="1" stop-color="#eeece8" />
        </linearGradient>

        <linearGradient id="deck" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#3a3a3c" />
          <stop offset="1" stop-color="#1c1c1e" />
        </linearGradient>

        <pattern id="keys" width="34" height="26" patternUnits="userSpaceOnUse" patternTransform="skewX(-38) rotate(-4)">
          <rect x="2" y="2" width="29" height="20" rx="3" fill="#0c0c0d" />
        </pattern>

        <filter id="blur-xl" x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="40" />
        </filter>
        <filter id="blur-l" x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="18" />
        </filter>
        <clipPath id="deskClip"><rect x="-400" y="700" width="2400" height="400" /></clipPath>
        <filter id="blur-s">
          <feGaussianBlur stdDeviation="1.2" />
        </filter>
      </defs>

      <g ref="world">
        <!-- 공기 -->
        <rect x="-400" y="-500" width="2400" height="1600" fill="url(#haze)" />

        <!-- 햇빛 기둥 -->
        <g ref="beams" class="beams" filter="url(#blur-xl)">
          <polygon points="820,-400 1300,-400 1520,900 560,900" fill="url(#beam)" />
          <polygon points="985,-400 1130,-400 1290,900 880,900" fill="url(#beam)" opacity="0.7" class="ray r1" />
          <polygon points="955,-400 1015,-400 860,900 700,900" fill="url(#beam)" opacity="0.45" class="ray r2" />
        </g>

        <!-- 책상 -->
        <g ref="deskLayer">
          <polygon points="-400,700 2000,700 2000,1100 -400,1100" fill="url(#desk)" />
          <ellipse cx="1000" cy="700" rx="620" ry="160" fill="url(#deskLight)" clip-path="url(#deskClip)" />
          <line x1="-400" y1="700" x2="2000" y2="700" stroke="#57534a" stroke-opacity="0.5" stroke-width="1.5" />
        </g>

        <!-- 노트북 -->
        <g ref="laptop">
          <!-- 화면에서 나오는 빛이 책상에 번짐 -->
          <ellipse cx="1180" cy="760" rx="420" ry="90" fill="#ffffff" opacity="0.16" filter="url(#blur-l)" />
          <polygon points="1095,205 1720,-10 1720,820 1045,795" fill="#ffffff" opacity="0.22" filter="url(#blur-xl)" />

          <!-- 덮개(베젤) -->
          <polygon points="1095,200 1720,-20 1720,822 1043,797" fill="#0b0b0c" />
          <!-- 화면 -->
          <polygon points="1111,224 1720,14 1720,786 1066,768" fill="url(#screen)" />
          <!-- 덮개 아래 힌지 -->
          <polygon points="1043,797 1720,822 1720,842 1040,806" fill="#2a2a2c" />

          <!-- 본체 -->
          <polygon points="700,920 1040,806 1720,842 1720,920" fill="url(#deck)" />
          <polygon points="700,920 1040,806 1720,842 1720,920" fill="url(#keys)" opacity="0.3" />
          <line x1="700" y1="920" x2="1040" y2="806" stroke="#6b6b6e" stroke-width="2" />
          <!-- 화면 빛이 키보드에 비침 -->
          <polygon points="760,920 1040,812 1720,846 1720,920" fill="#ffffff" opacity="0.08" filter="url(#blur-l)" />
        </g>
      </g>
    </svg>

    <!-- 먼지 -->
    <canvas class="layer" ref="dust"></canvas>
    <!-- 필름 그레인 -->
    <canvas class="layer grain" ref="grain"></canvas>
    <div class="layer vignette"></div>
  </div>
</template>

<script>
const VB_W = 1600;
const VB_H = 900;

// 햇빛 기둥(사다리꼴) 안쪽이면 1에 가깝다. 먼지 밝기 계산용.
function beamIntensity(x, y) {
  const t = Math.min(Math.max((y + 400) / 1300, 0), 1);
  const left = 820 + (560 - 820) * t;
  const right = 1300 + (1520 - 1300) * t;
  const center = (left + right) / 2;
  const half = (right - left) / 2;
  const d = Math.abs(x - center) / half;
  const across = Math.max(0, 1 - d * d);
  const along = 1 - t * 0.55;
  return across * along;
}

export default {
  name: 'DeskScene',
  data() {
    return { reduce: false };
  },
  mounted() {
    this.reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    this.mouse = { x: 0, y: 0, tx: 0, ty: 0 };
    this.makeGrainTiles();
    this.resize();
    this.makeDust();
    this.onResize = () => {
      this.resize();
      this.makeDust();
    };
    this.onMove = (e) => {
      this.mouse.tx = (e.clientX / window.innerWidth) * 2 - 1;
      this.mouse.ty = (e.clientY / window.innerHeight) * 2 - 1;
    };
    window.addEventListener('resize', this.onResize);
    window.addEventListener('pointermove', this.onMove);
    this.last = performance.now();
    this.grainTime = 0;
    this.raf = requestAnimationFrame(this.tick);
  },
  beforeUnmount() {
    cancelAnimationFrame(this.raf);
    window.removeEventListener('resize', this.onResize);
    window.removeEventListener('pointermove', this.onMove);
  },
  methods: {
    // 화면 비율에 맞춰 viewBox 좌표 → 픽셀 변환을 정한다. 세로 화면에서는 노트북 쪽으로 시점을 옮긴다.
    resize() {
      const W = this.$refs.root.clientWidth;
      const H = this.$refs.root.clientHeight;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      // 세로 화면은 위쪽 공기를 더 보여줘서 노트북이 화면을 다 덮지 않게 한다.
      const effH = W / H < 1 ? VB_H + 260 : VB_H;
      const s = Math.max(W / VB_W, H / effH);
      const visibleW = W / s;
      const aspect = W / H;
      const focus = aspect >= 1.4 ? 800 : 800 + (1.4 - aspect) * 420;
      let left = focus - visibleW / 2;
      left = Math.min(Math.max(left, 0), VB_W - visibleW);
      this.view = { W, H, s, tx: -left * s, ty: H - VB_H * s, dpr };

      const svg = this.$refs.svg;
      svg.setAttribute('width', W);
      svg.setAttribute('height', H);

      for (const c of [this.$refs.dust]) {
        c.width = Math.round(W * dpr);
        c.height = Math.round(H * dpr);
      }
      const g = this.$refs.grain;
      g.width = W;
      g.height = H;
    },

    makeDust() {
      const area = this.view.W * this.view.H;
      const count = Math.round(Math.min(1400, Math.max(450, area / 900)));
      const bokeh = 14;
      const p = [];
      for (let i = 0; i < count + bokeh; i++) {
        const big = i >= count;
        p.push({
          x: 500 + Math.random() * 1150,
          y: -300 + Math.random() * 1220,
          vx: (Math.random() - 0.5) * 6,
          vy: (Math.random() - 0.5) * 6,
          z: big ? 1.6 + Math.random() * 0.6 : 0.3 + Math.random() * 0.9,
          r: big ? 3 + Math.random() * 4 : 0.5 + Math.random() * 1.1,
          tw: Math.random() * Math.PI * 2,
          big,
        });
      }
      this.particles = p;
    },

    makeGrainTiles() {
      this.grainTiles = [];
      for (let k = 0; k < 6; k++) {
        const c = document.createElement('canvas');
        c.width = c.height = 160;
        const ctx = c.getContext('2d');
        const img = ctx.createImageData(160, 160);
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
      m.x += (m.tx - m.x) * 0.04;
      m.y += (m.ty - m.y) * 0.04;

      this.drawWorld();
      this.drawDust(dt, now);
      this.drawGrain(dt);

      if (!this.reduce) this.raf = requestAnimationFrame(this.tick);
    },

    // 마우스에 따라 층마다 다르게 움직여서 깊이감을 낸다.
    drawWorld() {
      const { s, tx, ty } = this.view;
      const m = this.mouse;
      const base = `translate(${tx} ${ty}) scale(${s})`;
      this.$refs.world.setAttribute('transform', base);
      this.$refs.beams.setAttribute('transform', `translate(${m.x * -6} ${m.y * -3})`);
      this.$refs.deskLayer.setAttribute('transform', `translate(${m.x * 4} 0)`);
      this.$refs.laptop.setAttribute('transform', `translate(${m.x * 14} ${m.y * 5})`);
    },

    drawDust(dt, now) {
      const c = this.$refs.dust;
      const ctx = c.getContext('2d');
      const { s, tx, ty, dpr } = this.view;
      const m = this.mouse;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, c.width, c.height);
      ctx.setTransform(s * dpr, 0, 0, s * dpr, tx * dpr, ty * dpr);
      ctx.globalCompositeOperation = 'lighter';

      for (const p of this.particles) {
        // 브라운 운동: 속도에 무작위 충격을 주고 감쇠시킨다.
        p.vx += (Math.random() - 0.5) * 60 * dt;
        p.vy += (Math.random() - 0.5) * 60 * dt + 1.5 * dt;
        p.vx *= 0.97;
        p.vy *= 0.97;
        p.x += p.vx * dt * p.z;
        p.y += p.vy * dt * p.z;
        if (p.y > 930) p.y = -300;
        if (p.y < -310) p.y = 920;
        if (p.x < 420) p.x = 1700;
        if (p.x > 1720) p.x = 430;

        const px = p.x + m.x * 18 * p.z;
        const py = p.y + m.y * 8 * p.z;
        const light = beamIntensity(px, py);
        const flicker = 0.75 + 0.25 * Math.sin(now / 600 + p.tw);
        let a = (0.04 + light * 0.9) * flicker;
        if (p.big) a *= 0.12;
        if (a < 0.02) continue;

        ctx.fillStyle = `rgba(255, 246, 228, ${a.toFixed(3)})`;
        ctx.beginPath();
        ctx.arc(px, py, p.r, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalCompositeOperation = 'source-over';
    },

    drawGrain(dt) {
      this.grainTime += dt;
      if (this.grainTime < 1 / 24 && !this.reduce) return;
      this.grainTime = 0;
      const c = this.$refs.grain;
      const ctx = c.getContext('2d');
      const tile = this.grainTiles[(Math.random() * this.grainTiles.length) | 0];
      const ox = (Math.random() * 160) | 0;
      const oy = (Math.random() * 160) | 0;
      for (let y = -oy; y < c.height; y += 160) {
        for (let x = -ox; x < c.width; x += 160) ctx.drawImage(tile, x, y);
      }
    },
  },
};
</script>

<style scoped>
.desk-scene {
  position: fixed;
  inset: 0;
  overflow: hidden;
  background: #0d0c0b;
}
.layer {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  display: block;
}
.beams .ray {
  animation: breathe 9s ease-in-out infinite;
}
.beams .r2 {
  animation-duration: 13s;
  animation-delay: -4s;
}
@keyframes breathe {
  0%, 100% { opacity: 0.35; }
  50% { opacity: 0.75; }
}
.grain {
  mix-blend-mode: overlay;
  opacity: 0.09;
  pointer-events: none;
}
.vignette {
  background: radial-gradient(ellipse at 60% 40%, transparent 50%, rgba(0, 0, 0, 0.4) 100%);
  pointer-events: none;
}
@media (prefers-reduced-motion: reduce) {
  .beams .ray { animation: none; }
}
</style>
