#!/usr/bin/env python3
"""Verify that a GUAC instance returns the packages and edges in a CycloneDX SBOM.

Start GUAC and ingest the SBOM first; see scripts/run_guac.sh. This script only
queries GUAC and reports what came back. It does not claim that every SBOM edge
was semantically validated, only that GUAC stored and can return it.
"""

from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path
from typing import Any


def gql(endpoint: str, query: str) -> dict[str, Any]:
    request = urllib.request.Request(
        endpoint,
        data=json.dumps({"query": query}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.load(response)
    if data.get("errors"):
        raise ValueError(f"GUAC GraphQL error: {data['errors']}")
    return data["data"]


def package_purls(package: dict[str, Any]) -> list[str]:
    return [
        version["purl"]
        for namespace in package.get("namespaces", [])
        for name in namespace.get("names", [])
        for version in name.get("versions", [])
        if version.get("purl")
    ]


def clean(purl: str) -> str:
    return purl.split("?", 1)[0]


def expected(sbom: dict[str, Any]) -> tuple[set[str], set[tuple[str, str]]]:
    purls = {
        clean(component["purl"])
        for component in sbom.get("components", [])
        if component.get("purl")
    }
    edges = set()
    for dependency in sbom.get("dependencies", []):
        source = clean(dependency["ref"])
        for target in dependency.get("dependsOn", []):
            edges.add((source, clean(target)))
    return purls, edges


def returned(endpoint: str) -> tuple[set[str], set[tuple[str, str]]]:
    data = gql(
        endpoint,
        """
        {
          packages(pkgSpec: {}) {
            namespaces { names { versions { purl } } }
          }
          IsDependency(isDependencySpec: {}) {
            package { namespaces { names { versions { purl } } } }
            dependencyPackage { namespaces { names { versions { purl } } } }
          }
        }
        """,
    )
    purls = {
        clean(purl)
        for package in data.get("packages", [])
        for purl in package_purls(package)
    }
    edges = set()
    for edge in data.get("IsDependency", []):
        for source in package_purls(edge["package"]):
            for target in package_purls(edge["dependencyPackage"]):
                edges.add((clean(source), clean(target)))
    return purls, edges


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sbom", required=True)
    parser.add_argument("--endpoint", default="http://127.0.0.1:18787/query")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    sbom = json.loads(Path(args.sbom).read_text(encoding="utf-8"))
    expected_purls, expected_edges = expected(sbom)
    actual_purls, actual_edges = returned(args.endpoint)

    result = {
        "expected_packages": len(expected_purls),
        "returned_packages": len(actual_purls),
        "missing_packages": sorted(expected_purls - actual_purls),
        "extra_packages": sorted(actual_purls - expected_purls),
        "expected_edges": len(expected_edges),
        "returned_edges": len(actual_edges),
        "missing_edges": sorted(f"{source} -> {target}" for source, target in expected_edges - actual_edges),
        "extra_edges": sorted(f"{source} -> {target}" for source, target in actual_edges - expected_edges),
    }
    text = json.dumps(result, indent=2)
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    return 0 if not result["missing_packages"] and not result["missing_edges"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
