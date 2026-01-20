"""
Core mapping service with caching and fallback logic.
"""

from typing import Optional, Tuple
from cachetools import TTLCache

from agent.settings import get_settings
from agent.logging_config import get_logger
from agent.umls_client import get_umls_client
from agent.database import get_database
from agent.models import MapRequest, MapResponse
from agent import metrics

logger = get_logger("mapping_service")


class MappingService:
    """
    Service for mapping terminology codes.
    
    Uses a three-tier strategy:
    1. Check in-memory cache
    2. Call UMLS API
    3. Fall back to local SQLite database
    """
    
    def __init__(self):
        self.settings = get_settings()
        self._cache: TTLCache = TTLCache(
            maxsize=self.settings.cache_max_size,
            ttl=self.settings.cache_ttl_seconds,
        )
    
    def _get_cache_key(self, request: MapRequest) -> str:
        """Generate a cache key from the request."""
        return f"{request.concept}:{request.source_system}:{request.source_code}:{request.target_system}"
    
    def get_cache_size(self) -> int:
        """Get the current cache size."""
        return len(self._cache)
    
    async def map_code(self, request: MapRequest) -> MapResponse:
        """
        Map a code from source system to target system.
        
        Args:
            request: The mapping request.
            
        Returns:
            The mapping response.
        """
        cache_key = self._get_cache_key(request)
        
        logger.info(
            "Processing mapping request",
            concept=request.concept,
            source_system=request.source_system,
            source_code=request.source_code,
            target_system=request.target_system,
        )
        
        # Step 1: Check cache
        cached_result = self._check_cache(cache_key)
        if cached_result:
            metrics.cache_hits_total.inc()
            logger.info("Cache hit", cache_key=cache_key)
            return MapResponse(
                success=True,
                target_code=cached_result[0],
                target_display=cached_result[1],
                source="cache",
                cached=True,
            )
        
        metrics.cache_misses_total.inc()
        
        # Step 2: Try UMLS API
        umls_result = await self._try_umls(request)
        if umls_result:
            self._add_to_cache(cache_key, umls_result)
            return MapResponse(
                success=True,
                target_code=umls_result[0],
                target_display=umls_result[1],
                source="umls",
                cached=False,
            )
        
        # Step 3: Fall back to local database
        local_result = await self._try_local_db(request)
        if local_result:
            self._add_to_cache(cache_key, local_result)
            return MapResponse(
                success=True,
                target_code=local_result[0],
                target_display=local_result[1],
                source="local",
                cached=False,
            )
        
        # No mapping found
        logger.warning(
            "No mapping found",
            concept=request.concept,
            source_code=request.source_code,
        )
        
        return MapResponse(
            success=False,
            target_code=None,
            target_display=None,
            source="none",
            cached=False,
        )
    
    def _check_cache(self, cache_key: str) -> Optional[Tuple[str, str]]:
        """Check if the mapping is in cache."""
        return self._cache.get(cache_key)
    
    def _add_to_cache(self, cache_key: str, result: Tuple[str, str]) -> None:
        """Add a mapping result to cache."""
        self._cache[cache_key] = result
        metrics.cache_size.set(len(self._cache))
    
    async def _try_umls(self, request: MapRequest) -> Optional[Tuple[str, str]]:
        """
        Try to get mapping from UMLS API.
        
        Returns:
            Tuple of (target_code, target_display) or None.
        """
        try:
            client = get_umls_client()
            
            # Map source system to UMLS vocabulary
            umls_source = self._map_to_umls_vocab(request.source_system)
            
            # Search for the concept
            result = await client.search_concept(
                search_string=request.source_code,
                source_vocabulary=umls_source,
            )
            
            if result:
                logger.info("UMLS mapping found", result=result)
                # Extract relevant fields
                code = result.get("ui", result.get("code", request.source_code))
                display = result.get("name", request.source_display)
                return (code, display)
            
            return None
            
        except Exception as e:
            logger.warning("UMLS lookup failed", error=str(e))
            return None
    
    async def _try_local_db(self, request: MapRequest) -> Optional[Tuple[str, str]]:
        """
        Try to get mapping from local SQLite database.
        
        Returns:
            Tuple of (target_code, target_display) or None.
        """
        try:
            db = await get_database()
            
            result = await db.get_mapping(
                concept=request.concept,
                source_system=request.source_system,
                source_code=request.source_code,
                target_system=request.target_system,
            )
            
            if result:
                logger.info("Local mapping found", result=result)
                return (result["target_code"], result["target_display"])
            
            return None
            
        except Exception as e:
            logger.warning("Local DB lookup failed", error=str(e))
            return None
    
    def _map_to_umls_vocab(self, source_system: str) -> str:
        """Map source system name to UMLS vocabulary identifier."""
        vocab_map = {
            "HL7v2": "HL7V2.5",
            "HL7v3": "HL7V3.0",
            "CDA": "HL7V3.0",
            "SNOMED": "SNOMEDCT_US",
            "ICD10": "ICD10CM",
            "LOINC": "LNC",
        }
        return vocab_map.get(source_system, source_system)


# Global service instance
_service: Optional[MappingService] = None


def get_mapping_service() -> MappingService:
    """Get the mapping service singleton."""
    global _service
    if _service is None:
        _service = MappingService()
    return _service
