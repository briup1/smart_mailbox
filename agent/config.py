from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    base_url: str
    api_key: str
    port: int = 8900
    timeout: int = 10
    model_name: str = "deepseek-chat"
    llm_temperature: float = 0.3
    confidence_threshold: float = 0.7
    max_concurrent: int = 5
    skills_dir: str = str(Path(__file__).resolve().parent.parent / "skills")

    @property
    def project_root(self) -> Path:
        return Path(__file__).resolve().parent.parent


settings = Settings()
