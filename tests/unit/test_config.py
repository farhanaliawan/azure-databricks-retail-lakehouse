import pytest

from retail_pipeline.common.config import Settings


def test_settings_builds_qualified_table(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("RETAIL_LANDING_PATH", "abfss://landing@example.dfs.core.windows.net/wwi/")
    monkeypatch.setenv("RETAIL_CHECKPOINT_PATH", "abfss://checkpoints@example.dfs.core.windows.net/x/")
    settings = Settings.from_env()
    assert settings.catalog == "retail_test"
    assert settings.landing_path.endswith("/wwi")
    assert settings.table("silver", "orders") == "retail_test.silver.orders"


def test_settings_rejects_unknown_layer(monkeypatch):
    monkeypatch.setenv("RETAIL_LANDING_PATH", "x")
    monkeypatch.setenv("RETAIL_CHECKPOINT_PATH", "y")
    with pytest.raises(ValueError, match="Unsupported"):
        Settings.from_env().table("raw", "orders")

