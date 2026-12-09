# Phase two: from case studies to estimates

Phase one is a case-study pilot. It shows that the pipeline works and that the
metrics behave, but it cannot support an ecosystem-wide rate. Phase two defines
a population, samples from it, and pre-registers the analysis before collecting
more data.

This document is the design to review **before** the next collection run. It is
deliberately a plan, not an implementation.

## Work backward from the claim

| Claim we want to make | Design it requires |
| --- | --- |
| "In these trees we observed…" | Phase one. Case studies with documented selection. |
| "The pipeline measures depth, missing data, and sharing." | Phase one. Mechanics and tests. |
| "X% of projects in ecosystem E inherit weakness." | A defined frame, random sampling within strata, and a coverage policy. |
| "Ecosystem A differs from B." | Enough roots per stratum for a powered between-group comparison, plus clustering-aware variance. |

Phase two should commit to one of these claims per report. Do not mix a
descriptive pilot table with an inferential ecosystem claim.

## 1. Define the population

The population is a dated list of **roots**, not a list of dependency
observations. A root is a project version whose resolved tree we analyze.

The frame must be written down before sampling:

- **Source.** One registry index per ecosystem (for example ecosyste.ms
  packages, or a deps.dev-derived package list) captured on a fixed date.
- **Ecosystems.** npm, PyPI, Maven, Cargo. Go and NuGet stay out until a
  resolved graph exists; a manifest is not a graph.
- **Eligibility.** A root must have a resolvable graph from deps.dev, a
  parseable version, and a source repository that can be mapped. Eligibility is
  checked against the frame before the draw, not after.
- **Exclusions.** None after the draw. A selected root that later fails
  collection is reported as a non-response with a reason, not silently replaced.
- **Snapshot date.** Frame, graphs, Scorecard, and OSV are pinned to one date.
  Phase one mixed live Scorecard results with dated deps.dev snapshots; phase
  two should not.

The frame itself is a deliverable. Publish the list and its hash so a reader can
redraw the sample.

## 2. Stratify by ecosystem

Ecosystems differ in graph shape, naming, and Scorecard coverage. Stratify by
ecosystem at minimum.

Two optional stratifiers, in order of preference:

1. **Criticality Score or a popularity proxy.** Useful when the claim is about
   widely depended-on projects. It also concentrates the sample where inherited
   risk matters most.
2. **Graph size band.** Useful when the claim is about typical trees rather
   than the largest ones.

Do not stratify by the outcome (observed weakness). That would guarantee the
headline rate.

Within a stratum, use a probability sample. A seeded hash over a complete frame
is acceptable and keeps the draw reproducible; what phase one lacks is the
complete frame and recorded inclusion probabilities, not randomness. Phase two
needs both. Proportional or Neyman allocation across ecosystems is acceptable;
equal allocation is better for between-ecosystem comparisons.

## 3. Avoid nesting, or model it

Roots are not independent. In phase one, `body-parser` is part of the Express
tree, and several npm and Cargo packages appear under both roots.

Three options, in order of preference:

1. **Exclude nested roots at draw time.** If root A appears in root B's resolved
   tree, keep one and record the exclusion. This is clean but costs sample and
   needs a graph pass before the final draw.
2. **Allow nesting and cluster at the root.** Report cluster-robust intervals
   and a design effect. This is simpler and keeps the sample representative.
3. **Sample package versions instead of roots.** This answers a different
   question ("which versions are weak?") and loses the root-level inheritance
   claim. Use only if that is the intended claim.

Whatever the choice, do not treat dependency observations as independent draws.
One root can contribute dozens of observations.

## 4. Size the sample from the pilot

Pilot weak-observation share was 34.3% (59 / 172). Per-root shares were
uneven — 0% in the small `requests` tree, about a third in the large npm tree,
and about 43% in `serde_json` — which is exactly why clustering matters.

Planning with `p = 0.35`, 95% confidence, and a design effect for clustering:

| Target precision | Design effect 1.0 | Design effect 1.5 | Design effect 2.0 |
| --- | ---: | ---: | ---: |
| ±10 percentage points | 88 roots | 132 roots | 175 roots |
| ±7.5 points | 155 roots | 233 roots | 311 roots |
| ±5 points | 350 roots | 525 roots | 700 roots |

These are roots, not dependency observations. The design effect should be
estimated from the phase-one per-root spread and revised after a short phase-two
run; 1.5–2.0 is a conservative starting range given that some roots share
packages.

