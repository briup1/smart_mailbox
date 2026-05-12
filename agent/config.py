"""配置管理模块。

使用 pydantic-settings 从环境变量和 .env 文件读取配置。
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用配置。

    从 .env 文件和环境变量读取，环境变量优先。
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # LLM API Base URL（必填）
    base_url: str

    # LLM API Key（必填）
    api_key: str

    # Agent 服务端口
    port: int = 8900

    # API 超时时间（秒）
    timeout: int = 10

    # LLM 模型名称
    model_name: str = "deepseek-chat"

    # LLM 温度参数
    llm_temperature: float = 0.3

    # 置信度阈值（低于此值不执行移动，仅打标签）
    confidence_threshold: float = 0.7

    # Skills 目录路径（相对于项目根目录）
    skills_dir: str = str(
        Path(__file__).resolve().parent.parent / "skills"
    )

    @property
    def project_root(self) -> Path:
        """项目根目录。"""
        return Path(__file__).resolve().parent.parent


settings = Settings()
