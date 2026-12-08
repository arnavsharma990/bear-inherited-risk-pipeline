from __future__ import annotations

import math
from typing import Any
from urllib.parse import quote

from .graph import bfs_depths, build_adjacency, filter_edges, select_nodes
from .http import HttpClient
from .purl import normalize_repo, purl

DEPSDEV = "https://api.deps.dev/v3"


def _package_path(system: str, name: str) -> str:
    return f"{DEPSDEV}/systems/{system}/packages/{quote(name, safe='')}"


def version_url(system: str, name: str, version: str) -> str:
    return f"{_package_path(system, name)}/versions/{quote(version, safe='')}"


def graph_url(system: str, name: str, version: str) -> str:
    return version_url(system, name, version) + ":dependencies"


def project_url(project_id: str) -> str:
    return f"{DEPSDEV}/projects/{quote(project_id, safe='')}"


def get_version(client: HttpClient, system: str, name: str, version: str) -> dict[str, Any]:
    response = client.get_json(version_url(system, name, version))
    if response.status != 200 or not isinstance(response.data, dict):
        return {
            "status": "error",
            "error": response.error or f"HTTP {response.status}",
            "related_repos": [],
            "advisory_ids": [],
        }

    data = response.data
    related = sorted(
        {
            normalize_repo(item.get("projectKey", {}).get("id", ""))
            for item in data.get("relatedProjects", [])
            if item.get("relationType") == "SOURCE_REPO"
            and item.get("projectKey", {}).get("id")
        }
    )
    advisory_ids = sorted(
        {
            item.get("id")
            for item in data.get("advisoryKeys", [])
            if isinstance(item, dict) and item.get("id")
        }
    )
    return {
        "status": "ok",
        "error": None,
        "related_repos": related,
        "advisory_ids": advisory_ids,
        "published_at": data.get("publishedAt"),
        "is_deprecated": bool(data.get("isDeprecated")),
        "deprecated_reason": data.get("deprecatedReason") or "",
    }


def map_repo(meta: dict[str, Any]) -> dict[str, Any]:
    candidates = meta.get("related_repos", [])
    if len(candidates) == 1:
        return {"status": "mapped", "repo": candidates[0], "candidates": candidates}
    if len(candidates) > 1:
        return {"status": "ambiguous", "repo": None, "candidates": candidates}
    return {"status": "unknown", "repo": None, "candidates": []}


def get_project(client: HttpClient, project_id: str) -> dict[str, Any] | None:
    response = client.get_json(project_url(project_id))
    if response.status == 200 and isinstance(response.data, dict):
        return response.data
    return None


def get_dependencies(
    client: HttpClient,
    system: str,
    name: str,
    version: str,
    max_depth: int | None = None,
    max_nodes: int | None = None,
) -> dict[str, Any]:
    response = client.get_json(graph_url(system, name, version))
    if response.status == 404:
        return {"status": "error", "error": "not_found", "nodes": [], "edges": []}
    if response.status != 200 or not isinstance(response.data, dict):
        return {
            "status": "error",
            "error": response.error or f"HTTP {response.status}",
            "nodes": [],
            "edges": [],
        }

    data = response.data
    raw_nodes = data.get("nodes", [])
    raw_edges = data.get("edges", [])
    graph_error = data.get("error") or ""
    if not isinstance(raw_nodes, list) or not raw_nodes:
        return {
            "status": "error",
            "error": graph_error or "dependency graph has no nodes",
            "nodes": [],
            "edges": [],
        }

    root_index = next(
        (index for index, node in enumerate(raw_nodes) if node.get("relation") == "SELF"),
        0,
    )
    adjacency = build_adjacency(len(raw_nodes), raw_edges)
    depth_map, order = bfs_depths(adjacency, root_index)
    selected, truncation_reasons = select_nodes(depth_map, order, max_depth, max_nodes)
    selected_set = set(selected)
    selected_edges = filter_edges(raw_edges, selected_set)

    nodes: list[dict[str, Any]] = []
    node_errors = 0
    for index in selected:
        raw = raw_nodes[index]
        key = raw.get("versionKey", {})
        node_system = key.get("system", system)
        node_name = key.get("name", "")
        node_version = key.get("version", "")
        errors = raw.get("errors") or []
        if errors:
            node_errors += 1
        nodes.append(
            {
                "index": index,
                "purl": purl(node_system, node_name, node_version),
                "system": node_system,
                "name": node_name,
                "version": node_version,
                "depth": depth_map.get(index),
                "relation": raw.get("relation"),
                "bundled": bool(raw.get("bundled")),
                "errors": errors,
            }
        )

    edges = [
        {
            "from": int(edge["fromNode"]),
            "to": int(edge["toNode"]),
            "requirement": edge.get("requirement") or "",
        }
        for edge in selected_edges
        if isinstance(edge.get("fromNode"), int) and isinstance(edge.get("toNode"), int)
    ]

    status = "ok"
    if graph_error or node_errors or truncation_reasons:
        status = "partial"

    return {
        "status": status,
        "error": graph_error or None,
        "nodes": nodes,
        "edges": edges,
        "root_index": root_index,
        "raw_nodes": len(raw_nodes),
        "raw_edges": len(raw_edges),
        "selected_nodes": len(nodes),
        "selected_edges": len(edges),
        "max_observed_depth": max(depth_map.values()) if depth_map else 0,
        "node_error_count": node_errors,
        "truncated": bool(truncation_reasons),
        "truncation_reasons": truncation_reasons,
    }


def parse_scorecard(project: dict[str, Any] | None) -> dict[str, Any] | None:
    """Parse a deps.dev project scorecard as a fallback source."""
    if not project:
        return None
    card = project.get("scorecard") or {}
    if not card:
        return None
    overall = card.get("overallScore")
    if not _valid_score(overall):
        overall = None
    checks: dict[str, dict[str, Any]] = {}
    for item in card.get("checks", []) or []:
        check_name = item.get("name")
        score = item.get("score")
        if not check_name:
            continue
        checks[check_name] = {
            "score": float(score) if _valid_score(score) else None,
            "reason": item.get("reason") or "",
        }
    repository = card.get("repository") or {}
    tool = card.get("scorecard") or {}
    return {
        "status": "ok",
        "source": "deps.dev",
        "score": float(overall) if overall is not None else None,
        "date": card.get("date"),
        "commit": repository.get("commit"),
        "version": tool.get("version"),
        "checks": checks,
    }


def _valid_score(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and 0 <= value <= 10
    )
