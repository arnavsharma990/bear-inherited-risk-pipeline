from __future__ import annotations

from typing import Any
from urllib.parse import quote

from .http import HttpClient

DEPSDEV_API = "https://api.deps.dev/v3"


def _segment(value: str) -> str:
    return quote(value, safe="@/:.+-_~")


def _url(system: str, name: str, version: str, suffix: str) -> str:
    return (
        f"{DEPSDEV_API}/systems/{_segment(system)}/packages/{_segment(name)}"
        f"/versions/{_segment(version)}{suffix}"
    )


def _error(response_status: int | None, error: str | None) -> str:
    if error:
        return error
    return f"HTTP {response_status}" if response_status is not None else "request failed"


def fetch_dependencies(
    client: HttpClient, system: str, name: str, version: str
) -> dict[str, Any]:
    """Resolved dependency graph for one package version."""
    response = client.get_json(_url(system, name, version, ":dependencies"))
    if response.status != 200 or not isinstance(response.data, dict):
        return {
            "status": "error",
            "error": _error(response.status, response.error),
            "nodes": [],
            "edges": [],
        }
    data = response.data
    return {
        "status": "ok",
        "error": data.get("error") or None,
        "nodes": data.get("nodes") or [],
        "edges": data.get("edges") or [],
    }


def fetch_version(
    client: HttpClient, system: str, name: str, version: str
) -> dict[str, Any]:
    """Version metadata: source repositories, advisory keys, publication date."""
    response = client.get_json(_url(system, name, version, ""))
    if response.status != 200 or not isinstance(response.data, dict):
        return {
            "status": "error",
            "error": _error(response.status, response.error),
            "related_repos": [],
            "advisory_ids": [],
            "published_at": None,
            "is_deprecated": None,
        }
    data = response.data
    related = []
    for project in data.get("relatedProjects") or []:
        if not isinstance(project, dict):
            continue
        if project.get("relationType") not in (None, "SOURCE_REPO"):
            continue
        project_id = (project.get("projectKey") or {}).get("id")
        if isinstance(project_id, str) and project_id.strip():
            related.append(project_id.strip())
    advisories = sorted(
        {
            item.get("id")
            for item in data.get("advisoryKeys") or []
            if isinstance(item, dict) and item.get("id")
        }
    )
    return {
        "status": "ok",
        "error": None,
        "related_repos": related,
        "advisory_ids": advisories,
        "published_at": data.get("publishedAt"),
        "is_deprecated": data.get("isDeprecated"),
    }


def fetch_project(client: HttpClient, project_id: str) -> dict[str, Any]:
    """deps.dev project record, used as a dated Scorecard fallback."""
    url = f"{DEPSDEV_API}/projects/{quote(project_id, safe='/')}"
    response = client.get_json(url)
    if response.status != 200 or not isinstance(response.data, dict):
        return {
            "status": "error",
            "error": _error(response.status, response.error),
            "scorecard": None,
        }
    return {
        "status": "ok",
        "error": None,
        "scorecard": response.data.get("scorecard"),
    }
