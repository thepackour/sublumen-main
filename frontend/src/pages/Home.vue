<template>
  <DeskScene
    :wide="wide"
    :tall="tall"
    :hits="hits"
    :clips="clips"
    :phrase="phrase"
    interactive
    @go="go"
  />
</template>

<script>
import DeskScene from '../components/DeskScene.vue';
import wide from '../assets/hero/hero-wide.webp';
import tall from '../assets/hero/hero-tall.webp';
import hits from '../assets/hero/hits.json';
import laptopClip from '../assets/hero/clip-laptop.mp4';
import notebookClip from '../assets/hero/clip-notebook.mp4';
import boardClip from '../assets/hero/clip-board.mp4';

// 공책 위 빛 속에 떠 있는 문구
const PHRASE = '빛이 들어야 보이는 것들';

const LINKS = {
  laptop: 'https://me.sublumen.xyz',
  notebook: 'https://thepackour.github.io',
};

export default {
  name: 'HomePage',
  components: { DeskScene },
  data() {
    return {
      wide,
      tall,
      hits,
      phrase: PHRASE,
      clips: { laptop: laptopClip, notebook: notebookClip, board: boardClip },
    };
  },
  methods: {
    go(key) {
      if (key === 'board') this.$router.push('/blog/');
      else window.location.href = LINKS[key];
    },
  },
};
</script>
