from __future__ import annotations

from pathlib import Path

from bearpipe.sbom import compare, load_sbom, load_syft, to_cyclonedx

FIXTURES = Path(__file__).parent / "fixtures"


def test_compare_reports_missing_and_extra(make_dataset) -> None:
    root = make_dataset["roots"][0]
    packages = [
        {"purl": "pkg:npm/direct-weak@1.0.0", "name": "direct-weak", "version": "1.0.0", "type": "npm"},
        {"purl": "pkg:npm/extra@9.9.9", "name": "extra", "version": "9.9.9", "type": "npm"},
    ]
    result = compare(root, packages)
    assert result["expected"] == 4
    assert result["observed"] == 2
    assert result["exact"] == 1
    assert "NPM:trans-weak@2.0.0" in result["missing"]
    assert "NPM:extra@9.9.9" in result["extra"]


def test_cyclonedx_has_components_and_edges(make_dataset) -> None:
    root = make_dataset["roots"][0]
    document = to_cyclonedx(root)
    assert document["bomFormat"] == "CycloneDX"
    assert document["specVersion"] == "1.5"
    refs = {component["bom-ref"] for component in document["components"]}
    assert "pkg:npm/a@1.0.0" in refs
    assert "pkg:npm/trans-weak@2.0.0" in refs
    dependency_refs = {item["ref"] for item in document["dependencies"]}
    assert "pkg:npm/a@1.0.0" in dependency_refs


def test_load_syft_reads_artifacts() -> None:
    packages = load_syft(FIXTURES / "syft.json")
    assert len(packages) == 2
    assert packages[1]["purl"] is None


def test_load_sbom_reads_cyclonedx() -> None:
    packages = load_sbom(FIXTURES / "cyclonedx.json")
    assert len(packages) == 2
    assert packages[0]["purl"] == "pkg:npm/direct-weak@1.0.0"


def test_load_sbom_accepts_syft_json() -> None:
    packages = load_sbom(FIXTURES / "syft.json")
    assert len(packages) == 2
