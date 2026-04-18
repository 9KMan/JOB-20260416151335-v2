<template>
  <div class="metrics-view">
    <h1>System Metrics</h1>
    <div class="refresh-controls">
      <button @click="refreshMetrics">Refresh</button>
      <span v-if="apiStore.metrics?.timestamp">
        Last updated: {{ formatTime(apiStore.metrics.timestamp) }}
      </span>
    </div>
    <div class="metrics-details">
      <div class="metric-row">
        <span class="metric-label">Total Raw Events</span>
        <span class="metric-value">{{ apiStore.metrics?.total_raw_events || 0 }}</span>
      </div>
      <div class="metric-row">
        <span class="metric-label">Canonical Entities</span>
        <span class="metric-value">{{ apiStore.metrics?.total_canonical_entities || 0 }}</span>
      </div>
      <div class="metric-row">
        <span class="metric-label">Pending Reconciliation</span>
        <span class="metric-value">{{ apiStore.metrics?.pending_reconciliation || 0 }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { useApiStore } from '@/stores/api'

const apiStore = useApiStore()

onMounted(() => {
  refreshMetrics()
})

async function refreshMetrics() {
  await apiStore.fetchMetrics()
}

function formatTime(timestamp: string): string {
  return new Date(timestamp).toLocaleString()
}
</script>

<style scoped>
.metrics-view {
  max-width: 800px;
  margin: 0 auto;
}
.refresh-controls {
  display: flex;
  align-items: center;
  gap: 1rem;
  margin-bottom: 2rem;
}
.refresh-controls button {
  padding: 0.5rem 1rem;
  background: #1d9bf0;
  border: none;
  border-radius: 4px;
  color: #fff;
  font-weight: 600;
  cursor: pointer;
}
.refresh-controls span {
  font-size: 0.875rem;
  color: #71767b;
}
.metrics-details {
  background: #1a1f25;
  border: 1px solid #2f3336;
  border-radius: 8px;
  padding: 1.5rem;
}
.metric-row {
  display: flex;
  justify-content: space-between;
  padding: 1rem 0;
  border-bottom: 1px solid #2f3336;
}
.metric-row:last-child {
  border-bottom: none;
}
.metric-label {
  color: #71767b;
}
.metric-value {
  font-weight: 600;
}
</style>