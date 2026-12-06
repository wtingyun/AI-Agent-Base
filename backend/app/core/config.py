from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_env: str = "dev"
    database_url: str = "DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/agentdb"
    openai_api_key: str = ""
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

settings = Settings()

# 在其他 Python 文件中，只需 from 这个文件 import settings，就可以直接通过 settings.openai_api_key 等方式获取配置，而不需要每次都手动调用 os.getenv()。