import sys
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def _get_env_file() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / ".env"
    return Path(".env")


class ServerEnvConfig(BaseSettings):
    ROOM: str = "default"

    model_config = SettingsConfigDict(
        env_file=_get_env_file(), env_file_encoding="utf-8", extra="ignore"
    )


env_config = ServerEnvConfig()
