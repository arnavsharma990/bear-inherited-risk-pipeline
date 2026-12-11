from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from .http import HttpClient
from .purl import OSV_ECOSYSTEM, normalize_name

OSV_QUERY = "https://api.osv.dev/v1/query"
OSV_QUERYBATCH = "https://api.osv.dev/v1/querybatch"


def osv_key(system: str, name: str, version: str) -> str:
    return f"{system}:{normalize_name(system, name)}@{version}"


def _payload(system: str, name: str, version: str) -> dict[str, Any]:
    return {
        "package": {
            "name": normalize_name(system, name),
            "ecosystem": OSV_ECOSYSTEM[system],
        },
        "version": version,
    }


def parse_vuln(vuln: dict[str, Any]) -> dict[str, Any]:
    aliases = sorted({alias for alias in vuln.get("aliases", []) if alias})
    severity_label = None
    database_specific = vuln.get("database_specific") or {}
    if isinstance(database_specific, dict):
        severity_label = database_specific.get("severity")
    cvss3 = None
    for severity in vuln.get("severity", []) or []:
        if severity.get("type") == "CVSS_V3":
            cvss3 = severity.get("score")
            break
    return {
        "id": vuln.get("id"),
        "aliases": aliases,
        "summary": vuln.get("summary") or "",
        "severity": severity_label,
        "cvss3": cvss3,
        "published": vuln.get("published"),
        "modified": vuln.get("modified"),
    }


def _result_from_vulns(vulns: list[dict[str, Any]]) -> dict[str, Any]:
    parsed: list[dict[str, Any]] = []
    seen: set[str] = set()
    for vuln in vulns:
        if not vuln.get("id") or vuln["id"] in seen:
            continue
        seen.add(vuln["id"])
        parsed.append(parse_vuln(vuln))
    return {
        "status": "ok",
        "ids": sorted({item["id"] for item in parsed}),
        "vulns": parsed,
        "error": None,
    }


def query_one(client: HttpClient, system: str, name: str, version: str) -> dict[str, Any]:
    payload = _payload(system, name, version)
    vulns: list[dict[str, Any]] = []
    while True:
        response = client.post_json(OSV_QUERY, payload)
        if response.status != 200 or not isinstance(response.data, dict):
            return {
                "status": "error",
                "ids": [],
                "vulns": [],
                "error": response.error or f"HTTP {response.status}",
            }
        vulns.extend(response.data.get("vulns", []) or [])
        token = response.data.get("next_page_token")
        if not token:
            break
        payload["page_token"] = token
    return _result_from_vulns(vulns)


def query_batch(
    client: HttpClient,
    packages: Iterable[dict[str, Any]],
    batch_size: int = 100,
) -> dict[str, dict[str, Any]]:
    unique: dict[str, dict[str, Any]] = {}
    for package in packages:
        unique[osv_key(package["system"], package["name"], package["version"])] = package

    results: dict[str, dict[str, Any]] = {}
    items = list(unique.values())
    for start in range(0, len(items), batch_size):
        chunk = items[start : start + batch_size]
        payload = {
            "queries": [_payload(item["system"], item["name"], item["version"]) for item in chunk]
        }
        response = client.post_json(OSV_QUERYBATCH, payload)
        if response.status != 200 or not isinstance(response.data, dict):
            error = response.error or f"HTTP {response.status}"
            for item in chunk:
                results[osv_key(item["system"], item["name"], item["version"])] = {
                    "status": "error",
                    "ids": [],
                    "vulns": [],
                    "error": error,
                }
            continue

        returned = response.data.get("results", []) or []
        if len(returned) != len(chunk):
            for item in chunk:
                results[osv_key(item["system"], item["name"], item["version"])] = {
                    "status": "error",
                    "ids": [],
                    "vulns": [],
                    "error": "OSV batch response length mismatch",
                }
            continue

        for item, result in zip(chunk, returned, strict=True):
            key = osv_key(item["system"], item["name"], item["version"])
            if result.get("next_page_token"):
                results[key] = query_one(client, item["system"], item["name"], item["version"])
            else:
                results[key] = _result_from_vulns(result.get("vulns", []) or [])
    return results
