from __future__ import annotations

from bearpipe.osv import _result_from_vulns, osv_key, parse_vuln


def test_parse_vuln_extracts_labels_and_aliases() -> None:
    parsed = parse_vuln(
        {
            "id": "GHSA-xxxx-yyyy-zzzz",
            "aliases": ["CVE-2024-0001", "GHSA-xxxx-yyyy-zzzz"],
            "summary": "Example",
            "database_specific": {"severity": "HIGH"},
            "severity": [{"type": "CVSS_V3", "score": "CVSS:3.1/AV:N"}],
            "published": "2024-01-01T00:00:00Z",
            "modified": "2024-01-02T00:00:00Z",
        }
    )
    assert parsed["aliases"] == ["CVE-2024-0001", "GHSA-xxxx-yyyy-zzzz"]
    assert parsed["severity"] == "HIGH"
    assert parsed["cvss3"] == "CVSS:3.1/AV:N"


def test_result_deduplicates_ids() -> None:
    result = _result_from_vulns(
        [
            {"id": "A", "aliases": []},
            {"id": "A", "aliases": []},
            {"id": "B", "aliases": ["CVE-1"]},
            {"aliases": ["ignored"]},
        ]
    )
    assert result["status"] == "ok"
    assert result["ids"] == ["A", "B"]
    assert len(result["vulns"]) == 2


def test_osv_key_normalizes_pypi() -> None:
    assert osv_key("PYPI", "Flask_SQLAlchemy", "1.0") == "PYPI:flask-sqlalchemy@1.0"
