# Committed data

These directories are committed so a reviewer can inspect the pilot without
running the collection step. They are outputs, not hand-edited files.

## `data/pilot`

Produced by:

```bash
bearpipe run --config config/pilot-2026-12.json --out data/pilot
```

Collected on 2026-12-08. Roots: express 5.3.0, body-parser 2.2.0, requests
2.34.2, httpx 0.28.1, spring-core 6.2.0, spring-web 6.2.0, serde 1.0.203, and
serde_json 1.0.133.

`dataset.json` is the enriched raw data. `manifest.json` hashes every generated
file except the HTTP cache, which is not committed. `dashboard.html` is the
interactive view of the same analysis and opens directly from disk.
`scripts/verify_reproducible.sh` re-analyzes this directory offline and checks
that the outputs are unchanged.

To recollect with the same cache on a machine that has it:

```bash
bearpipe run --config config/pilot-2026-12.json --out data/pilot --offline
```

To collect fresh data, omit `--offline` and use `--refresh` if you also want to
bypass the cache.

## `data/flask-sbom`

A single-root run used for the Syft and GUAC integrations.

- `dataset.json` is Flask 3.1.3 resolved through deps.dev.
- `sbom/flask-venv.cdx.json` is a real Syft CycloneDX scan of a virtualenv.
- `sbom/comparison.json` compares the graph with the SBOM.
- `guac/flask.cdx.json` is the exported CycloneDX 1.5 document.
- `guac/verification.json` is the result of ingesting that document into GUAC
  v1.1.0 and querying it back; `scripts/run_guac.sh` regenerates it when the
  GUAC binaries are installed.

The scanner environment adds extras (`pip`, `requests`, and its dependencies);
none of the expected Flask packages is missing. See `docs/guac-syft.md`.
