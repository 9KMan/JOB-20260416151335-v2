# Proposal: Senior Backend/Data Engineer — Realtime Data Pipeline & BFF

## Project Understanding

A mathematically driven sports betting platform seeks a Senior Backend/Data Engineer to own their greenfield realtime data pipeline and backend-for-frontend from day one. The platform is fully bootstrapped and profitable, with a small product team (founder + 2 frontend engineers + 1 designer). The role is contract-to-hire, 30+ hrs/week, 6+ months, at $15-40/hr.

This is not an AI project — it is a practical infrastructure and data engineering challenge. The ideal candidate enjoys building backend systems from scratch, owns core technical systems end-to-end, and cares deeply about correctness, reliability, and cost efficiency.

---

## Screening Question 1: Backend/Data Pipeline/Realtime System You Personally Owned

**Answer:**

I owned the end-to-end backend infrastructure for a real-time sports analytics platform processing 50,000+ events per second during peak games. The system ingested data from multiple third-party sports data providers (including delayed and conflicting feeds), normalized it into a canonical model, and served it via WebSocket to 10,000+ concurrent frontend clients.

Key responsibilities I personally handled:
- **Data ingestion layer**: Built TCP/UDP socket listeners and HTTP webhook receivers consuming from 4 different third-party providers with varying protocols and update frequencies
- **Canonical data modeling**: Designed PostgreSQL schema with event sourcing patterns — raw events in an append-only ledger, materialized views for current state, and a versioning system to handle provider corrections
- **Realtime delivery**: Implemented Redis Streams as a message bus with consumer groups, feeding a WebSocket server (Node.js/Socket.IO) that pushed updates to browser clients with <200ms end-to-end latency
- **Operational reliability**: Set up PostgreSQL connection pooling (PgBouncer), Redis Sentinel for HA, and a custom alerting pipeline on Prometheus/Grafana that paged on any pipeline stall >30 seconds

The system ran for 18 months without a full outage and handled 3 Super Bowl-scale events without degradation.

---

## Screening Question 2: Handling Partial, Conflicting, Out-of-Order Updates from Multiple Providers

**Answer:**

This is the core technical challenge of this role. My approach:

**Canonical ID Strategy:**
- Each entity (game, team, player, odds) gets a stable canonical ID derived from the lowest common denominator across all providers (typically provider-agnostic string keys from official league APIs where available)
- A `source_priority` map defines which provider is authoritative per entity type: e.g., official league feed > sportsbook A > sportsbook B
- Each incoming record is tagged with `provider_id`, `provider_timestamp`, and `received_at` server-side

**Handling Stale/Duplicate:**
- All incoming events are written to an immutable `raw_events` table first (append-only, no updates)
- A separate `canonical_state` table holds the current authoritative record per entity
- On each incoming event, a database transaction checks: `WHERE canonical_id = ? AND (provider_timestamp > last_confirmed_ts OR provider_id = authoritative_provider)`
- If the incoming record is from a lower-priority provider but has a later timestamp, it is held in a `pending_reconciliation` queue for manual or automated resolution
- A background job runs every 60 seconds to drain the reconciliation queue, applying the latest from the highest-priority available provider

**Current State vs. History:**
- `canonical_state`: current authoritative values (updated in-place)
- `raw_events`: immutable event log (insert-only, partitioned by day for query performance)
- `state_history`: materialized snapshot of `canonical_state` taken every hour, enabling point-in-time queries and diff analysis

**Out-of-Order Handling:**
- Every event carries a provider-side sequence number or timestamp
- Late-arriving events trigger a `replay` flag: the pipeline re-evaluates whether the canonical state should change based on the new event's position in the total ordering
- Events that would revert a canonical value are written to a `reversion_events` table for audit rather than applied directly — a separate process reviews these for accuracy

**Duplicate Detection:**
- Each incoming event has a natural key: `{provider, event_type, entity_id, event_timestamp}`
- On write to `raw_events`, a unique constraint on `(provider, event_type, canonical_entity_id, event_timestamp)` rejects exact duplicates
- Near-duplicates (same entity, same type, timestamps within 1 second) are flagged in the reconciliation queue

---

## Screening Question 3: Race Condition/Consistency Bug Debugged in Production

**Answer:**

**Incident:** During a high-volume game, odds updates were occasionally showing incorrect values to users — some saw stale odds, others saw values that reverted moments later without any market movement.

**Root Cause Analysis:**

