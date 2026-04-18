import os
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from sqlalchemy import Column, String, DateTime, Integer, Text, JSON, Float, Boolean, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid

Base = declarative_base()


class RawEvent(Base):
    __tablename__ = 'raw_events'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_id = Column(String(100), nullable=False)
    provider_timestamp = Column(DateTime, nullable=False)
    received_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    event_type = Column(String(100), nullable=False)
    canonical_entity_id = Column(String(200), nullable=False, index=True)
    raw_payload = Column(JSONB, nullable=False)
    pipeline_version = Column(Integer, default=0)

    __table_args__ = (
        Index('idx_raw_events_entity_time', 'canonical_entity_id', 'provider_timestamp'),
        Index('idx_raw_events_provider', 'provider_id', 'event_type'),
    )


class CanonicalState(Base):
    __tablename__ = 'canonical_state'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canonical_id = Column(String(200), unique=True, nullable=False, index=True)
    entity_type = Column(String(100), nullable=False)
    current_value = Column(JSONB, nullable=False)
    authoritative_provider = Column(String(100), nullable=False)
    last_confirmed_ts = Column(DateTime, nullable=False)
    pipeline_version = Column(Integer, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class StateHistory(Base):
    __tablename__ = 'state_history'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canonical_id = Column(String(200), nullable=False, index=True)
    entity_type = Column(String(100), nullable=False)
    snapshot_value = Column(JSONB, nullable=False)
    pipeline_version = Column(Integer, nullable=False)
    snapshot_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class PendingReconciliation(Base):
    __tablename__ = 'pending_reconciliation'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canonical_entity_id = Column(String(200), nullable=False, index=True)
    provider_id = Column(String(100), nullable=False)
    provider_timestamp = Column(DateTime, nullable=False)
    event_type = Column(String(100), nullable=False)
    raw_payload = Column(JSONB, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved = Column(Boolean, default=False)


class ProviderPriority(BaseModel):
    provider_id: str
    priority: int
    entity_types: List[str]


class SourcePriorityMap(BaseModel):
    priorities: Dict[str, int]


class EventIngestionRequest(BaseModel):
    provider_id: str
    provider_timestamp: datetime
    event_type: str
    canonical_entity_id: str
    raw_payload: Dict[str, Any]


class CanonicalUpdateEvent(BaseModel):
    canonical_id: str
    entity_type: str
    value: Dict[str, Any]
    pipeline_version: int
    timestamp: datetime


class WebSocketMessage(BaseModel):
    event: str
    data: Dict[str, Any]
    pipeline_version: int
    timestamp: datetime