from __future__ import annotations

import platform
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable

from . import __version__
from .config import config_hash
from .depsdev import get_dependencies, get_version, map_repo
from .http import HttpClient
from .osv import osv_key, query_batch
from .purl import SUPPORTED_GRAPH_SYSTEMS, purl
from .scorecard import fetch as fetch_scorecard
from .util import now_iso, write_json

USER_AGENT = f"bearpipe/{__version__} (+https://github.com/arnavsharma990/bear-inherited-risk-pipeline)"


def _basic_stats(nodes: list[dict[str, Any]], root_index: int, low_score: float) -> dict[str, Any]:
    dependencies = [node for node in nodes if node.get("index") != root_index]
    known = [node for node in dependencies if node.get("score") is not None]
    low = [node for node in known if node["score"] < low_score]
    vulnerable = [node for node in dependencies if node.get("osv", {}).get("ids_union")]
    weak = [node for node in dependencies if node.get("score") is not None and node["score"] < low_score]
    weak += [node for node in vulnerable if node not in weak]
    osv_known = [
        node for node in dependencies if node.get("osv", {}).get("status") in {"ok", "partial"}
    ]
    return {
        "dependencies": len(dependencies),
        "direct": sum(1 for node in dependencies if node.get("depth") == 1),
        "transitive": sum(1 for node in dependencies if (node.get("depth") or 0) > 1),
        "known_scores": len(known),
        "unknown_scores": len(dependencies) - len(known),
        "low_scores": len(low),
        "vulnerable": len(vulnerable),
        "osv_known": len(osv_known),
        "unknown_osv": len(dependencies) - len(osv_known),
        "weak": len(weak),
        "weak_known_signal": len(
            {
                id(node)
                for node in dependencies
                if node.get("score") is not None
                or node.get("osv", {}).get("status") in {"ok", "partial"}
            }
        ),
    }


