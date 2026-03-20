"""
JSON-backed persistence layer for Hamsta Logger.

@author [Hamsta-25]
TDPs
{
    time_ex 13:22:45
    date_ex 20/03/2026
    place_ex HomeToRoom
}
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

from .config import Config
from .models import Project


class ProjectStore:
    def __init__(self, config: Config) -> None:
        self._config = config
        self._dir: Path = config.data_dir()
        self._dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------

    def _path(self, project_id: str) -> Path:
        safe_id = project_id.replace("/", "_").replace("\\", "_")
        return self._dir / f"{safe_id}.json"

    # ------------------------------------------------------------------

    def save(self, project: Project) -> None:
        tmp = self._path(project.id).with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(project.to_dict(), fh, indent=2, ensure_ascii=False)
        tmp.replace(self._path(project.id))

    def load(self, project_id: str) -> Optional[Project]:
        path = self._path(project_id)
        if not path.exists():
            return None
        try:
            with open(path, "r", encoding="utf-8") as fh:
                return Project.from_dict(json.load(fh))
        except (json.JSONDecodeError, KeyError, TypeError):
            return None

    def list_projects(self) -> List[Project]:
        projects: List[Project] = []
        for p in sorted(self._dir.glob("*.json")):
            if p.name.startswith("_"):
                continue
            try:
                with open(p, "r", encoding="utf-8") as fh:
                    projects.append(Project.from_dict(json.load(fh)))
            except (json.JSONDecodeError, KeyError, TypeError):
                continue
        return sorted(projects, key=lambda x: x.created_at, reverse=True)

    def delete(self, project_id: str) -> bool:
        path = self._path(project_id)
        if path.exists():
            path.unlink()
            return True
        return False
