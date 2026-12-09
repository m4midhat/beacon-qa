"""Loads settings.yaml and credentials.yaml into plain, typed-ish containers.

Kept deliberately dumb: no env-var magic, no auto-discovery. Two files in,
two dataclasses out, so it's obvious where a value came from when something
looks wrong.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SETTINGS_PATH = REPO_ROOT / "config" / "settings.yaml"
DEFAULT_CREDENTIALS_PATH = REPO_ROOT / "config" / "credentials.yaml"


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def _merge(base: dict, override: dict) -> dict:
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


_DEFAULTS: dict[str, Any] = {
    "model": {
        "name": "llama3.1:8b",
        "host": "http://localhost:11434",
        "temperature": 0.2,
        "context_window_tokens": 32768,
    },
    "session_budget": {"max_usage_percent": 80, "warn_at_percent": 65},
    "paths": {
        "best_practices_dir": "docs",
        "output_dir": "output",
        "state_dir": "state",
        "log_dir": "logs",
    },
    "workflow": {
        "completion_phrase": "BEACON_RUN_COMPLETE",
        "max_turns": 40,
        "pause_for_clarifications": True,
    },
    "exporters": {"excel": True, "csv": True, "markdown": True, "testrail": False},
    "figma": {"enabled": False, "file_key": ""},
}


@dataclass
class Credentials:
    jira: dict[str, str] = field(default_factory=dict)
    confluence: dict[str, str] = field(default_factory=dict)
    testrail: dict[str, str] = field(default_factory=dict)
    figma: dict[str, str] = field(default_factory=dict)

    def has(self, service: str) -> bool:
        block = getattr(self, service, {}) or {}
        return bool(block.get("api_token") or block.get("api_key"))


@dataclass
class Settings:
    raw: dict[str, Any]
    credentials: Credentials
    root: Path = REPO_ROOT

    @property
    def model_name(self) -> str:
        return self.raw["model"]["name"]

    @property
    def ollama_host(self) -> str:
        return self.raw["model"]["host"]

    @property
    def temperature(self) -> float:
        return self.raw["model"]["temperature"]

    @property
    def context_window_tokens(self) -> int:
        return self.raw["model"]["context_window_tokens"]

    @property
    def max_usage_percent(self) -> float:
        return self.raw["session_budget"]["max_usage_percent"]

    @property
    def warn_at_percent(self) -> float:
        return self.raw["session_budget"]["warn_at_percent"]

    @property
    def completion_phrase(self) -> str:
        return self.raw["workflow"]["completion_phrase"]

    @property
    def max_turns(self) -> int:
        return self.raw["workflow"]["max_turns"]

    @property
    def pause_for_clarifications(self) -> bool:
        return self.raw["workflow"]["pause_for_clarifications"]

    def path(self, key: str) -> Path:
        value = Path(self.raw["paths"][key])
        return value if value.is_absolute() else self.root / value

    def exporter_enabled(self, name: str) -> bool:
        return bool(self.raw["exporters"].get(name, False))

    @property
    def figma_enabled(self) -> bool:
        return bool(self.raw["figma"].get("enabled")) and self.credentials.has("figma")

    @property
    def figma_file_key(self) -> str:
        return self.raw["figma"].get("file_key", "")


def load_settings(
    settings_path: Path | None = None,
    credentials_path: Path | None = None,
) -> Settings:
    settings_path = settings_path or DEFAULT_SETTINGS_PATH
    credentials_path = credentials_path or DEFAULT_CREDENTIALS_PATH

    merged = _merge(_DEFAULTS, _read_yaml(settings_path))
    creds_raw = _read_yaml(credentials_path)
    credentials = Credentials(
        jira=creds_raw.get("jira", {}) or {},
        confluence=creds_raw.get("confluence", {}) or {},
        testrail=creds_raw.get("testrail", {}) or {},
        figma=creds_raw.get("figma", {}) or {},
    )
    return Settings(raw=merged, credentials=credentials)
