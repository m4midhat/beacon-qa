"""The shared record that every agent reads from and writes back to.

Nothing here talks to a model. It's plain data plus load/save, so a run can
be interrupted — a crashed process, a closed terminal, hitting the usage
ceiling mid-run — and picked back up later from state/<run_id>.json without
redoing finished stages.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

Stage = Literal[
    "intake",
    "clarification",
    "user_flows",
    "test_plan",
    "test_cases",
    "ui_ux_cases",
    "export",
    "done",
]

STAGE_ORDER: list[Stage] = [
    "intake",
    "clarification",
    "user_flows",
    "test_plan",
    "test_cases",
    "ui_ux_cases",
    "export",
    "done",
]


@dataclass
class ClarifyingQuestion:
    question: str
    answer: str | None = None
    raised_by: str = "clarification-specialist"

    @property
    def resolved(self) -> bool:
        return bool(self.answer)


@dataclass
class TestCase:
    id: str
    title: str
    preconditions: str
    steps: list[str]
    expected_result: str
    tags: list[str]
    severity: str
    priority: str
    platform: str
    test_data: str = ""
    linked_flow: str = ""


@dataclass
class ProjectProfile:
    """What kind of thing is being tested — decides which coverage applies."""

    has_web_ui: bool = False
    has_mobile_app: bool = False
    has_api: bool = False
    has_database: bool = False
    notes: str = ""

    @property
    def needs_cross_browser(self) -> bool:
        return self.has_web_ui

    @property
    def needs_cross_device(self) -> bool:
        return self.has_mobile_app


@dataclass
class WorkflowState:
    run_id: str = field(default_factory=lambda: uuid.uuid4().hex[:10])
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    stage: Stage = "intake"
    source_paths: list[str] = field(default_factory=list)
    requirements_text: str = ""
    project_profile: ProjectProfile = field(default_factory=ProjectProfile)
    clarifying_questions: list[ClarifyingQuestion] = field(default_factory=list)
    user_flows_markdown: str = ""
    test_plan_markdown: str = ""
    test_cases: list[TestCase] = field(default_factory=list)
    ui_ux_cases: list[TestCase] = field(default_factory=list)
    exported_files: list[str] = field(default_factory=list)
    usage_summary: str = ""

    # -- lifecycle -----------------------------------------------------

    def advance(self, stage: Stage) -> None:
        self.stage = stage

    def unresolved_questions(self) -> list[ClarifyingQuestion]:
        return [q for q in self.clarifying_questions if not q.resolved]

    def all_test_cases(self) -> list[TestCase]:
        return [*self.test_cases, *self.ui_ux_cases]

    # -- persistence -----------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "WorkflowState":
        data = dict(data)
        data["project_profile"] = ProjectProfile(**data.get("project_profile", {}))
        data["clarifying_questions"] = [
            ClarifyingQuestion(**q) for q in data.get("clarifying_questions", [])
        ]
        data["test_cases"] = [TestCase(**tc) for tc in data.get("test_cases", [])]
        data["ui_ux_cases"] = [TestCase(**tc) for tc in data.get("ui_ux_cases", [])]
        return cls(**data)

    def save(self, state_dir: Path) -> Path:
        state_dir.mkdir(parents=True, exist_ok=True)
        path = state_dir / f"{self.run_id}.json"
        path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
        return path

    @classmethod
    def load(cls, state_dir: Path, run_id: str) -> "WorkflowState":
        path = state_dir / f"{run_id}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls.from_dict(data)

    @staticmethod
    def latest_run_id(state_dir: Path) -> str | None:
        if not state_dir.exists():
            return None
        candidates = sorted(state_dir.glob("*.json"), key=lambda p: p.stat().st_mtime)
        return candidates[-1].stem if candidates else None
