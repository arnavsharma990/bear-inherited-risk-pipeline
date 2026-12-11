# Mapping this prototype to the BEAR project

This note connects the repository to the mentorship brief: the three questions, the
deliverables, the 12-week plan, and the open design questions. It is written for a reviewer who
wants to know what already works and what the mentorship would add.

## Why this project

A project can have a strong OpenSSF Scorecard result and still resolve a tree of poorly
maintained or vulnerable dependencies. That gap is the interesting part of supply-chain risk:
it is inherited, not declared. This prototype already measures the gap end to end on eight
documented case studies, and it is deliberately explicit about what a convenience sample
cannot claim.

## The three questions

| Brief question | What the prototype already does | What the mentorship adds |
| --- | --- | --- |
| **Common security gaps**: which checks fail most, and does it differ by ecosystem? | Repo-level check prevalence with Wilson intervals, overall and per ecosystem (`check_prevalence_by_ecosystem.csv`), plus interpretation notes for CII-Best-Practices and Signed-Releases | A probability sample large enough to compare ecosystems without over-reading two roots per stratum |
| **Hidden dependency risk**: how often do well-scored projects depend on weak packages? | Per-root inherited metrics: weak share, hidden weak (depth ≥ 2), unknown coverage, and the "good roots, risky trees" summary. In the pilot, 6/8 roots inherited weakness and 2/3 good-scoring roots did too | A powered estimate, cluster-aware intervals, and a pre-registered definition of "weak" |
| **Shared weak points**: do many projects rely on the same few weak packages? | Shared-package table, per-root reach, and a concentration curve. 17 weak package versions were shared by 2+ roots in the pilot | A larger frame to separate genuinely shared choke points from artefacts of nested roots |

## Deliverables in the brief

| Brief deliverable | Status in this repository |
| --- | --- |
| **The pipeline** | Working: config validation, deps.dev graphs, BFS with caps and truncation, source-repo mapping, Scorecard with fallback, OSV batch queries, content-addressed cache, deterministic outputs, 50+ tests |
| **A public dataset** | Committed pilot dataset with `manifest.json` hashes and a byte-for-byte reproducibility script. The schema is documented in `data/README.md` and `docs/methods.md` |
| **A short report** | Generated `report.md` / `report.html` with scope, the three questions, threshold sensitivity, missing-data handling and a fairness section |
| **A final presentation** | Not in the repo; the dashboard is built to be demoed. `docs/pilot-writeup.md` is the narrative backbone |
| **A user guide** | `README.md` (quickstart and CLI), `CONTRIBUTING.md`, plus `docs/methods.md` and `docs/guac-syft.md` |

## 12-week plan

The brief's milestones, mapped to this prototype:

| Week | Brief milestone | Already possible | Mentorship work |
| --- | --- | --- | --- |
| 1–4 | Set up tools, review earlier research, agree sample | Tools are stdlib-only and the pipeline runs offline; the pilot config exists | Agree the frame, stratification and claim; review Scorecard-vulnerability literature with mentors |
| 5–6 | Scorecard results and SBOMs for sample + dependencies | Scorecard collection, caching, Syft/CycloneDX comparison, GUAC export | Scale the sample; pin one snapshot date; run Syft on real builds where available |
| 7–8 | Data linked in GUAC, first answers | GUAC CycloneDX export and a verification script; the three questions are computed in analysis | Ingest the larger graph into GUAC and reconcile it with deps.dev |
| 9–11 | Analyse patterns, publish dataset | Analysis, bands, concentration, dashboard, manifest | Add clustering-aware intervals, finalise the public dataset and its license |
| 12 | Report, user guide, presentation | Report and dashboard generators | Polish narrative, present |

## Open design questions from the brief

| Question | Current stance in the repo | Proposed next step |
| --- | --- | --- |
| **Sampling** | Deterministic hash sample over a curated pool; explicitly not a documented frame and not Criticality-stratified | Define a dated frame, stratify by ecosystem, optionally by Criticality Score, and record inclusion probabilities (`docs/phase-two.md`) |
| **Thresholds** | Overall score with a 5.0 low cut-off and 7.0 good-root cut-off; full grid 3.0–8.0; raw scores retained | Pre-register the cut-off and report the union signal (score or advisory) separately from each signal |
| **Missing data** | Unknown is never zero and never passing; four reasons are recorded per package; coverage is reported before rates | Exclude unknowns from score-based rates and publish coverage per ecosystem; decide whether to impute nothing (recommended) |
| **Depth** | BFS shortest path with `max_depth: 6` and `max_nodes_per_root: 250`; truncation is recorded, not hidden | Test sensitivity to depth and node caps on the phase-two sample; report truncated roots explicitly |
| **Fair reporting** | Repo-level denominators, no guessed repos, no new vulnerability disclosure, maintainer-facing framing | Agree a public-naming policy and a review step before publishing named packages |

## What the mentorship would add

1. A documented sampling frame and a probability draw with inclusion probabilities.
2. Pre-registration of the metrics, thresholds and missing-data rules before collection.
3. Cluster-aware variance and a powered design for at least one claim.
4. A pinned snapshot across deps.dev, Scorecard and OSV.
5. A maintainer-friendly report and a public dataset with a clear license.
6. A GUAC-linked view of the same graph for artifact-level reconciliation.

## Skills fit

The brief asks for basic Python or Go, Git/GitHub and an interest in supply-chain security;
nice-to-haves are GitHub Actions, JSON, SBOM formats and GraphQL. This prototype exercises all
of those: Python pipeline, GitHub Actions CI, JSON dataset contracts, CycloneDX/Syft, GUAC
GraphQL verification, and reproducible data packaging. The bigger gap is not code but
statistical design, which is exactly what the mentors' guidance is for.

## Boundaries I would keep

- Scorecard is a hygiene signal, not a verdict on a maintainer.
- OSV matches are advisory presence, not reachability or exploitability.
- Unknown stays unknown.
- Phase one is case studies; only a probability sample supports an ecosystem rate.
