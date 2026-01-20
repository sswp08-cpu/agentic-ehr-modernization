"""
Configuration management using Pydantic BaseSettings.

Loads configuration from environment variables with validation.
All secrets are managed via environment variables - never hardcoded.
"""

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    Security: All sensitive values (database credentials) must be provided
    via environment variables. The .env file is used for local development only.
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
    
    # Database Configuration
    database_url: str = Field(
        ...,
        description="PostgreSQL connection URL",
        examples=["postgresql://user:password@localhost:5432/dbname"],
    )
    
    database_pool_min_size: int = Field(
        default=5,
        ge=1,
        le=50,
        description="Minimum number of connections in the pool",
    )
    
    database_pool_max_size: int = Field(
        default=20,
        ge=1,
        le=100,
        description="Maximum number of connections in the pool",
    )
    
    database_command_timeout: float = Field(
        default=30.0,
        ge=1.0,
        le=300.0,
        description="Database command timeout in seconds",
    )
    
    # Logging Configuration
    log_level: str = Field(
        default="INFO",
        description="Logging level",
    )
    
    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate and normalize log level."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        normalized = v.upper()
        if normalized not in valid_levels:
            raise ValueError(f"Invalid log level: {v}. Must be one of {valid_levels}")
        return normalized
    
    @field_validator("database_pool_max_size")
    @classmethod
    def validate_pool_sizes(cls, v: int, info) -> int:
        """Ensure max pool size is >= min pool size."""
        min_size = info.data.get("database_pool_min_size", 5)
        if v < min_size:
            raise ValueError(
                f"database_pool_max_size ({v}) must be >= database_pool_min_size ({min_size})"
            )
        return v


# Global settings instance - loaded once at startup
_settings: Settings | None = None


def get_settings() -> Settings:
    """
    Get the application settings singleton.
    
    Returns:
        Settings: The application settings instance.
        
    Raises:
        ValidationError: If required environment variables are missing or invalid.
    """
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
