from __future__ import annotations

from collections import defaultdict
from typing import Any

from .config import DEFAULT_SETTINGS
from .util import sha256_text


def deterministic_sample(
    candidates: list[dict[str, Any]],
    per_ecosystem: int,
    seed: str = "bear",
    name: str = "generated-sample",
) -> dict[str, Any]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for candidate in candidates:
        system = str(candidate.get("system", "")).strip().upper()
        if not system:
            continue
        groups[system].append(
            {
                "system": system,
                "name": str(candidate["name"]),
                "version": str(candidate["version"]),
            }
        )

    selected: list[dict[str, Any]] = []
    for system in sorted(groups):
        ranked = sorted(
            groups[system],
            key=lambda item: sha256_text(f"{seed}:{system}:{item['name']}"),
        )
        selected.extend(ranked[:per_ecosystem])

    return {
        "name": name,
        "description": (
            f"Deterministic hash sample, seed={seed!r}, "
            f"up to {per_ecosystem} roots per ecosystem. This is a convenience sample, "
            "not a Criticality Score stratified sample."
        ),
        "roots": selected,
        "settings": dict(DEFAULT_SETTINGS),
    }
