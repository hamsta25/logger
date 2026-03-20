"""
Configuration management for Hamsta Logger.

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
from typing import Any, Optional


_DEFAULTS: dict = {
    "version":       "1.0.0",
    "author":        "Hamsta-25",
    "default_place": "HomeToRoom",
    "theme":         "dark",
    "data_dir":      "",
    "window_width":  1280,
    "window_height": 820,
    "font_ui":       "Segoe UI",
    "font_mono":     "Consolas",
    "encrypt_data":  False,
}


class Config:
    def __init__(self, config_path: Optional[Path] = None) -> None:
        if config_path is None:
            config_path = Path.home() / ".hamsta_logger" / "config.json"
        self.path = config_path
        self._data: dict = dict(_DEFAULTS)
        self._load()

    # ------------------------------------------------------------------

    def _load(self) -> None:
        if self.path.exists():
            try:
                with open(self.path, "r", encoding="utf-8") as fh:
                    loaded = json.load(fh)
                self._data.update(loaded)
            except (json.JSONDecodeError, OSError):
                pass

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(self._data, fh, indent=2, ensure_ascii=False)

    # ------------------------------------------------------------------

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._data[key] = value
        self.save()

    def all(self) -> dict:
        return dict(self._data)

    # ------------------------------------------------------------------

    def data_dir(self) -> Path:
        custom = self._data.get("data_dir", "")
        if custom:
            return Path(custom)
        return Path.home() / ".hamsta_logger" / "data"
