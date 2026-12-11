from __future__ import annotations

import pytest

from bearpipe.config import ConfigError, config_hash, validate_config
from bearpipe.sample import deterministic_sample


def test_validate_config_defaults_and_normalization() -> None:
    config = validate_config(
        {
            "name": "demo",
            "roots": [{"system": "npm", "name": "express", "version": "5.3.0"}],
        }
    )
    assert config["roots"][0]["system"] == "NPM"
    assert config["roots"][0]["supported_graph"] is True
    assert config["settings"]["low_score"] == 5.0
    assert config["settings"]["max_depth"] == 6


def test_validate_config_flags_unsupported_graph_systems() -> None:
    config = validate_config(
        {
            "roots": [
                {"system": "GO", "name": "github.com/gin-gonic/gin", "version": "v1.10.0"},
            ]
        }
    )
    assert config["roots"][0]["supported_graph"] is False


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"roots": []},
        {"roots": [{"system": "NPM", "name": "x"}]},
        {"roots": [{"system": "NPM", "name": "x", "version": "1"}], "settings": {"low_score": 11}},
        {"roots": [{"system": "NPM", "name": "x", "version": "1"}], "settings": {"low_score": 8, "good_score": 7}},
        {"roots": [{"system": "NPM", "name": "x", "version": "1"}], "settings": []},
        {"roots": [{"system": "NPM", "name": "x", "version": "1"}], "settings": {"max_depth": 0}},
        {"roots": [{"system": "NPM", "name": "x", "version": "1"}], "settings": {"osv_batch_size": 0}},
    ],
)
def test_invalid_configs_raise(payload: dict) -> None:
    with pytest.raises(ConfigError):
        validate_config(payload)


def test_config_hash_is_stable() -> None:
    config = validate_config({"roots": [{"system": "NPM", "name": "x", "version": "1"}]})
    assert config_hash(config) == config_hash(config)


def test_committed_pilot_config_loads() -> None:
    from pathlib import Path

    from bearpipe.config import load_config

    path = Path(__file__).resolve().parents[1] / "config" / "pilot-2026-12.json"
    config = load_config(path)
    assert len(config["roots"]) == 8
    assert {root["system"] for root in config["roots"]} == {"NPM", "PYPI", "MAVEN", "CARGO"}
    assert all(root["supported_graph"] for root in config["roots"])


def test_deterministic_sample_is_stable_and_balanced() -> None:
    candidates = [
        {"system": "NPM", "name": "a", "version": "1"},
        {"system": "NPM", "name": "b", "version": "1"},
        {"system": "NPM", "name": "c", "version": "1"},
        {"system": "PYPI", "name": "d", "version": "1"},
        {"system": "PYPI", "name": "e", "version": "1"},
    ]
    first = deterministic_sample(candidates, per_ecosystem=2, seed="fixed")
    second = deterministic_sample(candidates, per_ecosystem=2, seed="fixed")
    assert first == second
    assert len(first["roots"]) == 4
    assert first["description"].startswith("Deterministic hash sample")
