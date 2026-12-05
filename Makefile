.PHONY: build build-arch-query build-arch-analyzer build-arch-doc test test-python test-arch-query test-arch-analyzer test-arch-doc clean lint lint-python lint-go

build: build-arch-query build-arch-analyzer build-arch-doc

build-arch-query:
	$(MAKE) -C src/arch-query build

build-arch-analyzer:
	$(MAKE) -C src/arch-analyzer build

build-arch-doc:
	$(MAKE) -C src/arch-doc build

test: test-python test-arch-query test-arch-analyzer test-arch-doc

test-python:
	uv run pytest -q tests/test_agent_runner.py tests/test_architecture_baseline.py tests/test_architecture_corpus.py tests/test_architecture_routing.py tests/test_cli.py tests/test_distribution.py tests/test_pipeline_orchestration.py tests/test_snapshot_regression.py tests/test_static_analysis.py tests/test_validate_architecture.py

test-arch-query:
	$(MAKE) -C src/arch-query test

test-arch-analyzer:
	$(MAKE) -C src/arch-analyzer test

test-arch-doc:
	$(MAKE) -C src/arch-doc test

clean:
	$(MAKE) -C src/arch-query clean
	$(MAKE) -C src/arch-analyzer clean
	$(MAKE) -C src/arch-doc clean

lint: lint-python lint-go

lint-python:
	uv run ruff check .

lint-go:
	$(MAKE) -C src/arch-query lint
	$(MAKE) -C src/arch-analyzer lint
	$(MAKE) -C src/arch-doc lint
