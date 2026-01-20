"""
Configuration settings for the Terminology Mapping Agent.
"""

from typing import List
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AgentSettings(BaseSettings):
    """Agent configuration loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
    
    # API Security
    agent_api_keys: str = Field(
        default="dev-key-123",
        description="Comma-separated list of valid API keys",
    )
    
    # UMLS API Configuration
    umls_api_key: str = Field(
        default="",
        description="UMLS API key from NLM",
    )
    
    umls_api_base_url: str = Field(
        default="https://uts-ws.nlm.nih.gov/rest",
        description="UMLS REST API base URL",
    )
    
    umls_api_timeout: int = Field(
        default=10,
        description="Timeout for UMLS API calls in seconds",
    )
    
    umls_api_retries: int = Field(
        default=3,
        description="Number of retries for UMLS API calls",
    )
    
    # Cache Configuration
    cache_ttl_seconds: int = Field(
        default=300,
        description="Cache TTL in seconds",
    )
    
    cache_max_size: int = Field(
        default=1000,
        description="Maximum cache entries",
    )
    
    # Database Configuration
    sqlite_path: str = Field(
        default="./mappings.db",
        description="Path to SQLite fallback database",
    )
    
    # Logging
    log_level: str = Field(
        default="INFO",
        description="Logging level",
    )
    
    def get_api_keys(self) -> List[str]:
        """Parse comma-separated API keys."""
        return [k.strip() for k in self.agent_api_keys.split(",") if k.strip()]
    
    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        normalized = v.upper()
        if normalized not in valid_levels:
            raise ValueError(f"Invalid log level: {v}")
        return normalized


# Global settings instance
_settings: AgentSettings | None = None


def get_settings() -> AgentSettings:
    """Get the agent settings singleton."""
    global _settings
    if _settings is None:
        _settings = AgentSettings()
    return _settings
