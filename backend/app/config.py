"""Configuration settings for LocalMind backend."""
from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Optional, List
import os


class Settings(BaseSettings):
    """Application settings with memory-optimized defaults."""
    
    # API Settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    
    @field_validator('CORS_ORIGINS', mode='before')
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS_ORIGINS from string or list."""
        if isinstance(v, str):
            # Split by comma and strip whitespace
            return [origin.strip() for origin in v.split(',') if origin.strip()]
        elif isinstance(v, list):
            return v
        return ["http://localhost:3000", "http://127.0.0.1:3000"]  # Default fallback
    
    # Ollama Settings
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    DEFAULT_MODEL: str = "phi3:mini"
    FALLBACK_MODEL: str = "phi3:mini"
    MAX_CONTEXT_TOKENS: int = 2048  # Conservative for low RAM
    LLM_TIMEOUT: int = 30  # seconds
    
    # Embedding Settings
    EMBEDDING_MODEL: str = "BAAI/bge-small-en-v1.5"
    EMBEDDING_DIM: int = 384
    EMBEDDING_BATCH_SIZE: int = 4  # Memory-optimized
    
    # RAG Settings
    CHUNK_SIZE: int = 512  # tokens
    CHUNK_OVERLAP: int = 50
    MAX_FILE_SIZE_MB: int = 10
    CHROMA_DB_PATH: str = "data/chroma_db"
    DOCUMENTS_PATH: str = "data/documents"
    
    # Memory Optimization
    LRU_CACHE_SIZE: int = 100
    MAX_CONCURRENT_REQUESTS: int = 3
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: Optional[str] = "localmind.log"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()

# Ensure directories exist
os.makedirs(settings.CHROMA_DB_PATH, exist_ok=True)
os.makedirs(settings.DOCUMENTS_PATH, exist_ok=True)

