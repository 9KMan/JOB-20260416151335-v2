<template>
  <div class="dashboard">
    <h1>Sports Betting Platform</h1>
    <div class="status-bar">
      <span :class="['status-indicator', { connected: apiStore.connected }]"></span>
      {{ apiStore.connected ? 'Connected' : 'Disconnected' }}
    </div>
    <div class="metrics-grid">
      <div class="metric-card">
        <h3>Total Events</h3>
        <p class="metric-value">{{ apiStore.metrics?.total_raw_events || 0 }}</p>
      </div>
      <div class="metric-card">
        <h3>Canonical Entities</h3>
        <p class="metric-value">{{ apiStore.metrics?.total_canonical_entities || 0 }}</p>
      </div>
      <div class="metric-card">
        <h3>Pending Reconciliation</h3>
        <p class="metric-value">{{ apiStore.metrics?.pending_reconciliation || 0 }}</p>
      </div>
      <div class="metric-card">
        <h3>Last Updated</h3>
        <p class="metric-value">{{ formatTime(apiStore.metrics?.timestamp) }}</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import { useApiStore } from '@/stores/api'

const apiStore = useApiStore()

onMounted(() => {
  apiStore.initSocket()
  apiStore.fetchMetrics()
})

onUnmounted(() => {
  apiStore.disconnectSocket()
})

function formatTime(timestamp: string | undefined): string {
  if (!timestamp) return 'N/A'
  return new Date(timestamp).toLocaleTimeString()
}
</script>

<style scoped>
.dashboard {
  max-width: 1200px;
  margin: 0 auto;
}
.status-bar {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 2rem;
  font-size: 0.875rem;
}
.status-indicator {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #e74c3c;
}
.status-indicator.connected {
  background: #2ecc71;
}
.metrics-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1.5rem;
  margin-bottom: 2rem;
}
.metric-card {
  background: #1a1f25;
  border: 1px solid #2f3336;
  border-radius: 8px;
  padding: 1.5rem;
}
.metric-card h3 {
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #71767b;
  margin: 0 0 0.5rem 0;
}
.metric-value {
  font-size: 2rem;
  font-weight: 600;
  margin: 0;
}
</style>