"""Pulls an epic (and everything under it) out of Jira as requirements text.

Uses Jira's REST API directly over basic auth with an API token — no Jira
SDK dependency, just `requests`. Give it an epic key (e.g. "PROJ-123") or a
bare project key (e.g. "PROJ") to pull the whole project's issues instead.
"""

from __future__ import annotations

import requests

from .readers import RequirementsDocument


class JiraConfigError(RuntimeError):
    pass


def _auth_session(base_url: str, email: str, api_token: str) -> requests.Session:
    session = requests.Session()
    session.auth = (email, api_token)
    session.headers.update({"Accept": "application/json"})
    return session


def _issue_text(issue: dict) -> str:
    fields = issue.get("fields", {})
    summary = fields.get("summary", "")
    description = fields.get("description")
    description_text = _adf_to_text(description) if isinstance(description, dict) else (description or "")
    issue_type = fields.get("issuetype", {}).get("name", "")
    status = fields.get("status", {}).get("name", "")
    parts = [f"[{issue.get('key')}] ({issue_type}, {status}) {summary}"]
    if description_text.strip():
        parts.append(description_text.strip())
    acceptance = fields.get("customfield_10100")  # common Acceptance Criteria field; harmless if absent
    if isinstance(acceptance, str) and acceptance.strip():
        parts.append(f"Acceptance criteria: {acceptance.strip()}")
    return "\n".join(parts)


def _adf_to_text(node: dict) -> str:
    """Flattens Jira's Atlassian Document Format description into plain text."""
    if not isinstance(node, dict):
        return str(node)
    text_parts: list[str] = []
    if node.get("type") == "text":
        text_parts.append(node.get("text", ""))
    for child in node.get("content", []) or []:
        text_parts.append(_adf_to_text(child))
    return " ".join(p for p in text_parts if p)


def fetch_epic_or_project(
    base_url: str,
    email: str,
    api_token: str,
    key: str,
    max_issues: int = 200,
) -> list[RequirementsDocument]:
    if not (base_url and email and api_token):
        raise JiraConfigError(
            "Jira credentials are incomplete — fill in config/credentials.yaml"
        )

    session = _auth_session(base_url.rstrip("/"), email, api_token)
    is_epic_key = "-" in key
    jql = f'"Epic Link" = {key} OR parent = {key}' if is_epic_key else f"project = {key}"

    documents: list[RequirementsDocument] = []

    if is_epic_key:
        epic_resp = session.get(f"{base_url.rstrip('/')}/rest/api/3/issue/{key}")
        epic_resp.raise_for_status()
        documents.append(
            RequirementsDocument(source=f"jira:{key}", text=_issue_text(epic_resp.json()))
        )

    search_resp = session.get(
        f"{base_url.rstrip('/')}/rest/api/3/search",
        params={"jql": jql, "maxResults": max_issues},
    )
    search_resp.raise_for_status()
    for issue in search_resp.json().get("issues", []):
        documents.append(
            RequirementsDocument(source=f"jira:{issue.get('key')}", text=_issue_text(issue))
        )

    return documents
