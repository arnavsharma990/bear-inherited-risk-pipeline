from __future__ import annotations

import math
import statistics
from collections import defaultdict
from collections.abc import Iterable
from typing import Any

LOW_DEFAULT = 5.0
CHECK_MIN_APPLICABLE = 10
THRESHOLD_GRID = (3.0, 4.0, 5.0, 6.0, 7.0, 8.0)

# Reporting bands. They are descriptive buckets, not statistical boundaries.
SCORE_BANDS = (
    ("critical", "Critical", 0.0, 3.0),
    ("low", "Low", 3.0, 5.0),
    ("moderate", "Moderate", 5.0, 7.0),
    ("healthy", "Healthy", 7.0, 10.01),
)


def score_band(score: float | None) -> str:
    if score is None:
        return "unknown"
    for band, _label, low, high in SCORE_BANDS:
        if low <= score < high:
            return band
    return "unknown"

# Scorecard checks that are frequently not applicable. Kept for readable output.
CHECK_LABELS = {
    "Binary-Artifacts": "binary artifacts",
    "Branch-Protection": "branch protection",
    "CI-Tests": "CI tests",
    "CII-Best-Practices": "CII best practices",
    "Code-Review": "code review",
    "Contributors": "contributors",
    "Dangerous-Workflow": "dangerous workflow",
    "Dependency-Update-Tool": "dependency update tool",
    "Fuzzing": "fuzzing",
    "License": "license",
    "Maintained": "maintained",
    "Packaging": "packaging",
    "Pinned-Dependencies": "pinned dependencies",
    "SAST": "SAST",
    "Security-Policy": "security policy",
    "Signed-Releases": "signed releases",
    "Token-Permissions": "token permissions",
    "Vulnerabilities": "vulnerabilities",
    "Webhooks": "webhooks",
}


def wilson_interval(successes: int, total: int, z: float = 1.96) -> tuple[float | None, float | None]:
    """Wilson score interval for a binomial proportion."""
    if total <= 0:
        return None, None
    p = successes / total
    denom = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denom
    margin = z * math.sqrt((p * (1 - p) + z * z / (4 * total)) / total) / denom
    return max(0.0, center - margin), min(1.0, center + margin)


def _ecosystem_of(system: str) -> str:
    return {
        "NPM": "npm",
        "PYPI": "PyPI",
        "MAVEN": "Maven",
        "CARGO": "Cargo",
    }.get(system, system.lower())


def _dependency_nodes(root: dict[str, Any]) -> list[dict[str, Any]]:
    nodes = root.get("graph", {}).get("nodes", [])
    root_index = root.get("root_index")
    return [node for node in nodes if node.get("index") != root_index]


def _root_node(root: dict[str, Any]) -> dict[str, Any] | None:
    nodes = root.get("graph", {}).get("nodes", [])
    root_index = root.get("root_index")
    return next((node for node in nodes if node.get("index") == root_index), None)


def _weak(node: dict[str, Any], low_score: float) -> bool:
    low = node.get("score") is not None and node["score"] < low_score
    vuln = bool(node.get("osv", {}).get("ids_union"))
    return low or vuln


def _missing_reason(node: dict[str, Any]) -> str | None:
    """Classify why a dependency has no overall Scorecard score."""
    if node.get("score") is not None:
        return None
    repo = node.get("repo") or {}
    status = repo.get("status")
    if status == "unknown":
        return "no_source_repo"
    if status == "ambiguous":
        return "ambiguous_source_repo"
    if status != "mapped":
        return "other"
    card = node.get("scorecard")
    if not card or card.get("status") != "ok":
        return "scorecard_unavailable"
    return "score_not_reported"


def _repo_ecosystems(dataset: dict[str, Any]) -> dict[str, str]:
    counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for root in dataset.get("roots", []):
        for node in root.get("graph", {}).get("nodes", []):
            repo = (node.get("repo") or {}).get("repo")
            if repo:
                counts[repo][_ecosystem_of(node.get("system", ""))] += 1
    result = {}
    for repo, ecosystems in counts.items():
        result[repo] = sorted(ecosystems.items(), key=lambda item: (-item[1], item[0]))[0][0]
    return result


