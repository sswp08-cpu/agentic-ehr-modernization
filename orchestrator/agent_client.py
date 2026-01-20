"""
Agent Service Client for the FHIR Migration Orchestrator.

Calls the Phase 3 Terminology Mapping Agent via HTTP.
"""

from typing import Optional, Dict, Any
import httpx

from orchestrator.settings import get_settings
from orchestrator.logging_config import get_logger

logger = get_logger("agent_client")


class AgentClientError(Exception):
    """Error from Agent Service."""
    pass


class AgentClient:
    """
    HTTP client for the Terminology Mapping Agent service.
    """
    
    def __init__(self):
        self.settings = get_settings()
        self.base_url = self.settings.agent_service_url
        self.api_key = self.settings.agent_service_api_key
        self.timeout = self.settings.agent_service_timeout
    
    async def map_code(
        self,
        concept: str,
        source_system: str,
        source_code: str,
        target_system: str,
        source_display: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Map a code using the agent service.
        
        Args:
            concept: Type of concept (e.g., 'gender')
            source_system: Source coding system
            source_code: Code in source system
            target_system: Target coding system URI
            source_display: Optional display text
            
        Returns:
            Mapping result with target_code and target_display.
            
        Raises:
            AgentClientError: If the call fails.
        """
        if not self.base_url:
            logger.warning("Agent service URL not configured, using fallback")
            return await self._local_fallback(concept, source_code)
        
        logger.info(
            "Calling agent service",
            concept=concept,
            source_system=source_system,
            source_code=source_code,
        )
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/map",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "concept": concept,
                        "source_system": source_system,
                        "source_code": source_code,
                        "source_display": source_display,
                        "target_system": target_system,
                    },
                )
                
                if response.status_code == 401:
                    raise AgentClientError("Agent service authentication failed")
                
                response.raise_for_status()
                data = response.json()
                
                if data.get("success"):
                    logger.info(
                        "Agent mapping successful",
                        target_code=data.get("target_code"),
                        source=data.get("source"),
                    )
                    return data
                else:
                    logger.warning("Agent service returned no mapping")
                    return data
                    
        except httpx.TimeoutException:
            logger.error("Agent service timeout")
            raise AgentClientError("Agent service timeout")
        except httpx.HTTPStatusError as e:
            logger.error("Agent service HTTP error", status=e.response.status_code)
            raise AgentClientError(f"Agent service error: {e.response.status_code}")
        except Exception as e:
            logger.error("Agent service call failed", error=str(e))
            raise AgentClientError(f"Agent service call failed: {str(e)}")
    
    async def _local_fallback(self, concept: str, source_code: str) -> Dict[str, Any]:
        """
        Local fallback when agent service is not available.
        
        Uses simple hardcoded mappings for gender.
        """
        logger.info("Using local fallback mapping")
        
        if concept == "gender":
            gender_map = {
                "M": ("male", "Male"),
                "F": ("female", "Female"),
                "O": ("other", "Other"),
                "U": ("unknown", "Unknown"),
            }
            if source_code.upper() in gender_map:
                code, display = gender_map[source_code.upper()]
                return {
                    "success": True,
                    "target_code": code,
                    "target_display": display,
                    "source": "fallback",
                    "cached": False,
                }
        
        return {
            "success": False,
            "target_code": None,
            "target_display": None,
            "source": "fallback",
            "cached": False,
        }


# Global client instance
_client: Optional[AgentClient] = None


def get_agent_client() -> AgentClient:
    """Get the agent client singleton."""
    global _client
    if _client is None:
        _client = AgentClient()
    return _client


async def map_gender(source_code: str, source_display: Optional[str] = None) -> Dict[str, Any]:
    """
    Convenience function to map gender codes.
    
    Args:
        source_code: HL7v2 gender code (M, F, O, U)
        source_display: Optional display text
        
    Returns:
        Mapping result.
    """
    client = get_agent_client()
    return await client.map_code(
        concept="gender",
        source_system="HL7v2",
        source_code=source_code,
        target_system="http://hl7.org/fhir/administrative-gender",
        source_display=source_display,
    )
