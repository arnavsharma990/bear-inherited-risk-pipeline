# Contributing

This is a prototype for the OpenSSF BEAR mentorship project. Small, focused
changes with tests are welcome.

## Setup

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"
```

## Before opening a pull request

```bash
ruff check src tests    # lint
pytest                  # unit tests
bash scripts/verify_reproducible.sh   # committed pilot outputs still match
```

## Regenerating committed data

Outputs under `data/pilot` and `data/flask-sbom` are generated, not hand-edited.
After changing analysis or output code:

```bash
bearpipe analyze --data data/pilot
bearpipe analyze --data data/flask-sbom
bash scripts/verify_reproducible.sh
```

Commit the dataset together with the regenerated outputs and `manifest.json` so
reviewers can reproduce the run offline.

## Style

- Standard library only in the pipeline; the dashboard is plain HTML/CSS/JS.
- Type hints on public functions.
- A missing score is `unknown`, never zero and never passing.
- New metrics need a definition in `docs/methods.md` and a test in `tests/`.
