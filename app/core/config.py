from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://mised:mised@postgres:5432/mised"
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    dataset_path: str = "/dataset/mised"


@lru_cache
def get_settings() -> Settings:
    return Settings()
