from __future__ import annotations

import platform
import time
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import __version__
from .config import config_hash
from .depsdev import DEPSDEV_API, fetch_dependencies, fetch_version
from .graph import bfs_depths, build_adjacency, filter_edges, select_nodes
from .http import HttpClient
from .osv import OSV_QUERY, osv_key, query_batch
from .purl import (
    SUPPORTED_GRAPH_SYSTEMS,
    normalize_repo,
    purl,
)
from .scorecard import SCORECARD_API, fetch_card
from .util import ensure_dir, now_iso, write_json

SCHEMA_VERSION = "1.0"

ENDPOINTS = {
    "depsdev": DEPSDEV_API,
    "scorecard": SCORECARD_API,
    "osv": OSV_QUERY.rsplit("/", 1)[0],
}


def _repo_info(candidates: Iterable[str]) -> dict[str, Any]:
    repos = sorted({normalize_repo(item) for item in candidates if item and item.strip()})
    if not repos:
        return {"status": "unknown", "repo": None, "candidates": []}
    if len(repos) == 1:
        return {"status": "mapped", "repo": repos[0], "candidates": repos}
    return {"status": "ambiguous", "repo": None, "candidates": repos}


def _version_identity(raw: dict[str, Any]) -> tuple[str, str, str]:
    key = raw.get("versionKey") or {}
    return (
        str(key.get("system") or raw.get("system") or ""),
        str(key.get("name") or raw.get("name") or ""),
        str(key.get("version") or raw.get("version") or ""),
    )


def _card_summary(card: dict[str, Any] | None) -> dict[str, Any] | None:
    if not card or card.get("status") != "ok":
        return None
    return {
        "status": card["status"],
        "source": card["source"],
        "repo": card["repo"],
        "date": card["date"],
        "commit": card["commit"],
        "version": card["version"],
    }


def _node_checks(card: dict[str, Any] | None) -> dict[str, float]:
    if not card or card.get("status") != "ok":
        return {}
    return {
        name: item["score"]
        for name, item in (card.get("checks") or {}).items()
        if item.get("score") is not None
    }


def _fetch_version_metadata(
    client: HttpClient,
    identities: list[tuple[str, str, str]],
    workers: int,
) -> dict[tuple[str, str, str], dict[str, Any]]:
    """Fetch deps.dev version metadata with bounded parallelism, in stable order."""

    def one(identity: tuple[str, str, str]) -> tuple[tuple[str, str, str], dict[str, Any]]:
        system, name, version = identity
        return identity, fetch_version(client, system, name, version)

    unique = sorted(set(identities))
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        results = list(pool.map(one, unique))

    metadata: dict[tuple[str, str, str], dict[str, Any]] = {}
    for (system, name, version), meta in results:
        metadata[(system, name, version)] = {
            "system": system,
            "name": name,
            "version": version,
            "status": meta["status"],
            "related_repos": sorted({normalize_repo(repo) for repo in meta["related_repos"]}),
            "advisory_ids": meta["advisory_ids"],
            "published_at": meta["published_at"],
            "is_deprecated": meta["is_deprecated"],
        }
    return metadata


def _empty_root(root_cfg: dict[str, Any], error: str) -> dict[str, Any]:
    system, name, version = root_cfg["system"], root_cfg["name"], root_cfg["version"]
    return {
        "system": system,
        "name": name,
        "version": version,
        "root_purl": purl(system, name, version) if system in SUPPORTED_GRAPH_SYSTEMS else None,
        "status": "error",
        "error": error,
        "graph": {
            "status": "error",
            "error": error,
            "nodes": [],
            "edges": [],
            "root_index": None,
            "raw_nodes": 0,
            "raw_edges": 0,
            "selected_nodes": 0,
            "selected_edges": 0,
            "max_observed_depth": 0,
            "node_error_count": 0,
            "truncated": False,
            "truncation_reasons": [],
        },
        "root_index": None,
        "root_repo": {"status": "unknown", "repo": None, "candidates": []},
        "root_score": None,
        "root_checks": {},
        "root_scorecard": None,
        "stats": {},
    }


