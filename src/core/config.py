"""
Configuration management for the AI Presentation Generator.
"""
import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application
    app_name: str = Field(default="AI Presentation Generator", env="APP_NAME")
    app_version: str = Field(default="1.0.0", env="APP_VERSION")
    debug: bool = Field(default=False, env="DEBUG")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    # API Configuration
    api_host: str = Field(default="0.0.0.0", env="API_HOST")
    api_port: int = Field(default=8000, env="API_PORT")
    api_prefix: str = Field(default="/api/v1", env="API_PREFIX")
    
    # Database
    database_url: str = Field(default="sqlite:///./presentations.db", env="DATABASE_URL")
    vector_db_path: str = Field(default="./data/vector_db", env="VECTOR_DB_PATH")
    
    # AI Model Configuration
    openai_api_key: Optional[str] = Field(default=None, env="OPENAI_API_KEY")
    anthropic_api_key: Optional[str] = Field(default=None, env="ANTHROPIC_API_KEY")
    google_api_key: Optional[str] = Field(default=None, env="GOOGLE_API_KEY")
    
    default_llm_provider: str = Field(default="openai", env="DEFAULT_LLM_PROVIDER")
    default_model: str = Field(default="gpt-4-turbo-preview", env="DEFAULT_MODEL")
    embedding_model: str = Field(default="text-embedding-ada-002", env="EMBEDDING_MODEL")
    max_tokens: int = Field(default=4000, env="MAX_TOKENS")
    temperature: float = Field(default=0.7, env="TEMPERATURE")
    
    # Performance Settings
    enable_caching: bool = Field(default=True, env="ENABLE_CACHING")
    cache_ttl: int = Field(default=3600, env="CACHE_TTL")
    max_concurrent_requests: int = Field(default=10, env="MAX_CONCURRENT_REQUESTS")
    stream_chunk_size: int = Field(default=1024, env="STREAM_CHUNK_SIZE")
    
    # Security
    secret_key: str = Field(default="your-secret-key-change-in-production", env="SECRET_KEY")
    access_token_expire_minutes: int = Field(default=30, env="ACCESS_TOKEN_EXPIRE_MINUTES")
    
    # Presentation Settings
    max_slides: int = Field(default=50, env="MAX_SLIDES")
    default_slide_count: int = Field(default=10, env="DEFAULT_SLIDE_COUNT")
    supported_formats: str = Field(default="pptx,pdf,html", env="SUPPORTED_FORMATS")

    # Evaluation Settings
    enable_metrics: bool = Field(default=True, env="ENABLE_METRICS")
    rouge_types: str = Field(default="rouge1,rouge2,rougeL", env="ROUGE_TYPES")
    bleu_max_order: int = Field(default=4, env="BLEU_MAX_ORDER")

    @property
    def supported_formats_list(self) -> List[str]:
        """Get supported formats as a list."""
        return [fmt.strip() for fmt in self.supported_formats.split(",")]

    @property
    def rouge_types_list(self) -> List[str]:
        """Get ROUGE types as a list."""
        return [rouge_type.strip() for rouge_type in self.rouge_types.split(",")]
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()


def get_llm_config(provider: Optional[str] = None) -> dict:
    """Get LLM configuration for the specified provider."""
    provider = provider or settings.default_llm_provider
    
    config = {
        "temperature": settings.temperature,
        "max_tokens": settings.max_tokens,
    }
    
    if provider == "openai":
        config.update({
            "api_key": settings.openai_api_key,
            "model": settings.default_model,
        })
    elif provider == "anthropic":
        config.update({
            "api_key": settings.anthropic_api_key,
            "model": "claude-3-sonnet-20240229",
        })
    elif provider == "google":
        config.update({
            "api_key": settings.google_api_key,
            "model": "gemini-pro",
        })
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")
    
    return config


def validate_api_keys():
    """Validate that required API keys are present."""
    if settings.default_llm_provider == "openai" and not settings.openai_api_key:
        raise ValueError("OpenAI API key is required when using OpenAI as the default provider")
    elif settings.default_llm_provider == "anthropic" and not settings.anthropic_api_key:
        raise ValueError("Anthropic API key is required when using Anthropic as the default provider")
    elif settings.default_llm_provider == "google" and not settings.google_api_key:
        raise ValueError("Google API key is required when using Google as the default provider")
