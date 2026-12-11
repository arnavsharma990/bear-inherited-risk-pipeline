from __future__ import annotations

import json

from bearpipe.analysis import analyze
from bearpipe.dashboard import dashboard_payload, render_dashboard


def test_dashboard_payload_embeds_graphs(make_dataset) -> None:
    analysis = analyze(make_dataset)
    payload = dashboard_payload(make_dataset, analysis)

    assert payload["meta"]["low"] == 5.0
    assert payload["meta"]["good"] == 7.0
    assert len(payload["graphs"]) == 2
    express = payload["graphs"][0]
    assert express["root"] == "pkg:npm/a@1.0.0"
    assert len(express["nodes"]) == 4
    assert express["edges"] == [[0, 1], [0, 3], [1, 2]]
    weak = [node for node in express["nodes"] if node["weak"]]
    assert {node["name"] for node in weak} == {"direct-weak", "trans-weak"}


def test_dashboard_is_self_contained_and_parses(make_dataset) -> None:
    analysis = analyze(make_dataset)
    html = render_dashboard(make_dataset, analysis)

    assert html.startswith("<!doctype html>")
    assert "__BEARPIPE_DATA__" not in html
    assert "Inherited Risk Observatory" in html
    assert "<script src=" not in html
    assert '<link rel="stylesheet"' not in html

    start = html.index("const DATA = ") + len("const DATA = ")
    end = html.index(";\n\nconst $", start)
    embedded = json.loads(html[start:end])
    assert embedded["summary"]["roots"] == 2
    assert embedded["checkLabels"]["Code-Review"] == "code review"
    assert len(embedded["bands"]) == 5
