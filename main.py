#!/usr/bin/env python3
"""Command-line entry point for Beacon QA.

Examples:
    python3 main.py --source ./requirements/spec.docx
    python3 main.py --source ./requirements/spec.pdf --source jira:PROJ-123
    python3 main.py --resume 3f9a21c8b4
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from beacon_qa.config import load_settings  # noqa: E402
from beacon_qa.state import WorkflowState  # noqa: E402
from beacon_qa.workflow import run_pipeline  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate user flows, test plans, and test cases from requirements.")
    parser.add_argument(
        "--source", action="append", default=[],
        help="A requirements file (docx/pdf/html/md/txt/json/xml/zip), or jira:<EPIC-OR-PROJECT-KEY>. "
             "Repeat for multiple sources.",
    )
    parser.add_argument("--resume", metavar="RUN_ID", help="Resume a previously interrupted run.")
    parser.add_argument("--list-runs", action="store_true", help="List saved runs and their stage, then exit.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = load_settings()

    if args.list_runs:
        state_dir = settings.path("state_dir")
        runs = sorted(state_dir.glob("*.json")) if state_dir.exists() else []
        if not runs:
            print("No saved runs yet.")
            return
        for path in runs:
            state = WorkflowState.load(state_dir, path.stem)
            print(f"{state.run_id}  stage={state.stage}  created={state.created_at}")
        return

    if not args.resume and not args.source:
        print("Give at least one --source, or --resume <run_id>. See --help.")
        raise SystemExit(1)

    state = asyncio.run(run_pipeline(args.source, settings, resume_run_id=args.resume))

    print(f"\nRun {state.run_id} finished at stage '{state.stage}'.")
    print(state.usage_summary)
    if state.exported_files:
        print("Written:")
        for path in state.exported_files:
            print(f"  - {path}")
    if state.stage != "done":
        print(f"Not finished — resume with: python3 main.py --resume {state.run_id}")


if __name__ == "__main__":
    main()
