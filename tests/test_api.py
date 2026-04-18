import pytest
from app import create_app


class TestApiRoutes:
    @pytest.fixture
    def client(self):
        app = create_app()
        app.config['TESTING'] = True
        with app.test_client() as client:
            yield client

    def test_health_check(self, client):
        response = client.get('/api/health')
        assert response.status_code in [200, 503]

    def test_list_providers(self, client):
        response = client.get('/api/providers')
        assert response.status_code == 200
        data = response.get_json()
        assert 'providers' in data

    def test_invalid_ingest(self, client):
        response = client.post('/api/events/ingest', json={})
        assert response.status_code == 400

    def test_ingest_invalid_json(self, client):
        response = client.post('/api/events/ingest',
                              data="not json",
                              content_type='application/json')
        assert response.status_code in [400, 500]