def _root_stats(nodes: list[dict[str, Any]], root_index: int | None, low_score: float) -> dict[str, int]:
    deps = [node for node in nodes if node.get("index") != root_index]
    weak = [
        node
        for node in deps
        if (node.get("score") is not None and node["score"] < low_score)
        or bool(node.get("osv", {}).get("ids_union"))
    ]
    osv_known = sum(1 for node in deps if node.get("osv", {}).get("status") == "ok")
    signal_known = sum(
        1
        for node in deps
        if node.get("score") is not None or node.get("osv", {}).get("status") == "ok"
    )
    return {
        "dependencies": len(deps),
        "direct": sum(1 for node in deps if node.get("depth") == 1),
        "transitive": sum(1 for node in deps if (node.get("depth") or 0) >= 2),
        "known_scores": sum(1 for node in deps if node.get("score") is not None),
        "unknown_scores": sum(1 for node in deps if node.get("score") is None),
        "low_scores": sum(
            1 for node in deps if node.get("score") is not None and node["score"] < low_score
        ),
        "vulnerable": sum(1 for node in deps if node.get("osv", {}).get("ids_union")),
        "osv_known": osv_known,
        "unknown_osv": len(deps) - osv_known,
        "weak": len(weak),
        "weak_known_signal": signal_known,
    }


