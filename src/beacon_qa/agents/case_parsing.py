"""Turns a model's JSON-array response into TestCase records.

Local models don't reliably stick to "respond with only JSON" — there's
often a stray code fence, a sentence before or after, or — on a long batch
that outgrows the context window — the array just stops partway through a
case. None of that should mean throwing the whole batch away: this looks
for a fenced code block first, falls back to a bracket-depth scan for a
complete `[...]` array anywhere in the text (not just "first [ to last ]",
which breaks the moment there's another bracket later in the prose), and
if nothing in the text is a complete array, recovers whatever individual
`{...}` objects it can still parse rather than returning nothing.
"""

from __future__ import annotations

import json
import re

from ..logging_setup import get_logger
from ..state import TestCase

logger = get_logger("case_parsing")

_FENCE_PATTERN = re.compile(r"```(?:json)?\s*(\[.*?\])\s*```", re.DOTALL)

_VALID_SEVERITIES = {"critical", "high", "medium", "low"}
_VALID_PRIORITIES = {"p0", "p1", "p2", "p3"}


def _balanced_substrings(text: str, open_char: str, close_char: str) -> list[str]:
    """Every substring starting at an `open_char` that's balanced against
    its matching `close_char`, respecting quoted strings so a bracket
    inside a string value doesn't throw off the depth count."""
    found: list[str] = []
    length = len(text)
    start = 0
    while True:
        start = text.find(open_char, start)
        if start == -1:
            break
        depth = 0
        in_string = False
        escape = False
        for end in range(start, length):
            char = text[end]
            if in_string:
                if escape:
                    escape = False
                elif char == "\\":
                    escape = True
                elif char == '"':
                    in_string = False
                continue
            if char == '"':
                in_string = True
            elif char == open_char:
                depth += 1
            elif char == close_char:
                depth -= 1
                if depth == 0:
                    found.append(text[start:end + 1])
                    break
        start += 1
    return found


def _recover_objects(text: str) -> list[dict]:
    """Falls back to pulling out every complete JSON object in the text —
    used when the array itself never closed (the model ran out of room
    mid-batch), so the cases generated before the cutoff aren't lost."""
    recovered: list[dict] = []
    for candidate in _balanced_substrings(text, "{", "}"):
        try:
            obj = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and "title" in obj:
            recovered.append(obj)
    return recovered


def extract_json_array(text: str) -> list[dict]:
    candidates = [*_FENCE_PATTERN.findall(text), *_balanced_substrings(text, "[", "]")]
    # Try the longest candidates first — a short, complete-looking array
    # earlier in the text shouldn't win over the real, larger one.
    for candidate in sorted(candidates, key=len, reverse=True):
        try:
            data = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        # A nested field inside a case — "steps": [...] or "tags": [...] —
        # is itself a balanced `[...]` the scan above will find. Requiring
        # every element to be an object keeps one of those from being
        # mistaken for the real batch when the real array fails to parse
        # but a small inner list happens to be valid JSON on its own.
        if isinstance(data, list) and data and all(isinstance(item, dict) for item in data):
            return data

    recovered = _recover_objects(text)
    if recovered:
        logger.warning(
            "the response never closed as a single JSON array — recovered "
            "%d case(s) from the objects that did parse",
            len(recovered),
        )
        return recovered

    logger.warning(
        "could not find any parseable test case in the model's response "
        "(%d chars); response started with: %r",
        len(text), text[:200],
    )
    return []


def merge_raw_cases(message_texts: list[str]) -> list[dict]:
    """Merges a writer's turns across a revision round-robin into one
    ordered batch, instead of trusting the last turn to repeat everything
    said before. Each turn's cases are matched to earlier ones by `id` —
    a later turn with the same id replaces that case in place; a new id
    is appended. This is what lets the writer answer a reviewer's request
    with only the new or corrected cases rather than re-sending the whole
    batch each round, which is what used to blow up the context window on
    a large batch.
    """
    merged: dict[str, dict] = {}
    order: list[str] = []
    for turn_index, text in enumerate(message_texts):
        for position, raw in enumerate(extract_json_array(text)):
            if not isinstance(raw, dict):
                logger.warning("skipping a non-object entry in turn %d: %r", turn_index, raw)
                continue
            key = str(raw.get("id") or f"_turn{turn_index}_pos{position}")
            if key not in merged:
                order.append(key)
            merged[key] = raw
    return [merged[key] for key in order]


def _as_text(value) -> str:
    """Coerces a field that's supposed to read as plain text but that the
    model sometimes hands back as a richer structure — test data as a
    dict of field names and values is a common one. Renders something
    readable instead of leaving a dict/list for the exporters to choke on.
    """
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return ", ".join(f"{key}: {_as_text(val)}" for key, val in value.items())
    if isinstance(value, list):
        return ", ".join(_as_text(item) for item in value)
    return str(value)


def _normalize_severity(value: str) -> str:
    cleaned = (value or "").strip().lower()
    return cleaned.capitalize() if cleaned in _VALID_SEVERITIES else "Medium"


def _normalize_priority(value: str) -> str:
    cleaned = (value or "").strip().lower()
    return cleaned.upper() if cleaned in _VALID_PRIORITIES else "P2"


def to_test_cases(raw_cases: list[dict], id_prefix: str, start_index: int = 1) -> list[TestCase]:
    cases: list[TestCase] = []
    for offset, raw in enumerate(raw_cases, start=start_index):
        steps = raw.get("steps") or []
        if isinstance(steps, str):
            steps = [s.strip() for s in steps.split("\n") if s.strip()]
        tags = raw.get("tags") or []
        if isinstance(tags, str):
            tags = [t.strip() for t in tags.split(",") if t.strip()]
        tags = [_as_text(t) for t in tags]

        cases.append(
            TestCase(
                id=_as_text(raw.get("id")) or f"{id_prefix}-{offset:03d}",
                title=_as_text(raw.get("title")) or "Untitled test case",
                preconditions=_as_text(raw.get("preconditions")),
                steps=[_as_text(s) for s in steps],
                expected_result=_as_text(raw.get("expected_result")),
                tags=[t.lower().replace(" ", "_") for t in tags],
                severity=_normalize_severity(raw.get("severity", "")),
                priority=_normalize_priority(raw.get("priority", "")),
                platform=_as_text(raw.get("platform")),
                test_data=_as_text(raw.get("test_data")),
                linked_flow=_as_text(raw.get("linked_flow")),
            )
        )
    return cases
