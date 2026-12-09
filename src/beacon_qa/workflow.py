"""The coordinator — walks a run through each stage in order, saving state
after every stage so the run can be resumed, and stopping cleanly if the
session usage budget is crossed before everything is finished.

This is the "autonomous" part of the pipeline: once it's started, nothing
after intake needs a person at the keyboard except answering the
clarification questions, which is the one deliberate pause point.
"""

from __future__ import annotations

from pathlib import Path

from .agents import (
    clarifier_agent,
    figma_ui_agent,
    requirements_agent,
    test_case_agent,
    test_plan_agent,
    user_flow_agent,
)
from .config import Settings
from .document_intake.jira_reader import fetch_epic_or_project
from .document_intake.readers import combine, read_many
from .exporters import csv_exporter, excel_exporter, md_exporter, testrail_uploader
from .logging_setup import configure_logging, get_logger
from .model_client import build_model_client
from .state import STAGE_ORDER, WorkflowState
from .usage_tracker import BudgetExceeded, UsageTracker

logger = get_logger("workflow")


def _collect_requirements_text(source_paths: list[str], settings: Settings) -> str:
    file_sources = [s for s in source_paths if not s.startswith("jira:")]
    jira_sources = [s.removeprefix("jira:") for s in source_paths if s.startswith("jira:")]

    documents = read_many(file_sources) if file_sources else []

    for key in jira_sources:
        creds = settings.credentials.jira
        documents.extend(
            fetch_epic_or_project(
                base_url=creds.get("base_url", ""),
                email=creds.get("email", ""),
                api_token=creds.get("api_token", ""),
                key=key,
            )
        )

    if not documents:
        raise ValueError("no requirements documents were readable from the given sources")
    return combine(documents)


def _run_exports(state: WorkflowState, settings: Settings) -> None:
    output_dir = settings.path("output_dir") / state.run_id
    all_cases = state.all_test_cases()

    if settings.exporter_enabled("excel"):
        path = excel_exporter.export(all_cases, output_dir / "test_cases.xlsx")
        state.exported_files.append(str(path))
    if settings.exporter_enabled("csv"):
        path = csv_exporter.export(all_cases, output_dir / "test_cases.csv")
        state.exported_files.append(str(path))
    if settings.exporter_enabled("markdown"):
        paths = md_exporter.export(state, output_dir)
        state.exported_files.extend(str(p) for p in paths)
    if settings.exporter_enabled("testrail") and settings.credentials.has("testrail"):
        count = testrail_uploader.upload(all_cases, settings)
        logger.info("pushed %d case(s) to TestRail", count)


async def run_pipeline(
    source_paths: list[str],
    settings: Settings,
    resume_run_id: str | None = None,
) -> WorkflowState:
    state_dir = settings.path("state_dir")
    configure_logging(settings.path("log_dir"), run_id=resume_run_id)

    if resume_run_id:
        state = WorkflowState.load(state_dir, resume_run_id)
        logger.info("resuming run %s at stage '%s'", state.run_id, state.stage)
    else:
        state = WorkflowState(source_paths=source_paths)
        logger.info("starting new run %s", state.run_id)

    model_client = build_model_client(settings)
    usage_tracker = UsageTracker(
        context_window_tokens=settings.context_window_tokens,
        max_usage_percent=settings.max_usage_percent,
        warn_at_percent=settings.warn_at_percent,
    )
    best_practices_dir = settings.path("best_practices_dir")

    try:
        for stage in STAGE_ORDER:
            if STAGE_ORDER.index(stage) < STAGE_ORDER.index(state.stage):
                continue  # already finished this one in a prior run

            try:
                usage_tracker.check()
            except BudgetExceeded as exc:
                logger.warning("%s — writing out what's finished so far", exc)
                print(f"\nStopping before '{stage}': {exc}")
                break

            print(f"-> {stage.replace('_', ' ')}")

            if stage == "intake":
                state.requirements_text = _collect_requirements_text(state.source_paths, settings)
                state.advance("clarification")

            elif stage == "clarification":
                await requirements_agent.run(state, model_client, usage_tracker)
                has_questions = await clarifier_agent.run(state, model_client, usage_tracker)
                if has_questions and settings.pause_for_clarifications:
                    clarifier_agent.collect_answers_from_stdin(state)
                state.advance("user_flows")

            elif stage == "user_flows":
                await user_flow_agent.run(state, model_client, best_practices_dir, usage_tracker)
                state.advance("test_plan")

            elif stage == "test_plan":
                await test_plan_agent.run(state, model_client, best_practices_dir, usage_tracker)
                state.advance("test_cases")

            elif stage == "test_cases":
                await test_case_agent.run(state, model_client, best_practices_dir, usage_tracker)
                state.advance("ui_ux_cases")

            elif stage == "ui_ux_cases":
                await figma_ui_agent.run(state, model_client, settings, usage_tracker)
                state.advance("export")

            elif stage == "export":
                _run_exports(state, settings)
                state.advance("done")

            state.usage_summary = usage_tracker.summary()
            state.save(state_dir)

        logger.info("run %s finished — %s", state.run_id, usage_tracker.summary())
    finally:
        close = getattr(model_client, "close", None)
        if close is not None:
            await close()

    return state
