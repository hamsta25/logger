"""
Data models for Hamsta Logger.

@author [Hamsta-25]
TDPs
{
    time_ex 13:22:45
    date_ex 20/03/2026
    place_ex HomeToRoom
}
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional


STATUS_ICONS: Dict[str, str] = {
    "Complete":    "🟢",
    "In Progress": "🟡",
    "Not Started": "⚪",
    "Blocked":     "🔴",
}

PRIORITY_ICONS: Dict[str, str] = {
    "Critical": "🔴",
    "High":     "🟡",
    "Medium":   "🟢",
    "Low":      "⚪",
}

RISK_COLOURS: Dict[str, str] = {
    "HIGH":   "#f85149",
    "MEDIUM": "#d29922",
    "LOW":    "#3fb950",
}


# ---------------------------------------------------------------------------
# TDP Stamp
# ---------------------------------------------------------------------------

@dataclass
class TDPStamp:
    time_ex:  str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))
    date_ex:  str = field(default_factory=lambda: datetime.now().strftime("%d/%m/%Y"))
    place_ex: str = "HomeToRoom"
    author:   str = "Hamsta-25"

    def render(self) -> str:
        return (
            f"@author [{self.author}]\n"
            f"TDPs\n{{\n"
            f"    time_ex  {self.time_ex}\n"
            f"    date_ex  {self.date_ex}\n"
            f"    place_ex {self.place_ex}\n"
            f"}}"
        )

    def to_dict(self) -> dict:
        return {
            "time_ex":  self.time_ex,
            "date_ex":  self.date_ex,
            "place_ex": self.place_ex,
            "author":   self.author,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "TDPStamp":
        return cls(**{k: v for k, v in d.items() if k in ("time_ex", "date_ex", "place_ex", "author")})


# ---------------------------------------------------------------------------
# Task
# ---------------------------------------------------------------------------

@dataclass
class Task:
    id:         str  = field(default_factory=lambda: str(uuid.uuid4()))
    title:      str  = ""
    done:       bool = False
    notes:      str  = ""
    created_at: str  = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict:
        return {
            "id":         self.id,
            "title":      self.title,
            "done":       self.done,
            "notes":      self.notes,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Task":
        d = d.copy()
        return cls(**{k: v for k, v in d.items() if k in ("id", "title", "done", "notes", "created_at")})


# ---------------------------------------------------------------------------
# Phase
# ---------------------------------------------------------------------------

@dataclass
class Phase:
    id:            str       = field(default_factory=lambda: str(uuid.uuid4()))
    name:          str       = ""
    status:        str       = "Not Started"
    progress:      int       = 0
    priority:      str       = "Medium"
    target_window: str       = ""
    tasks:         List[Task] = field(default_factory=list)

    def status_icon(self) -> str:
        return STATUS_ICONS.get(self.status, "⚪")

    def priority_icon(self) -> str:
        return PRIORITY_ICONS.get(self.priority, "⚪")

    def to_dict(self) -> dict:
        return {
            "id":            self.id,
            "name":          self.name,
            "status":        self.status,
            "progress":      self.progress,
            "priority":      self.priority,
            "target_window": self.target_window,
            "tasks":         [t.to_dict() for t in self.tasks],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Phase":
        d = d.copy()
        tasks = [Task.from_dict(t) for t in d.pop("tasks", [])]
        obj = cls(**{k: v for k, v in d.items()
                     if k in ("id", "name", "status", "progress", "priority", "target_window")})
        obj.tasks = tasks
        return obj


# ---------------------------------------------------------------------------
# Risk
# ---------------------------------------------------------------------------

@dataclass
class Risk:
    id:          str = field(default_factory=lambda: str(uuid.uuid4()))
    level:       str = "MEDIUM"
    description: str = ""
    mitigation:  str = ""

    def colour(self) -> str:
        return RISK_COLOURS.get(self.level, "#8b949e")

    def to_dict(self) -> dict:
        return {
            "id":          self.id,
            "level":       self.level,
            "description": self.description,
            "mitigation":  self.mitigation,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Risk":
        d = d.copy()
        return cls(**{k: v for k, v in d.items()
                      if k in ("id", "level", "description", "mitigation")})


# ---------------------------------------------------------------------------
# Log Entry
# ---------------------------------------------------------------------------

@dataclass
class LogEntry:
    id:       str       = field(default_factory=lambda: str(uuid.uuid4()))
    title:    str       = ""
    content:  str       = ""
    category: str       = "General"
    tags:     List[str] = field(default_factory=list)
    stamp:    TDPStamp  = field(default_factory=TDPStamp)

    def to_dict(self) -> dict:
        return {
            "id":       self.id,
            "title":    self.title,
            "content":  self.content,
            "category": self.category,
            "tags":     self.tags,
            "stamp":    self.stamp.to_dict(),
        }

    @classmethod
    def from_dict(cls, d: dict) -> "LogEntry":
        d = d.copy()
        stamp_data = d.pop("stamp", {})
        stamp = TDPStamp.from_dict(stamp_data) if stamp_data else TDPStamp()
        obj = cls(**{k: v for k, v in d.items()
                     if k in ("id", "title", "content", "category", "tags")})
        obj.stamp = stamp
        return obj


# ---------------------------------------------------------------------------
# Project  (top-level aggregate)
# ---------------------------------------------------------------------------

@dataclass
class Project:
    id:               str             = field(default_factory=lambda: str(uuid.uuid4()))
    name:             str             = "My Project"
    description:      str             = ""
    baseline_date:    str             = ""
    deadline:         str             = ""
    overall_progress: int             = 0
    phases:           List[Phase]     = field(default_factory=list)
    risks:            List[Risk]      = field(default_factory=list)
    log_entries:      List[LogEntry]  = field(default_factory=list)
    blockers:         List[str]       = field(default_factory=list)
    links:            Dict[str, str]  = field(default_factory=dict)
    created_at:       str             = field(default_factory=lambda: datetime.now().isoformat())

    def days_until_deadline(self) -> Optional[int]:
        if not self.deadline:
            return None
        for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
            try:
                target = datetime.strptime(self.deadline, fmt)
                return max(0, (target - datetime.now()).days)
            except ValueError:
                continue
        return None

    def to_dict(self) -> dict:
        return {
            "id":               self.id,
            "name":             self.name,
            "description":      self.description,
            "baseline_date":    self.baseline_date,
            "deadline":         self.deadline,
            "overall_progress": self.overall_progress,
            "phases":           [p.to_dict() for p in self.phases],
            "risks":            [r.to_dict() for r in self.risks],
            "log_entries":      [e.to_dict() for e in self.log_entries],
            "blockers":         self.blockers,
            "links":            self.links,
            "created_at":       self.created_at,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Project":
        d = d.copy()
        phases      = [Phase.from_dict(p) for p in d.pop("phases", [])]
        risks       = [Risk.from_dict(r)  for r in d.pop("risks",  [])]
        log_entries = [LogEntry.from_dict(e) for e in d.pop("log_entries", [])]
        obj = cls(**{k: v for k, v in d.items()
                     if k in ("id", "name", "description", "baseline_date", "deadline",
                               "overall_progress", "blockers", "links", "created_at")})
        obj.phases      = phases
        obj.risks       = risks
        obj.log_entries = log_entries
        return obj
