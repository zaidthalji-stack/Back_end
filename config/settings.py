"""
Configuration settings for XPLORA Search Engine
Loads from .env file using pydantic-settings
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables
    """
    
    # ═══════════════════════════════════════════════════════════
    # AI APIs
    # ═══════════════════════════════════════════════════════════
    openai_api_key: str
    anthropic_api_key: str
    
    # ═══════════════════════════════════════════════════════════
    # Vector Database
    # ═══════════════════════════════════════════════════════════
    qdrant_url: str
    qdrant_api_key: str
    
    # ═══════════════════════════════════════════════════════════
    # PostgreSQL Database
    # ═══════════════════════════════════════════════════════════
    postgres_host: str
    postgres_port: int = 6543
    postgres_db: str = "postgres"
    postgres_user: str
    postgres_password: str
    
    # ═══════════════════════════════════════════════════════════
    # Location Services
    # ═══════════════════════════════════════════════════════════
    mapbox_token: str
    
    # ═══════════════════════════════════════════════════════════
    # Server Configuration
    # ═══════════════════════════════════════════════════════════
    host: str = "0.0.0.0"
    port: int = 8000
    
    # ═══════════════════════════════════════════════════════════
    # Redis (Optional)
    # ═══════════════════════════════════════════════════════════
    redis_url: Optional[str] = "redis://localhost:6379"
    
    # ═══════════════════════════════════════════════════════════
    # MONITORING (NEW)
    # ═══════════════════════════════════════════════════════════
    sentry_enabled: bool = False
    sentry_dsn: Optional[str] = None
    prometheus_enabled: bool = False
    environment: str = "production"
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        # Allow extra fields for backwards compatibility
        extra = "ignore"


# Create global settings instance
settings = Settings()