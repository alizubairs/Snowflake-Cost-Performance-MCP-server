import pytest


@pytest.fixture
def key_pair_env(monkeypatch, tmp_path):
    """A minimal valid key-pair-auth environment. The key file's contents
    are never actually parsed in these tests -- config loading only checks
    that the path is set."""
    key_path = tmp_path / "fake_key.p8"
    key_path.write_text("not-a-real-key")
    monkeypatch.setenv("SNOWFLAKE_ACCOUNT", "test_account")
    monkeypatch.setenv("SNOWFLAKE_USER", "test_user")
    monkeypatch.setenv("SNOWFLAKE_PRIVATE_KEY_PATH", str(key_path))
    monkeypatch.delenv("SNOWFLAKE_PASSWORD", raising=False)
    monkeypatch.delenv("SNOWFLAKE_MCP_ALLOW_ARBITRARY_QUERIES", raising=False)
    return key_path
