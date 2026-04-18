import pytest
import json
from datetime import datetime
from unittest.mock import MagicMock, patch
from models import EventIngestionRequest, SourcePriorityMap
from pipeline import EventIngester, CacheManager


class TestEventIngester:
    def setup_method(self):
        self.source_priority = SourcePriorityMap(priorities={
            "official_league": 1,
            "sportsbook_a": 2,
        })

    @patch('pipeline.SessionLocal')
    @patch('pipeline.redis_client')
    def test_ingest_new_event(self, mock_redis, mock_session):
        mock_db = MagicMock()
        mock_session.return_value = mock_db

        event = EventIngestionRequest(
            provider_id="official_league",
            provider_timestamp=datetime.utcnow(),
            event_type="game_update",
            canonical_entity_id="game_123",
            raw_payload={"game_id": "123", "home_score": 21}
        )

        ingester = EventIngester(mock_db, mock_redis, self.source_priority)
        result = ingester.ingest(event)

        assert result["status"] == "updated"
        assert result["canonical_id"] == "game_123"
        mock_db.add.assert_called()
        mock_db.commit.assert_called()


class TestCacheManager:
    @patch('pipeline.redis_client')
    def test_cache_get_set(self, mock_redis):
        mock_redis.get.return_value = json.dumps({"score": 21})

        cache = CacheManager(mock_redis)
        result = cache.get("game_123")

        assert result == {"score": 21}
        mock_redis.set.assert_called()


class TestModels:
    def test_event_ingestion_request_validation(self):
        event = EventIngestionRequest(
            provider_id="test",
            provider_timestamp=datetime.utcnow(),
            event_type="update",
            canonical_entity_id="entity_1",
            raw_payload={"key": "value"}
        )
        assert event.provider_id == "test"
        assert event.canonical_entity_id == "entity_1"

    def test_source_priority_map(self):
        priority = SourcePriorityMap(priorities={"a": 1, "b": 2})
        assert priority.priorities["a"] == 1
        assert priority.priorities["b"] == 2