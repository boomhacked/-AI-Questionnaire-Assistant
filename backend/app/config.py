from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # API settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    
    # Ollama settings
    OLLAMA_HOST: str = "http://ollama:11434"
    OLLAMA_MODEL: str = "llama3.1:8b-instruct-fp16"
    
    # Storage paths
    UPLOAD_DIR: str = "/app/data/uploads"
    OUTPUT_DIR: str = "/app/data/outputs"
    CHROMA_DIR: str = "/app/data/chroma"
    
    # Embedding model
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    
    # Chunking settings
    CHUNK_SIZE: int = 768
    CHUNK_OVERLAP: int = 75
    
    # RAG settings
    TOP_K_RESULTS: int = 5
    
    # LLM settings
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = 1024
    
    # Security settings
    ALLOWED_ORIGINS: str = "*"  # Override with specific origins in production
    TRUSTED_HOSTS: str = ""  # Comma-separated list of trusted hosts
    ENABLE_DOCS: bool = True  # Set to False in production
    MAX_UPLOAD_SIZE: int = 50 * 1024 * 1024  # 50MB
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
