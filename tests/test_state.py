import pytest
import os
import tempfile

from src.state import StateStore


@pytest.fixture
def store(tmp_path):
    return StateStore(str(tmp_path / "state.db"))


class TestStateStore:
    def test_get_last_sync_returns_none_on_first_run(self, store):
        assert store.get_last_sync() is None

    def test_set_and_get_last_sync(self, store):
        store.set_last_sync("2025-11-05T07:00:00")
        assert store.get_last_sync() == "2025-11-05T07:00:00"

    def test_set_last_sync_defaults_to_now(self, store):
        ts = store.set_last_sync()
        assert ts is not None
        # Should be a valid ISO-8601 datetime string
        assert "T" in ts
        assert len(ts) == 19

    def test_set_last_sync_overwrites_previous(self, store):
        store.set_last_sync("2025-01-01T00:00:00")
        store.set_last_sync("2025-12-31T23:59:59")
        assert store.get_last_sync() == "2025-12-31T23:59:59"

    def test_creates_parent_directory_if_missing(self, tmp_path):
        nested = str(tmp_path / "deep" / "nested" / "state.db")
        s = StateStore(nested)
        s.set_last_sync("2025-01-01T00:00:00")
        assert s.get_last_sync() == "2025-01-01T00:00:00"

    def test_persists_across_instances(self, tmp_path):
        db = str(tmp_path / "state.db")
        StateStore(db).set_last_sync("2025-06-15T12:00:00")
        assert StateStore(db).get_last_sync() == "2025-06-15T12:00:00"
