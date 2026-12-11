from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .purl import SUPPORTED_GRAPH_SYSTEMS
from .util import read_json, sha256_json

DEFAULT_SETTINGS: dict[str, Any] = {
    "low_score": 5.0,
    "good_score": 7.0,
    "max_depth": 6,
    "max_nodes_per_root": 250,
    "osv_batch_size": 100,
    "workers": 8,
}

_FLOAT_SETTINGS = {"low_score", "good_score"}
_INT_SETTINGS = {
    "max_depth": (1, 100),
    "max_nodes_per_root": (1, 100_000),
    "osv_batch_size": (1, 1000),
    "workers": (1, 64),
}


class ConfigError(ValueError):
    """A configuration file is missing, malformed, or out of range."""


def _require_text(value: Any, field: str, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{where}: {field} must be a non-empty string")
    return value.strip()


def _validate_settings(raw: Any) -> dict[str, Any]:
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ConfigError("settings must be an object")
    unknown = set(raw) - set(DEFAULT_SETTINGS)
    if unknown:
        raise ConfigError(f"unknown setting(s): {', '.join(sorted(unknown))}")

    settings = dict(DEFAULT_SETTINGS)
    settings.update(raw)
    for key in _FLOAT_SETTINGS:
        value = settings[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ConfigError(f"settings.{key} must be a number")
        settings[key] = float(value)
        if not 0.0 <= settings[key] <= 10.0:
            raise ConfigError(f"settings.{key} must be between 0 and 10")
    if settings["low_score"] >= settings["good_score"]:
        raise ConfigError("settings.low_score must be lower than settings.good_score")

    for key, (minimum, maximum) in _INT_SETTINGS.items():
        value = settings[key]
        if isinstance(value, bool) or not isinstance(value, int):
            raise ConfigError(f"settings.{key} must be an integer")
        if not minimum <= value <= maximum:
            raise ConfigError(f"settings.{key} must be between {minimum} and {maximum}")
    return settings


def validate_config(payload: Any) -> dict[str, Any]:
    """Validate and normalize a run configuration.

    The returned object is the canonical form used for collection and hashing:
    systems are upper-case, defaults are filled in, and each root records whether
    deps.dev can return a resolved graph for it.
    """
    if not isinstance(payload, dict):
        raise ConfigError("configuration must be a JSON object")

    roots_raw = payload.get("roots")
    if not isinstance(roots_raw, list) or not roots_raw:
        raise ConfigError("roots must be a non-empty list")

    roots: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    for index, item in enumerate(roots_raw):
        where = f"roots[{index}]"
        if not isinstance(item, dict):
            raise ConfigError(f"{where} must be an object")
        system = _require_text(item.get("system"), "system", where).upper()
        name = _require_text(item.get("name"), "name", where)
        version = _require_text(item.get("version"), "version", where)
        identity = (system, name, version)
        if identity in seen:
            raise ConfigError(f"{where} duplicates {system}:{name}@{version}")
        seen.add(identity)
        roots.append(
            {
                "system": system,
                "name": name,
                "version": version,
                "supported_graph": system in SUPPORTED_GRAPH_SYSTEMS,
            }
        )

    name = payload.get("name", "unnamed-run")
    description = payload.get("description", "")
    if not isinstance(name, str) or not name.strip():
        raise ConfigError("name must be a non-empty string")
    if not isinstance(description, str):
        raise ConfigError("description must be a string")

    return {
        "name": name.strip(),
        "description": description.strip(),
        "roots": roots,
        "settings": _validate_settings(payload.get("settings")),
    }


def config_hash(config: dict[str, Any]) -> str:
    """Stable content hash of a validated configuration."""
    return sha256_json(config)


def load_config(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise ConfigError(f"config not found: {path}")
    try:
        payload = read_json(path)
    except json.JSONDecodeError as exc:
        raise ConfigError(f"config is not valid JSON: {path}: {exc}") from exc
    return validate_config(payload)
