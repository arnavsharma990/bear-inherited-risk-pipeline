from __future__ import annotations

from collections import deque
from typing import Any


def build_adjacency(node_count: int, edges: list[dict[str, Any]]) -> list[list[int]]:
    adjacency: list[list[int]] = [[] for _ in range(node_count)]
    for edge in edges:
        source = edge.get("fromNode")
        target = edge.get("toNode")
        if (
            isinstance(source, int)
            and isinstance(target, int)
            and 0 <= source < node_count
            and 0 <= target < node_count
        ):
            adjacency[source].append(target)
    return adjacency


def bfs_depths(adjacency: list[list[int]], root: int) -> tuple[dict[int, int], list[int]]:
    depths = {root: 0}
    order = [root]
    queue: deque[int] = deque([root])
    while queue:
        node = queue.popleft()
        for child in adjacency[node]:
            if child in depths:
                continue
            depths[child] = depths[node] + 1
            order.append(child)
            queue.append(child)
    return depths, order


def select_nodes(
    depth_map: dict[int, int],
    order: list[int],
    max_depth: int | None,
    max_nodes: int | None,
) -> tuple[list[int], list[str]]:
    reasons: list[str] = []
    eligible = [index for index in order if max_depth is None or depth_map[index] <= max_depth]
    if any(depth > max_depth for depth in depth_map.values()) if max_depth is not None else False:
        reasons.append("max_depth")
    if max_nodes is not None and len(eligible) > max_nodes:
        eligible = eligible[:max_nodes]
        reasons.append("max_nodes")
    return eligible, reasons


def filter_edges(
    edges: list[dict[str, Any]],
    selected: set[int],
) -> list[dict[str, Any]]:
    result = []
    for edge in edges:
        source = edge.get("fromNode")
        target = edge.get("toNode")
        if source in selected and target in selected:
            result.append(edge)
    return result
