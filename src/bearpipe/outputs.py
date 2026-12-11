from __future__ import annotations

import csv
import hashlib
import html
import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from .dashboard import render_dashboard
from .util import ensure_dir, fmt_score, sha256_json, write_json

CSV_SCHEMAS = {
    "ecosystem_summary.csv": [
        "ecosystem",
        "roots",
        "dependencies",
        "known_scores",
        "unknown_scores",
        "low_scores",
        "vulnerable",
        "weak",
        "hidden_weak",
        "roots_with_weak",
        "roots_with_hidden_weak",
        "roots_with_unknown",
    ],
    "roots.csv": [
        "root",
        "ecosystem",
        "status",
        "root_score",
        "root_band",
        "root_repo",
        "dependencies",
        "direct",
        "transitive",
        "known_scores",
        "unknown_scores",
        "unknown_rate",
        "low_scores",
        "vulnerable",
        "weak",
        "weak_rate",
        "hidden_weak",
        "hidden_weak_rate",
        "median_dep_score",
        "worst_dep_score",
        "max_depth",
        "truncated",
    ],
    "packages.csv": [
        "purl",
        "ecosystem",
        "name",
        "version",
        "score",
        "repo",
        "repo_status",
        "missing_reason",
        "checks_below_low",
        "vulns",
        "roots",
        "min_depth",
        "max_depth",
        "weak",
        "hidden",
    ],
    "shared_packages.csv": [
        "purl",
        "ecosystem",
        "name",
        "version",
        "score",
        "vulns",
        "roots",
        "min_depth",
        "max_depth",
        "weak",
        "hidden",
        "root_list",
    ],
    "check_prevalence.csv": [
        "check",
        "label",
        "repos_with_result",
        "applicable",
        "unknown",
        "low",
        "low_rate",
        "ci_low",
        "ci_high",
        "unknown_rate",
    ],
    "check_prevalence_by_ecosystem.csv": [
        "scope",
        "check",
        "label",
        "repos_with_result",
        "applicable",
        "unknown",
        "low",
        "low_rate",
        "ci_low",
        "ci_high",
        "unknown_rate",
    ],
    "depth_distribution.csv": ["ecosystem", "depth", "observations", "weak", "unknown"],
    "missing_data.csv": ["ecosystem", "reason", "observations"],
    "threshold_sensitivity.csv": [
        "threshold",
        "low_observations",
        "weak_observations",
        "low_rate",
        "weak_rate",
    ],
    "risk_bands.csv": [
        "band",
        "label",
        "min",
        "max",
        "packages",
        "weak",
        "vulnerable",
        "roots",
    ],
    "concentration.csv": [
        "purl",
        "ecosystem",
        "name",
        "version",
        "score",
        "vulns",
        "roots",
        "cumulative_roots",
        "share",
        "cumulative_share",
    ],
}

MISSING = ""


def _csv_value(value: Any) -> Any:
    if value is None:
        return MISSING
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return ";".join(str(item) for item in value)
    return value


def write_csv(path: Path, rows: Iterable[dict[str, Any]], columns: list[str]) -> None:
    ensure_dir(path.parent)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({column: _csv_value(row.get(column)) for column in columns})


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    ensure_dir(path.parent)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n")


def _md_table(headers: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(cell.replace("|", "\\|") for cell in row) + " |")
    return "\n".join(lines)


def _rate(value: float | None) -> str:
    return "—" if value is None else f"{value * 100:.1f}%"


def _ci(item: dict[str, Any]) -> str:
    if item.get("ci_low") is None or item.get("ci_high") is None:
        return "—"
    return f"{item['ci_low'] * 100:.0f}–{item['ci_high'] * 100:.0f}%"


