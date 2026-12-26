import sys
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def _get_env_file() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / ".env"
    return Path(".env")


class Config(BaseSettings):
    AGENT_NAME: str = "agent"
    SERVER_HOST: str = "None"
    SERVER_PORT: int = 8888
    ROOM: str = "default"
    TELEMETRY_INTERVAL: int = 1
    SCREEN_INTERVAL: int = 10
    RECONNECT_DELAY: float = 3.0
    VERSION: str = "0.0.0"

    model_config = SettingsConfigDict(
        env_file=_get_env_file(), env_file_encoding="utf-8", extra="ignore"
    )


config = Config()
