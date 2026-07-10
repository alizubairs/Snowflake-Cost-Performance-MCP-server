# Changelog

All notable changes to this project are documented in this file.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-07-10

### Added
- Initial release: `list_warehouses`, `get_warehouse_credit_usage`, `find_expensive_queries`, `get_query_detail`, `get_warehouse_right_sizing_recommendations`, and an opt-in `run_readonly_query` tool.
- Key-pair (recommended) and username/password authentication.
- Read-only SQL guard for the free-form query tool, defense in depth alongside a least-privilege Snowflake role.
- Unit test suite (mocked Snowflake connection) and GitHub Actions CI across Python 3.10-3.12.
