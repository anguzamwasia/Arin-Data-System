"""App configuration using pydantic-settings."""
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://postgres:Cynthia@localhost:5432/arin_dss"
    openai_api_key: str = ""
    kobo_api_token: str = ""
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "gemma:2b"
    upload_dir: str = "./uploads"
    log_level: str = "INFO"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
