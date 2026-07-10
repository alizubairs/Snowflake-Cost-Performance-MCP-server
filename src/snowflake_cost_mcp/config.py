"""Environment-driven configuration for the Snowflake Cost MCP server."""
from __future__ import annotations

import os
from dataclasses import dataclass


class ConfigError(RuntimeError):
    """Raised when required configuration is missing or inconsistent."""


@dataclass(frozen=True)
class SnowflakeAuthConfig:
    account: str
    user: str
    role: str | None
    warehouse: str | None
    database: str | None
    # Key-pair auth (recommended)
    private_key_path: str | None
    private_key_passphrase: str | None
    # Password auth (fallback, dev-only)
    password: str | None

    @property
    def uses_key_pair(self) -> bool:
        return bool(self.private_key_path)


@dataclass(frozen=True)
class ServerConfig:
    auth: SnowflakeAuthConfig
    lookback_days_default: int
    max_rows_default: int
    allow_arbitrary_readonly_queries: bool


def _getenv_bool(name: str, default: bool) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


def load_config() -> ServerConfig:
    """Load configuration from environment variables.

    Required: SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER, and either
    SNOWFLAKE_PRIVATE_KEY_PATH (recommended) or SNOWFLAKE_PASSWORD.
    See .env.example for the full list of supported variables.
    """
    account = os.getenv("SNOWFLAKE_ACCOUNT")
    user = os.getenv("SNOWFLAKE_USER")
    private_key_path = os.getenv("SNOWFLAKE_PRIVATE_KEY_PATH")
    password = os.getenv("SNOWFLAKE_PASSWORD")

    if not account or not user:
        raise ConfigError(
            "SNOWFLAKE_ACCOUNT and SNOWFLAKE_USER must be set. See .env.example."
        )
    if not private_key_path and not password:
        raise ConfigError(
            "Set either SNOWFLAKE_PRIVATE_KEY_PATH (recommended) or SNOWFLAKE_PASSWORD."
        )

    auth = SnowflakeAuthConfig(
        account=account,
        user=user,
        role=os.getenv("SNOWFLAKE_ROLE"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database=os.getenv("SNOWFLAKE_DATABASE") or None,
        private_key_path=private_key_path,
        private_key_passphrase=os.getenv("SNOWFLAKE_PRIVATE_KEY_PASSPHRASE") or None,
        password=password,
    )

    return ServerConfig(
        auth=auth,
        lookback_days_default=int(os.getenv("SNOWFLAKE_MCP_LOOKBACK_DAYS", "7")),
        max_rows_default=int(os.getenv("SNOWFLAKE_MCP_MAX_ROWS", "50")),
        allow_arbitrary_readonly_queries=_getenv_bool(
            "SNOWFLAKE_MCP_ALLOW_ARBITRARY_QUERIES", False
        ),
    )
