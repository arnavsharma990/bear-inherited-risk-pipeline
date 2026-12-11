# Syft and GUAC integration

The core pilot only needs deps.dev, Scorecard, and OSV. Syft and GUAC are
optional artifact-level checks: a registry graph and a build SBOM can disagree,
and that disagreement is useful evidence on its own.

## Why artifact-level

A resolved graph answers "what would a fresh install resolve today?" An SBOM
answers "what was actually built?" They differ when a lockfile pins older
versions, when a package is vendored, or when the scanner sees the build
environment. The pipeline does not merge the two silently. It reports exact
matches, missing expected packages, and extras.

## Syft

Generate a CycloneDX SBOM from a directory or image:

```bash
syft dir:. -o cyclonedx-json > sbom.cdx.json
```

Syft's native JSON (`-o syft-json`) is also accepted.

Compare it with one collected root:

```bash
bearpipe sbom \
  --data data/flask-sbom \
  --root pkg:pypi/flask@3.1.3 \
  --sbom data/flask-sbom/sbom/flask-venv.cdx.json \
  --out data/flask-sbom/sbom/comparison.json
```

The committed example is a real scan of a virtualenv containing Flask 3.1.3:

```json
{
  "expected": 7,
  "observed": 14,
  "exact": 7,
  "missing": [],
  "extra": ["PYPI:certifi@2026.11.20", "PYPI:charset-normalizer@3.5.3", "..."],
  "match_rate": 1.0
}
```

The extras are the scanner environment: `pip`, `requests`, and its dependencies.
No expected Flask dependency was missing.

## GUAC

Export one root as CycloneDX 1.5:

```bash
bearpipe guac \
  --data data/flask-sbom \
  --root pkg:pypi/flask@3.1.3 \
  --out data/flask-sbom/guac/flask.cdx.json
```

Start a disposable GUAC backend, ingest the document, and verify it:

```bash
GUAC_GQL_BIN=/path/to/guacgql GUACONE_BIN=/path/to/guacone \
  ./scripts/run_guac.sh
```

The script starts `guacgql` on port 18787, ingests with `guacone collect files`,
and queries the GraphQL endpoint. It writes `verification.json` and exits
non-zero if any expected package or edge is missing.

Committed result for the Flask export (`scripts/run_guac.sh` regenerates `verification.json`):

```json
{
  "expected_packages": 7,
  "returned_packages": 7,
  "missing_packages": [],
  "extra_packages": [],
  "expected_edges": 8,
  "returned_edges": 8,
  "missing_edges": [],
  "extra_edges": []
}
```

## What this proves

- The CycloneDX document is well-formed enough for GUAC v1.1.0 to ingest.
- GUAC returns the same package versions and dependency edges.
- The Syft comparison can distinguish exact matches, missing packages, and
  scanner-environment extras.

## What this does not prove

- That the SBOM is complete for every runtime path.
- That a vulnerable package is reachable or exploitable.
- That GUAC's graph is the same as deps.dev's resolution. It is an independent
  artifact view, not a second opinion on the same data.

## Installing the tools

Syft: <https://github.com/anchore/syft>

GUAC: <https://github.com/guacsec/guac> (v1.1.0 was used here). The scripts take
binary paths from `GUAC_GQL_BIN` and `GUACONE_BIN`, so the tools do not need to be
committed to this repository.
