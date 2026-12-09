# Inherited supply-chain risk: a reproducible BEAR pilot

`bearpipe` measures the risk a project **inherits** from its resolved dependency
tree, rather than the risk it reports about itself. It combines resolved graphs
from [deps.dev](https://deps.dev/), [OpenSSF Scorecard](https://securityscorecards.dev/),
and [OSV](https://osv.dev/), and it keeps missing data visible instead of
treating it as safe.

This is a prototype for the OpenSSF **BEAR** project. It is intentionally small
enough to audit and structured so the sample, thresholds, and outputs can be
replaced by the BEAR working group without rewriting the pipeline.

Start with the generated report ([Markdown](data/pilot/report.md) or
[HTML](data/pilot/report.html)), then read [`docs/methods.md`](docs/methods.md)
for the method and its limits.

This is a **case-study pilot**, not a prevalence estimate. The selection
criteria and the claims it can support are in
[`docs/pilot-writeup.md`](docs/pilot-writeup.md). The design for a sample that
can support ecosystem estimates is in [`docs/phase-two.md`](docs/phase-two.md).

## The three questions

| BEAR question | What this pilot does |
| --- | --- |
| Where are the common check gaps? | Repo-level prevalence for each Scorecard check, with denominators, unknown counts, and Wilson 95% intervals. |
| How much risk is hidden in the dependency tree? | Root vs dependency scores, direct vs transitive weakness, depth profile, and truncation flags. |
| Which weak packages are shared? | Package versions ranked by how many root trees contain them, with low-score and advisory evidence. |

## Pilot at a glance

The committed run is `data/pilot`: eight curated roots across npm, PyPI, Maven,
and Cargo, resolved with deps.dev on 2026-12-08.

| Metric | Value |
| --- | --- |
| Roots / ecosystems | 8 / npm, PyPI, Maven, Cargo |
| Dependency observations | 172 (123 unique package versions) |
| Known overall Scorecard score | 139 / 172 (80.8%) |
| Low score (< 5.0) or public advisory | 59 / 172 (34.3%) |
| Weak observations at depth 2+ | 42 / 172 (24.4%) |
| Roots with at least one weak dependency | 6 / 8 |
| Roots with at least one hidden weak dependency | 5 / 8 |
| Good roots (score >= 7.0) that still inherit weakness | 2 / 3 |
| Weak package versions shared by more than one root | 17 |

Common check gaps in this sample:

| Scorecard check | Applicable repos | Below 5.0 | Rate (95% CI) |
| --- | --- | --- | --- |
| CII-Best-Practices | 96 | 93 | 96.9% (91–99%) |
| Branch-Protection | 73 | 67 | 91.8% (83–96%) |
| Fuzzing | 96 | 78 | 81.2% (72–88%) |
| Pinned-Dependencies | 87 | 58 | 66.7% (56–76%) |
| Code-Review | 96 | 62 | 64.6% (55–73%) |
| Maintained | 96 | 62 | 64.6% (55–73%) |

Examples from the run: `express@5.3.0` has an overall score of 8.9 but 22 of its
67 dependencies are weak, 16 of them below depth 1. `serde_json@1.0.133` scores
6.5 and carries 17 weak dependencies. `quote@1.0.47` is weak and appears in both
Cargo roots.

These numbers describe **this curated pilot**, not an ecosystem. The sample was
chosen to exercise four package formats, not drawn randomly. Read them as case
studies ("in these trees we observed…"), not as "X% of projects do…". See
[`docs/pilot-writeup.md`](docs/pilot-writeup.md) for the selection criteria and
the claim ladder, [`docs/phase-two.md`](docs/phase-two.md) for the sampling
design, and [`docs/methods.md`](docs/methods.md) for the full method and threats
to validity.

## Quick start

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'

# Re-analyze the committed dataset with no network access.
bearpipe analyze --data data/pilot

# Or collect a fresh run (network required; results are cached).
bearpipe run --config config/pilot-2026-12.json --out data/run

# Rebuild a deterministic convenience sample from a candidate pool.
bearpipe sample --candidates config/candidates.json --per-ecosystem 2 \
  --out config/generated.json

pytest
./scripts/verify_reproducible.sh
```

`bearpipe analyze` writes the report, tables, and manifest in place. The
committed outputs are reproducible: `scripts/verify_reproducible.sh` re-runs the
analysis in a temporary copy and compares byte-for-byte.

## Pipeline

```text
config roots
    |
    v
deps.dev :dependencies  ---> resolved graph, depth, truncation
    |
    +--> deps.dev relatedProjects --> source repository
    |         |
    |         +--> Scorecard API --> overall + per-check scores
    |         |         (deps.dev snapshot fallback, source and date recorded)
    |         |
    |         +--> OSV querybatch --> public advisories
    |
    v
analysis: check prevalence, root vs dependency, depth, shared weak packages
    |
    v
dataset.json + observations.jsonl + CSVs + summary.json + report.md/html + manifest
```

Everything is content-addressed and cached under `<out>/cache`, so a rerun with
the same cache is offline and fast. `--refresh` bypasses the cache; `--offline`
uses only the cache.

## Data sources and a real coverage boundary

| Stage | Source | Notes |
| --- | --- | --- |
| Resolved graph | deps.dev v3 `GetDependencies` | npm, PyPI, Maven, and Cargo only |
| Source repository | deps.dev `relatedProjects` (`SOURCE_REPO`) | ambiguous or missing mappings are not guessed |
| Check scores | Scorecard API, deps.dev fallback | source, date, commit, and tool version recorded |
| Advisories | OSV `/v1/querybatch`, `/v1/query` | public advisories only |

deps.dev does not return resolved graphs for Go or NuGet. The pipeline **fails
explicitly** for those systems instead of silently substituting a manifest or a
guessed graph. This is a documented boundary, not a hidden one, and it is the
first thing to revisit if BEAR wants those ecosystems.

## Design decisions

**Sampling.** The pilot is curated and the repository includes a deterministic
hash sampler for convenience samples. It is not a Criticality Score stratified
sample. Any claim about an ecosystem needs a real sampling frame and a
probability draw; phase two is designed in
[`docs/phase-two.md`](docs/phase-two.md). The code is structured so that
replacing `roots` is the only change.

**Thresholds.** The low cut-off defaults to 5.0 and is configurable. The report
shows a sensitivity grid from 3.0 to 8.0, and the per-package CSVs keep the
underlying scores so any reader can recompute at a different cut-off. The
threshold is a reporting choice, not a property of the data.

**Missing data.** A missing score is `unknown`, never zero and never passing.
`missing_data.csv` splits unknowns into: no source repository, ambiguous source
repository, no Scorecard result, and a result without an overall score.

**Dependency depth.** Depth is the shortest path from the root, computed with
BFS over the resolved graph. The run records `max_depth`, `max_nodes_per_root`,
and per-root `truncated` flags so a capped result cannot be mistaken for a
complete one.

**Fair reporting.** Low Scorecard scores are hygiene signals, not evidence of a
breach or of maintainer negligence. OSV matches are public advisories, not proof
that a vulnerable path is reachable or exploitable. New vulnerabilities found
during analysis should go privately to maintainers, never into a public report.

## Outputs

```text
data/pilot/
  dataset.json              raw enriched graph, scores, advisories, run metadata
  observations.jsonl        one row per (root, dependency) observation
  summary.json              headline counts and findings
  report.md / report.html   generated narrative with tables
  run_metadata.json         tool, platform, timing, config hash, sources
  manifest.json             sha256 for every output file
  tables/
    ecosystem_summary.csv
    roots.csv
    packages.csv
    shared_packages.csv
    check_prevalence.csv
    check_prevalence_by_ecosystem.csv
    depth_distribution.csv
    missing_data.csv
    threshold_sensitivity.csv
```

`manifest.json` excludes the cache and hashes everything else, so a reviewer
can verify that a reported number came from the committed data.

## SBOM and GUAC (optional)

The core analysis does not require Syft or GUAC. The integration is deliberately
artifact-level, because a graph from a registry and an SBOM from a build can
disagree.

**Syft comparison.** `bearpipe sbom` accepts Syft JSON or CycloneDX JSON and
compares it with one collected root:

```bash
syft dir:. -o cyclonedx-json > sbom.cdx.json
bearpipe sbom --data data/flask-sbom --root pkg:pypi/flask@3.1.3 \
  --sbom sbom.cdx.json --out comparison.json
```

The committed example compares a real Syft scan of a Flask 3.1.3 virtualenv:
7 / 7 expected packages matched exactly and 0 were missing. The seven extras are
the scanner environment (`pip`, `requests`, and its dependencies).

**GUAC verification.** `bearpipe guac` exports CycloneDX 1.5 for one root, and
`scripts/run_guac.sh` starts a disposable GUAC backend, ingests the document, and
checks that GUAC returns the same packages and edges. The committed run returned
7 / 7 packages and 8 / 8 edges with nothing missing. See
[`docs/guac-syft.md`](docs/guac-syft.md).

GUAC is a verification layer here, not a second source of truth. The report does
not use GUAC to claim reachability or exploitability.

## Tests and CI

- 42 unit tests use synthetic fixtures and never touch the network.
- `scripts/verify_reproducible.sh` proves the committed pilot outputs are stable.
- CI runs the tests on Python 3.11 and 3.12 and runs the reproducibility check
  offline.

## Limitations

- The sample is curated and small. Confidence intervals are wide on purpose.
- Scorecard coverage depends on deps.dev's repository mapping; stale mappings
  show up as `unknown` rather than being corrected by guessing.
- The graph is a registry resolution, not a lockfile from a specific build.
- OSV matches are advisory presence, not exploitability.
- Go and NuGet are not resolved by deps.dev and are rejected explicitly.
- GUAC and Syft are optional; they are not required to reproduce the pilot.

## Repository layout

```text
src/bearpipe/
  collect.py     graph, repository, Scorecard, and OSV collection
  depsdev.py     deps.dev URLs and graph normalization
  scorecard.py   Scorecard API client with deps.dev fallback
  osv.py         OSV batch/query client with pagination
  analysis.py    prevalence, depth, missing data, shared packages
  outputs.py     CSV, JSONL, Markdown, HTML, manifest
  sbom.py        Syft/CycloneDX comparison and GUAC export
  cli.py         command-line entry point
tests/           synthetic fixtures, no network
config/          pilot configs and candidate pool
data/            committed pilot outputs and SBOM/GUAC example
docs/            method and integration notes
scripts/         reproducibility and GUAC helpers
```

## License

Apache-2.0. See [`LICENSE`](LICENSE).

Maintained by [Arnav Sharma](https://github.com/arnavsharma990) as a BEAR
prototype. Feedback and corrections are welcome, especially on sampling,
fairness, and thresholds.
