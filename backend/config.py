
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "KubeAI Enterprise Backend"
    APP_VERSION: str = "1.0.0"

    DATABASE_URL: str

    QDRANT_URL: str = (
        "http://qdrant.kubeai-database.svc.cluster.local:6333"
    )

    #LLM_BASE_URL: str = "http://host.docker.internal:8000/v1"
    LLM_BASE_URL: str = "http://127.0.0.1:8001/v1"
    LLM_MODEL: str = "mlx-community/Qwen2.5-3B-Instruct-4bit"
    LLM_API_KEY: str = "not-needed"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
