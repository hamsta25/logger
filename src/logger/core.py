"""
Core business logic for Hamsta Logger.

@author [Hamsta-25]
TDPs
{
    time_ex 13:22:45
    date_ex 20/03/2026
    place_ex HomeToRoom
}
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from .config import Config
from .models import LogEntry, Phase, Project, Risk, Task, TDPStamp
from .store import ProjectStore


class LoggerCore:
    def __init__(self, config: Optional[Config] = None) -> None:
        self._config = config or Config()
        self._store  = ProjectStore(self._config)

    # ------------------------------------------------------------------
    # Project CRUD
    # ------------------------------------------------------------------

    def create_project(
        self,
        name:        str,
        description: str = "",
        deadline:    str = "",
    ) -> Project:
        project = Project(
            name=name,
            description=description,
            baseline_date=datetime.now().strftime("%d/%m/%Y"),
            deadline=deadline,
        )
        self._store.save(project)
        return project

    def get_project(self, project_id: str) -> Optional[Project]:
        return self._store.load(project_id)

    def list_projects(self) -> List[Project]:
        return self._store.list_projects()

    def save_project(self, project: Project) -> None:
        project.overall_progress = self._calc_overall(project)
        self._store.save(project)

    def delete_project(self, project_id: str) -> bool:
        return self._store.delete(project_id)

    # ------------------------------------------------------------------
    # Phase management
    # ------------------------------------------------------------------

    def add_phase(
        self,
        project:       Project,
        name:          str,
        priority:      str = "Medium",
        target_window: str = "",
    ) -> Phase:
        phase = Phase(name=name, priority=priority, target_window=target_window)
        project.phases.append(phase)
        self.save_project(project)
        return phase

    def update_phase(
        self,
        project:  Project,
        phase_id: str,
        **kwargs,
    ) -> bool:
        for phase in project.phases:
            if phase.id == phase_id:
                for key, val in kwargs.items():
                    if key == "progress":
                        phase.progress = max(0, min(100, int(val)))
                    elif hasattr(phase, key):
                        setattr(phase, key, val)
                self.save_project(project)
                return True
        return False

    def delete_phase(self, project: Project, phase_id: str) -> bool:
        before = len(project.phases)
        project.phases = [p for p in project.phases if p.id != phase_id]
        if len(project.phases) < before:
            self.save_project(project)
            return True
        return False

    # ------------------------------------------------------------------
    # Task management
    # ------------------------------------------------------------------

    def add_task(
        self,
        project:  Project,
        phase_id: str,
        title:    str,
    ) -> Optional[Task]:
        for phase in project.phases:
            if phase.id == phase_id:
                task = Task(title=title)
                phase.tasks.append(task)
                self.save_project(project)
                return task
        return None

    def toggle_task(self, project: Project, phase_id: str, task_id: str) -> bool:
        for phase in project.phases:
            if phase.id == phase_id:
                for task in phase.tasks:
                    if task.id == task_id:
                        task.done = not task.done
                        self.save_project(project)
                        return True
        return False

    def delete_task(self, project: Project, phase_id: str, task_id: str) -> bool:
        for phase in project.phases:
            if phase.id == phase_id:
                before = len(phase.tasks)
                phase.tasks = [t for t in phase.tasks if t.id != task_id]
                if len(phase.tasks) < before:
                    self.save_project(project)
                    return True
        return False

    # ------------------------------------------------------------------
    # Risk management
    # ------------------------------------------------------------------

    def add_risk(
        self,
        project:     Project,
        level:       str,
        description: str,
        mitigation:  str = "",
    ) -> Risk:
        risk = Risk(level=level, description=description, mitigation=mitigation)
        project.risks.append(risk)
        self.save_project(project)
        return risk

    def delete_risk(self, project: Project, risk_id: str) -> bool:
        before = len(project.risks)
        project.risks = [r for r in project.risks if r.id != risk_id]
        if len(project.risks) < before:
            self.save_project(project)
            return True
        return False

    # ------------------------------------------------------------------
    # Log entries
    # ------------------------------------------------------------------

    def add_log_entry(
        self,
        project:  Project,
        title:    str,
        content:  str,
        category: str = "General",
        tags:     Optional[List[str]] = None,
        place:    Optional[str] = None,
    ) -> LogEntry:
        stamp = TDPStamp(
            place_ex=place or self._config.get("default_place", "HomeToRoom"),
            author=self._config.get("author", "Hamsta-25"),
        )
        entry = LogEntry(
            title=title,
            content=content,
            category=category,
            tags=tags or [],
            stamp=stamp,
        )
        project.log_entries.insert(0, entry)
        self.save_project(project)
        return entry

    def delete_log_entry(self, project: Project, entry_id: str) -> bool:
        before = len(project.log_entries)
        project.log_entries = [e for e in project.log_entries if e.id != entry_id]
        if len(project.log_entries) < before:
            self.save_project(project)
            return True
        return False

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def export_markdown(self, project: Project) -> str:
        days = project.days_until_deadline()
        days_str = f"~{days} days" if days is not None else "N/A"

        lines = [
            f"# {project.name}",
            "",
            f"**Baseline Date:** {project.baseline_date}  ",
            f"**Deadline:** {project.deadline}  ",
            f"**Days Until Deadline:** {days_str}  ",
            f"**Overall Progress:** {project.overall_progress}%",
            "",
            "---",
            "",
        ]

        if project.description:
            lines += [project.description, "", "---", ""]

        if project.phases:
            lines += [
                "## Phase Status Overview",
                "",
                "| Phase | Status | Progress | Priority | Target Window |",
                "|-------|--------|----------|----------|---------------|",
            ]
            for ph in project.phases:
                lines.append(
                    f"| {ph.name} | {ph.status_icon()} {ph.status} | "
                    f"{ph.progress}% | {ph.priority_icon()} {ph.priority} | "
                    f"{ph.target_window} |"
                )
            lines.append("")

        if project.blockers:
            lines += ["## Active Blockers", ""]
            for b in project.blockers:
                lines.append(f"- {b}")
            lines.append("")

        if project.risks:
            lines += ["---", "", "## Active Risks", ""]
            for r in project.risks:
                lines += [
                    f"**{r.level}:** {r.description}  ",
                    f"- **Mitigation:** {r.mitigation}" if r.mitigation else "",
                    "",
                ]

        if project.log_entries:
            lines += ["---", "", "## Log Entries", ""]
            for e in project.log_entries:
                lines += [
                    f"### {e.stamp.date_ex} — {e.title}",
                    f"*Category: {e.category}*",
                    "",
                    e.content,
                    "",
                    e.stamp.render(),
                    "",
                ]

        if project.links:
            lines += ["---", "", "## Resources & Links", ""]
            for label, url in project.links.items():
                lines.append(f"- **{label}:** {url}")

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _calc_overall(self, project: Project) -> int:
        if not project.phases:
            return project.overall_progress
        return int(sum(p.progress for p in project.phases) / len(project.phases))
