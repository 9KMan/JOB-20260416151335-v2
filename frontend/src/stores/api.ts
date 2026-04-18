import { defineStore } from 'pinia'
import { ref } from 'vue'
import axios from 'axios'
import { io, Socket } from 'socket.io-client'

interface CanonicalState {
  canonical_id: string
  value: Record<string, unknown>
  pipeline_version: number
  entity_type?: string
  authoritative_provider?: string
  last_confirmed_ts?: string
  source: string
}

interface Metric {
  total_raw_events: number
  total_canonical_entities: number
  pending_reconciliation: number
  timestamp: string
}

export const useApiStore = defineStore('api', () => {
  const entities = ref<Map<string, CanonicalState>>(new Map())
  const metrics = ref<Metric | null>(null)
  const connected = ref(false)
  const socket = ref<Socket | null>(null)

  const api = axios.create({
    baseURL: '/api',
    timeout: 10000
  })

  function initSocket() {
    socket.value = io('/', {
      transports: ['websocket', 'polling']
    })

    socket.value.on('connect', () => {
      connected.value = true
      socket.value?.emit('subscribe', {})
    })

    socket.value.on('disconnect', () => {
      connected.value = false
    })

    socket.value.on('update', (data: CanonicalState) => {
      entities.value.set(data.canonical_id, data)
    })
  }

  function disconnectSocket() {
    socket.value?.disconnect()
    socket.value = null
    connected.value = false
  }

  async function fetchState(canonicalId: string) {
    try {
      const response = await api.get<CanonicalState>(`/state/${canonicalId}`)
      entities.value.set(canonicalId, response.data)
      return response.data
    } catch (error) {
      console.error(`Failed to fetch state for ${canonicalId}:`, error)
      throw error
    }
  }

  async function fetchMetrics() {
    try {
      const response = await api.get<{ metrics: Metric }>('/metrics')
      metrics.value = response.data.metrics
      return response.data.metrics
    } catch (error) {
      console.error('Failed to fetch metrics:', error)
      throw error
    }
  }

  async function ingestEvent(event: Record<string, unknown>) {
    try {
      const response = await api.post('/events/ingest', event)
      return response.data
    } catch (error) {
      console.error('Failed to ingest event:', error)
      throw error
    }
  }

  return {
    entities,
    metrics,
    connected,
    initSocket,
    disconnectSocket,
    fetchState,
    fetchMetrics,
    ingestEvent
  }
})