import logging
from flask import Blueprint, request, jsonify
from datetime import datetime
from pydantic import ValidationError

from app import engine, SessionLocal, redis_client, socketio
from config import config
from models import EventIngestionRequest, SourcePriorityMap
from pipeline import EventIngester, CacheManager

logger = logging.getLogger(__name__)
api_bp = Blueprint("api", __name__)

source_priority = SourcePriorityMap(priorities=config.SOURCE_PRIORITY)
cache_manager = CacheManager(redis_client)


def get_db():
    db = SessionLocal()
    try:
        return db
    except Exception:
        db.close()
        raise


@api_bp.route("/health", methods=["GET"])
def health_check():
    try:
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        redis_ok = redis_client.ping()
        return jsonify({
            "status": "healthy",
            "database": "connected",
            "redis": "connected" if redis_ok else "disconnected",
            "timestamp": datetime.utcnow().isoformat()
        })
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({"status": "unhealthy", "error": str(e)}), 503


@api_bp.route("/events/ingest", methods=["POST"])
def ingest_event():
    try:
        data = request.get_json()
        event = EventIngestionRequest(**data)
    except ValidationError as e:
        return jsonify({"error": "Invalid request", "details": e.errors()}), 400
    except Exception as e:
        return jsonify({"error": "Invalid request", "details": str(e)}), 400

    db = get_db()
    try:
        ingester = EventIngester(db, redis_client, source_priority)
        result = ingester.ingest(event)
        return jsonify(result), 200
    except Exception as e:
        logger.error(f"Ingestion failed: {e}")
        db.rollback()
        return jsonify({"error": "Ingestion failed", "details": str(e)}), 500
    finally:
        db.close()


@api_bp.route("/events/batch", methods=["POST"])
def ingest_batch():
    try:
        data = request.get_json()
        events = [EventIngestionRequest(**e) for e in data.get("events", [])]
    except ValidationError as e:
        return jsonify({"error": "Invalid request", "details": e.errors()}), 400
    except Exception as e:
        return jsonify({"error": "Invalid request", "details": str(e)}), 400

    db = get_db()
    try:
        ingester = EventIngester(db, redis_client, source_priority)
        results = []
        for event in events:
            result = ingester.ingest(event)
            results.append(result)
        return jsonify({"processed": len(results), "results": results}), 200
    except Exception as e:
        logger.error(f"Batch ingestion failed: {e}")
        db.rollback()
        return jsonify({"error": "Batch ingestion failed", "details": str(e)}), 500
    finally:
        db.close()


@api_bp.route("/state/<canonical_id>", methods=["GET"])
def get_state(canonical_id: str):
    cached = cache_manager.get(canonical_id)
    if cached:
        version = cache_manager.get_version(canonical_id)
        return jsonify({
            "canonical_id": canonical_id,
            "value": cached,
            "pipeline_version": version,
            "source": "cache"
        })

    db = get_db()
    try:
        from sqlalchemy import select
        from models import CanonicalState
        state = db.execute(
            select(CanonicalState).where(CanonicalState.canonical_id == canonical_id)
        ).scalar_one_or_none()

        if not state:
            return jsonify({"error": "Not found", "canonical_id": canonical_id}), 404

        cache_manager.set(canonical_id, state.current_value, state.pipeline_version)

        return jsonify({
            "canonical_id": canonical_id,
            "value": state.current_value,
            "pipeline_version": state.pipeline_version,
            "entity_type": state.entity_type,
            "authoritative_provider": state.authoritative_provider,
            "last_confirmed_ts": state.last_confirmed_ts.isoformat(),
            "source": "database"
        })
    except Exception as e:
        logger.error(f"Get state failed: {e}")
        return jsonify({"error": "Failed to get state", "details": str(e)}), 500
    finally:
        db.close()


@api_bp.route("/state/<canonical_id>/history", methods=["GET"])
def get_state_history(canonical_id: str):
    db = get_db()
    try:
        from sqlalchemy import select
        from models import StateHistory
        history = db.execute(
            select(StateHistory)
            .where(StateHistory.canonical_id == canonical_id)
            .order_by(StateHistory.snapshot_at.desc())
            .limit(100)
        ).scalars().all()

        return jsonify({
            "canonical_id": canonical_id,
            "history": [
                {
                    "pipeline_version": h.pipeline_version,
                    "snapshot_value": h.snapshot_value,
                    "snapshot_at": h.snapshot_at.isoformat()
                }
                for h in history
            ]
        })
    except Exception as e:
        logger.error(f"Get history failed: {e}")
        return jsonify({"error": "Failed to get history", "details": str(e)}), 500
    finally:
        db.close()


@api_bp.route("/reconciliation/pending", methods=["GET"])
def get_pending_reconciliation():
    db = get_db()
    try:
        from sqlalchemy import select
        from models import PendingReconciliation
        pending = db.execute(
            select(PendingReconciliation).where(PendingReconciliation.resolved == False)
        ).scalars().all()

        return jsonify({
            "pending_count": len(pending),
            "items": [
                {
                    "canonical_entity_id": p.canonical_entity_id,
                    "provider_id": p.provider_id,
                    "provider_timestamp": p.provider_timestamp.isoformat(),
                    "event_type": p.event_type,
                    "created_at": p.created_at.isoformat()
                }
                for p in pending
            ]
        })
    except Exception as e:
        logger.error(f"Get pending reconciliation failed: {e}")
        return jsonify({"error": "Failed to get pending", "details": str(e)}), 500
    finally:
        db.close()


@api_bp.route("/providers", methods=["GET"])
def list_providers():
    return jsonify({
        "providers": [
            {"provider_id": k, "priority": v}
            for k, v in config.SOURCE_PRIORITY.items()
        ]
    })


@api_bp.route("/metrics", methods=["GET"])
def metrics():
    try:
        db = get_db()
        from sqlalchemy import select, func
        from models import RawEvent, CanonicalState, PendingReconciliation

        total_events = db.execute(select(func.count(RawEvent.id))).scalar()
        total_entities = db.execute(select(func.count(CanonicalState.id))).scalar()
        pending_count = db.execute(
            select(func.count(PendingReconciliation.id))
            .where(PendingReconciliation.resolved == False)
        ).scalar()

        return jsonify({
            "metrics": {
                "total_raw_events": total_events or 0,
                "total_canonical_entities": total_entities or 0,
                "pending_reconciliation": pending_count or 0,
                "timestamp": datetime.utcnow().isoformat()
            }
        })
    except Exception as e:
        logger.error(f"Metrics failed: {e}")
        return jsonify({"error": "Failed to get metrics", "details": str(e)}), 500
    finally:
        db.close()


@socketio.on("connect")
def on_connect():
    logger.info("Client connected")


@socketio.on("disconnect")
def on_disconnect():
    logger.info("Client disconnected")


@socketio.on("subscribe")
def on_subscribe(data):
    canonical_id = data.get("canonical_id")
    if canonical_id:
        logger.info(f"Client subscribed to {canonical_id}")
    else:
        logger.info("Client subscribed to all updates")


@socketio.on("unsubscribe")
def on_unsubscribe(data):
    canonical_id = data.get("canonical_id")
    logger.info(f"Client unsubscribed from {canonical_id}")