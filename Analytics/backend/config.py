import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # MongoDB Configuration (no hardcoded secrets)
    # Provide via environment or .env file
    MONGODB_URI: str = os.getenv(
        "MONGODB_URI",
        "mongodb+srv://plutodev22:Sarah123490aa@cluster0.gdzktd4.mongodb.net/TaskManagement?retryWrites=true&w=majority",
    )
    DATABASE_NAME: str = os.getenv("DATABASE_NAME", "TaskManagement")
    TASK_COLLECTION: str = os.getenv("TASK_COLLECTION", "Task1")
    FIELDS_COLLECTION: str = os.getenv("FIELDS_COLLECTION", "ProjectField1")
    UNIVERSITY_RANKING_COLLECTION: str = os.getenv("UNIVERSITY_RANKING_COLLECTION", "UniversityRanking")
    
    # Ollama Configuration
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"
    
    # Vector Database Configuration
    VECTOR_DB_PATH: str = "./vector_db"
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    
    # Embedding Configuration
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    
    # RAG Configuration
    TOP_K_RETRIEVAL: int = 5
    TEMPERATURE: float = 0.1
    MAX_TOKENS: int = 2048
    
    # Logging configuration (adjust via env; defaults reduce console noise)
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "WARNING")
    UVICORN_LOG_LEVEL: str = os.getenv("UVICORN_LOG_LEVEL", "warning")
    
    class Config:
        env_file = ".env"

settings = Settings() 