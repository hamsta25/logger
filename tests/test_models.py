"""
Tests for data models.

@author [Hamsta-25]
TDPs
{
    time_ex 13:22:45
    date_ex 20/03/2026
    place_ex HomeToRoom
}
"""

import pytest
from src.logger.models import (
    LogEntry,
    Phase,
    Project,
    Risk,
    Task,
    TDPStamp,
)


# ── TDPStamp ─────────────────────────────────────────────────────────────────

class TestTDPStamp:
    def test_render_contains_author(self):
        stamp = TDPStamp(author="Hamsta-25")
        assert "@author [Hamsta-25]" in stamp.render()

    def test_render_contains_time_and_place(self):
        stamp = TDPStamp(time_ex="12:00:00", date_ex="20/03/2026", place_ex="Rome")
        text = stamp.render()
        assert "12:00:00" in text
        assert "20/03/2026" in text
        assert "Rome" in text

    def test_round_trip(self):
        stamp = TDPStamp(time_ex="09:15:00", date_ex="01/04/2026", place_ex="Singapore")
        restored = TDPStamp.from_dict(stamp.to_dict())
        assert restored.time_ex  == stamp.time_ex
        assert restored.date_ex  == stamp.date_ex
        assert restored.place_ex == stamp.place_ex
        assert restored.author   == stamp.author


# ── Task ─────────────────────────────────────────────────────────────────────

class TestTask:
    def test_defaults(self):
        t = Task(title="Draft position paper")
        assert not t.done
        assert t.title == "Draft position paper"
        assert t.id

    def test_round_trip(self):
        t = Task(title="Book flights", done=True)
        restored = Task.from_dict(t.to_dict())
        assert restored.title == t.title
        assert restored.done  == t.done
        assert restored.id    == t.id


# ── Phase ─────────────────────────────────────────────────────────────────────

class TestPhase:
    def test_status_icon_mapping(self):
        assert Phase(status="Complete").status_icon()    == "🟢"
        assert Phase(status="In Progress").status_icon() == "🟡"
        assert Phase(status="Not Started").status_icon() == "⚪"
        assert Phase(status="Blocked").status_icon()     == "🔴"

    def test_priority_icon_mapping(self):
        assert Phase(priority="Critical").priority_icon() == "🔴"
        assert Phase(priority="High").priority_icon()     == "🟡"
        assert Phase(priority="Medium").priority_icon()   == "🟢"
        assert Phase(priority="Low").priority_icon()      == "⚪"

    def test_round_trip_with_tasks(self):
        ph = Phase(name="Travel Arrangements", status="In Progress", progress=20)
        ph.tasks = [Task(title="Book flights"), Task(title="Get visa", done=True)]
        restored = Phase.from_dict(ph.to_dict())
        assert restored.name     == ph.name
        assert restored.status   == ph.status
        assert restored.progress == ph.progress
        assert len(restored.tasks) == 2
        assert restored.tasks[1].done is True


# ── Risk ─────────────────────────────────────────────────────────────────────

class TestRisk:
    def test_colour_mapping(self):
        assert Risk(level="HIGH").colour()   == "#f85149"
        assert Risk(level="MEDIUM").colour() == "#d29922"
        assert Risk(level="LOW").colour()    == "#3fb950"

    def test_round_trip(self):
        r = Risk(level="HIGH", description="LMS access blocked", mitigation="Email support")
        restored = Risk.from_dict(r.to_dict())
        assert restored.level       == r.level
        assert restored.description == r.description
        assert restored.mitigation  == r.mitigation


# ── LogEntry ──────────────────────────────────────────────────────────────────

class TestLogEntry:
    def test_round_trip(self):
        stamp = TDPStamp(time_ex="15:00:00", date_ex="13/03/2026", place_ex="Singapore")
        entry = LogEntry(
            title="Session 1",
            content="Attended Change the World Talk",
            category="Session",
            tags=["CWMUN", "AI"],
            stamp=stamp,
        )
        restored = LogEntry.from_dict(entry.to_dict())
        assert restored.title          == entry.title
        assert restored.content        == entry.content
        assert restored.category       == entry.category
        assert restored.tags           == entry.tags
        assert restored.stamp.time_ex  == "15:00:00"
        assert restored.stamp.place_ex == "Singapore"


# ── Project ───────────────────────────────────────────────────────────────────

class TestProject:
    def _make_project(self) -> Project:
        p = Project(name="CWMUN Singapore 2026", deadline="22/04/2026",
                    baseline_date="06/03/2026")
        p.phases = [
            Phase(name="Application Recovery", status="In Progress",
                  progress=45, priority="Critical"),
            Phase(name="Financial Planning",   status="In Progress",
                  progress=30, priority="Critical"),
            Phase(name="Travel Arrangements",  status="In Progress",
                  progress=20, priority="Critical"),
        ]
        p.risks = [
            Risk(level="HIGH",   description="LMS access delay",
                 mitigation="Same-day support email"),
            Risk(level="HIGH",   description="Late flight booking",
                 mitigation="Book by Mar 12"),
            Risk(level="MEDIUM", description="Incomplete admin path",
                 mitigation="Sprint close"),
        ]
        return p

    def test_days_until_deadline_positive(self):
        from datetime import datetime, timedelta
        future = (datetime.now() + timedelta(days=32)).strftime("%d/%m/%Y")
        p = Project(deadline=future)
        days = p.days_until_deadline()
        assert days is not None
        assert 30 <= days <= 33

    def test_days_until_deadline_none(self):
        p = Project(deadline="")
        assert p.days_until_deadline() is None

    def test_round_trip(self):
        p = self._make_project()
        p.log_entries = [
            LogEntry(title="Week 1", content="Started preparations",
                     stamp=TDPStamp(place_ex="HomeToRoom"))
        ]
        restored = Project.from_dict(p.to_dict())
        assert restored.name                == p.name
        assert restored.deadline            == p.deadline
        assert len(restored.phases)         == 3
        assert len(restored.risks)          == 3
        assert len(restored.log_entries)    == 1
        assert restored.phases[0].progress  == 45
        assert restored.risks[2].level      == "MEDIUM"

    def test_to_dict_is_json_serialisable(self):
        import json
        p = self._make_project()
        data = p.to_dict()
        serialised = json.dumps(data)
        assert "CWMUN" in serialised
