import pytest

from snowflake_cost_mcp.config import ConfigError, load_config


def test_requires_account_and_user(monkeypatch):
    monkeypatch.delenv("SNOWFLAKE_ACCOUNT", raising=False)
    monkeypatch.delenv("SNOWFLAKE_USER", raising=False)
    with pytest.raises(ConfigError):
        load_config()


def test_requires_an_auth_method(monkeypatch):
    monkeypatch.setenv("SNOWFLAKE_ACCOUNT", "acct")
    monkeypatch.setenv("SNOWFLAKE_USER", "user")
    monkeypatch.delenv("SNOWFLAKE_PRIVATE_KEY_PATH", raising=False)
    monkeypatch.delenv("SNOWFLAKE_PASSWORD", raising=False)
    with pytest.raises(ConfigError):
        load_config()


def test_loads_with_key_pair_auth(key_pair_env):
    cfg = load_config()
    assert cfg.auth.account == "test_account"
    assert cfg.auth.uses_key_pair is True
    assert cfg.lookback_days_default == 7
    assert cfg.max_rows_default == 50
    assert cfg.allow_arbitrary_readonly_queries is False


def test_password_auth_is_accepted_as_fallback(monkeypatch):
    monkeypatch.setenv("SNOWFLAKE_ACCOUNT", "acct")
    monkeypatch.setenv("SNOWFLAKE_USER", "user")
    monkeypatch.delenv("SNOWFLAKE_PRIVATE_KEY_PATH", raising=False)
    monkeypatch.setenv("SNOWFLAKE_PASSWORD", "hunter2")
    cfg = load_config()
    assert cfg.auth.uses_key_pair is False
    assert cfg.auth.password == "hunter2"
