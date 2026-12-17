<template>
  <DeskScene :wide="wide" :tall="tall" :focus="focus">
    <div class="blog">
      <router-link to="/" class="back">← 책상으로</router-link>
      <p class="soon">아직 꽂아둔 글이 없어요</p>
    </div>
  </DeskScene>
</template>

<script>
import DeskScene from '../components/DeskScene.vue';
import wide from '../assets/hero/board-wide.webp';
import tall from '../assets/hero/board-tall.webp';

export default {
  name: 'BlogPage',
  components: { DeskScene },
  data() {
    return { wide, tall, focus: { wide: [0.62, 0.5], tall: [0.5, 0.5] } };
  },
};
</script>

<style scoped>
.blog {
  position: absolute;
  inset: 0;
  pointer-events: none;
}
.back,
.soon {
  position: absolute;
  font-weight: 200;
  letter-spacing: 0.2em;
  color: rgba(255, 250, 240, 0.85);
  text-shadow: 0 0 16px rgba(0, 0, 0, 0.7);
}
.back {
  top: 28px;
  left: 32px;
  font-size: 15px;
  text-decoration: none;
  pointer-events: auto;
  animation: in 0.8s ease 0.2s both;
}
.soon {
  left: 50%;
  bottom: 8%;
  margin: 0;
  transform: translateX(-50%);
  font-size: clamp(14px, 1.2vw, 18px);
  white-space: nowrap;
  animation: in 0.8s ease 0.4s both;
}
@keyframes in {
  from { opacity: 0; }
}
</style>
