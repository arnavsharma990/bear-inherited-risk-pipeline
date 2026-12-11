from __future__ import annotations

from typing import Any

from .depsdev import fetch_project
from .http import HttpClient
from .purl import scorecard_repo

SCORECARD_API = "https://api.securityscorecards.dev"


def normalize_score(value: Any) -> float | None:
    """Scorecard uses -1 for 'not applicable'; anything outside 0-10 is unknown."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    score = float(value)
    if 0.0 <= score <= 10.0:
        return score
    return None


def normalize_checks(raw: Any) -> dict[str, dict[str, Any]]:
    """Accept Scorecard's list form or an already-keyed mapping."""
    checks: dict[str, dict[str, Any]] = {}
    if isinstance(raw, dict):
        items = [
            {"name": name, **(value if isinstance(value, dict) else {"score": value})}
            for name, value in raw.items()
        ]
    elif isinstance(raw, list):
        items = [item for item in raw if isinstance(item, dict)]
    else:
        items = []
    for item in items:
        name = item.get("name")
        if not isinstance(name, str) or not name:
            continue
        checks[name] = {
            "score": normalize_score(item.get("score")),
            "reason": item.get("reason") or "",
        }
    return dict(sorted(checks.items()))


def _card(
    repo: str,
    source: str,
    score: Any,
    date: Any,
    commit: Any,
    version: Any,
    checks: Any,
    error: str | None = None,
) -> dict[str, Any]:
    return {
        "status": "ok" if error is None else "error",
        "source": source,
        "repo": repo,
        "score": normalize_score(score),
        "date": date,
        "commit": commit,
        "version": version,
        "checks": normalize_checks(checks),
        "error": error,
    }


def fetch_scorecard(client: HttpClient, repo: str) -> dict[str, Any]:
    """Fetch the live OpenSSF Scorecard result for a repository."""
    if not scorecard_repo(repo):
        return _card(
            repo,
            "scorecard_api",
            None,
            None,
            None,
            None,
            {},
            error="repository host is not supported by the Scorecard API",
        )
    response = client.get_json(f"{SCORECARD_API}/projects/{repo}")
    if response.status != 200 or not isinstance(response.data, dict):
        return _card(
            repo,
            "scorecard_api",
            None,
            None,
            None,
            None,
            {},
            error=response.error or f"HTTP {response.status}",
        )
    data = response.data
    card = data.get("scorecard") if isinstance(data.get("scorecard"), dict) else data
    return _card(
        repo,
        "scorecard_api",
        card.get("score", data.get("score")),
        data.get("date"),
        card.get("commit"),
        card.get("version"),
        card.get("checks"),
    )


def fetch_depsdev_scorecard(client: HttpClient, repo: str) -> dict[str, Any]:
    """Dated deps.dev fallback when the Scorecard API is unavailable."""
    project = fetch_project(client, repo)
    scorecard = project.get("scorecard")
    if project.get("status") != "ok" or not isinstance(scorecard, dict):
        return _card(
            repo,
            "deps.dev",
            None,
            None,
            None,
            None,
            {},
            error=project.get("error") or "no Scorecard data in deps.dev",
        )
    return _card(
        repo,
        "deps.dev",
        scorecard.get("overallScore", scorecard.get("score")),
        scorecard.get("date"),
        scorecard.get("commit"),
        scorecard.get("version"),
        scorecard.get("checks"),
    )


def fetch_card(client: HttpClient, repo: str) -> dict[str, Any]:
    """Live Scorecard first, dated deps.dev fallback second."""
    card = fetch_scorecard(client, repo)
    if card["status"] == "ok" and card["score"] is not None:
        return card
    fallback = fetch_depsdev_scorecard(client, repo)
    if fallback["status"] == "ok" and fallback["score"] is not None:
        return fallback
    return card
