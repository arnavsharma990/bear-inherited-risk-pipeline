# Case-study pilot write-up

This is the write-up the mentor asked for: the eight roots are **case studies**,
not a prevalence estimate. It records why each root was chosen, what the pilot
can and cannot claim, and what has to change before phase two.

## What this pilot is for

The pilot answers a narrow question:

> Can a reproducible pipeline surface inherited risk — weak dependency
> repositories, risk below the direct dependencies, and packages shared across
> trees — in a way that is honest about missing data?

It does **not** answer:

> What percentage of open-source projects inherit risk?

That second claim needs a defined population and a random sample. The eight
roots were chosen to exercise the pipeline, not to represent an ecosystem.

## Claim ladder

Use the weakest claim that the data supports.

| Claim | Supported now? | Why |
| --- | --- | --- |
| “In these eight trees, we observed…” | Yes | The roots and graph snapshots are committed and reproducible. |
| “The pipeline can measure depth, missing data, and shared packages…” | Yes | The outputs and tests demonstrate the mechanics. |
| “X% of projects in ecosystem E do Y.” | No | There is no sampling frame and no random selection. |
| “Ecosystem A differs from ecosystem B.” | No | Two roots per ecosystem cannot support a between-ecosystem comparison. |

The report and README use the first two forms. They should not be read as the
third or fourth.

## Root selection criteria

The roots were chosen to cover four package formats, a range of graph sizes, and
a mix of strong and weak trees. Two roots per ecosystem allow a within-ecosystem
sanity check, not a comparison.

| Root | Ecosystem | Deps | Root score | Why it is in the pilot |
| --- | --- | ---: | ---: | --- |
| `express@5.3.0` | npm | 67 | 8.9 | Large, widely used tree with a strong root score; shows inherited risk under a healthy root. |
| `body-parser@2.2.0` | npm | 44 | 7.9 | Mid-size tree that is also a dependency of Express; exposes structural sharing between roots. |
| `requests@2.34.2` | PyPI | 4 | 7.7 | Small, clean tree with no weak dependencies; a negative/control case. |
| `httpx@0.28.1` | PyPI | 6 | 5.6 | Small tree with a borderline root score; tests a shallower PyPI graph. |
| `spring-core@6.2.0` | Maven | 1 | 6.2 | Tiny Maven graph; tests `groupId:artifactId` names and purl handling. |
| `spring-web@6.2.0` | Maven | 5 | 6.2 | Small Maven graph whose tree contains an advisory-bearing `spring-core`; tests the advisory signal. |
| `serde@1.0.203` | Cargo | 5 | 5.2 | Small Cargo graph; tests Cargo resolution and depth. |
| `serde_json@1.0.133` | Cargo | 40 | 6.5 | Larger Cargo tree; tests depth and sharing with `serde`. |

These are **not independent observations**. `body-parser` is part of the
Express tree, so packages shared between them are structural, not evidence that
unrelated projects rely on the same weak package. For a larger study, roots must
be sampled in a way that accounts for nesting and for shared dependencies.

## What the pilot observed

These are case-study counts, not rates for an ecosystem.

- 59 of 172 dependency observations carried a low Scorecard score or a public
  advisory.
- 42 of those observations sat at depth 2 or deeper.
- 6 of 8 roots contained at least one weak dependency.
- 5 of 8 roots contained at least one hidden weak dependency.
- 2 of 3 roots with a good overall score (>= 7.0) still inherited weakness.
- 17 weak package versions appeared in more than one root tree.

The dependency observation is one package version reached from one root. Unique
package versions are reported separately (123 in this run). Check prevalence is
repo-level, because one repository can publish several packages.

## Root repo versus dependency tree

Two different measurements are reported:

1. **Root repo score.** The root project's own Scorecard result. This describes
   the project's repository practices.
2. **Inherited tree risk.** The low scores and advisories of the packages the
   root depends on. This describes what the root inherits.

The headline inherited-risk numbers are about the tree, not the root repository.
A root can score well and still have a risky tree; that is the point of the
pilot, not a contradiction.

## Missing data and source mixing

- 33 of 172 dependency observations had no overall Scorecard score. They are
  `unknown`, never zero and never passing.
- 31 unknowns came from repositories with no Scorecard result; 2 came from
  packages with no source repository in deps.dev.
- 88 repositories used the live Scorecard API and 8 used a dated deps.dev
  snapshot. Source and date are recorded, but the mixed snapshot dates are a
  limitation for a larger study.

`missing_data.csv` and `packages.csv` keep the reasons, so a reader can separate
“no repository mapped” from “repository exists but is not scored.”

## Independence and stratification

The pilot has two roots per ecosystem. They are not independent:

- Express and body-parser are nested.
- Several npm packages appear in both trees.
- Cargo roots share `quote` and other transitive packages.

For phase two, sample within ecosystem strata and report stratum-level estimates.
At minimum, do not treat dependency observations as independent draws. If the
analysis compares ecosystems, use a power analysis and a method that accounts
for clustering or repeated packages.

## What phase two changes

Phase two will:

1. Define the population before sampling.
2. Randomly sample within ecosystem strata.
3. Use the pilot variance for a power analysis.
4. Pre-register the metrics, thresholds, and missing-data rules.
5. Report selection probabilities and coverage alongside the estimates.

See [`phase-two.md`](phase-two.md) for the design.

## Readings

- Baltes, S. and Ralph, P. “Sampling in Software Engineering Research: A Critical
  Review and Guidelines.” *Empirical Software Engineering*, 2022.
- Nagappan, N., Zimmermann, T., and Bird, C. “Diversity in Software Engineering
  Research.” *FSE*, 2013.

The first is the practical guide for choosing and defending a sample. The second
is for measuring how representative the sample actually is.
