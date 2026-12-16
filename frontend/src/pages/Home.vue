<template>
  <div class="home">
    <DeskScene />
  </div>
</template>

<script>
import DeskScene from '../components/DeskScene.vue';

export default {
  name: 'HomePage',
  components: { DeskScene },
};
</script>

<style scoped>
.home {
  min-height: 100vh;
}
</style>