def render_markdown(dataset: dict[str, Any], analysis: dict[str, Any]) -> str:
    summary = analysis["summary"]
    thresholds = summary["thresholds"]
    run = dataset.get("run", {})
    config = dataset.get("config", {})
    ecosystems = analysis["ecosystems"]
    checks = analysis["checks"]
    roots = analysis["roots"]
    shared_weak = analysis["shared_weak"]
    bands = analysis["bands"]
    concentration = analysis["concentration"]
    missing = analysis["missing"]
    depths = analysis["depths"]
    threshold_rows = analysis["thresholds"]
    min_applicable = summary.get("checks_min_applicable", 10)
    report_checks = [item for item in checks if item["applicable"] >= min_applicable]

    lines: list[str] = []
    lines.append("# Inherited supply-chain risk: a reproducible pilot")
    lines.append("")
    lines.append(
        "This report is generated by `bearpipe`. It measures risk that a project inherits "
        "from its resolved dependency graph rather than risk it declares about itself."
    )
    lines.append("")
    lines.append("## Scope")
    lines.append("")
    lines.append(f"- Run: `{run.get('run_id', 'unknown')}` at {summary.get('generated_at')}")
    lines.append(f"- Config: `{config.get('name')}` — {config.get('description', '')}")
    lines.append(f"- Thresholds: low Scorecard score < {fmt_score(thresholds['low_score'])}, good >= {fmt_score(thresholds['good_score'])}")
    lines.append(f"- Roots: {summary['roots']} across {', '.join(summary['ecosystems'])}")
    lines.append(f"- Dependency observations: {summary['dependencies']} (unique package versions: {len(analysis['packages'])})")
    lines.append(
        f"- Scorecard coverage: {summary['known_scores']} of {summary['dependencies']} dependency observations "
        f"({_rate(summary['known_scores'] / summary['dependencies'] if summary['dependencies'] else None)}) "
        "have a known overall score"
    )
    lines.append(
        f"- Scorecard snapshots: {summary.get('repos_with_result', 0)} repositories with a result"
        + (
            f", dated {summary['scorecard_date_min'][:10]} to {summary['scorecard_date_max'][:10]}"
            if summary.get("scorecard_date_min")
            else ""
        )
    )
    if summary.get("scorecard_sources"):
        sources = ", ".join(f"{count} from {name}" for name, count in summary["scorecard_sources"].items())
        lines.append(f"- Scorecard sources: {sources}")
    lines.append("")
    lines.append("## What the pilot found")
    lines.append("")
    lines.append(
        f"- **Inherited, not declared.** {summary['weak']} of {summary['dependencies']} dependency observations "
        f"({_rate(summary['weak_rate'])}) carry a low Scorecard score or a public OSV advisory. "
        f"{summary['roots_with_weak']} of {summary['roots']} roots contain at least one such dependency."
    )
    lines.append(
        f"- **Hidden below the surface.** {summary['hidden_weak']} weak observations "
        f"({_rate(summary['hidden_weak_rate'])}) sit at depth 2 or deeper. "
        f"{summary['roots_with_hidden_weak']} of {summary['roots']} roots have at least one hidden weak dependency."
    )
    if summary.get("good_roots"):
        lines.append(
            f"- **Good roots, risky trees.** {summary['good_roots_with_weak']} of {summary['good_roots']} roots "
            f"with a good overall score (>= {fmt_score(thresholds['good_score'])}) still contain at least one weak "
            f"dependency; {summary['good_roots_with_hidden_weak']} contain a hidden one. A healthy root score "
            "does not describe the tree below it."
        )
    if summary["direct_rate"] is not None:
        lines.append(
            f"- **Direct dependencies are not the whole story.** {summary['direct_weak']} of "
            f"{sum(row['direct'] for row in roots)} direct dependency observations are weak "
            f"({_rate(summary['direct_rate'])}); the rest of the inherited risk appears only transitively."
        )
    lines.append(
        f"- **Unknown is not safe.** {summary['unknown_scores']} of {summary['dependencies']} dependency observations "
        f"({_rate(summary['unknown_rate'])}) have no Scorecard score. These are reported as unknown, never as passing."
    )
    lines.append(
        f"- **Shared weak packages.** {summary['shared_weak_packages']} weak package versions appear in more than one root tree; "
        f"the most widely shared weak version appears in {shared_weak[0]['roots'] if shared_weak else 0} roots."
    )
    lines.append("")

    lines.append("## Question 1: where are the common check gaps?")
    lines.append("")
    lines.append(
        "Prevalence is computed over repositories with a Scorecard result. A repository where a check is "
        "not applicable counts as unknown, not as passing. Intervals are Wilson 95% intervals and widen "
        "quickly at this sample size."
    )
    lines.append("")
    rows = []
    for item in report_checks[:10]:
        rows.append(
            [
                item["label"],
                str(item["applicable"]),
                str(item["low"]),
                _rate(item["low_rate"]),
                _ci(item),
                str(item["unknown"]),
            ]
        )
    lines.append(_md_table(["Check", "Applicable repos", "Below threshold", "Rate", "95% CI", "Unknown"], rows))
    lines.append("")
    lines.append(
        "Read this as a description of this pilot's repositories, not as an ecosystem-wide estimate. "
        "The sample is small and curated; the confidence intervals are shown to make that visible. "
        f"Checks with fewer than {min_applicable} applicable repositories are excluded here "
        f"({summary.get('checks_excluded_small_denominator', 0)} excluded) and remain in the CSV. "
        "CII-Best-Practices and Signed-Releases depend on badge or attestation adoption, so a low rate "
        "often means the badge is absent, not that the project is insecure."
    )
    lines.append("")

    lines.append("## Question 2: how much risk is hidden in the tree?")
    lines.append("")
    rows = []
    for row in ecosystems:
        rows.append(
            [
                row["ecosystem"],
                str(row["roots"]),
                str(row["dependencies"]),
                str(row["known_scores"]),
                str(row["unknown_scores"]),
                str(row["low_scores"]),
                str(row["vulnerable"]),
                str(row["hidden_weak"]),
                f"{row['roots_with_hidden_weak']}/{row['roots']}",
            ]
        )
    lines.append(
        _md_table(
            ["Ecosystem", "Roots", "Deps", "Scored", "Unknown", "Low", "Vulnerable", "Hidden weak", "Roots with hidden weak"],
            rows,
        )
    )
    lines.append("")
    lines.append("Root-level detail is in `roots.csv`; every dependency observation is in `observations.jsonl`.")
    lines.append("")
    lines.append("### Depth profile")
    lines.append("")
    rollup: dict[int, dict[str, int]] = {}
    for row in depths:
        bucket = rollup.setdefault(row["depth"], {"observations": 0, "weak": 0, "unknown": 0})
        bucket["observations"] += row["observations"]
        bucket["weak"] += row["weak"]
        bucket["unknown"] += row["unknown"]
    depth_table = []
    for depth in sorted(rollup):
        values = rollup[depth]
        depth_table.append(
            [
                str(depth),
                str(values["observations"]),
                str(values["weak"]),
                _rate(values["weak"] / values["observations"] if values["observations"] else None),
                str(values["unknown"]),
            ]
        )
    lines.append(_md_table(["Depth", "Observations", "Weak", "Weak rate", "Unknown score"], depth_table))
    lines.append("")
    lines.append(
        "Depth is the shortest path from the root. Hidden risk is the share that only appears at depth 2 or deeper."
    )
    lines.append("")

    lines.append("## Question 3: which weak packages are shared?")
    lines.append("")
    if shared_weak:
        rows = []
        for row in shared_weak[:10]:
            rows.append(
                [
                    f"`{row['name']}@{row['version']}`",
                    row["ecosystem"],
                    fmt_score(row["score"]),
                    str(row["vulns"]),
                    str(row["roots"]),
                    ", ".join(root.split("/")[-1].split("@")[0] for root in row["root_list"][:4])
                    + ("…" if len(row["root_list"]) > 4 else ""),
                ]
            )
        lines.append(
            _md_table(["Package", "Ecosystem", "Score", "Advisories", "Roots", "Example roots"], rows)
        )
    else:
        lines.append("No weak package version appears in more than one root in this run.")
    lines.append("")
    lines.append(
        "Sharing is counted per root dependency tree. The same version reached through two paths in one "
        "tree counts once; that is deliberate, because one upgrade can address both paths."
    )
    lines.append("")
    lines.append("### Concentration of shared weakness")
    lines.append("")
    if concentration:
        lines.append(
            f"The top 10 shared weak packages account for {_rate(summary.get('top10_shared_weak_share'))} "
            f"of the {summary.get('shared_weak_root_edges', 0)} shared-root weak exposures. "
            "A small set of upgrades would reach many trees."
        )
        lines.append("")
        rows = [
            [
                f"`{row['name']}@{row['version']}`",
                row["ecosystem"],
                fmt_score(row["score"]),
                str(row["roots"]),
                _rate(row["cumulative_share"]),
            ]
            for row in concentration[:8]
        ]
        lines.append(_md_table(["Package", "Ecosystem", "Score", "Roots", "Cumulative share"], rows))
    else:
        lines.append("No weak package is shared between roots in this run.")
    lines.append("")
    lines.append("### Risk bands")
    lines.append("")
    lines.append(
        "Bands are descriptive buckets over unique package versions, not statistical boundaries. "
        "Unknown is kept separate and is never counted as healthy."
    )
    lines.append("")
    rows = [
        [
            row["label"],
            str(row["packages"]),
            str(row["weak"]),
            str(row["vulnerable"]),
            str(row["roots"]),
        ]
        for row in bands
    ]
    lines.append(_md_table(["Band", "Package versions", "Weak", "Vulnerable", "Root reach"], rows))
    lines.append("")

    lines.append("## Threshold sensitivity")
    lines.append("")
    lines.append(
        "The low-score cut-off is a design choice, so the result is shown across a grid. "
        "`low` counts only Scorecard scores below the cut-off; `weak` also includes public advisories, "
        "which do not move with the threshold."
    )
    lines.append("")
    threshold_table = [
        [
            fmt_score(row["threshold"]),
            str(row["low_observations"]),
            _rate(row["low_rate"]),
            str(row["weak_observations"]),
            _rate(row["weak_rate"]),
        ]
        for row in threshold_rows
    ]
    lines.append(_md_table(["Low cut-off", "Low observations", "Low rate", "Weak observations", "Weak rate"], threshold_table))
    lines.append("")
    lines.append(
        f"The configured cut-off is {fmt_score(thresholds['low_score'])}. Absolute counts move with the cut-off; "
        "the per-package CSVs keep the underlying scores so any reader can recompute a ranking at a different threshold."
    )
    lines.append("")

    lines.append("## Data sources and method")
    lines.append("")
    lines.append("| Stage | Source | What it contributes |")
    lines.append("| --- | --- | --- |")
    lines.append("| Resolved graph | deps.dev v3 `:dependencies` | nodes, edges, depth, resolved versions |")
    lines.append("| Project mapping | deps.dev `relatedProjects` with `SOURCE_REPO` | package version to source repository |")
    lines.append("| Check scores | OpenSSF Scorecard API, deps.dev fallback | overall score and per-check scores |")
    lines.append("| Advisories | OSV `/v1/querybatch` and `/v1/query` | public advisory IDs and metadata |")
    lines.append("")
    lines.append(
        "Graphs are traversed breadth-first from the root. Depth is the shortest path from the root. "
        f"The run caps depth at {config.get('settings', {}).get('max_depth')} and nodes at "
        f"{config.get('settings', {}).get('max_nodes_per_root')} per root; `truncated` records whether "
        "either cap changed the result."
    )
    lines.append("")
    lines.append("## Missing data and fairness")
    lines.append("")
    if missing:
        reason_labels = {
            "no_source_repo": "No source repository in deps.dev",
            "ambiguous_source_repo": "Multiple source repositories",
            "scorecard_unavailable": "No Scorecard result for the repository",
            "score_not_reported": "Scorecard result without an overall score",
            "other": "Other",
        }
        missing_totals: dict[str, int] = {}
        for row in missing:
            missing_totals[row["reason"]] = missing_totals.get(row["reason"], 0) + row["observations"]
        rows = [
            [reason_labels.get(reason, reason), str(count)]
            for reason, count in sorted(missing_totals.items(), key=lambda item: -item[1])
        ]
        lines.append(_md_table(["Why a score is unknown", "Dependency observations"], rows))
        lines.append("")
    lines.append("- A missing Scorecard score is `unknown`, not zero and not passing.")
    lines.append("- Repositories that cannot be mapped unambiguously are reported as unmapped or ambiguous; no guess is made.")
    lines.append("- OSV matches are public advisories, not proof that the vulnerable code path is reachable or exploitable.")
    lines.append("- Low-score counts describe project hygiene signals; they are not accusations about maintainers.")
    lines.append("- The sample is curated, not random. Results describe this pilot and cannot be generalized to an ecosystem.")
    lines.append("")
    lines.append("## Reproduce")
    lines.append("")
    lines.append("```bash")
    lines.append("python3 -m venv .venv && . .venv/bin/activate")
    lines.append("pip install -e '.[dev]'")
    config_source = run.get("config_source") or f"config/{config.get('name', 'sample')}.json"
    lines.append(f"bearpipe collect --config {config_source} --out data/run")
    lines.append("bearpipe analyze --data data/run")
    lines.append("pytest")
    lines.append("```")
    lines.append("")
    return "\n".join(lines) + "\n"


