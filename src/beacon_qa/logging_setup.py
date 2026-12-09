"""Routes every run's logging to a file under logs/, not the console.

The console stays reserved for the clarification prompts and the short
progress line printed between stages; everything else — agent turns, model
calls, exporter activity — goes to the log file so a run can be handed to
someone else for troubleshooting without re-running it.
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path


def configure_logging(log_dir: Path, run_id: str | None = None) -> Path:
    log_dir.mkdir(parents=True, exist_ok=True)
    run_id = run_id or datetime.now().strftime("%Y%m%d-%H%M%S")
    log_path = log_dir / f"run-{run_id}.log"

    root = logging.getLogger("beacon_qa")
    root.setLevel(logging.DEBUG)
    root.propagate = False

    for handler in root.handlers[:]:
        handler.close()
        root.removeHandler(handler)

    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)-8s %(name)s | %(message)s")
    )
    root.addHandler(file_handler)

    return log_path


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"beacon_qa.{name}")
