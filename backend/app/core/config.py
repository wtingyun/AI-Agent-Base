from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]  # 项目根目录


class Settings(BaseSettings):
    app_env: str = "dev"
    database_url: str = "DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/agentdb"
    openai_api_key: str = ""
    log_level: str = "INFO"
    upload_dir: Path = PROJECT_ROOT / "uploads"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
