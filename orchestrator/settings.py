"""
Configuration settings for the FHIR Migration Orchestrator.

All configuration is loaded from environment variables with sensible defaults.
"""

from pathlib import Path
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class OrchestratorSettings(BaseSettings):
    """
    Orchestrator configuration loaded from environment variables.
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        env_prefix="ORCHESTRATOR_",
    )
    
    # MCP Server Configuration
    mcp_server_command: str = Field(
        default="python",
        description="Command to run MCP server",
    )
    
    mcp_server_script: str = Field(
        default="mcp_server.py",
        description="Path to MCP server script",
    )
    
    mcp_server_cwd: str = Field(
        default="..",
        description="Working directory for MCP server",
    )
    
    # FHIR Configuration
    fhir_version: str = Field(
        default="R4",
        description="FHIR version for validation",
    )
    
    # Output Configuration
    output_dir: str = Field(
        default="./output",
        description="Directory to store FHIR output files",
    )
    
    # Logging Configuration
    log_level: str = Field(
        default="INFO",
        description="Logging level",
    )
    
    # Human Review Configuration
    human_review_timeout_seconds: int = Field(
        default=5,
        description="Timeout for simulated human review (seconds)",
    )
    
    # Agent Service Configuration
    agent_service_url: str = Field(
        default="http://localhost:8000",
        description="URL of the Terminology Mapping Agent service",
    )
    
    agent_service_api_key: str = Field(
        default="dev-key-123",
        description="API key for the agent service",
    )
    
    agent_service_timeout: int = Field(
        default=10,
        description="Timeout for agent service calls in seconds",
    )
    
    use_agent_service: bool = Field(
        default=True,
        description="Whether to use the agent service for mapping (vs local)",
    )
    
    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        normalized = v.upper()
        if normalized not in valid_levels:
            raise ValueError(f"Invalid log level: {v}")
        return normalized
    
    def get_output_path(self) -> Path:
        """Get output directory path, creating it if needed."""
        path = Path(self.output_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path


# Global settings instance
_settings: OrchestratorSettings | None = None


def get_settings() -> OrchestratorSettings:
    """Get the orchestrator settings singleton."""
    global _settings
    if _settings is None:
        _settings = OrchestratorSettings()
    return _settings
