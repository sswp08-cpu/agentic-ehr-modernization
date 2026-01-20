"""
UMLS API client with retry logic.
"""

from typing import Optional, Dict, Any

import httpx
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from agent.settings import get_settings
from agent.logging_config import get_logger
from agent import metrics

logger = get_logger("umls_client")


class UMLSClientError(Exception):
    """Error from UMLS API."""
    pass


class UMLSClient:
    """
    Client for the UMLS REST API.
    
    Uses the NLM UMLS Terminology Services (UTS) API.
    """
    
    def __init__(self):
        self.settings = get_settings()
        self.base_url = self.settings.umls_api_base_url
        self.api_key = self.settings.umls_api_key
        self.timeout = self.settings.umls_api_timeout
    
    def _get_retry_decorator(self):
        """Get the retry decorator with current settings."""
        return retry(
            stop=stop_after_attempt(self.settings.umls_api_retries),
            wait=wait_exponential(multiplier=1, min=1, max=10),
            retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
            reraise=True,
        )
    
    async def search_concept(
        self,
        search_string: str,
        source_vocabulary: str = "HL7V2.5",
    ) -> Optional[Dict[str, Any]]:
        """
        Search for a concept in UMLS.
        
        Args:
            search_string: The term or code to search for.
            source_vocabulary: The source vocabulary (e.g., HL7V2.5).
            
        Returns:
            The first matching concept, or None if not found.
        """
        if not self.api_key:
            logger.warning("No UMLS API key configured, skipping API call")
            metrics.umls_api_calls_total.labels(status="skipped").inc()
            return None
        
        logger.info(
            "Searching UMLS",
            search_string=search_string,
            source=source_vocabulary,
        )
        
        try:
            result = await self._search_with_retry(search_string, source_vocabulary)
            metrics.umls_api_calls_total.labels(status="success").inc()
            return result
        except Exception as e:
            logger.error("UMLS API call failed", error=str(e))
            metrics.umls_api_calls_total.labels(status="error").inc()
            return None
    
    async def _search_with_retry(
        self,
        search_string: str,
        source_vocabulary: str,
    ) -> Optional[Dict[str, Any]]:
        """Execute search with retry logic."""
        
        @self._get_retry_decorator()
        async def _do_search():
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Search endpoint
                url = f"{self.base_url}/search/current"
                params = {
                    "apiKey": self.api_key,
                    "string": search_string,
                    "sabs": source_vocabulary,
                    "returnIdType": "code",
                }
                
                response = await client.get(url, params=params)
                response.raise_for_status()
                
                data = response.json()
                results = data.get("result", {}).get("results", [])
                
                if results:
                    return results[0]
                return None
        
        return await _do_search()
    
    async def get_crosswalk(
        self,
        source_code: str,
        source_vocabulary: str,
        target_vocabulary: str,
    ) -> Optional[Dict[str, Any]]:
        """
        Get a crosswalk mapping between vocabularies.
        
        Args:
            source_code: The code in the source vocabulary.
            source_vocabulary: Source vocabulary (e.g., HL7V2.5).
            target_vocabulary: Target vocabulary (e.g., SNOMEDCT_US).
            
        Returns:
            The mapping result, or None if not found.
        """
        if not self.api_key:
            logger.warning("No UMLS API key configured, skipping crosswalk")
            metrics.umls_api_calls_total.labels(status="skipped").inc()
            return None
        
        logger.info(
            "Getting UMLS crosswalk",
            source_code=source_code,
            source=source_vocabulary,
            target=target_vocabulary,
        )
        
        try:
            result = await self._crosswalk_with_retry(
                source_code, source_vocabulary, target_vocabulary
            )
            metrics.umls_api_calls_total.labels(status="success").inc()
            return result
        except Exception as e:
            logger.error("UMLS crosswalk failed", error=str(e))
            metrics.umls_api_calls_total.labels(status="error").inc()
            return None
    
    async def _crosswalk_with_retry(
        self,
        source_code: str,
        source_vocabulary: str,
        target_vocabulary: str,
    ) -> Optional[Dict[str, Any]]:
        """Execute crosswalk with retry logic."""
        
        @self._get_retry_decorator()
        async def _do_crosswalk():
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Crosswalk endpoint
                url = f"{self.base_url}/crosswalk/current/source/{source_vocabulary}/{source_code}"
                params = {
                    "apiKey": self.api_key,
                    "targetSource": target_vocabulary,
                }
                
                response = await client.get(url, params=params)
                response.raise_for_status()
                
                data = response.json()
                results = data.get("result", [])
                
                if results:
                    return results[0]
                return None
        
        return await _do_crosswalk()


# Global client instance
_client: Optional[UMLSClient] = None


def get_umls_client() -> UMLSClient:
    """Get the UMLS client singleton."""
    global _client
    if _client is None:
        _client = UMLSClient()
    return _client
