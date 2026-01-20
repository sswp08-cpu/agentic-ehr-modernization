"""
Integration tests for API endpoints.
"""

import pytest
from fastapi.testclient import TestClient

from agent.main import app


class TestHealthEndpoint:
    """Tests for the /health endpoint."""
    
    @pytest.fixture
    def client(self):
        """Create a test client."""
        return TestClient(app)
    
    def test_health_returns_200(self, client):
        """Test that /health returns 200."""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "database" in data
        assert "cache_size" in data


class TestMetricsEndpoint:
    """Tests for the /metrics endpoint."""
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    def test_metrics_returns_200(self, client):
        """Test that /metrics returns 200."""
        response = client.get("/metrics")
        assert response.status_code == 200
        assert "map_requests_total" in response.text


class TestCapabilitiesEndpoint:
    """Tests for the /capabilities endpoint."""
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    def test_capabilities_requires_auth(self, client):
        """Test that /capabilities requires API key."""
        response = client.get("/capabilities")
        assert response.status_code == 401
    
    def test_capabilities_with_valid_key(self, client):
        """Test /capabilities with valid API key."""
        response = client.get(
            "/capabilities",
            headers={"Authorization": "Bearer dev-key-123"},
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["service_name"] == "Terminology Mapping Agent"
        assert "supported_concepts" in data


class TestMapEndpoint:
    """Tests for the /map endpoint."""
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    @pytest.fixture
    def valid_request(self):
        return {
            "concept": "gender",
            "source_system": "HL7v2",
            "source_code": "M",
            "source_display": "Male",
            "target_system": "http://hl7.org/fhir/administrative-gender",
        }
    
    def test_map_requires_auth(self, client, valid_request):
        """Test that /map requires API key."""
        response = client.post("/map", json=valid_request)
        assert response.status_code == 401
    
    def test_map_with_valid_key(self, client, valid_request):
        """Test /map with valid API key returns mapping."""
        response = client.post(
            "/map",
            json=valid_request,
            headers={"Authorization": "Bearer dev-key-123"},
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert data["target_code"] == "male"
        assert data["target_display"] == "Male"
    
    def test_map_female_gender(self, client):
        """Test mapping female gender."""
        request = {
            "concept": "gender",
            "source_system": "HL7v2",
            "source_code": "F",
            "target_system": "http://hl7.org/fhir/administrative-gender",
        }
        
        response = client.post(
            "/map",
            json=request,
            headers={"Authorization": "Bearer dev-key-123"},
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is True
        assert data["target_code"] == "female"
    
    def test_map_unknown_code(self, client):
        """Test mapping unknown code returns not found."""
        request = {
            "concept": "unknown_concept",
            "source_system": "HL7v2",
            "source_code": "XYZ",
            "target_system": "http://example.com/unknown",
        }
        
        response = client.post(
            "/map",
            json=request,
            headers={"Authorization": "Bearer dev-key-123"},
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] is False
        assert data["target_code"] is None
    
    def test_map_validation_error(self, client):
        """Test that invalid request returns 422."""
        response = client.post(
            "/map",
            json={"invalid": "data"},
            headers={"Authorization": "Bearer dev-key-123"},
        )
        assert response.status_code == 422
