from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .analysis import analyze
from .collect import collect
from .config import ConfigError, load_config
from .dashboard import render_dashboard
from .outputs import write_outputs
from .sample import deterministic_sample
from .sbom import compare, load_sbom, write_cyclonedx
from .util import read_json, write_json


def _load_dataset(path: Path) -> dict[str, Any]:
    dataset_path = path / "dataset.json" if path.is_dir() else path
    if not dataset_path.exists():
        raise SystemExit(f"dataset not found: {dataset_path}")
    return read_json(dataset_path)


def _root(dataset: dict[str, Any], value: str) -> dict[str, Any]:
    for root in dataset.get("roots", []):
        if root.get("root_purl") == value:
            return root
    raise SystemExit(f"root not found in dataset: {value}")


def cmd_collect(args: argparse.Namespace) -> int:
    config = load_config(Path(args.config))
    collect(config, Path(args.out), refresh=args.refresh, offline=args.offline, config_source=args.config)
    return 0


def cmd_analyze(args: argparse.Namespace) -> int:
    data_dir = Path(args.data)
    dataset = _load_dataset(data_dir)
    settings = dataset.get("config", {}).get("settings", {})
    low = args.low_score if args.low_score is not None else float(settings.get("low_score", 5.0))
    good = args.good_score if args.good_score is not None else float(settings.get("good_score", 7.0))
    result = analyze(dataset, low_score=low, good_score=good)
    write_outputs(dataset, result, data_dir)
    print(json.dumps(result["summary"], indent=2))
    return 0


def cmd_dashboard(args: argparse.Namespace) -> int:
    data_dir = Path(args.data)
    dataset = _load_dataset(data_dir)
    settings = dataset.get("config", {}).get("settings", {})
    result = analyze(
        dataset,
        low_score=args.low_score if args.low_score is not None else float(settings.get("low_score", 5.0)),
        good_score=args.good_score if args.good_score is not None else float(settings.get("good_score", 7.0)),
    )
    out = Path(args.out) if args.out else data_dir / "dashboard.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_dashboard(dataset, result), encoding="utf-8")
    print(f"wrote {out}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    config = load_config(Path(args.config))
    out_dir = Path(args.out)
    collect(config, out_dir, refresh=args.refresh, offline=args.offline, config_source=args.config)
    dataset = _load_dataset(out_dir)
    result = analyze(
        dataset,
        low_score=float(config["settings"]["low_score"]),
        good_score=float(config["settings"]["good_score"]),
    )
    write_outputs(dataset, result, out_dir)
    print(json.dumps(result["summary"], indent=2))
    return 0


def cmd_sample(args: argparse.Namespace) -> int:
    candidates = read_json(Path(args.candidates))
    sample = deterministic_sample(
        candidates.get("candidates", []),
        per_ecosystem=args.per_ecosystem,
        seed=args.seed,
        name=args.name,
    )
    write_json(Path(args.out), sample)
    print(f"wrote {args.out} with {len(sample['roots'])} roots")
    return 0


def cmd_sbom(args: argparse.Namespace) -> int:
    dataset = _load_dataset(Path(args.data))
    root = _root(dataset, args.root)
    packages = load_sbom(Path(args.sbom))
    result = compare(root, packages)
    print(json.dumps(result, indent=2))
    if args.out:
        write_json(Path(args.out), result)
    return 0


def cmd_guac(args: argparse.Namespace) -> int:
    dataset = _load_dataset(Path(args.data))
    root = _root(dataset, args.root)
    write_cyclonedx(root, Path(args.out), tool_version=__version__)
    print(f"wrote CycloneDX {args.out}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bearpipe",
        description="Reproducible inherited supply-chain risk analysis for OpenSSF BEAR.",
    )
    parser.add_argument("--version", action="version", version=f"bearpipe {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    collect_parser = sub.add_parser("collect", help="collect graphs, Scorecard and OSV data")
    collect_parser.add_argument("--config", required=True)
    collect_parser.add_argument("--out", required=True)
    collect_parser.add_argument("--refresh", action="store_true", help="ignore the cache")
    collect_parser.add_argument("--offline", action="store_true", help="use the cache only")
    collect_parser.set_defaults(func=cmd_collect)

    analyze_parser = sub.add_parser("analyze", help="analyze a collected dataset")
    analyze_parser.add_argument("--data", required=True)
    analyze_parser.add_argument("--low-score", type=float, default=None)
    analyze_parser.add_argument("--good-score", type=float, default=None)
    analyze_parser.set_defaults(func=cmd_analyze)

    dashboard_parser = sub.add_parser("dashboard", help="regenerate the interactive dashboard")
    dashboard_parser.add_argument("--data", required=True)
    dashboard_parser.add_argument("--out", default=None)
    dashboard_parser.add_argument("--low-score", type=float, default=None)
    dashboard_parser.add_argument("--good-score", type=float, default=None)
    dashboard_parser.set_defaults(func=cmd_dashboard)

    run_parser = sub.add_parser("run", help="collect and analyze in one step")
    run_parser.add_argument("--config", required=True)
    run_parser.add_argument("--out", required=True)
    run_parser.add_argument("--refresh", action="store_true")
    run_parser.add_argument("--offline", action="store_true")
    run_parser.set_defaults(func=cmd_run)

    sample_parser = sub.add_parser("sample", help="build a deterministic convenience sample")
    sample_parser.add_argument("--candidates", required=True)
    sample_parser.add_argument("--per-ecosystem", type=int, default=2)
    sample_parser.add_argument("--seed", default="bear")
    sample_parser.add_argument("--name", default="generated-sample")
    sample_parser.add_argument("--out", required=True)
    sample_parser.set_defaults(func=cmd_sample)

    sbom_parser = sub.add_parser("sbom", help="compare a Syft SBOM with a collected graph")
    sbom_parser.add_argument("--data", required=True)
    sbom_parser.add_argument("--root", required=True)
    sbom_parser.add_argument("--sbom", required=True)
    sbom_parser.add_argument("--out", default=None)
    sbom_parser.set_defaults(func=cmd_sbom)

    guac_parser = sub.add_parser("guac", help="export a CycloneDX document for GUAC")
    guac_parser.add_argument("--data", required=True)
    guac_parser.add_argument("--root", required=True)
    guac_parser.add_argument("--out", required=True)
    guac_parser.set_defaults(func=cmd_guac)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ConfigError as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
