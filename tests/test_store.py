"""
Tests for Config and ProjectStore.

@author [Hamsta-25]
TDPs
{
    time_ex 13:22:45
    date_ex 20/03/2026
    place_ex HomeToRoom
}
"""

import json
import tempfile
from pathlib import Path

import pytest

from src.logger.config import Config
from src.logger.models import Project, Phase, Risk, LogEntry, TDPStamp
from src.logger.store import ProjectStore


# ── Config ────────────────────────────────────────────────────────────────────

class TestConfig:
    def _config(self, tmp_path: Path) -> Config:
        return Config(config_path=tmp_path / "config.json")

    def test_defaults(self, tmp_path):
        cfg = self._config(tmp_path)
        assert cfg.get("author") == "Hamsta-25"
        assert cfg.get("version") == "1.0.0"
        assert cfg.get("theme") == "dark"

    def test_set_and_persist(self, tmp_path):
        cfg = self._config(tmp_path)
        cfg.set("default_place", "Singapore")
        cfg2 = self._config(tmp_path)
        assert cfg2.get("default_place") == "Singapore"

    def test_data_dir_default(self, tmp_path):
        cfg = self._config(tmp_path)
        d = cfg.data_dir()
        assert "hamsta_logger" in str(d)

    def test_data_dir_custom(self, tmp_path):
        cfg = self._config(tmp_path)
        custom = str(tmp_path / "mydata")
        cfg.set("data_dir", custom)
        assert cfg.data_dir() == Path(custom)

    def test_get_missing_key(self, tmp_path):
        cfg = self._config(tmp_path)
        assert cfg.get("nonexistent_key") is None
        assert cfg.get("nonexistent_key", "fallback") == "fallback"

    def test_all_returns_copy(self, tmp_path):
        cfg = self._config(tmp_path)
        d = cfg.all()
        d["version"] = "99.0"
        assert cfg.get("version") == "1.0.0"


# ── ProjectStore ──────────────────────────────────────────────────────────────

class TestProjectStore:
    def _store(self, tmp_path: Path) -> ProjectStore:
        cfg = Config(config_path=tmp_path / "config.json")
        cfg.set("data_dir", str(tmp_path / "data"))
        return ProjectStore(cfg)

    def _project(self, name: str = "Test Project") -> Project:
        p = Project(name=name, deadline="22/04/2026", baseline_date="20/03/2026")
        p.phases = [Phase(name="Phase 1", status="In Progress", progress=40)]
        p.risks  = [Risk(level="HIGH", description="Sample risk")]
        return p

    def test_save_and_load(self, tmp_path):
        store = self._store(tmp_path)
        p = self._project()
        store.save(p)
        loaded = store.load(p.id)
        assert loaded is not None
        assert loaded.name     == p.name
        assert loaded.deadline == p.deadline

    def test_load_nonexistent(self, tmp_path):
        store = self._store(tmp_path)
        assert store.load("does-not-exist") is None

    def test_list_projects(self, tmp_path):
        store = self._store(tmp_path)
        p1 = self._project("Project Alpha")
        p2 = self._project("Project Beta")
        store.save(p1)
        store.save(p2)
        projects = store.list_projects()
        names = {p.name for p in projects}
        assert "Project Alpha" in names
        assert "Project Beta" in names

    def test_delete(self, tmp_path):
        store = self._store(tmp_path)
        p = self._project()
        store.save(p)
        assert store.load(p.id) is not None
        assert store.delete(p.id) is True
        assert store.load(p.id) is None

    def test_delete_nonexistent(self, tmp_path):
        store = self._store(tmp_path)
        assert store.delete("ghost-id") is False

    def test_save_overwrites(self, tmp_path):
        store = self._store(tmp_path)
        p = self._project()
        store.save(p)
        p.name = "Renamed Project"
        store.save(p)
        loaded = store.load(p.id)
        assert loaded.name == "Renamed Project"

    def test_corrupted_file_is_skipped(self, tmp_path):
        store = self._store(tmp_path)
        p = self._project()
        store.save(p)
        # Corrupt the file
        path = store._path(p.id)
        path.write_text("{ not valid json }")
        projects = store.list_projects()
        assert all(proj.id != p.id for proj in projects)

    def test_phases_and_risks_persisted(self, tmp_path):
        store = self._store(tmp_path)
        p = self._project()
        store.save(p)
        loaded = store.load(p.id)
        assert len(loaded.phases) == 1
        assert loaded.phases[0].name == "Phase 1"
        assert len(loaded.risks) == 1
        assert loaded.risks[0].level == "HIGH"
