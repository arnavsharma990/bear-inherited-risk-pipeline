from __future__ import annotations

from bearpipe.analysis import analyze, wilson_interval


def test_wilson_interval_bounds() -> None:
    low, high = wilson_interval(0, 10)
    assert low == 0
    assert 0 < high < 0.35
    low, high = wilson_interval(10, 10)
    assert high == 1
    assert low > 0.65
    assert wilson_interval(0, 0) == (None, None)


def test_analysis_counts(make_dataset) -> None:
    result = analyze(make_dataset, low_score=5.0, good_score=7.0)
    summary = result["summary"]

    assert summary["roots"] == 2
    assert summary["dependencies"] == 6
    assert summary["known_scores"] == 5
    assert summary["unknown_scores"] == 1
    assert summary["low_scores"] == 4
    assert summary["vulnerable"] == 2
    assert summary["weak"] == 4
    assert summary["hidden_weak"] == 2
    assert summary["direct_weak"] == 2
    assert summary["roots_with_weak"] == 2
    assert summary["roots_with_hidden_weak"] == 2
    assert summary["unknown_rate"] == 1 / 6


def test_analysis_shared_packages(make_dataset) -> None:
    result = analyze(make_dataset)
    shared = result["shared"]
    assert len(shared) == 1
    assert shared[0]["name"] == "trans-weak"
    assert shared[0]["roots"] == 2
    assert shared[0]["hidden"] is True
    assert result["shared_weak"] == shared


def test_analysis_check_prevalence_uses_repo_denominator(make_dataset) -> None:
    result = analyze(make_dataset)
    checks = {item["check"]: item for item in result["checks"]}

    code_review = checks["Code-Review"]
    assert code_review["repos_with_result"] == 5
    assert code_review["applicable"] == 5
    assert code_review["low"] == 2
    assert code_review["unknown"] == 0
    assert code_review["ci_low"] is not None

    sast = checks["SAST"]
    assert sast["applicable"] == 2
    assert sast["unknown"] == 3
    assert sast["low"] == 1
    assert sast["low_rate"] == 0.5


def test_analysis_ecosystem_rows(make_dataset) -> None:
    result = analyze(make_dataset)
    rows = {row["ecosystem"]: row for row in result["ecosystems"]}
    assert set(rows) == {"npm", "PyPI"}
    assert rows["npm"]["roots"] == 1
    assert rows["npm"]["dependencies"] == 3
    assert rows["PyPI"]["unknown_scores"] == 1


def test_analysis_missing_reasons_and_depths(make_dataset) -> None:
    result = analyze(make_dataset)
    assert {"ecosystem": "PyPI", "reason": "no_source_repo", "observations": 1} in result["missing"]
    depth_pairs = {(row["ecosystem"], row["depth"]): row for row in result["depths"]}
    assert depth_pairs[("npm", 1)]["observations"] == 2
    assert depth_pairs[("npm", 2)]["weak"] == 1
    assert depth_pairs[("PyPI", 2)]["unknown"] == 1


def test_analysis_threshold_grid(make_dataset) -> None:
    result = analyze(make_dataset)
    rows = {row["threshold"]: row for row in result["thresholds"]}
    assert rows[5.0]["low_observations"] == 4
    assert rows[5.0]["weak_observations"] == 4
    assert rows[3.0]["low_observations"] == 0
    assert result["summary"]["checks_excluded_small_denominator"] == 3


def test_package_rows_explain_missing_scores(make_dataset) -> None:
    result = analyze(make_dataset)
    packages = {row["purl"]: row for row in result["packages"]}
    unknown = packages["pkg:pypi/unknown@1.0.0"]
    assert unknown["missing_reason"] == "no_source_repo"
    assert unknown["repo_status"] == "unknown"
    assert packages["pkg:npm/clean@1.0.0"]["missing_reason"] is None


def test_risk_bands_cover_every_package(make_dataset) -> None:
    result = analyze(make_dataset)
    bands = {row["band"]: row for row in result["bands"]}
    assert sum(row["packages"] for row in result["bands"]) == len(result["packages"])
    assert bands["unknown"]["packages"] == 1
    assert bands["low"]["packages"] == 3
    assert result["summary"]["risk_bands"]["unknown"] == 1


def test_concentration_is_cumulative(make_dataset) -> None:
    result = analyze(make_dataset)
    concentration = result["concentration"]
    assert concentration
    assert concentration[-1]["cumulative_share"] == 1.0
    assert concentration[0]["purl"] == "pkg:npm/trans-weak@2.0.0"
    assert result["summary"]["shared_weak_root_edges"] == 2

