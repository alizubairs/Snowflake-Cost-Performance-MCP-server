# Contributing

Thanks for considering a contribution to `snowflake-cost-mcp`.

## Scope

This project deliberately stays narrow: Snowflake **cost attribution and performance right-sizing**, via `ACCOUNT_USAGE`. Schema browsing, Cortex integration, and write operations are explicitly out of scope — that's what Snowflake's official managed MCP server is for. PRs that expand into that territory will likely be redirected there instead.

## Development setup

```bash
git clone https://github.com/alizubairs/Snowflake-Cost-Performance-MCP-server.git
cd Snowflake-Cost-Performance-MCP-server
pip install -e ".[dev]"
pytest -q
ruff check src tests
```

Tests run entirely against a mocked Snowflake connection, so no live Snowflake account is needed to contribute.

## Guidelines

- Every new tool must use parameterized SQL — no string-built queries from user input.
- Any tool that could plausibly write data needs an explicit, documented reason and should default to disabled (see `run_readonly_query` for the pattern).
- Add or update tests for any behavior change; PRs without test coverage for new code paths will be asked to add it.
- Run `ruff check` and `pytest` before opening a PR — CI will run both anyway, but catching it locally saves a round trip.
- Keep tool docstrings accurate — they're what the connected agent sees when deciding whether/how to call a tool.

## Reporting issues

Use the issue templates in `.github/ISSUE_TEMPLATE/`. For anything security-related (e.g., a way to bypass the read-only guard), please open an issue marked accordingly rather than a public PR with exploit details.
