from __future__ import annotations

import csv
import json

from bearpipe.analysis import analyze
from bearpipe.outputs import CSV_SCHEMAS, write_outputs
from bearpipe.util import read_json


def test_write_outputs_creates_expected_files(tmp_path, make_dataset) -> None:
    dataset = make_dataset
    analysis = analyze(dataset)
    cache = tmp_path / "cache" / "ignored.json"
    cache.parent.mkdir(parents=True)
    cache.write_text("{}", encoding="utf-8")

    manifest = write_outputs(dataset, analysis, tmp_path)

    for name in (
        "observations.jsonl",
        "summary.json",
        "run_metadata.json",
        "report.md",
        "report.html",
        "dashboard.html",
        "manifest.json",
    ):
        assert (tmp_path / name).exists(), name

    for name in CSV_SCHEMAS:
        path = tmp_path / "tables" / name
        assert path.exists(), name
        with path.open(encoding="utf-8") as handle:
            rows = list(csv.reader(handle))
        assert rows[0] == CSV_SCHEMAS[name]

    paths = [item["path"] for item in manifest["files"]]
    assert "tables/packages.csv" in paths
    assert not any(path.startswith("cache/") for path in paths)


def test_manifest_hashes_are_consistent(tmp_path, make_dataset) -> None:
    dataset = make_dataset
    analysis = analyze(dataset)
    write_outputs(dataset, analysis, tmp_path)
    manifest = read_json(tmp_path / "manifest.json")
    for item in manifest["files"]:
        assert item["bytes"] == (tmp_path / item["path"]).stat().st_size


def test_report_contains_three_questions(tmp_path, make_dataset) -> None:
    dataset = make_dataset
    write_outputs(dataset, analyze(dataset), tmp_path)
    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "Question 1" in report
    assert "Question 2" in report
    assert "Question 3" in report
    assert "Unknown is not safe" in report
    assert "Risk bands" in report
    assert "Concentration of shared weakness" in report
    html = (tmp_path / "report.html").read_text(encoding="utf-8")
    assert "<table>" in html
    assert "Question 2" in html


def test_summary_json_is_serializable(tmp_path, make_dataset) -> None:
    dataset = make_dataset
    write_outputs(dataset, analyze(dataset), tmp_path)
    summary = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))
    assert summary["roots"] == 2
    assert summary["thresholds"] == {"low_score": 5.0, "good_score": 7.0}