def _html_table(headers: list[str], rows: list[list[str]]) -> str:
    head = "".join(f"<th>{html.escape(header)}</th>" for header in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{html.escape(cell)}</td>" for cell in row) + "</tr>" for row in rows
    )
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def _md_to_html(markdown_text: str, title: str) -> str:
    """Minimal, dependency-free Markdown renderer for the generated report.

    Supports the subset the report emits: headings, bullets, pipe tables,
    fenced code blocks, bold, inline code, and paragraphs.
    """
    lines = markdown_text.splitlines()
    out: list[str] = []
    in_code = False
    table: list[str] = []

    def flush_table() -> None:
        if not table:
            return
        rows = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in table]
        if len(rows) >= 2 and set(rows[1][0]) <= {"-"}:
            headers = rows[0]
            body = rows[2:]
        else:
            headers = rows[0]
            body = rows[1:]
        out.append(_html_table(headers, body))
        table.clear()

    def inline(text: str) -> str:
        parts = text.split("`")
        rendered = []
        for index, part in enumerate(parts):
            escaped = html.escape(part)
            if index % 2 == 1:
                rendered.append(f"<code>{escaped}</code>")
            else:
                escaped = escaped.replace("**", "\x00")
                pieces = escaped.split("\x00")
                escaped = "".join(
                    f"<strong>{piece}</strong>" if idx % 2 == 1 else piece
                    for idx, piece in enumerate(pieces)
                )
                rendered.append(escaped)
        return "".join(rendered)

    index = 0
    while index < len(lines):
        line = lines[index]
        if line.startswith("```"):
            flush_table()
            if in_code:
                out.append("</code></pre>")
            else:
                out.append("<pre><code>")
            in_code = not in_code
            index += 1
            continue
        if in_code:
            out.append(html.escape(line))
            index += 1
            continue
        if line.startswith("|"):
            table.append(line)
            index += 1
            continue
        flush_table()
        stripped = line.strip()
        if not stripped:
            out.append("")
        elif stripped.startswith("### "):
            out.append(f"<h3>{inline(stripped[4:])}</h3>")
        elif stripped.startswith("## "):
            out.append(f"<h2>{inline(stripped[3:])}</h2>")
        elif stripped.startswith("# "):
            out.append(f"<h1>{inline(stripped[2:])}</h1>")
        elif stripped.startswith("- "):
            out.append(f"<li>{inline(stripped[2:])}</li>")
        else:
            out.append(f"<p>{inline(stripped)}</p>")
        index += 1
    flush_table()

    body = "\n".join(item for item in out if item != "")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
  :root {{ color-scheme: light dark; }}
  body {{ font: 16px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; max-width: 58rem; margin: 2rem auto; padding: 0 1.2rem; }}
  h1 {{ font-size: 1.9rem; line-height: 1.2; }}
  h2 {{ margin-top: 2.2rem; border-top: 1px solid #8884; padding-top: 1.2rem; }}
  table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; font-size: 0.92rem; }}
  th, td {{ border: 1px solid #8884; padding: 0.45rem 0.55rem; text-align: left; vertical-align: top; }}
  th {{ background: #8881; }}
  code {{ background: #8881; padding: 0.1rem 0.3rem; border-radius: 3px; font-size: 0.9em; }}
  pre {{ background: #8881; padding: 1rem; overflow-x: auto; border-radius: 6px; }}
  li {{ margin: 0.3rem 0; }}
</style>
</head>
<body>
{body}
</body>
</html>
"""


def write_outputs(dataset: dict[str, Any], analysis: dict[str, Any], out_dir: Path) -> dict[str, Any]:
    ensure_dir(out_dir)
    tables_dir = ensure_dir(out_dir / "tables")

    for name, columns in CSV_SCHEMAS.items():
        source = {
            "ecosystem_summary.csv": analysis["ecosystems"],
            "roots.csv": analysis["roots"],
            "packages.csv": analysis["packages"],
            "shared_packages.csv": analysis["shared"],
            "check_prevalence.csv": analysis["checks"],
            "check_prevalence_by_ecosystem.csv": analysis["checks_by_ecosystem"],
            "depth_distribution.csv": analysis["depths"],
            "missing_data.csv": analysis["missing"],
            "threshold_sensitivity.csv": analysis["thresholds"],
            "risk_bands.csv": analysis["bands"],
            "concentration.csv": analysis["concentration"],
        }[name]
        write_csv(tables_dir / name, source, columns)

    write_jsonl(out_dir / "observations.jsonl", analysis["observations"])
    write_json(out_dir / "summary.json", analysis["summary"])

    markdown = render_markdown(dataset, analysis)
    (out_dir / "report.md").write_text(markdown, encoding="utf-8")
    (out_dir / "report.html").write_text(
        _md_to_html(markdown, "Inherited supply-chain risk pilot"),
        encoding="utf-8",
    )
    (out_dir / "dashboard.html").write_text(
        render_dashboard(dataset, analysis),
        encoding="utf-8",
    )

    run = dict(dataset.get("run", {}))
    run["analysis"] = {
        "tool": "bearpipe",
        "thresholds": analysis["summary"]["thresholds"],
        "dataset_sha256": sha256_json(dataset),
    }
    write_json(out_dir / "run_metadata.json", run)

    files = sorted(
        path
        for path in out_dir.rglob("*")
        if path.is_file() and path.name != "manifest.json" and "cache" not in path.parts
    )
    manifest = {
        "files": [
            {
                "path": str(path.relative_to(out_dir)),
                "bytes": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
            for path in files
        ]
    }
    write_json(out_dir / "manifest.json", manifest)
    return manifest
