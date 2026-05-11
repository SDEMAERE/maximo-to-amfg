import pytest


@pytest.fixture(autouse=True)
def patch_settings(monkeypatch):
    """Override settings for all tests — keeps real credentials out of the test run."""
    import src.config as cfg

    monkeypatch.setattr(cfg.settings, "maximo_base_url", "https://maximo.test")
    monkeypatch.setattr(cfg.settings, "maximo_api_key", "test-maximo-key")
    monkeypatch.setattr(cfg.settings, "amfg_base_url", "https://amfg.test")
    monkeypatch.setattr(cfg.settings, "amfg_api_key", "test-amfg-key")
    monkeypatch.setattr(cfg.settings, "dry_run", True)
    monkeypatch.setattr(cfg.settings, "environment", "qa")
    monkeypatch.setattr(cfg.settings, "state_db_path", ":memory:")