For a between-ecosystem claim, a two-proportion comparison (two-sided 5%, 80%
power) needs roughly:

| Difference to detect | Roots per ecosystem, design effect 1.0 | Design effect 2.0 |
| --- | ---: | ---: |
| 20 points (25% vs 45%) | ~86 | ~171 |
| 15 points (35% vs 50%) | ~167 | ~333 |

With four ecosystems, the 15-point design is over 1,300 roots. That is the real
cost of a between-ecosystem claim. Phase two should state which comparison it is
powered for and report the rest as descriptive.

Recommended phase-two scope:

- **2a, descriptive:** ~350 roots overall, stratified by ecosystem, for a ±5
  point overall estimate. Report per-ecosystem estimates with intervals but do
  not test differences.
- **2b, comparative:** only if the working group needs a between-ecosystem
  claim. Power it explicitly and budget for the larger sample.

## 5. Pre-register the analysis

Before collection, write down and hash:

- The frame, snapshot date, and inclusion rule.
- The random seed and the draw.
- The unit of analysis: dependency observation, with root-level clustering.
- The denominator for each headline metric.
- The low-score threshold (5.0) and the sensitivity grid (3.0–8.0).
- The definition of "weak": low score, advisory, or the union. If the union
  stays, also report the two signals separately.
- The missing-data rule: unknown is excluded from score-based rates and reported
  as a separate coverage rate; it is never counted as passing.
- The minimum denominator for a published check row (currently 10 applicable
  repositories).
- The public-naming policy and the review step.
- The tool version and config hash used for the run.

Any change after collection is a documented deviation, not a quiet edit.

## 6. Report coverage before estimates

Every estimate should be accompanied by:

- The number of roots drawn, collected, and excluded, with reasons.
- The share of observations with a known overall score.
- The share with a mapped source repository.
- Missing-data counts by reason, per ecosystem.
- Wilson or cluster-robust intervals, labelled with the method.

A rate over 60% of the intended observations is not the same claim as a rate
over 95%. The report should say which one it is.

## 7. Keep the existing boundaries

Phase two does not need a new architecture. It keeps:

- deps.dev resolved graphs as the tree source.
- Scorecard as a hygiene signal, not a verdict.
- OSV matches as advisory presence, not exploitability.
- Explicit failure for Go and NuGet.
- Syft and GUAC as optional artifact-level validation, not core inputs.
- Separate reporting of root score and inherited tree risk.

The likely code addition is a frame-aware sampler: read a complete frame, apply
the inclusion rule, draw within strata with a recorded seed, record inclusion
probabilities, and emit the same `roots` config the current pipeline already
consumes. The existing hash logic can be reused; analysis code should not
change.

## 8. Questions for the working group

These change the headline numbers and should be settled before phase two:

1. **Population and claim.** Which population, and which claim is phase two
   powered for: overall descriptive, per-ecosystem, or between-ecosystem?
2. **Stratification.** Ecosystem only, or ecosystem plus Criticality Score or
   graph-size band?
3. **Unit and denominator.** Dependency observations, unique package versions,
   or roots? We recommend observations with root-level clustering.
4. **Weak definition.** One union flag, or separate hygiene and vulnerability
   axes?
5. **Missing data.** Exclude unknowns from score-based rates and publish
   coverage, or impute? We recommend the former.
6. **Snapshot policy.** One pinned date for frame, graphs, Scorecard, and OSV.
7. **Public naming.** Named packages and repositories with context, or
   aggregated output until a review step?
8. **Scope.** Runtime dependencies only, or dev/build/test reported separately?

## 9. Readings

- Baltes, S. and Ralph, P. "Sampling in Software Engineering Research: A
  Critical Review and Guidelines." *Empirical Software Engineering*, 2022.
- Nagappan, N., Zimmermann, T., and Bird, C. "Diversity in Software Engineering
  Research." *FSE*, 2013.

The first is the practical guide for choosing and defending the sample. The
second is for measuring whether the sample represents the population.

## 10. Definition of done for phase two

- A published frame with a hash and a date.
- A recorded random draw with inclusion probabilities.
- A pre-registered analysis plan.
- A collection run with a pinned snapshot and documented non-response.
- A report that separates description from inference and states coverage.
- A revision of the design effect and sample size after the first tranche.
