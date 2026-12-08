from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .purl import normalize_name, split_purl
from .util import write_json


def _artifact(artifact: dict[str, Any]) -> dict[str, Any] | None:
    purl = artifact.get("purl") or ""
    name = artifact.get("name") or ""
    version = artifact.get("version") or ""
    if not (purl or (name and version)):
        return None
    return {
        "purl": purl or None,
        "name": name,
        "version": version,
        "type": artifact.get("type"),
    }


def load_syft(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    packages = []
    for artifact in data.get("artifacts", []) or []:
        item = _artifact(artifact)
        if item:
            packages.append(item)
    return packages


def load_sbom(path: Path) -> list[dict[str, Any]]:
    """Load either Syft JSON or CycloneDX JSON."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("bomFormat") == "CycloneDX":
        packages = []
        for component in data.get("components", []) or []:
            item = _artifact(component)
            if item:
                packages.append(item)
        return packages
    return load_syft(path)


def _node_key(purl: str | None, name: str, version: str) -> str:
    if purl:
        parsed = split_purl(purl)
        if parsed:
            system, parsed_name, parsed_version = parsed
            return f"{system}:{normalize_name(system, parsed_name)}@{parsed_version}"
    return f"?{normalize_name('NONE', name)}@{version}"


def compare(root: dict[str, Any], sbom_packages: list[dict[str, Any]]) -> dict[str, Any]:
    expected = {}
    for node in root.get("graph", {}).get("nodes", []):
        key = f"{node['system']}:{normalize_name(node['system'], node['name'])}@{node['version']}"
        expected[key] = node["purl"]

    actual = {}
    for package in sbom_packages:
        key = _node_key(package.get("purl"), package.get("name", ""), package.get("version", ""))
        actual[key] = package.get("purl") or f"{package.get('name')}@{package.get('version')}"

    missing = sorted(set(expected) - set(actual))
    extra = sorted(set(actual) - set(expected))
    exact = sorted(set(expected) & set(actual))
    return {
        "root": root.get("root_purl"),
        "expected": len(expected),
        "observed": len(actual),
        "exact": len(exact),
        "missing": missing,
        "extra": extra,
        "match_rate": len(exact) / len(expected) if expected else None,
    }


def to_cyclonedx(root: dict[str, Any], tool_version: str = "1.0") -> dict[str, Any]:
    nodes = root.get("graph", {}).get("nodes", [])
    components = []
    dependencies = []
    seen = set()
    for node in nodes:
        purl = node["purl"]
        if purl not in seen:
            components.append(
                {
                    "type": "library",
                    "bom-ref": purl,
                    "name": node["name"],
                    "version": node["version"],
                    "purl": purl,
                }
            )
            seen.add(purl)
    by_index = {node["index"]: node["purl"] for node in nodes}
    edge_map: dict[str, set[str]] = {node["purl"]: set() for node in nodes}
    for edge in root.get("graph", {}).get("edges", []):
        source = by_index.get(edge.get("from"))
        target = by_index.get(edge.get("to"))
        if source and target:
            edge_map.setdefault(source, set()).add(target)
    for ref in sorted(edge_map):
        dependencies.append({"ref": ref, "dependsOn": sorted(edge_map[ref])})

    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "tools": [{"vendor": "bearpipe", "name": "bearpipe", "version": tool_version}],
            "component": {
                "type": "application",
                "bom-ref": root.get("root_purl"),
                "name": root.get("name"),
                "version": root.get("version"),
                "purl": root.get("root_purl"),
            },
        },
        "components": sorted(components, key=lambda item: item["bom-ref"]),
        "dependencies": dependencies,
    }


def write_cyclonedx(root: dict[str, Any], path: Path, tool_version: str = "1.0") -> None:
    write_json(path, to_cyclonedx(root, tool_version))