def check_prevalence(
    repos: dict[str, dict[str, Any]],
    repo_ecosystems: dict[str, str],
    low_score: float,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Repo-level check prevalence, overall and by ecosystem.

    The denominator for a check is repositories that have a Scorecard result,
    not package versions. This avoids inflating a single repository that
    publishes many packages. Repositories where a check is not applicable are
    counted as unknown instead of silently dropped.
    """
    overall: list[dict[str, Any]] = []
    by_eco: list[dict[str, Any]] = []

    check_names = sorted(
        {
            name
            for card in repos.values()
            for name in (card.get("checks") or {})
        }
    )

    def row(scope: str, name: str, cards: Iterable[dict[str, Any]]) -> dict[str, Any] | None:
        cards = list(cards)
        with_result = [card for card in cards if card.get("status") == "ok"]
        if not with_result:
            return None
        applicable = [card for card in with_result if (card.get("checks") or {}).get(name, {}).get("score") is not None]
        low = [card for card in applicable if card["checks"][name]["score"] < low_score]
        ci_low, ci_high = wilson_interval(len(low), len(applicable))
        return {
            "scope": scope,
            "check": name,
            "label": CHECK_LABELS.get(name, name),
            "repos_with_result": len(with_result),
            "applicable": len(applicable),
            "unknown": len(with_result) - len(applicable),
            "low": len(low),
            "low_rate": len(low) / len(applicable) if applicable else None,
            "ci_low": ci_low,
            "ci_high": ci_high,
            "unknown_rate": (len(with_result) - len(applicable)) / len(with_result),
        }

    for name in check_names:
        item = row("all", name, repos.values())
        if item:
            overall.append(item)

    ecosystems = sorted(set(repo_ecosystems.values()))
    for ecosystem in ecosystems:
        scoped = [repo for repo in repos if repo_ecosystems.get(repo) == ecosystem]
        for name in check_names:
            item = row(ecosystem, name, (repos[repo] for repo in scoped))
            if item:
                by_eco.append(item)

    overall.sort(key=lambda item: (-(item["low_rate"] or 0), item["check"]))
    by_eco.sort(key=lambda item: (item["scope"], -(item["low_rate"] or 0), item["check"]))
    return overall, by_eco


def analyze(dataset: dict[str, Any], low_score: float = LOW_DEFAULT, good_score: float = 7.0) -> dict[str, Any]:
    roots = dataset.get("roots", [])
    repo_ecosystems = _repo_ecosystems(dataset)
    check_overall, check_by_eco = check_prevalence(dataset.get("repos", {}), repo_ecosystems, low_score)

    root_rows: list[dict[str, Any]] = []
    observations: list[dict[str, Any]] = []
    package_roots: dict[str, set[str]] = defaultdict(set)
    package_depths: dict[str, set[int]] = defaultdict(set)
    package_info: dict[str, dict[str, Any]] = {}
    missing_counts: dict[tuple[str, str], int] = defaultdict(int)
    depth_counts: dict[tuple[str, int], dict[str, int]] = defaultdict(
        lambda: {"observations": 0, "weak": 0, "unknown": 0}
    )

    for root in roots:
        root_purl = root["root_purl"]
        ecosystem = _ecosystem_of(root["system"])
        deps = _dependency_nodes(root)
        root_node = _root_node(root)
        weak = [node for node in deps if _weak(node, low_score)]
        hidden = [node for node in weak if (node.get("depth") or 0) >= 2]
        low = [node for node in deps if node.get("score") is not None and node["score"] < low_score]
        vuln = [node for node in deps if node.get("osv", {}).get("ids_union")]
        known = [node for node in deps if node.get("score") is not None]
        known = [node for node in deps if node.get("score") is not None]
        known_dep_scores = sorted(node["score"] for node in known)
        root_score = (root_node or {}).get("score")
        root_rows.append(
            {
                "root": root_purl,
                "ecosystem": ecosystem,
                "status": root.get("status"),
                "root_score": root_score,
                "root_band": score_band(root_score),
                "root_repo": (root_node or {}).get("repo", {}).get("repo") if root_node else None,
                "dependencies": len(deps),
                "direct": sum(1 for node in deps if node.get("depth") == 1),
                "transitive": sum(1 for node in deps if (node.get("depth") or 0) >= 2),
                "known_scores": len(known),
                "unknown_scores": len(deps) - len(known),
                "unknown_rate": (len(deps) - len(known)) / len(deps) if deps else None,
                "low_scores": len(low),
                "vulnerable": len(vuln),
                "weak": len(weak),
                "weak_rate": len(weak) / len(deps) if deps else None,
                "hidden_weak": len(hidden),
                "hidden_weak_rate": len(hidden) / len(deps) if deps else None,
                "median_dep_score": statistics.median(known_dep_scores) if known_dep_scores else None,
                "worst_dep_score": known_dep_scores[0] if known_dep_scores else None,
                "max_depth": max((node.get("depth") or 0 for node in deps), default=0),
                "truncated": bool(root.get("graph", {}).get("truncated")),
            }
        )

        for node in deps:
            purl = node["purl"]
            package_roots[purl].add(root_purl)
            if node.get("depth") is not None:
                package_depths[purl].add(int(node["depth"]))
            current = package_info.get(purl)
            if current is None or (node.get("score") is not None and current.get("score") is None):
                package_info[purl] = node
            vuln_ids = node.get("osv", {}).get("ids_union", [])
            reason = _missing_reason(node)
            if reason:
                missing_counts[(ecosystem, reason)] += 1
            depth = node.get("depth")
            if depth is not None:
                bucket = depth_counts[(ecosystem, int(depth))]
                bucket["observations"] += 1
                bucket["weak"] += 1 if _weak(node, low_score) else 0
                bucket["unknown"] += 1 if node.get("score") is None else 0
            observations.append(
                {
                    "root": root_purl,
                    "purl": purl,
                    "ecosystem": ecosystem,
                    "depth": node.get("depth"),
                    "relation": node.get("relation"),
                    "score": node.get("score"),
                    "check_low": sum(
                        1
                        for value in (node.get("checks") or {}).values()
                        if value is not None and value < low_score
                    ),
                    "vuln_ids": vuln_ids,
                    "weak": _weak(node, low_score),
                }
            )

    package_rows: list[dict[str, Any]] = []
    for purl, info in package_info.items():
        depths = package_depths.get(purl, set())
        score = info.get("score")
        vulnerable = bool(info.get("osv", {}).get("ids_union"))
        weak = (score is not None and score < low_score) or vulnerable
        package_rows.append(
            {
                "purl": purl,
                "ecosystem": _ecosystem_of(info.get("system", "")),
                "name": info.get("name"),
                "version": info.get("version"),
                "score": score,
                "repo": (info.get("repo") or {}).get("repo"),
                "repo_status": (info.get("repo") or {}).get("status"),
                "missing_reason": _missing_reason(info),
                "checks_below_low": sum(
                    1
                    for value in (info.get("checks") or {}).values()
                    if value is not None and value < low_score
                ),
                "vulns": len(info.get("osv", {}).get("ids_union", [])),
                "roots": len(package_roots[purl]),
                "root_list": sorted(package_roots[purl]),
                "min_depth": min(depths) if depths else None,
                "max_depth": max(depths) if depths else None,
                "weak": weak,
                "hidden": weak and bool(depths) and min(depths) >= 2,
            }
        )

    shared = sorted(
        [row for row in package_rows if row["roots"] >= 2],
        key=lambda row: (-row["roots"], row["purl"]),
    )
    shared_weak = [row for row in shared if row["weak"]]

    band_rows: list[dict[str, Any]] = []
    for band, label, low_bound, high_bound in SCORE_BANDS:
        members = [
            row
            for row in package_rows
            if row["score"] is not None and low_bound <= row["score"] < high_bound
        ]
        band_rows.append(
            {
                "band": band,
                "label": label,
                "min": low_bound,
                "max": min(high_bound, 10.0),
                "packages": len(members),
                "weak": sum(1 for row in members if row["weak"]),
                "vulnerable": sum(1 for row in members if row["vulns"]),
                "roots": sum(row["roots"] for row in members),
            }
        )
    unknown_members = [row for row in package_rows if row["score"] is None]
    band_rows.append(
        {
            "band": "unknown",
            "label": "Unknown",
            "min": None,
            "max": None,
            "packages": len(unknown_members),
            "weak": sum(1 for row in unknown_members if row["weak"]),
            "vulnerable": sum(1 for row in unknown_members if row["vulns"]),
            "roots": sum(row["roots"] for row in unknown_members),
        }
    )

    # How concentrated is shared weakness? One root can reach the same package
    # through several paths, but the package is counted once per root.
    shared_root_edges = sum(row["roots"] for row in shared_weak)
    concentration: list[dict[str, Any]] = []
    cumulative = 0
    for row in shared_weak:
        cumulative += row["roots"]
        concentration.append(
            {
                "purl": row["purl"],
                "ecosystem": row["ecosystem"],
                "name": row["name"],
                "version": row["version"],
                "score": row["score"],
                "vulns": row["vulns"],
                "roots": row["roots"],
                "cumulative_roots": cumulative,
                "share": row["roots"] / shared_root_edges if shared_root_edges else None,
                "cumulative_share": cumulative / shared_root_edges if shared_root_edges else None,
            }
        )
    top10_share = concentration[9]["cumulative_share"] if len(concentration) >= 10 else (
        concentration[-1]["cumulative_share"] if concentration else None
    )

    ecosystem_rows: list[dict[str, Any]] = []
    for ecosystem in sorted({row["ecosystem"] for row in root_rows}):
        rows = [row for row in root_rows if row["ecosystem"] == ecosystem]
        deps = sum(row["dependencies"] for row in rows)
        ecosystem_rows.append(
            {
                "ecosystem": ecosystem,
                "roots": len(rows),
                "dependencies": deps,
                "known_scores": sum(row["known_scores"] for row in rows),
                "unknown_scores": sum(row["unknown_scores"] for row in rows),
                "low_scores": sum(row["low_scores"] for row in rows),
                "vulnerable": sum(row["vulnerable"] for row in rows),
                "weak": sum(row["weak"] for row in rows),
                "hidden_weak": sum(row["hidden_weak"] for row in rows),
                "roots_with_weak": sum(1 for row in rows if row["weak"] > 0),
                "roots_with_hidden_weak": sum(1 for row in rows if row["hidden_weak"] > 0),
                "roots_with_unknown": sum(1 for row in rows if row["unknown_scores"] > 0),
            }
        )

    total_deps = sum(row["dependencies"] for row in root_rows)
    total_known = sum(row["known_scores"] for row in root_rows)
    total_weak = sum(row["weak"] for row in root_rows)
    total_hidden = sum(row["hidden_weak"] for row in root_rows)
    flat_deps = [node for root in roots for node in _dependency_nodes(root)]
    direct_weak = sum(
        1 for node in flat_deps if node.get("depth") == 1 and _weak(node, low_score)
    )
    direct_deps = sum(row["direct"] for row in root_rows)

    missing_rows = [
        {"ecosystem": ecosystem, "reason": reason, "observations": count}
        for (ecosystem, reason), count in sorted(missing_counts.items())
    ]
    missing_totals: dict[str, int] = defaultdict(int)
    for row in missing_rows:
        missing_totals[row["reason"]] += row["observations"]

    depth_rows = [
        {
            "ecosystem": ecosystem,
            "depth": depth,
            "observations": values["observations"],
            "weak": values["weak"],
            "unknown": values["unknown"],
        }
        for (ecosystem, depth), values in sorted(depth_counts.items())
    ]

    threshold_rows = []
    for threshold in THRESHOLD_GRID:
        low_obs = sum(
            1
            for node in flat_deps
            if node.get("score") is not None and node["score"] < threshold
        )
        weak_obs = sum(1 for node in flat_deps if _weak(node, threshold))
        threshold_rows.append(
            {
                "threshold": threshold,
                "low_observations": low_obs,
                "weak_observations": weak_obs,
                "low_rate": low_obs / total_deps if total_deps else None,
                "weak_rate": weak_obs / total_deps if total_deps else None,
            }
        )

    cards = dataset.get("repos", {}).values()
    source_counts: dict[str, int] = defaultdict(int)
    dates = []
    for card in cards:
        if card.get("status") != "ok":
            continue
        if card.get("source"):
            source_counts[card["source"]] += 1
        if card.get("date"):
            dates.append(card["date"])
    dates.sort()

    checks_report = [item for item in check_overall if item["applicable"] >= CHECK_MIN_APPLICABLE]
    good_roots = [
        row for row in root_rows if row.get("root_score") is not None and row["root_score"] >= good_score
    ]

    summary = {
        "generated_at": dataset.get("run", {}).get("finished_at"),
        "roots": len(root_rows),
        "ecosystems": sorted({row["ecosystem"] for row in root_rows}),
        "dependencies": total_deps,
        "known_scores": total_known,
        "unknown_scores": total_deps - total_known,
        "unknown_rate": (total_deps - total_known) / total_deps if total_deps else None,
        "low_scores": sum(row["low_scores"] for row in root_rows),
        "vulnerable": sum(row["vulnerable"] for row in root_rows),
        "weak": total_weak,
        "weak_rate": total_weak / total_deps if total_deps else None,
        "hidden_weak": total_hidden,
        "hidden_weak_rate": total_hidden / total_deps if total_deps else None,
        "direct_weak": direct_weak,
        "direct_rate": direct_weak / direct_deps if direct_deps else None,
        "roots_with_weak": sum(1 for row in root_rows if row["weak"] > 0),
        "roots_with_hidden_weak": sum(1 for row in root_rows if row["hidden_weak"] > 0),
        "good_roots": len(good_roots),
        "good_roots_with_weak": sum(1 for row in good_roots if row["weak"] > 0),
        "good_roots_with_hidden_weak": sum(1 for row in good_roots if row["hidden_weak"] > 0),
        "repos_with_scorecard": len(dataset.get("repos", {})),
        "repos_with_result": sum(source_counts.values()),
        "scorecard_sources": dict(sorted(source_counts.items())),
        "scorecard_date_min": dates[0] if dates else None,
        "scorecard_date_max": dates[-1] if dates else None,
        "shared_packages": len(shared),
        "shared_weak_packages": len(shared_weak),
        "shared_weak_root_edges": shared_root_edges,
        "top10_shared_weak_share": top10_share,
        "risk_bands": {row["band"]: row["packages"] for row in band_rows},
        "checks_below_low": checks_report[:5],
        "checks_min_applicable": CHECK_MIN_APPLICABLE,
        "checks_excluded_small_denominator": len(check_overall) - len(checks_report),
        "missing_reasons": dict(sorted(missing_totals.items())),
        "max_observed_depth": max((row["depth"] for row in depth_rows), default=0),
        "thresholds": {"low_score": low_score, "good_score": good_score},
    }

    return {
        "summary": summary,
        "roots": root_rows,
        "packages": package_rows,
        "shared": shared,
        "shared_weak": shared_weak,
        "bands": band_rows,
        "concentration": concentration,
        "checks": check_overall,
        "checks_by_ecosystem": check_by_eco,
        "ecosystems": ecosystem_rows,
        "missing": missing_rows,
        "depths": depth_rows,
        "thresholds": threshold_rows,
        "observations": observations,
    }



