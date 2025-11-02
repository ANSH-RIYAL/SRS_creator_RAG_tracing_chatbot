"""Configuration management for the backend application."""
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # GCP Configuration (Dev default: srs-creator, Prod: srs-creator-app)
    PROJECT_ID: str = Field(default="srs-creator", alias="PROJECT_ID")
    VERTEX_LOCATION: str = Field(default="us-central1", alias="VERTEX_LOCATION")
    VERTEX_INDEX_ID: str = Field(default="srs-kb-index", alias="VERTEX_INDEX_ID")
    VERTEX_EMBED_MODEL: str = Field(
        default="text-embedding-004",  # Updated model name
        alias="VERTEX_EMBED_MODEL"
    )
    # Optional: explicit resource names (if known)
    VERTEX_INDEX_RESOURCE_NAME: Optional[str] = Field(default=None, alias="VERTEX_INDEX_RESOURCE_NAME")
    VERTEX_INDEX_ENDPOINT_RESOURCE_NAME: Optional[str] = Field(default=None, alias="VERTEX_INDEX_ENDPOINT_RESOURCE_NAME")
    
    # Firebase Configuration (Dev default)
    FIREBASE_PROJECT_ID: str = Field(default="srs-creator", alias="FIREBASE_PROJECT_ID")
    FIREBASE_CREDENTIALS_PATH: str = Field(
        default="../firebase-credentials_dev.json",  # Dev credentials by default
        alias="FIREBASE_CREDENTIALS_PATH"
    )
    FIREBASE_STORAGE_BUCKET: str = Field(
        default="srs-creator.appspot.com",
        alias="FIREBASE_STORAGE_BUCKET"
    )
    FIRESTORE_DB_URL: str = Field(
        default="https://srs-creator.firebaseio.com",
        alias="FIRESTORE_DB_URL"
    )
    
    # LLM API Keys
    DEEPSEEK_API_KEY: Optional[str] = Field(default=None, alias="DEEPSEEK_API_KEY")
    DEEPSEEK_API_BASE: str = Field(default="https://api.deepseek.com", alias="DEEPSEEK_API_BASE")
    GEMINI_API_KEY: Optional[str] = Field(default=None, alias="GEMINI_API_KEY")
    OPENAI_API_KEY: Optional[str] = Field(default=None, alias="OPENAI_API_KEY")
    
    # Pinecone Vector Store Configuration
    PINECONE_API_KEY: Optional[str] = Field(default=None, alias="PINECONE_API_KEY")
    PINECONE_ENVIRONMENT: str = Field(default="us-east-1", alias="PINECONE_ENVIRONMENT")
    PINECONE_INDEX_NAME: str = Field(default="srs-kb-index", alias="PINECONE_INDEX_NAME")
    
    # Embedding Configuration
    EMBEDDING_DIMENSION: int = Field(default=768, alias="EMBEDDING_DIMENSION")
    CHUNK_SIZE: int = Field(default=512, alias="CHUNK_SIZE")
    CHUNK_OVERLAP: int = Field(default=100, alias="CHUNK_OVERLAP")
    TOPK_RETRIEVAL: int = Field(default=5, alias="TOPK_RETRIEVAL")
    
    # Server Configuration
    PORT: int = Field(default=8000, alias="PORT")
    ENVIRONMENT: str = Field(default="development", alias="ENVIRONMENT")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        # Allow loading from parent directory
        extra = "allow"
        
        @classmethod
        def customise_sources(cls, init_settings, env_settings, file_secret_settings):
            # Try to load from parent configs directory first
            parent_env = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "configs", "secrets.env")
            return (
                init_settings,
                file_secret_settings(parent_env) if os.path.exists(parent_env) else env_settings,
                env_settings,
            )


# Global settings instance
settings = Settings()
