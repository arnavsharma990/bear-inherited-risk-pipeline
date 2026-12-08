from __future__ import annotations

import pytest

from bearpipe.graph import bfs_depths, build_adjacency, filter_edges, select_nodes


def test_adjacency_and_depths() -> None:
    edges = [
        {"fromNode": 0, "toNode": 1},
        {"fromNode": 0, "toNode": 2},
        {"fromNode": 1, "toNode": 3},
        {"fromNode": 3, "toNode": 0},  # cycle
    ]
    adjacency = build_adjacency(4, edges)
    assert adjacency == [[1, 2], [3], [], [0]]
    depths, order = bfs_depths(adjacency, 0)
    assert depths == {0: 0, 1: 1, 2: 1, 3: 2}
    assert order == [0, 1, 2, 3]


def test_select_nodes_records_truncation() -> None:
    depths = {0: 0, 1: 1, 2: 2, 3: 3}
    order = [0, 1, 2, 3]
    selected, reasons = select_nodes(depths, order, max_depth=2, max_nodes=None)
    assert selected == [0, 1, 2]
    assert reasons == ["max_depth"]

    selected, reasons = select_nodes(depths, order, max_depth=None, max_nodes=2)
    assert selected == [0, 1]
    assert reasons == ["max_nodes"]


def test_select_nodes_without_caps() -> None:
    depths = {0: 0, 1: 1}
    selected, reasons = select_nodes(depths, [0, 1], None, None)
    assert selected == [0, 1]
    assert reasons == []


def test_filter_edges_keeps_selected_nodes() -> None:
    edges = [
        {"fromNode": 0, "toNode": 1},
        {"fromNode": 1, "toNode": 2},
        {"fromNode": 0, "toNode": 9},
    ]
    assert filter_edges(edges, {0, 1}) == [{"fromNode": 0, "toNode": 1}]
