import secrets
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "SkinFit AI"
    VERSION: str = "2.0.0"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = False

    # Security
    JWT_SECRET_KEY: str = secrets.token_urlsafe(48)
    ENVIRONMENT: str = "development"
    LLM_MODEL: str = ""
    EMBEDDING_MODEL: str = ""
    MODEL_DIR: str = "../models"
    R2_ENDPOINT: str = ""
    R2_BUCKET: str = ""
    R2_ACCESS_KEY_ID: str = ""
    R2_SECRET_ACCESS_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./skinfit.db"

    # AI / LLM / RAG Providers
    LLM_PROVIDER: str = "local"  # "local", "gemini", "openai"
    EMBEDDING_PROVIDER: str = (
        "local"  # "local", "gemini", "openai", "sentence_transformers"
    )
    OPENAI_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None

    # Vector Database
    VECTOR_STORE: str = "lexical"  # "chroma", "faiss", "memory"
    CHROMA_HOST: Optional[str] = None
    CHROMA_PORT: Optional[int] = 8000
    CHROMA_PERSIST_DIRECTORY: str = "./chroma_data"

    # Redis
    REDIS_URL: Optional[str] = None

    # Storage
    IMAGE_STORAGE_PATH: str = "./storage"
    MAX_UPLOAD_SIZE_MB: int = 15
    ALLOWED_IMAGE_EXTENSIONS: List[str] = [".jpg", ".jpeg", ".png", ".webp"]

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"), env_file_encoding="utf-8", extra="ignore"
    )

    @property
    def sync_database_url(self) -> str:
        url = self.DATABASE_URL
        if url.startswith("sqlite+aiosqlite:///"):
            return url.replace("sqlite+aiosqlite:///", "sqlite:///")
        if url.startswith("postgresql+psycopg://"):
            return url.replace("postgresql+psycopg://", "postgresql://")
        return url


settings = Settings()

if settings.ENVIRONMENT == "production":
    if (
        "JWT_SECRET_KEY" not in settings.model_fields_set
        or len(settings.JWT_SECRET_KEY) < 32
        or settings.JWT_SECRET_KEY.startswith("skinfit_")
    ):
        raise RuntimeError("Set a unique production JWT secret")
    if (
        not settings.DATABASE_URL.startswith("postgresql+psycopg://")
        or not settings.CORS_ORIGINS
        or any(not x.startswith("https://") for x in settings.CORS_ORIGINS)
    ):
        raise RuntimeError("Production requires PostgreSQL and explicit HTTPS origins")
