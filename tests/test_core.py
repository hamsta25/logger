"""
Tests for LoggerCore business logic.

@author [Hamsta-25]
TDPs
{
    time_ex 13:22:45
    date_ex 20/03/2026
    place_ex HomeToRoom
}
"""

from pathlib import Path

import pytest

from src.logger.config import Config
from src.logger.core import LoggerCore
from src.logger.models import Project


def _core(tmp_path: Path) -> LoggerCore:
    cfg = Config(config_path=tmp_path / "config.json")
    cfg.set("data_dir", str(tmp_path / "data"))
    cfg.set("default_place", "TestCity")
    cfg.set("author", "Hamsta-25")
    return LoggerCore(cfg)


# ── Project CRUD ──────────────────────────────────────────────────────────────

class TestProjectCRUD:
    def test_create_and_retrieve(self, tmp_path):
        core = _core(tmp_path)
        p = core.create_project("CWMUN 2026", deadline="22/04/2026")
        loaded = core.get_project(p.id)
        assert loaded is not None
        assert loaded.name     == "CWMUN 2026"
        assert loaded.deadline == "22/04/2026"

    def test_list_projects(self, tmp_path):
        core = _core(tmp_path)
        core.create_project("Alpha")
        core.create_project("Beta")
        projects = core.list_projects()
        assert len(projects) == 2

    def test_delete_project(self, tmp_path):
        core = _core(tmp_path)
        p = core.create_project("Temp")
        assert core.delete_project(p.id) is True
        assert core.get_project(p.id) is None

    def test_overall_progress_recalculated_on_save(self, tmp_path):
        core = _core(tmp_path)
        p = core.create_project("Test")
        core.add_phase(p, "Phase A")
        core.add_phase(p, "Phase B")
        core.update_phase(p, p.phases[0].id, progress=60, status="In Progress")
        core.update_phase(p, p.phases[1].id, progress=40, status="In Progress")
        loaded = core.get_project(p.id)
        assert loaded.overall_progress == 50


# ── Phase management ──────────────────────────────────────────────────────────

class TestPhaseManagement:
    def test_add_phase(self, tmp_path):
        core = _core(tmp_path)
        p = core.create_project("Test")
        phase = core.add_phase(p, "Application Recovery", priority="Critical",
                               target_window="Mar 6-9, 2026")
        assert phase.name     == "Application Recovery"
        assert phase.priority == "Critical"
        loaded = core.get_project(p.id)
        assert len(loaded.phases) == 1

    def test_update_phase(self, tmp_path):
        core = _core(tmp_path)
        p = core.create_project("Test")
        core.add_phase(p, "Travel")
        phase_id = p.phases[0].id
        result = core.update_phase(p, phase_id, progress=50, status="In Progress")
        assert result is True
        loaded = core.get_project(p.id)
        assert loaded.phases[0].progress == 50
        assert loaded.phases[0].status   == "In Progress"

    def test_update_phase_progress_clamped(self, tmp_path):
        core = _core(tmp_path)
        p = core.create_project("Test")
        core.add_phase(p, "Finance")
        core.update_phase(p, p.phases[0].id, progress=150, status="Complete")
        loaded = core.get_project(p.id)
        assert loaded.phases[0].progress == 100

    def test_delete_phase(self, tmp_path):
        core = _core(tmp_path)
        p = core.create_project("Test")
        core.add_phase(p, "Alpha")
        core.add_phase(p, "Beta")
        phase_id = p.phases[0].id
        assert core.delete_phase(p, phase_id) is True
        loaded = core.get_project(p.id)
        assert len(loaded.phases) == 1
        assert loaded.phases[0].name == "Beta"


# ── Task management ───────────────────────────────────────────────────────────

class TestTaskManagement:
    def test_add_and_toggle_task(self, tmp_path):
        core = _core(tmp_path)
        p = core.create_project("Test")
        core.add_phase(p, "Prep")
        phase_id = p.phases[0].id
        task = core.add_task(p, phase_id, "Book flights")
        assert task is not None
        assert not task.done
        core.toggle_task(p, phase_id, task.id)
        loaded = core.get_project(p.id)
        assert loaded.phases[0].tasks[0].done is True

    def test_delete_task(self, tmp_path):
        core = _core(tmp_path)
        p = core.create_project("Test")
        core.add_phase(p, "Prep")
        phase_id = p.phases[0].id
        t = core.add_task(p, phase_id, "Visa application")
        assert core.delete_task(p, phase_id, t.id) is True
        loaded = core.get_project(p.id)
        assert len(loaded.phases[0].tasks) == 0


# ── Risk management ───────────────────────────────────────────────────────────

class TestRiskManagement:
    def test_add_risk(self, tmp_path):
        core = _core(tmp_path)
        p = core.create_project("Test")
        risk = core.add_risk(p, "HIGH", "LMS access blocked", "Contact support")
        assert risk.level       == "HIGH"
        assert risk.description == "LMS access blocked"
        loaded = core.get_project(p.id)
        assert len(loaded.risks) == 1

    def test_delete_risk(self, tmp_path):
        core = _core(tmp_path)
        p = core.create_project("Test")
        r = core.add_risk(p, "MEDIUM", "Flight delay")
        assert core.delete_risk(p, r.id) is True
        loaded = core.get_project(p.id)
        assert len(loaded.risks) == 0


# ── Log entries ───────────────────────────────────────────────────────────────

class TestLogEntries:
    def test_add_log_entry_with_tdp_stamp(self, tmp_path):
        core = _core(tmp_path)
        p = core.create_project("Test")
        entry = core.add_log_entry(p, "Session 1", "Attended CWMUN intro",
                                   category="Session", place="Singapore")
        assert entry.title           == "Session 1"
        assert entry.stamp.place_ex  == "Singapore"
        assert entry.stamp.author    == "Hamsta-25"
        loaded = core.get_project(p.id)
        assert len(loaded.log_entries) == 1

    def test_log_entries_newest_first(self, tmp_path):
        core = _core(tmp_path)
        p = core.create_project("Test")
        core.add_log_entry(p, "First",  "content A")
        core.add_log_entry(p, "Second", "content B")
        loaded = core.get_project(p.id)
        assert loaded.log_entries[0].title == "Second"
        assert loaded.log_entries[1].title == "First"

    def test_delete_log_entry(self, tmp_path):
        core = _core(tmp_path)
        p = core.create_project("Test")
        e = core.add_log_entry(p, "To delete", "body")
        assert core.delete_log_entry(p, e.id) is True
        loaded = core.get_project(p.id)
        assert len(loaded.log_entries) == 0


# ── Markdown export ───────────────────────────────────────────────────────────

class TestExport:
    def test_export_contains_project_name(self, tmp_path):
        core = _core(tmp_path)
        p = core.create_project("CWMUN Singapore 2026", deadline="22/04/2026")
        core.add_phase(p, "Application Recovery", priority="Critical")
        core.add_risk(p, "HIGH", "LMS access blocked", "Email support")
        core.add_log_entry(p, "Week 1", "Started preparations", place="HomeToRoom")
        md = core.export_markdown(p)
        assert "CWMUN Singapore 2026" in md
        assert "Application Recovery" in md
        assert "LMS access blocked" in md
        assert "Week 1" in md
        assert "@author [Hamsta-25]" in md
        assert "HomeToRoom" in md

    def test_export_phase_table_markdown(self, tmp_path):
        core = _core(tmp_path)
        p = core.create_project("Test")
        core.add_phase(p, "Phase A", priority="High")
        md = core.export_markdown(p)
        assert "| Phase |" in md
        assert "Phase A" in md