def collect(
    config: dict[str, Any],
    out_dir: Path,
    refresh: bool = False,
    offline: bool = False,
    progress: Callable[[str], None] | None = None,
    config_source: str | None = None,
) -> Path:
    say = progress or print
    settings = config["settings"]
    out_dir.mkdir(parents=True, exist_ok=True)
    client = HttpClient(
        cache_dir=out_dir / "cache",
        user_agent=USER_AGENT,
        refresh=refresh,
        offline=offline,
        min_interval=0.02,
    )

    started_at = now_iso()
    started = time.monotonic()
    roots: list[dict[str, Any]] = []

    for item in config["roots"]:
        system = item["system"]
        name = item["name"]
        version = item["version"]
        root_purl = purl(system, name, version)
        say(f"collect graph: {root_purl}")

        if system not in SUPPORTED_GRAPH_SYSTEMS:
            roots.append(
                {
                    "system": system,
                    "name": name,
                    "version": version,
                    "root_purl": root_purl,
                    "status": "error",
                    "error": (
                        f"unsupported_graph_system: deps.dev GetDependencies supports "
                        f"{sorted(SUPPORTED_GRAPH_SYSTEMS)}, not {system}"
                    ),
                    "graph": {"nodes": [], "edges": [], "status": "error"},
                    "root_index": None,
                    "root_repo": None,
                    "root_score": None,
                    "root_checks": {},
                    "root_scorecard": None,
                    "stats": {},
                }
            )
            continue

        graph = get_dependencies(
            client,
            system,
            name,
            version,
            max_depth=settings["max_depth"],
            max_nodes=settings["max_nodes_per_root"],
        )
        roots.append(
            {
                "system": system,
                "name": name,
                "version": version,
                "root_purl": root_purl,
                "status": graph["status"],
                "error": graph.get("error"),
                "graph": graph,
                "root_index": graph.get("root_index"),
                "root_repo": None,
                "root_score": None,
                "root_checks": {},
                "root_scorecard": None,
                "stats": {},
            }
        )

    version_keys = sorted(
        {
            (node["system"], node["name"], node["version"])
            for root in roots
            for node in root.get("graph", {}).get("nodes", [])
        }
    )
    say(f"fetch metadata for {len(version_keys)} package versions")

    def load_meta(key: tuple[str, str, str]) -> tuple[tuple[str, str, str], dict[str, Any]]:
        return key, get_version(client, *key)

    meta_map: dict[tuple[str, str, str], dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=settings["workers"]) as pool:
        for key, meta in pool.map(load_meta, version_keys):
            meta_map[key] = meta

    repo_map = {key: map_repo(meta) for key, meta in meta_map.items()}
    repos = sorted({info["repo"] for info in repo_map.values() if info["repo"]})
    say(f"fetch Scorecard for {len(repos)} unique repositories")

    def load_card(repo: str) -> tuple[str, dict[str, Any]]:
        return repo, fetch_scorecard(client, repo)

    cards: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=settings["workers"]) as pool:
        for repo, card in pool.map(load_card, repos):
            cards[repo] = card

    say(f"query OSV for {len(version_keys)} package versions")
    osv_results = query_batch(
        client,
        [
            {"system": system, "name": name, "version": version}
            for system, name, version in version_keys
        ],
        batch_size=settings["osv_batch_size"],
    )

    def enrich_node(node: dict[str, Any]) -> dict[str, Any]:
        key = (node["system"], node["name"], node["version"])
        meta = meta_map.get(key, {})
        repo_info = repo_map.get(key, {"status": "unknown", "repo": None, "candidates": []})
        card = cards.get(repo_info["repo"]) if repo_info.get("repo") else None
        osv_info = osv_results.get(
            osv_key(*key),
            {"status": "error", "ids": [], "vulns": [], "error": "missing OSV result"},
        )
        depsdev_ids = meta.get("advisory_ids", []) or []
        osv_ids = osv_info.get("ids", []) or []
        union = sorted(set(osv_ids) | set(depsdev_ids))

        if osv_info.get("status") == "ok":
            osv_status = "ok"
            source = "osv"
        elif depsdev_ids:
            osv_status = "partial"
            source = "deps.dev"
            osv_ids = union
        else:
            osv_status = osv_info.get("status", "error")
            source = None

        checks = {}
        if card:
            checks = {
                name: item.get("score")
                for name, item in (card.get("checks") or {}).items()
                if item.get("score") is not None
            }
        return {
            **node,
            "repo": repo_info,
            "scorecard": (
                {
                    "status": card.get("status"),
                    "source": card.get("source"),
                    "repo": card.get("repo"),
                    "date": card.get("date"),
                    "commit": card.get("commit"),
                    "version": card.get("version"),
                }
                if card
                else None
            ),
            "score": card.get("score") if card else None,
            "checks": checks,
            "osv": {
                "status": osv_status,
                "source": source,
                "ids": osv_ids,
                "depsdev_ids": depsdev_ids,
                "ids_union": union,
                "vulns": osv_info.get("vulns", []) or [],
                "error": osv_info.get("error"),
                "discrepancy": bool(
                    osv_info.get("status") == "ok" and set(depsdev_ids) - set(osv_info.get("ids", []))
                ),
            },
        }

    for root in roots:
        if root["status"] == "error" or not root.get("graph", {}).get("nodes"):
            continue
        nodes = [enrich_node(node) for node in root["graph"]["nodes"]]
        root["graph"]["nodes"] = nodes
        root_node = next(
            (node for node in nodes if node.get("index") == root["root_index"]),
            nodes[0],
        )
        root["root_repo"] = root_node.get("repo")
        root["root_score"] = root_node.get("score")
        root["root_checks"] = root_node.get("checks", {})
        root["root_scorecard"] = root_node.get("scorecard")
        root["stats"] = _basic_stats(nodes, root["root_index"], settings["low_score"])

    finished_at = now_iso()
    dataset = {
        "schema_version": "1.0",
        "run": {
            "run_id": f"bearpipe-{started_at[:19].replace(':', '').replace('-', '')}",
            "tool": f"bearpipe {__version__}",
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "started_at": started_at,
            "finished_at": finished_at,
            "elapsed_seconds": round(time.monotonic() - started, 3),
            "config_hash": config_hash(config),
            "config_source": config_source,
            "http": client.stats,
            "endpoints": {
                "depsdev": "https://api.deps.dev/v3",
                "scorecard": "https://api.securityscorecards.dev",
                "osv": "https://api.osv.dev/v1",
            },
        },
        "config": config,
        "roots": roots,
        "repos": cards,
        "version_meta": [
            {
                "system": system,
                "name": name,
                "version": version,
                "status": meta.get("status"),
                "related_repos": meta.get("related_repos", []),
                "advisory_ids": meta.get("advisory_ids", []),
                "published_at": meta.get("published_at"),
                "is_deprecated": meta.get("is_deprecated", False),
            }
            for (system, name, version), meta in sorted(meta_map.items())
        ],
    }
    path = out_dir / "dataset.json"
    write_json(path, dataset)
    say(f"wrote {path}")
    return path
