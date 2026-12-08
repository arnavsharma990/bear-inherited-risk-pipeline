.PHONY: install test analyze verify sbom guac clean

install:
	python3 -m pip install -e ".[dev]"

test:
	pytest

analyze:
	PYTHONPATH=src python3 -m bearpipe analyze --data data/pilot

verify:
	./scripts/verify_reproducible.sh

sbom:
	PYTHONPATH=src python3 -m bearpipe sbom \
		--data data/flask-sbom \
		--root pkg:pypi/flask@3.1.3 \
		--sbom data/flask-sbom/sbom/flask-venv.cdx.json \
		--out data/flask-sbom/sbom/comparison.json

guac:
	PYTHONPATH=src python3 -m bearpipe guac \
		--data data/flask-sbom \
		--root pkg:pypi/flask@3.1.3 \
		--out data/flask-sbom/guac/flask.cdx.json

clean:
	rm -rf .pytest_cache src/*.egg-info **/__pycache__
