"""Guardrails for the one tool that accepts free-form SQL.

This is defense-in-depth, not the primary security boundary. The primary
boundary should always be a Snowflake role with read-only / IMPORTED
PRIVILEGES-only grants (see README). This module exists so a misbehaving
or compromised client can't turn the optional raw-query tool into a write
path even if the connected role is over-privileged.
"""
from __future__ import annotations

import re

_FORBIDDEN_KEYWORDS = re.compile(
    r"\b("
    r"INSERT|UPDATE|DELETE|MERGE|CREATE|ALTER|DROP|TRUNCATE|GRANT|REVOKE|"
    r"COPY|PUT|GET|CALL|EXECUTE|USE|SET|UNSET|BEGIN|COMMIT|ROLLBACK"
    r")\b",
    re.IGNORECASE,
)

_ALLOWED_START = re.compile(r"^\s*(WITH|SELECT)\b", re.IGNORECASE)


class UnsafeQueryError(ValueError):
    """Raised when a query fails the read-only safety check."""


def assert_readonly_select(sql: str) -> None:
    """Raise UnsafeQueryError unless `sql` looks like a single, plain
    read-only SELECT (optionally preceded by a WITH clause)."""
    stripped = sql.strip().rstrip(";")

    if ";" in stripped:
        raise UnsafeQueryError("Multiple statements are not allowed.")

    if not _ALLOWED_START.match(stripped):
        raise UnsafeQueryError("Only SELECT / WITH ... SELECT statements are allowed.")

    if _FORBIDDEN_KEYWORDS.search(stripped):
        raise UnsafeQueryError("Query contains a disallowed keyword for this tool.")