def collect(
    config: dict[str, Any],
    out_dir: Path,
    refresh: bool = False,
    offline: bool = False,
    config_source: str | None = None,
) -> dict[str, Any]:
    """Collect resolved graphs, Scorecard results and OSV advisories into dataset.json."""
    started_at = now_iso()
    started = time.monotonic()
    ensure_dir(out_dir)
    settings = config["settings"]
    client = HttpClient(
        out_dir / "cache",
        user_agent=f"bearpipe/{__version__}",
        refresh=refresh,
        offline=offline,
    )

    repos: dict[str, dict[str, Any]] = {}
    version_meta: dict[tuple[str, str, str], dict[str, Any]] = {}
    root_records: list[dict[str, Any]] = []
    identity_to_nodes: dict[tuple[str, str, str], list[dict[str, Any]]] = {}

    for root_cfg in config["roots"]:
        system, name, version = root_cfg["system"], root_cfg["name"], root_cfg["version"]
        if system not in SUPPORTED_GRAPH_SYSTEMS:
            root_records.append(
                _empty_root(
                    root_cfg,
                    f"deps.dev does not provide a resolved dependency graph for {system}",
                )
            )
            continue

        root_purl = purl(system, name, version)
        deps = fetch_dependencies(client, system, name, version)
        if deps["status"] != "ok":
            record = _empty_root(root_cfg, deps["error"] or "dependency graph unavailable")
            record["root_purl"] = root_purl
            root_records.append(record)
            continue

        raw_nodes: list[dict[str, Any]] = deps["nodes"]
        raw_edges: list[dict[str, Any]] = deps["edges"]
        adjacency = build_adjacency(
            len(raw_nodes),
            [{"fromNode": edge.get("fromNode"), "toNode": edge.get("toNode")} for edge in raw_edges],
        )
        root_index = next(
            (
                index
                for index, node in enumerate(raw_nodes)
                if node.get("relation") == "SELF"
            ),
            0,
        )
        depths, order = bfs_depths(adjacency, root_index)
        selected, truncation_reasons = select_nodes(
            depths,
            order,
            settings["max_depth"],
            settings["max_nodes_per_root"],
        )
        selected_set = set(selected)
        edges = [
            {
                "from": edge.get("fromNode"),
                "to": edge.get("toNode"),
                "requirement": edge.get("requirement"),
            }
            for edge in filter_edges(raw_edges, selected_set)
        ]

        nodes: list[dict[str, Any]] = []
        identities: list[tuple[str, str, str]] = []
        for index in selected:
            raw = raw_nodes[index]
            node_system, node_name, node_version = _version_identity(raw)
            identity = (node_system, node_name, node_version)
            identities.append(identity)
            nodes.append(
                {
                    "index": index,
                    "purl": purl(node_system, node_name, node_version),
                    "system": node_system,
                    "name": node_name,
                    "version": node_version,
                    "depth": depths[index],
                    "relation": raw.get("relation"),
                    "bundled": bool(raw.get("bundled")),
                    "errors": list(raw.get("errors") or []),
                    "_identity": identity,
                }
            )

        missing = [identity for identity in identities if identity not in version_meta]
        if missing:
            version_meta.update(
                _fetch_version_metadata(client, missing, int(settings["workers"]))
            )

        for node in nodes:
            meta = version_meta.get(node["_identity"]) or {}
            node["repo"] = _repo_info(meta.get("related_repos") or [])

        for node in nodes:
            repo = node["repo"].get("repo")
            if repo and repo not in repos:
                repos[repo] = fetch_card(client, repo)

        for node in nodes:
            card = repos.get(node["repo"].get("repo") or "")
            node["scorecard"] = _card_summary(card)
            node["score"] = card.get("score") if card and card.get("status") == "ok" else None
            node["checks"] = _node_checks(card)
            node["osv"] = None
            identity = node.pop("_identity")
            identity_to_nodes.setdefault(identity, []).append(node)

        root_node = next((node for node in nodes if node["index"] == root_index), None)
        record = {
            "system": system,
            "name": name,
            "version": version,
            "root_purl": root_purl,
            "status": "ok",
            "error": deps["error"],
            "graph": {
                "status": "ok",
                "error": deps["error"],
                "nodes": nodes,
                "edges": edges,
                "root_index": root_index,
                "raw_nodes": len(raw_nodes),
                "raw_edges": len(raw_edges),
                "selected_nodes": len(selected),
                "selected_edges": len(edges),
                "max_observed_depth": max(depths.values(), default=0),
                "node_error_count": sum(1 for node in nodes if node.get("errors")),
                "truncated": bool(truncation_reasons),
                "truncation_reasons": truncation_reasons,
            },
            "root_index": root_index,
            "root_repo": (root_node or {}).get("repo")
            or {"status": "unknown", "repo": None, "candidates": []},
            "root_score": (root_node or {}).get("score"),
            "root_checks": (root_node or {}).get("checks") or {},
            "root_scorecard": (root_node or {}).get("scorecard"),
            "stats": {},
        }
        root_records.append(record)

    # One OSV batch for every unique package version in the run.
    packages = [
        {"system": system, "name": name, "version": version}
        for system, name, version in sorted(identity_to_nodes)
    ]
    osv_results = (
        query_batch(client, packages, batch_size=int(settings["osv_batch_size"]))
        if packages
        else {}
    )
    for identity, nodes in identity_to_nodes.items():
        system, name, version = identity
        result = osv_results.get(
            osv_key(system, name, version),
            {"status": "error", "ids": [], "vulns": [], "error": "missing OSV result"},
        )
        depsdev_ids = sorted((version_meta.get(identity) or {}).get("advisory_ids") or [])
        osv_ids = sorted(set(result.get("ids") or []))
        for node in nodes:
            node["osv"] = {
                "status": result.get("status"),
                "source": "osv",
                "ids": osv_ids,
                "depsdev_ids": depsdev_ids,
                "ids_union": sorted(set(osv_ids) | set(depsdev_ids)),
                "vulns": result.get("vulns") or [],
                "error": result.get("error"),
                "discrepancy": bool(set(osv_ids) ^ set(depsdev_ids)),
            }

    for record in root_records:
        if record["status"] != "ok":
            continue
        record["stats"] = _root_stats(
            record["graph"]["nodes"], record["root_index"], float(settings["low_score"])
        )

    finished_at = now_iso()
    elapsed = round(time.monotonic() - started, 3)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    run = {
        "run_id": f"bearpipe-{stamp}",
        "tool": f"bearpipe {__version__}",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "started_at": started_at,
        "finished_at": finished_at,
        "elapsed_seconds": elapsed,
        "config_hash": config_hash(config),
        "config_source": config_source,
        "http": dict(client.stats),
        "endpoints": dict(ENDPOINTS),
    }
    dataset = {
        "schema_version": SCHEMA_VERSION,
        "run": run,
        "config": config,
        "roots": root_records,
        "repos": dict(sorted(repos.items())),
        "version_meta": [version_meta[key] for key in sorted(version_meta)],
    }
    write_json(out_dir / "dataset.json", dataset)
    return dataset
