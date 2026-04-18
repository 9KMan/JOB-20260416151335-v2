<template>
  <div class="odds-view">
    <h1>Odds</h1>
    <div class="controls">
      <input
        v-model="oddsId"
        type="text"
        placeholder="Enter Odds ID"
        @keyup.enter="fetchOdds"
      />
      <button @click="fetchOdds">Fetch</button>
    </div>
    <div v-if="odds" class="odds-card">
      <h2>{{ odds.canonical_id }}</h2>
      <div class="odds-meta">
        <span>Provider: {{ odds.authoritative_provider }}</span>
        <span>Version: {{ odds.pipeline_version }}</span>
      </div>
      <pre>{{ JSON.stringify(odds.value, null, 2) }}</pre>
    </div>
    <div v-else class="empty-state">
      Enter an odds ID to view details
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useApiStore } from '@/stores/api'

const apiStore = useApiStore()
const oddsId = ref('')
const odds = ref<Record<string, unknown> | null>(null)

async function fetchOdds() {
  if (!oddsId.value) return
  try {
    const result = await apiStore.fetchState(oddsId.value)
    odds.value = result as unknown as Record<string, unknown> | null
  } catch {
    odds.value = null
  }
}
</script>

<style scoped>
.odds-view {
  max-width: 1200px;
  margin: 0 auto;
}
.controls {
  display: flex;
  gap: 1rem;
  margin-bottom: 2rem;
}
.controls input {
  flex: 1;
  max-width: 400px;
  padding: 0.75rem 1rem;
  background: #1a1f25;
  border: 1px solid #2f3336;
  border-radius: 4px;
  color: #e7e9ea;
  font-size: 1rem;
}
.controls button {
  padding: 0.75rem 1.5rem;
  background: #1d9bf0;
  border: none;
  border-radius: 4px;
  color: #fff;
  font-weight: 600;
  cursor: pointer;
}
.odds-card {
  background: #1a1f25;
  border: 1px solid #2f3336;
  border-radius: 8px;
  padding: 1.5rem;
}
.odds-card h2 {
  margin: 0 0 1rem 0;
}
.odds-meta {
  display: flex;
  gap: 2rem;
  font-size: 0.875rem;
  color: #71767b;
  margin-bottom: 1rem;
}
.odds-card pre {
  background: #0f1419;
  padding: 1rem;
  border-radius: 4px;
  overflow-x: auto;
}
.empty-state {
  color: #71767b;
  text-align: center;
  padding: 3rem;
}
</style>