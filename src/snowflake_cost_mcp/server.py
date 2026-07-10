"""Snowflake Cost & Performance MCP server.

Exposes read-only tools for warehouse cost attribution, expensive-query
detection, and basic right-sizing recommendations, built on top of
Snowflake's ACCOUNT_USAGE views. Complements (rather than duplicates) the
official Snowflake-managed MCP server, which focuses on schema browsing,
Cortex Analyst/Search, and general query execution.
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from . import queries
from .config import ConfigError, ServerConfig, load_config
from .connection import fetch_all_as_dicts, get_connection
from .safety import assert_readonly_select

mcp = FastMCP("snowflake-cost-mcp")

_config: ServerConfig | None = None


def _cfg() -> ServerConfig:
    global _config
    if _config is None:
        try:
            _config = load_config()
        except ConfigError as exc:
            raise RuntimeError(str(exc)) from exc
    return _config


@mcp.tool()
def list_warehouses() -> list[dict]:
    """List all warehouses visible to the connected role, with size,
    auto-suspend, and auto-resume settings, and current running/queued
    query counts."""
    cfg = _cfg()
    with get_connection(cfg.auth) as conn:
        return fetch_all_as_dicts(conn, queries.SHOW_WAREHOUSES)


@mcp.tool()
def get_warehouse_credit_usage(lookback_days: int | None = None) -> list[dict]:
    """Total Snowflake credits consumed per warehouse over the lookback
    window, split into compute vs. cloud services credits. Use this to see
    where spend is concentrated before drilling into individual warehouses
    or queries.

    Args:
        lookback_days: How many days back to look (default from server
            config, typically 7).
    """
    cfg = _cfg()
    days = lookback_days or cfg.lookback_days_default
    with get_connection(cfg.auth) as conn:
        return fetch_all_as_dicts(conn, queries.WAREHOUSE_CREDIT_USAGE, (-abs(days),))


@mcp.tool()
def find_expensive_queries(
    lookback_days: int | None = None, limit: int | None = None
) -> list[dict]:
    """Find the slowest / most expensive successful queries in the lookback
    window, ranked by elapsed time. Each result includes a truncated query
    text preview, warehouse, user, elapsed seconds, and GB scanned.

    Args:
        lookback_days: How many days back to look (default from server config).
        limit: Max number of queries to return (default from server config,
            typically 50).
    """
    cfg = _cfg()
    days = lookback_days or cfg.lookback_days_default
    row_limit = limit or cfg.max_rows_default
    with get_connection(cfg.auth) as conn:
        return fetch_all_as_dicts(conn, queries.EXPENSIVE_QUERIES, (-abs(days), row_limit))


@mcp.tool()
def get_query_detail(query_id: str) -> dict | None:
    """Get full detail for a single query by its Snowflake QUERY_ID,
    including warehouse size, database/schema, elapsed time, bytes scanned,
    rows produced, and any error message.

    Args:
        query_id: The Snowflake QUERY_ID (as shown in QUERY_HISTORY or the
            Snowsight UI).
    """
    cfg = _cfg()
    with get_connection(cfg.auth) as conn:
        rows = fetch_all_as_dicts(conn, queries.QUERY_DETAIL, (query_id,))
        return rows[0] if rows else None


@mcp.tool()
def get_warehouse_right_sizing_recommendations(
    lookback_days: int | None = None,
) -> list[dict]:
    """Heuristic right-sizing recommendations per warehouse, combining
    credit usage with query queueing behavior:

    - HIGH credits + very low query count -> likely oversized or left
      running idle; check auto-suspend and whether it's needed at all.
    - Meaningful average queued-overload time -> likely undersized or
      under-provisioned for concurrency; consider a larger size or a
      multi-cluster warehouse.
    - Otherwise -> no strong signal either way.

    This is a heuristic starting point for investigation, not a guaranteed
    cost-saving recommendation -- always sanity-check against actual
    workload requirements before resizing a production warehouse.

    Args:
        lookback_days: How many days back to look (default from server config).
    """
    cfg = _cfg()
    days = lookback_days or cfg.lookback_days_default

    with get_connection(cfg.auth) as conn:
        credit_rows = fetch_all_as_dicts(conn, queries.WAREHOUSE_CREDIT_USAGE, (-abs(days),))
        load_rows = fetch_all_as_dicts(conn, queries.WAREHOUSE_LOAD_PROFILE, (-abs(days),))

    load_by_wh = {row["WAREHOUSE_NAME"]: row for row in load_rows}
    recommendations = []

    for credit_row in credit_rows:
        wh = credit_row["WAREHOUSE_NAME"]
        load = load_by_wh.get(wh, {})
        query_count = load.get("QUERY_COUNT", 0) or 0
        avg_overload = load.get("AVG_QUEUED_OVERLOAD_SECONDS", 0) or 0
        credits = credit_row["TOTAL_CREDITS_USED"] or 0

        if credits > 0 and query_count < 5:
            signal = "POSSIBLY_OVERSIZED_OR_IDLE"
            note = (
                f"{credits} credits used over {days}d across only {query_count} "
                "queries. Check the auto-suspend setting and whether this "
                "warehouse is being left running unnecessarily."
            )
        elif avg_overload and avg_overload > 2:
            signal = "POSSIBLY_UNDERSIZED"
            note = (
                f"Average {avg_overload:.2f}s queued-overload time per query. "
                "Consider a larger warehouse size or a multi-cluster warehouse "
                "for concurrency."
            )
        else:
            signal = "NO_STRONG_SIGNAL"
            note = "No clear oversized/undersized signal in this window."

        recommendations.append(
            {
                "warehouse_name": wh,
                "total_credits_used": credits,
                "query_count": query_count,
                "avg_queued_overload_seconds": avg_overload,
                "signal": signal,
                "note": note,
            }
        )

    return recommendations


@mcp.tool()
def run_readonly_query(sql: str) -> list[dict]:
    """Run an arbitrary read-only SELECT query against Snowflake, for cost
    or performance investigation beyond the built-in tools. Disabled by
    default -- must be explicitly enabled via
    SNOWFLAKE_MCP_ALLOW_ARBITRARY_QUERIES=true in the server environment.
    Only SELECT / WITH...SELECT statements are accepted; the connected
    Snowflake role should also be read-only as the primary security
    boundary.

    Args:
        sql: A single read-only SELECT statement.
    """
    cfg = _cfg()
    if not cfg.allow_arbitrary_readonly_queries:
        raise PermissionError(
            "Arbitrary queries are disabled. Set "
            "SNOWFLAKE_MCP_ALLOW_ARBITRARY_QUERIES=true to enable this tool."
        )
    assert_readonly_select(sql)
    with get_connection(cfg.auth) as conn:
        return fetch_all_as_dicts(conn, sql)


def main() -> None:
    """Entrypoint for the `snowflake-cost-mcp` console script (stdio transport)."""
    mcp.run()


if __name__ == "__main__":
    main()
