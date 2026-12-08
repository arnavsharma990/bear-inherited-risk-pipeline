from __future__ import annotations

import math
from typing import Any

from .depsdev import get_project, parse_scorecard
from .http import HttpClient


def _valid_score(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and 0 <= value <= 10
    )


def parse_official(repo: str, data: dict[str, Any]) -> dict[str, Any]:
    score = data.get("score")
    checks: dict[str, dict[str, Any]] = {}
    for item in data.get("checks", []) or []:
        name = item.get("name")
        value = item.get("score")
        if not name:
            continue
        checks[name] = {
            "score": float(value) if _valid_score(value) else None,
            "reason": item.get("reason") or "",
        }
    repository = data.get("repo") or {}
    tool = data.get("scorecard") or {}
    return {
        "status": "ok" if checks or score is not None else "unavailable",
        "source": "scorecard_api",
        "repo": repo,
        "score": float(score) if _valid_score(score) else None,
        "date": data.get("date"),
        "commit": repository.get("commit"),
        "version": tool.get("version"),
        "checks": checks,
        "error": None,
    }


def fetch(client: HttpClient, repo: str) -> dict[str, Any]:
    """Fetch Scorecard data, preferring the public Scorecard API.

    deps.dev's project endpoint is used as a fallback because it carries a
    Scorecard snapshot with a date and commit. The source and date are stored so
    the analysis does not mix them silently.
    """
    response = client.get_json(f"https://api.securityscorecards.dev/projects/{repo}")
    if response.status == 200 and isinstance(response.data, dict):
        parsed = parse_official(repo, response.data)
        if parsed["status"] == "ok":
            return parsed

    fallback = parse_scorecard(get_project(client, repo))
    if fallback is not None:
        fallback["repo"] = repo
        fallback["error"] = None
        return fallback

    return {
        "status": "unavailable",
        "source": None,
        "repo": repo,
        "score": None,
        "date": None,
        "commit": None,
        "version": None,
        "checks": {},
        "error": response.error or "no Scorecard result",
    }