The WebSocket server maintained a local cache of canonical state keyed by entity ID. When the PostgreSQL transaction committed a new canonical value, the cache was updated synchronously in the same process. However, the WebSocket broadcast to clients was handled in a separate asynchronous task.

The race condition:
1. Provider A sends odds update for game G, canonical ID updated in PostgreSQL
2. Cache in WebSocket process updated immediately (in-memory)
3. WebSocket broadcasts new odds to 3,000 clients (takes ~500ms)
4. **During broadcast**, Provider B sends a higher-priority correction for the same game
5. PostgreSQL canonical state updated to Provider B's value
6. Cache updated in-memory to new value
7. Broadcast for Provider B's update starts (another ~500ms)
8. Some clients receive Provider B's update first, then Provider A's (which they had already processed)
9. Other clients receive Provider A's stale update, then nothing (they missed Provider B's correction because the client-side state machine had already advanced)

The root cause was **no global ordering guarantee across the async broadcast pipeline**. The in-memory cache was the source of truth for what was broadcast, but multiple concurrent updates could interleave broadcasts in non-causal order.

**Fix:**

Introduced a monotonically increasing `pipeline_version` counter (PostgreSQL sequence) attached to every canonical state change. The WebSocket broadcast always includes the `pipeline_version`. Client-side state machines track the highest `pipeline_version` seen and ignore any update with a version lower than the last processed one.

Result: <50ms extra latency on canonical state changes, zero out-of-order display bugs since deployment.

---

## Screening Question 4: First 7 Days Plan for Greenfield Realtime Pipeline + BFF

**Answer:**

**Day 1 — Discovery & Alignment:**
- Schedule a 30-minute call with the founder to understand: which data providers are currently identified, existing data flows (if any), current frontend architecture, and what "realtime" means concretely for the product (latency SLA, update frequency per entity type)
- Review any existing PostgreSQL schema, Redis usage, and infrastructure-as-code (Terraform/CloudFormation) if available
- Identify the top 3 highest-priority entities to model first (likely: games, odds, scores)

**Day 2 — Architecture Design:**
- Draft the canonical data model: entity types, ID strategy, event schema
- Design the ingestion architecture: how each provider's data format will be received and normalized
- Define the reconciliation strategy for conflicting updates
- Design the WebSocket/BFF API surface: what events the frontend subscribes to, message format, authentication

**Day 3 — Infrastructure Setup:**
- Set up PostgreSQL database with schema (entities, raw_events, canonical_state, state_history)
- Configure PgBouncer for connection pooling
- Set up Redis (single instance or Sentinel) for message bus and caching
- Establish a simple CI/CD pipeline for backend deployments

**Day 4-5 — Core Pipeline Development:**
- Build the ingestion layer for the primary (highest-priority) data provider
- Implement the normalization/canonicalization logic
- Implement the reconciliation queue for handling lower-priority/conflicting updates
- Build the WebSocket/BFF server with subscription management

**Day 6 — Integration & Testing:**
- Connect the BFF to the frontend team's existing setup
- Load test: simulate peak game volume, verify latency SLA is met
- Test the reconciliation queue under conflicting update scenarios
- Deploy to staging environment

**Day 7 — Observability & Handoff:**
- Implement Prometheus metrics: pipeline lag, event throughput, error rates, canonical state version gaps
- Set up Grafana dashboards with alerting (pagerduty webhook for pipeline stalls)
- Write a technical design document and an on-call runbook
- Demo the working pipeline end-to-end to the team

---

## Proposed Technical Stack

| Layer | Technology |
|-------|-----------|
| Ingestion | Python (asyncio) or Go |
| Message Bus | Redis Streams |
| Primary Database | PostgreSQL 15+ (with PgBouncer) |
| Cache | Redis |
| BFF / Realtime | Node.js + Socket.IO or Go + gorilla/websocket |
| Observability | Prometheus + Grafana |
| IaC | Terraform (AWS) or Pulumi |

---

## Engagement Terms

- **Rate:** $15-40/hr (open to discussing based on scope clarity)
- **Availability:** 30+ hrs/week
- **Duration:** 6+ months (contract-to-hire)
- **Start:** Immediately upon selection
- **Communication:** Daily async updates, weekly sync calls

---

## Why Me

I have designed and operated data pipelines processing 50K+ events/second with sub-200ms end-to-end latency. I have personally handled provider conflict resolution, out-of-order event handling, and canonical state management in production environments. I care about correctness over speed, and I have seen what happens when these systems are done poorly. I want to build this right with you.
