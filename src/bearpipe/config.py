from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .purl import SUPPORTED_GRAPH_SYSTEMS
from .util import sha256_json

DEFAULT_SETTINGS: dict[str, Any] = {
    "low_score": 5.0,
    "good_score": 7.0,
    "max_depth": 6,
    "max_nodes_per_root": 250,
    "osv_batch_size": 100,
    "workers": 8,
}


class ConfigError(ValueError):
    pass


def load_config(path: Path) -> dict[str, Any]:
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ConfigError(f"cannot read config {path}: {exc}") from exc
    return validate_config(config)


def validate_config(config: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(config, dict):
        raise ConfigError("config must be a JSON object")
    roots = config.get("roots")
    if not isinstance(roots, list) or not roots:
        raise ConfigError("config.roots must be a non-empty list")

    normalized_roots = []
    for index, root in enumerate(roots):
        if not isinstance(root, dict):
            raise ConfigError(f"roots[{index}] must be an object")
        system = str(root.get("system", "")).strip().upper()
        name = str(root.get("name", "")).strip()
        version = str(root.get("version", "")).strip()
        if not system or not name or not version:
            raise ConfigError(f"roots[{index}] needs system, name and version")
        normalized_roots.append(
            {
                "system": system,
                "name": name,
                "version": version,
                "supported_graph": system in SUPPORTED_GRAPH_SYSTEMS,
            }
        )

    settings = dict(DEFAULT_SETTINGS)
    raw_settings = config.get("settings")
    if raw_settings is None:
        raw_settings = {}
    if not isinstance(raw_settings, dict):
        raise ConfigError("settings must be an object")
    settings.update(raw_settings)
    settings["low_score"] = float(settings["low_score"])
    settings["good_score"] = float(settings["good_score"])
    settings["max_depth"] = int(settings["max_depth"]) if settings.get("max_depth") is not None else None
    settings["max_nodes_per_root"] = (
        int(settings["max_nodes_per_root"]) if settings.get("max_nodes_per_root") is not None else None
    )
    settings["osv_batch_size"] = int(settings["osv_batch_size"])
    settings["workers"] = int(settings["workers"])

    if not 0 <= settings["low_score"] <= 10:
        raise ConfigError("settings.low_score must be between 0 and 10")
    if not 0 <= settings["good_score"] <= 10:
        raise ConfigError("settings.good_score must be between 0 and 10")
    if settings["low_score"] > settings["good_score"]:
        raise ConfigError("settings.low_score must be <= settings.good_score")
    if settings["max_depth"] is not None and settings["max_depth"] < 1:
        raise ConfigError("settings.max_depth must be >= 1 or null")
    if settings["max_nodes_per_root"] is not None and settings["max_nodes_per_root"] < 1:
        raise ConfigError("settings.max_nodes_per_root must be >= 1 or null")
    if not 1 <= settings["osv_batch_size"] <= 1000:
        raise ConfigError("settings.osv_batch_size must be between 1 and 1000")
    if settings["workers"] < 1:
        raise ConfigError("settings.workers must be >= 1")

    return {
        "name": str(config.get("name") or "unnamed"),
        "description": str(config.get("description") or ""),
        "roots": normalized_roots,
        "settings": settings,
    }


def config_hash(config: dict[str, Any]) -> str:
    return sha256_json(config)
