from __future__ import annotations

from typing import Any

import pytest


def node(
    index: int,
    system: str,
    name: str,
    version: str,
    depth: int,
    relation: str,
    score: float | None,
    repo: str | None,
    checks: dict[str, float] | None = None,
    osv_ids: list[str] | None = None,
) -> dict[str, Any]:
    kind = {"NPM": "npm", "PYPI": "pypi"}[system]
    return {
        "index": index,
        "purl": f"pkg:{kind}/{name}@{version}",
        "system": system,
        "name": name,
        "version": version,
        "depth": depth,
        "relation": relation,
        "bundled": False,
        "errors": [],
        "repo": {"status": "mapped" if repo else "unknown", "repo": repo, "candidates": [repo] if repo else []},
        "scorecard": {"status": "ok", "source": "scorecard_api", "repo": repo} if repo else None,
        "score": score,
        "checks": checks or {},
        "osv": {
            "status": "ok",
            "source": "osv",
            "ids": osv_ids or [],
            "depsdev_ids": [],
            "ids_union": osv_ids or [],
            "vulns": [],
            "error": None,
        },
    }


def card(score: float, checks: dict[str, float | None], status: str = "ok") -> dict[str, Any]:
    return {
        "status": status,
        "source": "scorecard_api",
        "repo": "example",
        "score": score,
        "date": "2026-01-01T00:00:00Z",
        "commit": "abc",
        "version": "v5",
        "checks": {
            name: {"score": value, "reason": ""} for name, value in checks.items()
        },
        "error": None,
    }


@pytest.fixture
def make_dataset() -> Any:
    return _make_dataset()


def _make_dataset() -> dict[str, Any]:
    root_a = {
        "system": "NPM",
        "name": "a",
        "version": "1.0.0",
        "root_purl": "pkg:npm/a@1.0.0",
        "status": "ok",
        "error": None,
        "root_index": 0,
        "graph": {
            "status": "ok",
            "nodes": [
                node(0, "NPM", "a", "1.0.0", 0, "SELF", 8.0, "github.com/a/a", {"Code-Review": 8.0}),
                node(1, "NPM", "direct-weak", "1.0.0", 1, "DIRECT", 3.0, "github.com/dw/dw", {"Code-Review": 2.0}),
                node(2, "NPM", "trans-weak", "2.0.0", 2, "INDIRECT", 4.0, None, {}, ["GHSA-aaaa-bbbb-cccc"]),
                node(3, "NPM", "clean", "1.0.0", 1, "DIRECT", 8.0, "github.com/c/c", {"Code-Review": 8.0}),
            ],
            "edges": [
                {"from": 0, "to": 1, "requirement": "^1"},
                {"from": 0, "to": 3, "requirement": "^1"},
                {"from": 1, "to": 2, "requirement": "^2"},
            ],
            "truncated": False,
        },
        "root_repo": {"status": "mapped", "repo": "github.com/a/a", "candidates": ["github.com/a/a"]},
        "root_score": 8.0,
        "root_checks": {"Code-Review": 8.0},
    }
    root_b = {
        "system": "PYPI",
        "name": "b",
        "version": "1.0.0",
        "root_purl": "pkg:pypi/b@1.0.0",
        "status": "ok",
        "error": None,
        "root_index": 0,
        "graph": {
            "status": "ok",
            "nodes": [
                node(0, "PYPI", "b", "1.0.0", 0, "SELF", 6.0, "github.com/b/b", {"Maintained": 6.0}),
                node(1, "NPM", "shared-weak", "3.0.0", 1, "DIRECT", 3.0, "github.com/sw/sw", {"SAST": 1.0}),
                node(2, "PYPI", "unknown", "1.0.0", 2, "INDIRECT", None, None),
                node(3, "NPM", "trans-weak", "2.0.0", 2, "INDIRECT", 4.0, None, {}, ["GHSA-aaaa-bbbb-cccc"]),
            ],
            "edges": [
                {"from": 0, "to": 1, "requirement": "^3"},
                {"from": 0, "to": 3, "requirement": "^2"},
                {"from": 1, "to": 2, "requirement": "^1"},
            ],
            "truncated": False,
        },
        "root_repo": {"status": "mapped", "repo": "github.com/b/b", "candidates": ["github.com/b/b"]},
        "root_score": 6.0,
        "root_checks": {"Maintained": 6.0},
    }
    repos = {
        "github.com/a/a": card(8.0, {"Code-Review": 8.0, "Maintained": 9.0, "SAST": None}),
        "github.com/dw/dw": card(3.0, {"Code-Review": 2.0, "Maintained": 3.0, "SAST": None}),
        "github.com/c/c": card(8.0, {"Code-Review": 8.0, "Maintained": 8.0, "SAST": 8.0}),
        "github.com/b/b": card(6.0, {"Code-Review": 6.0, "Maintained": 6.0, "SAST": None}),
        "github.com/sw/sw": card(3.0, {"Code-Review": 3.0, "Maintained": 2.0, "SAST": 1.0}),
    }
    return {
        "schema_version": "1.0",
        "run": {
            "run_id": "test-run",
            "tool": "bearpipe test",
            "started_at": "2026-01-01T00:00:00Z",
            "finished_at": "2026-01-01T00:00:10Z",
            "elapsed_seconds": 10.0,
            "config_hash": "hash",
            "http": {},
            "endpoints": {},
        },
        "config": {
            "name": "test",
            "description": "synthetic fixture",
            "roots": [],
            "settings": {"low_score": 5.0, "good_score": 7.0, "max_depth": 6, "max_nodes_per_root": 250},
        },
        "roots": [root_a, root_b],
        "repos": repos,
        "version_meta": [],
    }
