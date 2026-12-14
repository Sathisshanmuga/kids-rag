PYTHON := .venv/bin/python

.PHONY: help clean test test-unit test-integration run

help:
	@echo "make clean            Remove caches"
	@echo "make test-unit        Run unit tests"
	@echo "make test-integration Run integration tests (needs Ollama)"
	@echo "make test             Run unit tests, then integration tests"
	@echo "make run              Start the app on http://127.0.0.1:8000"

clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -rf .pytest_cache

test-unit:
	$(PYTHON) -m pytest tests/unit -q

test-integration:
	$(PYTHON) -m pytest tests/integration -q

test: test-unit test-integration

run:
	$(PYTHON) -m uvicorn main.app:app --host 127.0.0.1 --port 8000