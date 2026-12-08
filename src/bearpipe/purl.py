from __future__ import annotations

import re
from urllib.parse import quote, unquote

# deps.dev resolved graph coverage. This is a real data boundary, not a choice:
# GetDependencies is documented for npm, Cargo, Maven and PyPI only.
SUPPORTED_GRAPH_SYSTEMS = frozenset({"NPM", "PYPI", "MAVEN", "CARGO"})

SYSTEM_TO_PURL = {
    "NPM": "npm",
    "PYPI": "pypi",
    "MAVEN": "maven",
    "CARGO": "cargo",
    "GO": "golang",
    "NUGET": "nuget",
    "RUBYGEMS": "gem",
}

OSV_ECOSYSTEM = {
    "NPM": "npm",
    "PYPI": "PyPI",
    "MAVEN": "Maven",
    "CARGO": "crates.io",
    "GO": "Go",
    "NUGET": "NuGet",
    "RUBYGEMS": "RubyGems",
}

SCORECARD_HOSTS = frozenset({"github.com", "gitlab.com"})

_PYPI_NORMALIZE = re.compile(r"[-_.]+")


def normalize_name(system: str, name: str) -> str:
    if system == "PYPI":
        return _PYPI_NORMALIZE.sub("-", name).lower()
    if system == "NUGET":
        return name.lower()
    return name


def package_identity(system: str, name: str) -> str:
    return f"{system}:{normalize_name(system, name)}"


def purl(system: str, name: str, version: str) -> str:
    """Return a package URL for the supported deps.dev systems.

    Maven names are ``groupId:artifactId`` and become a two-segment purl.
    npm scoped names keep their slash but encode ``@``.
    """
    kind = SYSTEM_TO_PURL.get(system)
    if kind is None:
        raise ValueError(f"unsupported package system: {system}")

    if system == "MAVEN":
        if ":" not in name:
            raise ValueError(f"Maven name must be group:artifact, got {name!r}")
        group, artifact = name.split(":", 1)
        return (
            f"pkg:maven/{quote(group, safe='.')}/{quote(artifact, safe='')}"
            f"@{quote(version, safe='')}"
        )
    if system == "NPM":
        return f"pkg:npm/{quote(name, safe='/')}@{quote(version, safe='')}"
    if system == "GO":
        return f"pkg:golang/{quote(name, safe='/')}@{quote(version, safe='')}"
    return f"pkg:{kind}/{quote(normalize_name(system, name), safe='')}@{quote(version, safe='')}"


def normalize_repo(project_id: str) -> str:
    value = project_id.strip()
    value = re.sub(r"^https?://", "", value)
    value = value.removesuffix(".git").rstrip("/")
    return value.lower()


def scorecard_repo(repo: str | None) -> bool:
    if not repo or "/" not in repo:
        return False
    return repo.split("/", 1)[0] in SCORECARD_HOSTS


def split_purl(value: str) -> tuple[str, str, str] | None:
    """Best-effort split of a purl into (system, name, version).

    This intentionally handles only the simple forms the pipeline emits.
    """
    if not value.startswith("pkg:"):
        return None
    body = value[4:]
    if "@" not in body:
        return None
    body, version = body.rsplit("@", 1)
    if "/" not in body:
        return None
    kind, rest = body.split("/", 1)
    system = next((key for key, val in SYSTEM_TO_PURL.items() if val == kind), None)
    if system is None:
        return None
    version = unquote(version)
    if system == "MAVEN":
        parts = rest.split("/", 1)
        if len(parts) != 2:
            return None
        rest = f"{unquote(parts[0])}:{unquote(parts[1])}"
    else:
        rest = unquote(rest)
    return system, rest, version
