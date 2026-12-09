"""Pulls a plain-text description of a Figma file's screens for the UI/UX
reviewer to work from — frame names, the text on them, and any comments
left on the file, which usually carry the most useful review notes.
"""

from __future__ import annotations

import requests

_API_ROOT = "https://api.figma.com/v1"


class FigmaConfigError(RuntimeError):
    pass


def _walk(node: dict, frames: list[dict], current_frame: dict | None = None) -> None:
    node_type = node.get("type")
    if node_type == "FRAME":
        current_frame = {"name": node.get("name", "Untitled frame"), "texts": []}
        frames.append(current_frame)
    elif node_type == "TEXT" and current_frame is not None:
        characters = node.get("characters", "").strip()
        if characters:
            current_frame["texts"].append(characters)

    for child in node.get("children", []) or []:
        _walk(child, frames, current_frame)


def describe_file(api_token: str, file_key: str) -> str:
    if not (api_token and file_key):
        raise FigmaConfigError("Figma is enabled but api_token or file_key is missing")

    headers = {"X-Figma-Token": api_token}

    file_resp = requests.get(f"{_API_ROOT}/files/{file_key}", headers=headers)
    file_resp.raise_for_status()
    document = file_resp.json().get("document", {})

    frames: list[dict] = []
    for page in document.get("children", []) or []:
        _walk(page, frames)

    comments_text = ""
    comments_resp = requests.get(f"{_API_ROOT}/files/{file_key}/comments", headers=headers)
    if comments_resp.ok:
        comments = comments_resp.json().get("comments", [])
        if comments:
            comments_text = "\n".join(f"- {c.get('message', '')}" for c in comments if c.get("message"))

    sections = []
    for frame in frames:
        text_block = "; ".join(frame["texts"][:20])
        sections.append(f"Frame: {frame['name']}" + (f"\n  Visible text: {text_block}" if text_block else ""))

    description = "\n".join(sections) if sections else "No frames found in this file."
    if comments_text:
        description += f"\n\nDesign review comments left on the file:\n{comments_text}"
    return description
