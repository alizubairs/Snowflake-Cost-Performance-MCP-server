# Snowflake Cost & Performance MCP Server — Design Doc (v1)

## 1. Discovery

**Problem.** Snowflake spend and query performance problems are invisible until the bill arrives. Most teams have no lightweight, agent-accessible way to ask "which warehouses are burning credits for no reason" or "what are our most expensive queries this week" without opening Snowsight and hand-writing ACCOUNT_USAGE SQL.

**Users.** Data platform leads, FinOps-adjacent data engineers, and consultants (including Zubair, for his own client work) who want cost/performance answers surfaced directly inside an agent workflow (Claude Code, Claude Desktop) instead of a separate BI dashboard.

**Why now.** Snowflake's own managed MCP server (and the community ones that preceded it) cover schema browsing, Cortex Analyst/Search, and general query execution — but none of them are focused on cost attribution or performance right-sizing. That's confirmed via direct research (see Project_Ideas_Backlog.md), not assumed.

**Non-goals for v1.** No schema browsing, no Cortex integration, no write operations, no arbitrary DDL/DML. Those are already well served by Snowflake's official server — duplicating them adds no value.

## 2. Requirements

**Functional (v1 tools):**
- `list_warehouses` — warehouse inventory + settings (via `SHOW WAREHOUSES`)
- `get_warehouse_credit_usage` — credits consumed per warehouse over a lookback window
- `find_expensive_queries` — slowest/costliest successful queries in a window
- `get_query_detail` — full detail for one query by QUERY_ID
- `get_warehouse_right_sizing_recommendations` — heuristic oversized/undersized/no-signal call per warehouse
- `run_readonly_query` — optional escape hatch for ad-hoc SELECT-only investigation, **disabled by default**

**Non-functional:**
- Read-only, enforced at two independent layers: (1) a SQL guard rejecting anything but `SELECT`/`WITH`, (2) a documented recommendation to connect with a least-privilege Snowflake role.
- Minimal dependency footprint (`mcp`, `snowflake-connector-python`, `cryptography`).
- stdio transport for local Claude Desktop / Claude Code use in v1.
- Config entirely via environment variables — no secrets in code or repo.

**Constraints:** `ACCOUNT_USAGE` views can lag up to ~45 minutes–3 hours behind real time (Snowflake's documented latency for these views) — this is a hard platform constraint, not a bug, and is called out in the README so users don't expect real-time numbers.

**Success metric for v1:** a new user can go from `pip install` to a real cost answer in under 5 minutes, using their own Snowflake account.

## 3. Architecture

```
snowflake-cost-mcp/
  pyproject.toml
  README.md
  DESIGN.md
  LICENSE
  .gitignore
  .env.example
  src/snowflake_cost_mcp/
    __init__.py
    config.py       # env-driven settings, fails fast with clear errors
    connection.py   # key-pair / password auth, per-call connection lifecycle
    safety.py       # read-only SQL guard (defense in depth)
    queries.py      # parameterized SQL templates against ACCOUNT_USAGE
    server.py       # FastMCP app + tool definitions
  tests/
    conftest.py
    test_config.py
    test_safety.py
    test_server_tools.py
  .github/workflows/ci.yml
```

**Data flow:** agent → MCP stdio → FastMCP tool function → `connection.get_connection()` (opens, yields, always closes) → parameterized query from `queries.py` → rows returned as plain dicts → MCP tool result. No connection pooling — this is a low-throughput analytics tool, not a request-serving backend, so a fresh connection per call keeps the security and error-handling model simple.

**Security model (defense in depth):**
1. Every built-in tool uses a hardcoded, parameterized SQL template — no string-built SQL from user input.
2. `run_readonly_query` (the one tool that accepts free-form SQL) is off by default and, when enabled, is passed through a regex-based guard rejecting any statement that isn't a plain `SELECT`/`WITH ... SELECT`.
3. The *real* security boundary is still the Snowflake role: the README instructs creating a dedicated role with `IMPORTED PRIVILEGES` on the `SNOWFLAKE` database only — no write grants — so even a bug in this server can't mutate data.

**Auth:** key-pair (recommended, headless-friendly, Snowflake's own recommended method for service/programmatic use) or username/password (fallback, dev-only), selected automatically based on which environment variables are present.

**Deployment model today:** local stdio process, run directly by Claude Desktop/Code. A streamable-HTTP hosted mode is the natural v2 step if this becomes the "hosted/enterprise tier" from the original product idea.

## 4. Milestones

- **M1** — scaffold, config, connection, safety layer *(this pass)*
- **M2** — warehouse cost + expensive-query tools *(this pass)*
- **M3** — right-sizing heuristic tool *(this pass)*
- **M4** — unit tests (mocked Snowflake connection) + CI *(this pass)*
- **M5 (next)** — validate against a real Snowflake trial account, publish to the public MCP registry, add a storage-cost tool

## Definition of Done (v1)

- All six tools implemented and unit-tested against a mocked connection.
- README covers setup end-to-end, including least-privilege role creation.
- CI green on Python 3.10–3.12.
- No write-capable SQL statement is reachable through any tool, by construction.
