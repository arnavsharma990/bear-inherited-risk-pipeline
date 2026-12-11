# Method and design notes

This document records what the pilot measures, how each number is computed, and
which choices are judgement calls rather than facts.

## Unit of analysis

The unit is a **dependency observation**: one package version reached from one
root. The same version can appear under several roots; that is counted once per
root, because fixing it in one tree does not fix another.

Shares in the report use dependency observations as the denominator and say so.
Unique package versions are reported separately (123 in the pilot) so a package
reached through many roots cannot inflate a percentage unnoticed.

Repositories, not packages, are the unit for Scorecard check prevalence. One
repository can publish several packages, and counting each package would make a
single project look like several independent observations.

## Collection

1. `deps.dev /v3/systems/{system}/packages/{name}/versions/{version}:dependencies`
   returns a resolved graph with nodes, edges, and a graph-level `error` field.
2. Nodes are traversed breadth-first from the node whose `relation` is `SELF`.
3. A node's depth is its shortest path from the root. Cycles are ignored after
   the first visit.
4. `max_depth` and `max_nodes_per_root` cap the work. Any cap that actually
   changed the selected set sets `truncated: true` and records the reason.
5. For every selected node, the version endpoint supplies `relatedProjects`
   (`SOURCE_REPO` only) and deps.dev's advisory keys.
6. Repositories are fetched from the Scorecard API. If that fails, the deps.dev
   project endpoint is used as a dated fallback. The source, date, commit, and
   tool version are stored per repository.
7. All package versions are sent to OSV in batches. A batch with pagination is
   re-queried individually. OSV IDs and deps.dev advisory keys are unioned, and
   a difference between the two is recorded as `discrepancy`.

Requests are cached by content hash at `<out>/cache`. `--offline` turns a cache
miss into an explicit error rather than a hidden network call.

## Scorecard handling

Scorecard uses `-1` for "not applicable". The parser treats any value outside
0–10 as unknown. A repository that has a result but no valid score for a check
is counted in the **unknown** column, not dropped from the denominator.

The overall score can be missing while individual checks exist. Such a package
is `unknown` for the overall score and still contributes to check prevalence.

Two checks need care in interpretation:

- `CII-Best-Practices` measures whether the project has a CII badge.
- `Signed-Releases` measures whether releases are signed.

A low rate on either often means the practice is not documented or the badge is
absent. It is not evidence of a compromise.

## Metrics

Let `D` be dependency observations, `K` those with a known overall score,
`L` those with a score below the threshold, `V` those with a public advisory,
and `W` those with either signal.

- Low rate: `L / D`
- Known rate: `K / D`
- Weak rate: `W / D`
- Hidden weak: observations in `W` with depth >= 2
- Direct weak: observations in `W` with depth == 1
- Check prevalence: repositories where the check score is below threshold,
  divided by repositories where the check is applicable
- Interval: Wilson score interval at 95%, shown because the sample is small
- Risk band: a descriptive bucket of the overall score
  (critical < 3, low 3–5, moderate 5–7, healthy ≥ 7, unknown). Bands are
  reporting labels, not statistical boundaries.
- Concentration: shared weak packages ranked by the number of root trees that
  reach them, with the cumulative share of shared-root exposures. It answers
  "how much of the shared problem comes from how few packages?" without
  claiming the packages are interchangeable.

`W` is a union: a package that is both low-scoring and vulnerable counts once.

## Sampling

The pilot roots were chosen by hand to cover npm, PyPI, Maven, and Cargo and to
include both small and large trees. This is a **convenience sample**. It cannot
support an ecosystem-wide rate.

`bearpipe sample` implements a deterministic hash sample over a candidate pool.
It is reproducible and balanced by ecosystem, but the candidate pool is not a
documented frame and inclusion probabilities are not recorded, so it cannot
support design-based inference. It is also not a Criticality Score
stratification. A production design needs a complete sampling frame, a
stratification variable, and a documented inclusion probability.

Phase one is a set of case studies, not a prevalence estimate; the selection
criteria and supported claims are in
[`pilot-writeup.md`](pilot-writeup.md). The design for a probability sample,
including stratification, clustering, and sample-size calculations from the
pilot variance, is in [`phase-two.md`](phase-two.md).

## Thresholds

The default low cut-off is 5.0 out of 10. This is a reporting convention, not a
natural boundary. The report includes a grid from 3.0 to 8.0 so a reader can see
how counts move. `packages.csv` retains the raw scores, so any ranking can be
recomputed at another cut-off without re-collecting data.

## Missing data

Unknown scores are split into four reasons:

| Reason | Meaning |
| --- | --- |
| `no_source_repo` | deps.dev has no `SOURCE_REPO` for the version |
| `ambiguous_source_repo` | more than one source repository; no guess is made |
| `scorecard_unavailable` | a repository was mapped, but no Scorecard result exists |
| `score_not_reported` | a result exists, but no valid overall score |

`missing_data.csv` reports counts by ecosystem and reason. Unknown is never
treated as passing in any aggregate.

## Fairness and interpretation

- Low scores describe project hygiene signals. They are not accusations about
  maintainers, and they do not show that a vulnerability was exploited.
- OSV matching is advisory presence. It does not establish reachability,
  exploitability, or impact in the root project.
- A high-scoring root can still inherit a weak tree. The report shows both, and
  the "Good roots, risky trees" line makes the distinction explicit.
- The pilot does not publish new vulnerability details. If analysis found a new
  issue, the correct path is private disclosure to the maintainers.
- Small denominators are excluded from the headline check table (fewer than 10
  applicable repositories) and remain in the CSV.

## Reproducibility

Every run writes:

- `run_metadata.json`: tool version, Python, platform, timing, config hash, HTTP
  cache statistics, and endpoint names.
- `manifest.json`: byte size and sha256 for every output except the cache.
- `dataset.json`: the enriched graph, cards, advisories, and version metadata.

`dashboard.html` is generated from the same analysis object as the CSV tables.
It embeds the analysis and the per-root graph payload in one file, makes no
network requests, and can be opened from `file://`. It is deterministic: the
committed run reproduces byte-for-byte.

`scripts/verify_reproducible.sh` copies the committed pilot, removes its cache,
runs `bearpipe analyze` offline, and compares the outputs byte-for-byte,
including `dashboard.html`. The committed run passes.

## Validation performed

- API shapes were probed across npm, PyPI, Maven, Cargo, Go, and NuGet. Go and
  NuGet have no resolved graph, which is why they fail explicitly.
- OSV was checked with a positive control (`requests==2.19.1`, 10 public
  advisories) and a negative control.
- deps.dev advisory keys were compared with OSV results and differences are
  retained in the dataset.
- A real Syft CycloneDX scan of a Flask 3.1.3 virtualenv matched 7 / 7 expected
  packages with 0 missing.
- The exported CycloneDX document was ingested into GUAC v1.1.0 and GUAC
  returned 7 / 7 packages and 8 / 8 edges.

## What would change with more time

- Replace the convenience sample with a documented sampling frame, possibly
  stratified by Criticality Score or download counts. The phase-two design is in
  [`phase-two.md`](phase-two.md).
- Compare registry graphs with lockfiles and SBOMs from real builds, and report
  disagreement as its own signal.
- Add per-root confidence intervals and account for multiple comparisons across
  checks.
- Add maintainer-facing explanations for each check so low scores are actionable
  without implying blame.
- Evaluate whether Go and NuGet can be supported through module proxies or
  lockfile parsing without pretending a manifest is a resolved graph.
