.PHONY: test lint demo dashboard verify clean

test:
	pytest

lint:
	ruff check src tests

demo:
	bearpipe analyze --data data/pilot

dashboard:
	bearpipe dashboard --data data/pilot

verify:
	bash scripts/verify_reproducible.sh

clean:
	rm -rf .pytest_cache .ruff_cache .coverage htmlcov
	find . -name "__pycache__" -type d -prune -exec rm -rf {} +
