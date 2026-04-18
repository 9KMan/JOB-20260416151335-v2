<template>
  <div class="app-container">
    <header class="app-header">
      <nav>
        <router-link to="/">Dashboard</router-link>
        <router-link to="/games">Games</router-link>
        <router-link to="/odds">Odds</router-link>
        <router-link to="/metrics">Metrics</router-link>
      </nav>
    </header>
    <main class="app-main">
      <router-view />
    </main>
  </div>
</template>

<script setup lang="ts">
</script>

<style scoped>
.app-container {
  min-height: 100vh;
  background: #0f1419;
  color: #e7e9ea;
}
.app-header {
  background: #1a1f25;
  padding: 1rem 2rem;
  border-bottom: 1px solid #2f3336;
}
.app-header nav {
  display: flex;
  gap: 2rem;
}
.app-header a {
  color: #e7e9ea;
  text-decoration: none;
  font-weight: 500;
}
.app-header a:hover,
.app-header a.router-link-active {
  color: #1d9bf0;
}
.app-main {
  padding: 2rem;
}
</style>