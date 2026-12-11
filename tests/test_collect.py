from __future__ import annotations

from bearpipe import collect as collect_module
from bearpipe.collect import collect
from bearpipe.config import validate_config


def _graph() -> dict:
    return {
        "status": "ok",
        "error": None,
        "nodes": [
            {
                "versionKey": {"system": "NPM", "name": "a", "version": "1.0.0"},
                "relation": "SELF",
            },
            {
                "versionKey": {"system": "NPM", "name": "b", "version": "1.0.0"},
                "relation": "DIRECT",
            },
            {
                "versionKey": {"system": "NPM", "name": "c", "version": "1.0.0"},
                "relation": "DIRECT",
            },
            {
                "versionKey": {"system": "NPM", "name": "d", "version": "1.0.0"},
                "relation": "INDIRECT",
            },
        ],
        "edges": [
            {"fromNode": 0, "toNode": 1, "requirement": "^1"},
            {"fromNode": 0, "toNode": 2, "requirement": "^1"},
            {"fromNode": 1, "toNode": 3, "requirement": "^2"},
        ],
    }


def _version(client, system, name, version):
    repos = {
        "a": ["github.com/a/a"],
        "b": ["github.com/b/b"],
        "c": ["github.com/c/c", "github.com/c2/c2"],
        "d": [],
    }[name]
    return {
        "status": "ok",
        "error": None,
        "related_repos": repos,
        "advisory_ids": ["GHSA-b"] if name == "b" else [],
        "published_at": "2026-01-01T00:00:00Z",
        "is_deprecated": False,
    }


def _card(client, repo):
    score = {"github.com/a/a": 8.0, "github.com/b/b": 4.0}[repo]
    return {
        "status": "ok",
        "source": "scorecard_api",
        "repo": repo,
        "score": score,
        "date": "2026-01-01",
        "commit": "abc",
        "version": "v5",
        "checks": {"Code-Review": {"score": score, "reason": ""}},
        "error": None,
    }


def _osv(client, packages, batch_size=100):
    return {
        f"{package['system']}:{package['name']}@{package['version']}": {
            "status": "ok",
            "ids": ["GHSA-osv-b"] if package["name"] == "b" else [],
            "vulns": [],
            "error": None,
        }
        for package in packages
    }


def test_collect_builds_a_dataset(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(collect_module, "fetch_dependencies", lambda *args: _graph())
    monkeypatch.setattr(collect_module, "fetch_version", _version)
    monkeypatch.setattr(collect_module, "fetch_card", _card)
    monkeypatch.setattr(collect_module, "query_batch", _osv)

    config = validate_config(
        {
            "name": "collect-test",
            "roots": [{"system": "npm", "name": "a", "version": "1.0.0"}],
            "settings": {"max_depth": 2},
        }
    )
    dataset = collect(config, tmp_path, config_source="config/test.json")

    assert dataset["schema_version"] == "1.0"
    assert dataset["run"]["config_source"] == "config/test.json"
    root = dataset["roots"][0]
    assert root["status"] == "ok"
    assert root["root_score"] == 8.0
    assert root["root_repo"]["repo"] == "github.com/a/a"
    assert root["graph"]["raw_nodes"] == 4
    assert root["graph"]["selected_nodes"] == 4
    assert root["graph"]["max_observed_depth"] == 2
    assert root["graph"]["truncated"] is False

    nodes = {node["name"]: node for node in root["graph"]["nodes"]}
    assert nodes["b"]["depth"] == 1
    assert nodes["d"]["depth"] == 2
    assert nodes["c"]["repo"]["status"] == "ambiguous"
    assert nodes["c"]["score"] is None
    assert nodes["d"]["repo"]["status"] == "unknown"

    assert nodes["b"]["osv"]["discrepancy"] is True
    assert nodes["b"]["osv"]["ids_union"] == ["GHSA-b", "GHSA-osv-b"]

    assert root["stats"]["dependencies"] == 3
    assert root["stats"]["direct"] == 2
    assert root["stats"]["transitive"] == 1
    assert root["stats"]["known_scores"] == 1
    assert root["stats"]["unknown_scores"] == 2
    assert root["stats"]["weak"] == 1
    assert root["stats"]["vulnerable"] == 1

    assert set(dataset["repos"]) == {"github.com/a/a", "github.com/b/b"}
    assert [item["name"] for item in dataset["version_meta"]] == ["a", "b", "c", "d"]
    assert (tmp_path / "dataset.json").exists()


def test_collect_reports_unsupported_graph_systems(tmp_path) -> None:
    config = validate_config(
        {"roots": [{"system": "GO", "name": "example.com/x", "version": "v1.0.0"}]}
    )
    dataset = collect(config, tmp_path)
    root = dataset["roots"][0]
    assert root["status"] == "error"
    assert "resolved dependency graph" in root["error"]
    assert root["graph"]["nodes"] == []


def test_collect_records_truncation(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(collect_module, "fetch_dependencies", lambda *args: _graph())
    monkeypatch.setattr(collect_module, "fetch_version", _version)
    monkeypatch.setattr(collect_module, "fetch_card", _card)
    monkeypatch.setattr(collect_module, "query_batch", _osv)

    config = validate_config(
        {
            "roots": [{"system": "NPM", "name": "a", "version": "1.0.0"}],
            "settings": {"max_depth": 1},
        }
    )
    root = collect(config, tmp_path)["roots"][0]
    assert root["graph"]["truncated"] is True
    assert root["graph"]["truncation_reasons"] == ["max_depth"]
    assert all(node["depth"] <= 1 for node in root["graph"]["nodes"])
