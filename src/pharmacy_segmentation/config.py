from functools import lru_cache
from pathlib import Path

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]

ENV_FILE = PROJECT_ROOT / ".env"


@lru_cache
def get_config() -> dict:
    config_path = PROJECT_ROOT / "config" / "config.yml"

    with open(config_path, encoding="utf-8") as file:
        return yaml.safe_load(file)


class SQLSettings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_prefix="SQL_",
        extra="ignore",
    )

    server: str
    db: str
    username: str
    password: str

    driver: str = "ODBC Driver 18 for SQL Server"
    trust_server_certificate: bool = True


class CHSettings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_prefix="CLICKHOUSE_",
        extra="ignore",
    )

    server: str
    db: str
    username: str
    password: str
    port: int


@lru_cache
def get_sql_settings() -> SQLSettings:
    return SQLSettings()


@lru_cache
def get_ch_settings() -> CHSettings:
    return CHSettings()