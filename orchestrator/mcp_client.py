"""
MCP Client for communicating with the legacy EHR MCP server.

Uses the MCP SDK to call tools exposed by the server.
"""

import asyncio
from typing import Dict, Any, Optional
import json

from mcp import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters

from orchestrator.settings import get_settings


class MCPClientError(Exception):
    """Raised when MCP communication fails."""
    pass


class MCPClient:
    """
    Async client for communicating with the MCP server.
    
    Uses stdio transport to spawn and communicate with the MCP server process.
    """
    
    def __init__(self):
        self.settings = get_settings()
        self._session: Optional[ClientSession] = None
        self._read = None
        self._write = None
    
    def _get_server_params(self) -> StdioServerParameters:
        """Build server parameters for stdio connection."""
        return StdioServerParameters(
            command=self.settings.mcp_server_command,
            args=[self.settings.mcp_server_script],
            cwd=self.settings.mcp_server_cwd,
        )
    
    async def get_patient_by_id(self, patient_id: str) -> Dict[str, Any]:
        """
        Call the MCP server's get_patient_by_id tool.
        
        Args:
            patient_id: The patient ID to fetch.
            
        Returns:
            Patient data dictionary.
            
        Raises:
            MCPClientError: If the call fails or patient not found.
        """
        try:
            async with stdio_client(self._get_server_params()) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    
                    result = await session.call_tool(
                        "get_patient_by_id",
                        {"patient_id": patient_id}
                    )
                    
                    # Parse the response
                    if result.content and len(result.content) > 0:
                        content = result.content[0]
                        if hasattr(content, 'text'):
                            data = json.loads(content.text)
                            
                            if data.get("success") and data.get("data"):
                                return data["data"]
                            elif data.get("message"):
                                raise MCPClientError(data["message"])
                            else:
                                raise MCPClientError("No patient data returned")
                    
                    raise MCPClientError("Empty response from MCP server")
                    
        except MCPClientError:
            raise
        except Exception as e:
            raise MCPClientError(f"MCP call failed: {str(e)}") from e


# Global client instance
_client: Optional[MCPClient] = None


def get_mcp_client() -> MCPClient:
    """Get the MCP client singleton."""
    global _client
    if _client is None:
        _client = MCPClient()
    return _client


async def fetch_patient(patient_id: str) -> Dict[str, Any]:
    """
    Convenience function to fetch a patient.
    
    Args:
        patient_id: The patient ID to fetch.
        
    Returns:
        Patient data dictionary.
    """
    client = get_mcp_client()
    return await client.get_patient_by_id(patient_id)
