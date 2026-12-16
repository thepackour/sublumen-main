<template>
  <DeskScene
    :wide="wide"
    :tall="tall"
    :hits="hits"
    :clips="clips"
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
