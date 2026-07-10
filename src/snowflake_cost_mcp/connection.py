"""Snowflake connection management.

Supports key-pair authentication (recommended, headless-friendly) and
username/password (fallback for local/dev use). Connections are opened
per tool-call and closed immediately after -- this is a low-throughput,
read-only analytics server, not a connection-pooled application backend,
so the simpler lifecycle is the right tradeoff.
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

import snowflake.connector
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import serialization

from .config import SnowflakeAuthConfig


def _load_private_key(path: str, passphrase: str | None) -> bytes:
    with open(path, "rb") as f:
        pem_data = f.read()

    key = serialization.load_pem_private_key(
        pem_data,
        password=passphrase.encode() if passphrase else None,
        backend=default_backend(),
    )
    return key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )


def _connect_kwargs(auth: SnowflakeAuthConfig) -> dict:
    kwargs: dict = {
        "account": auth.account,
        "user": auth.user,
    }
    if auth.role:
        kwargs["role"] = auth.role
    if auth.warehouse:
        kwargs["warehouse"] = auth.warehouse
    if auth.database:
        kwargs["database"] = auth.database

    if auth.uses_key_pair:
        kwargs["private_key"] = _load_private_key(
            auth.private_key_path, auth.private_key_passphrase
        )
    else:
        kwargs["password"] = auth.password

    return kwargs


@contextmanager
def get_connection(
    auth: SnowflakeAuthConfig,
) -> Iterator["snowflake.connector.SnowflakeConnection"]:
    """Open a Snowflake connection for the duration of a single tool call."""
    conn = snowflake.connector.connect(**_connect_kwargs(auth))
    try:
        yield conn
    finally:
        conn.close()


def fetch_all_as_dicts(conn, sql: str, params: tuple = ()) -> list[dict]:
    """Execute a query and return rows as a list of plain dicts."""
    cur = conn.cursor()
    try:
        cur.execute(sql, params)
        columns = [col[0] for col in cur.description]
        return [dict(zip(columns, row)) for row in cur.fetchall()]
    finally:
        cur.close()
