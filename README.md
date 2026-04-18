# Sports Betting Platform - Realtime Data Pipeline & BFF

A production-ready realtime data pipeline and backend-for-frontend for a mathematically driven sports betting platform.

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Data Providers │────▶│   Ingestion     │────▶│   Canonical     │
│  (multiple)     │     │   Layer         │     │   State Store   │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                               │                       │
                               ▼                       ▼
                        ┌─────────────────┐     ┌─────────────────┐
                        │  Redis Streams  │     │   PostgreSQL    │
                        │  (Message Bus)  │     │   (Persistence) │
                        └─────────────────┘     └─────────────────┘
                               │
                               ▼
                        ┌─────────────────┐     ┌─────────────────┐
                        │  WebSocket/BFF  │────▶│   Vue3          │
                        │   Server       │     │   Frontend      │
                        └─────────────────┘     └─────────────────┘
```

## Tech Stack

- **Backend**: Flask + Socket.IO + Gevent
- **Database**: PostgreSQL 15+ with PgBouncer
- **Cache/Message Bus**: Redis Streams
- **Frontend**: Vue 3 + TypeScript + Vite + Pinia
- **Containerization**: Docker + Docker Compose
- **Database Migrations**: Alembic

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.11+ (for local development)

### Using Docker Compose

```bash
docker-compose up --build
```

This starts:
- PostgreSQL on port 5432
- Redis on port 6379
- Backend API on port 5000
- Frontend on port 80

### Local Development

1. Install dependencies:
```bash
cd backend
pip install -r requirements.txt
```

2. Set environment variables:
```bash
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/sportsbet
export REDIS_URL=redis://localhost:6379/0
```

3. Run migrations:
```bash
cd backend
alembic upgrade head
```

4. Start backend:
```bash
python run.py
```

5. Start frontend:
```bash
cd frontend
npm install
npm run dev
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| POST | `/api/events/ingest` | Ingest single event |
| POST | `/api/events/batch` | Batch ingest events |
| GET | `/api/state/<canonical_id>` | Get entity state |
| GET | `/api/state/<canonical_id>/history` | Get entity history |
| GET | `/api/reconciliation/pending` | Get pending reconciliations |
| GET | `/api/providers` | List data providers |
| GET | `/api/metrics` | System metrics |

## WebSocket Events

| Event | Direction | Description |
|-------|-----------|-------------|
| `connect` | Client→Server | Connect to realtime updates |
| `subscribe` | Client→Server | Subscribe to entity updates |
| `update` | Server→Client | Entity state changed |

## Database Schema

- `raw_events` - Immutable event log from all providers
- `canonical_state` - Current authoritative state per entity
- `state_history` - Point-in-time snapshots for auditing
- `pending_reconciliation` - Conflicting updates awaiting resolution

## Running Tests

```bash
pytest tests/ -v
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | postgresql://postgres:postgres@localhost:5432/sportsbet | Database connection |
| `REDIS_URL` | redis://localhost:6379/0 | Redis connection |
| `FLASK_ENV` | production | Environment (production/development) |
| `SECRET_KEY` | - | Flask secret key |
| `SOCKETIO_ASYNC_MODE` | gevent | Socket.IO async mode |

## License

MIT