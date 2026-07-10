import pytest

from snowflake_cost_mcp import server


class FakeCursor:
    def __init__(self, rows, columns):
        self._rows = rows
        self.description = [(c,) for c in columns]
        self.last_sql = None
        self.last_params = None

    def execute(self, sql, params=()):
        self.last_sql = sql
        self.last_params = params

    def fetchall(self):
        return self._rows

    def close(self):
        pass


class FakeConnection:
    def __init__(self, rows, columns):
        self._rows = rows
        self._columns = columns

    def cursor(self):
        return FakeCursor(self._rows, self._columns)

    def close(self):
        pass


class _FakeConnCtx:
    def __init__(self, rows, columns):
        self._rows = rows
        self._columns = columns

    def __enter__(self):
        return FakeConnection(self._rows, self._columns)

    def __exit__(self, *exc):
        return False


@pytest.fixture(autouse=True)
def reset_config_cache(monkeypatch, key_pair_env):
    """Every test gets a fresh, valid, key-pair-auth config, and the
    module-level config cache is cleared before and after."""
    monkeypatch.setattr(server, "_config", None)
    yield
    monkeypatch.setattr(server, "_config", None)


def test_get_warehouse_credit_usage(monkeypatch):
    rows = [("ANALYTICS_WH", 12.5, 12.0, 0.5, 24)]
    columns = [
        "WAREHOUSE_NAME",
        "TOTAL_CREDITS_USED",
        "COMPUTE_CREDITS_USED",
        "CLOUD_SERVICES_CREDITS_USED",
        "METERING_INTERVALS",
    ]
    monkeypatch.setattr(server, "get_connection", lambda auth: _FakeConnCtx(rows, columns))

    result = server.get_warehouse_credit_usage(lookback_days=3)

    assert result == [
        {
            "WAREHOUSE_NAME": "ANALYTICS_WH",
            "TOTAL_CREDITS_USED": 12.5,
            "COMPUTE_CREDITS_USED": 12.0,
            "CLOUD_SERVICES_CREDITS_USED": 0.5,
            "METERING_INTERVALS": 24,
        }
    ]


def test_get_warehouse_right_sizing_flags_idle_warehouse(monkeypatch):
    credit_rows = [("ANALYTICS_WH", 40.0, 39.0, 1.0, 24)]
    credit_cols = [
        "WAREHOUSE_NAME",
        "TOTAL_CREDITS_USED",
        "COMPUTE_CREDITS_USED",
        "CLOUD_SERVICES_CREDITS_USED",
        "METERING_INTERVALS",
    ]
    load_rows = [("ANALYTICS_WH", 2, 1.0, 0.0, 0.0, 5.0)]
    load_cols = [
        "WAREHOUSE_NAME",
        "QUERY_COUNT",
        "AVG_ELAPSED_SECONDS",
        "AVG_QUEUED_PROVISIONING_SECONDS",
        "AVG_QUEUED_OVERLOAD_SECONDS",
        "TOTAL_GB_SCANNED",
    ]

    calls = {"n": 0}

    def fake_get_connection(auth):
        calls["n"] += 1
        if calls["n"] == 1:
            return _FakeConnCtx(credit_rows, credit_cols)
        return _FakeConnCtx(load_rows, load_cols)

    monkeypatch.setattr(server, "get_connection", fake_get_connection)

    result = server.get_warehouse_right_sizing_recommendations(lookback_days=7)

    assert len(result) == 1
    assert result[0]["signal"] == "POSSIBLY_OVERSIZED_OR_IDLE"
    assert result[0]["warehouse_name"] == "ANALYTICS_WH"


def test_run_readonly_query_disabled_by_default():
    with pytest.raises(PermissionError):
        server.run_readonly_query("SELECT 1")


def test_run_readonly_query_rejects_unsafe_sql(monkeypatch):
    monkeypatch.setenv("SNOWFLAKE_MCP_ALLOW_ARBITRARY_QUERIES", "true")
    monkeypatch.setattr(server, "_config", None)
    with pytest.raises(ValueError):
        server.run_readonly_query("DROP TABLE foo")


def test_run_readonly_query_allows_select_when_enabled(monkeypatch):
    monkeypatch.setenv("SNOWFLAKE_MCP_ALLOW_ARBITRARY_QUERIES", "true")
    monkeypatch.setattr(server, "_config", None)
    rows = [(1,)]
    columns = ["1"]
    monkeypatch.setattr(server, "get_connection", lambda auth: _FakeConnCtx(rows, columns))

    result = server.run_readonly_query("SELECT 1")
    assert result == [{"1": 1}]
