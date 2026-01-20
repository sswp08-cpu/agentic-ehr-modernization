"""
Unit tests for the mapping service.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from agent.models import MapRequest, MapResponse
from agent.mapping_service import MappingService


class TestMappingService:
    """Tests for the MappingService class."""
    
    @pytest.fixture
    def service(self):
        """Create a fresh mapping service for each test."""
        return MappingService()
    
    @pytest.fixture
    def gender_request(self):
        """Sample gender mapping request."""
        return MapRequest(
            concept="gender",
            source_system="HL7v2",
            source_code="M",
            source_display="Male",
            target_system="http://hl7.org/fhir/administrative-gender",
        )
    
    def test_cache_key_generation(self, service, gender_request):
        """Test that cache keys are generated correctly."""
        key = service._get_cache_key(gender_request)
        assert key == "gender:HL7v2:M:http://hl7.org/fhir/administrative-gender"
    
    def test_cache_size_starts_empty(self, service):
        """Test that cache starts empty."""
        assert service.get_cache_size() == 0
    
    def test_cache_add_and_check(self, service, gender_request):
        """Test adding to and checking cache."""
        cache_key = service._get_cache_key(gender_request)
        
        # Initially not in cache
        assert service._check_cache(cache_key) is None
        
        # Add to cache
        service._add_to_cache(cache_key, ("male", "Male"))
        
        # Now should be found
        result = service._check_cache(cache_key)
        assert result == ("male", "Male")
        assert service.get_cache_size() == 1
    
    @pytest.mark.asyncio
    async def test_map_code_from_local_db(self, service, gender_request):
        """Test mapping from local database."""
        # Mock the database to return a result
        mock_db = AsyncMock()
        mock_db.get_mapping.return_value = {
            "target_code": "male",
            "target_display": "Male",
        }
        
        with patch("agent.mapping_service.get_database", return_value=mock_db):
            with patch("agent.mapping_service.get_umls_client") as mock_umls:
                # UMLS returns nothing
                mock_umls.return_value.search_concept = AsyncMock(return_value=None)
                
                result = await service.map_code(gender_request)
        
        assert result.success is True
        assert result.target_code == "male"
        assert result.target_display == "Male"
        assert result.source == "local"
        assert result.cached is False
    
    @pytest.mark.asyncio
    async def test_map_code_from_cache(self, service, gender_request):
        """Test mapping from cache."""
        # Pre-populate cache
        cache_key = service._get_cache_key(gender_request)
        service._add_to_cache(cache_key, ("male", "Male"))
        
        result = await service.map_code(gender_request)
        
        assert result.success is True
        assert result.target_code == "male"
        assert result.source == "cache"
        assert result.cached is True
    
    @pytest.mark.asyncio
    async def test_map_code_not_found(self, service, gender_request):
        """Test when no mapping is found."""
        # Mock both sources to return nothing
        mock_db = AsyncMock()
        mock_db.get_mapping.return_value = None
        
        with patch("agent.mapping_service.get_database", return_value=mock_db):
            with patch("agent.mapping_service.get_umls_client") as mock_umls:
                mock_umls.return_value.search_concept = AsyncMock(return_value=None)
                
                result = await service.map_code(gender_request)
        
        assert result.success is False
        assert result.target_code is None
        assert result.source == "none"
    
    def test_umls_vocab_mapping(self, service):
        """Test source system to UMLS vocabulary mapping."""
        assert service._map_to_umls_vocab("HL7v2") == "HL7V2.5"
        assert service._map_to_umls_vocab("SNOMED") == "SNOMEDCT_US"
        assert service._map_to_umls_vocab("LOINC") == "LNC"
        assert service._map_to_umls_vocab("Unknown") == "Unknown"


class TestSecurityModule:
    """Tests for API key security."""
    
    @pytest.mark.asyncio
    async def test_missing_api_key_raises_401(self):
        """Test that missing API key raises 401."""
        from agent.security import verify_api_key
        from fastapi import HTTPException
        
        with pytest.raises(HTTPException) as exc_info:
            await verify_api_key(None)
        
        assert exc_info.value.status_code == 401
        assert "Missing API key" in str(exc_info.value.detail)
    
    @pytest.mark.asyncio
    async def test_invalid_api_key_raises_401(self):
        """Test that invalid API key raises 401."""
        from agent.security import verify_api_key
        from fastapi import HTTPException
        from fastapi.security import HTTPAuthorizationCredentials
        
        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials="invalid-key-xyz",
        )
        
        with pytest.raises(HTTPException) as exc_info:
            await verify_api_key(credentials)
        
        assert exc_info.value.status_code == 401
        assert "Invalid API key" in str(exc_info.value.detail)
