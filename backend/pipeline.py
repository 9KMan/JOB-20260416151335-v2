import os
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import redis
import json
from sqlalchemy.orm import Session
from sqlalchemy import select, update
import uuid
import threading
import time

from models import (
    RawEvent, CanonicalState, StateHistory, PendingReconciliation,
    EventIngestionRequest, SourcePriorityMap
)


class EventIngester:
    def __init__(self, db_session: Session, redis_client: redis.Redis, source_priority: SourcePriorityMap):
        self.db = db_session
        self.redis = redis_client
        self.source_priority = source_priority
        self._pipeline_version = 0
        self._lock = threading.Lock()

    def ingest(self, event: EventIngestionRequest) -> Dict[str, Any]:
        canonical_id = event.canonical_entity_id
        provider_priority = self.source_priority.priorities.get(event.provider_id, 999)

        raw_event = RawEvent(
            id=uuid.uuid4(),
            provider_id=event.provider_id,
            provider_timestamp=event.provider_timestamp,
            received_at=datetime.utcnow(),
            event_type=event.event_type,
            canonical_entity_id=canonical_id,
            raw_payload=event.raw_payload,
            pipeline_version=self._get_next_version()
        )
        self.db.add(raw_event)
        self.db.commit()

        existing = self.db.execute(
            select(CanonicalState).where(CanonicalState.canonical_id == canonical_id)
        ).scalar_one_or_none()

        should_update = True
        if existing:
            current_priority = self.source_priority.priorities.get(existing.authoritative_provider, 999)
            if provider_priority >= current_priority:
                if event.provider_timestamp <= existing.last_confirmed_ts:
                    should_update = False
                elif provider_priority > current_priority:
                    self._add_to_reconciliation(canonical_id, event)

        if should_update:
            return self._update_canonical(canonical_id, event, raw_event.pipeline_version)

        return {"status": "queued", "canonical_id": canonical_id}

    def _get_next_version(self) -> int:
        with self._lock:
            self._pipeline_version += 1
            return self._pipeline_version

    def _update_canonical(self, canonical_id: str, event: EventIngestionRequest, version: int) -> Dict[str, Any]:
        entity_type = self._infer_entity_type(event.event_type, event.raw_payload)

        canonical = CanonicalState(
            id=uuid.uuid4(),
            canonical_id=canonical_id,
            entity_type=entity_type,
            current_value=event.raw_payload,
            authoritative_provider=event.provider_id,
            last_confirmed_ts=event.provider_timestamp,
            pipeline_version=version
        )

        self.db.query(CanonicalState).filter(
            CanonicalState.canonical_id == canonical_id
        ).delete()
        self.db.add(canonical)

        history = StateHistory(
            id=uuid.uuid4(),
            canonical_id=canonical_id,
            entity_type=entity_type,
            snapshot_value=event.raw_payload,
            pipeline_version=version,
            snapshot_at=datetime.utcnow()
        )
        self.db.add(history)
        self.db.commit()

        self._publish_update(canonical_id, event.raw_payload, version)

        return {"status": "updated", "canonical_id": canonical_id, "pipeline_version": version}

    def _infer_entity_type(self, event_type: str, payload: Dict[str, Any]) -> str:
        if "game" in event_type.lower() or "game_id" in payload:
            return "game"
        if "odds" in event_type.lower():
            return "odds"
        if "score" in event_type.lower() or "team" in payload:
            return "score"
        if "player" in payload:
            return "player"
        return "unknown"

    def _add_to_reconciliation(self, canonical_id: str, event: EventIngestionRequest):
        pending = PendingReconciliation(
            id=uuid.uuid4(),
            canonical_entity_id=canonical_id,
            provider_id=event.provider_id,
            provider_timestamp=event.provider_timestamp,
            event_type=event.event_type,
            raw_payload=event.raw_payload
        )
        self.db.add(pending)
        self.db.commit()

    def _publish_update(self, canonical_id: str, value: Dict[str, Any], version: int):
        message = {
            "canonical_id": canonical_id,
            "value": value,
            "pipeline_version": version,
            "timestamp": datetime.utcnow().isoformat()
        }
        self.redis.publish(f"updates:{canonical_id}", json.dumps(message))
        self.redis.publish("updates:all", json.dumps(message))


class ReconciliationRunner:
    def __init__(self, db_session: Session, redis_client: redis.Redis, source_priority: SourcePriorityMap):
        self.db = db_session
        self.redis = redis_client
        self.source_priority = source_priority
        self._running = False
        self._thread = None

    def start(self, interval_seconds: int = 60):
        self._running = True
        self._thread = threading.Thread(target=self._run, args=(interval_seconds,), daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)

    def _run(self, interval_seconds: int):
        while self._running:
            time.sleep(interval_seconds)
            self._process_pending()

    def _process_pending(self):
        pending_items = self.db.execute(
            select(PendingReconciliation).where(PendingReconciliation.resolved == False)
        ).scalars().all()

        for item in pending_items:
            canonical = self.db.execute(
                select(CanonicalState).where(CanonicalState.canonical_id == item.canonical_entity_id)
            ).scalar_one_or_none()

            if not canonical:
                continue

            provider_priority = self.source_priority.priorities.get(item.provider_id, 999)
            authoritative_priority = self.source_priority.priorities.get(canonical.authoritative_provider, 999)

            if provider_priority < authoritative_priority:
                event = EventIngestionRequest(
                    provider_id=item.provider_id,
                    provider_timestamp=item.provider_timestamp,
                    event_type=item.event_type,
                    canonical_entity_id=item.canonical_entity_id,
                    raw_payload=item.raw_payload
                )
                ingester = EventIngester(self.db, self.redis, self.source_priority)
                ingester._update_canonical(item.canonical_entity_id, event, ingester._get_next_version())

            item.resolved = True

        self.db.commit()


class CacheManager:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self._local_cache: Dict[str, tuple] = {}
        self._lock = threading.Lock()

    def get(self, canonical_id: str) -> Optional[Dict[str, Any]]:
        cached = self.redis.get(f"cache:{canonical_id}")
        if cached:
            return json.loads(cached)

        with self._lock:
            if canonical_id in self._local_cache:
                value, version = self._local_cache[canonical_id]
                return value
        return None

    def set(self, canonical_id: str, value: Dict[str, Any], version: int):
        self.redis.set(f"cache:{canonical_id}", json.dumps(value), ex=3600)

        with self._lock:
            self._local_cache[canonical_id] = (value, version)

    def get_version(self, canonical_id: str) -> int:
        version_str = self.redis.get(f"cache:{canonical_id}:version")
        if version_str:
            return int(version_str)
        return 0

    def set_version(self, canonical_id: str, version: int):
        self.redis.set(f"cache:{canonical_id}:version", str(version), ex=3600)