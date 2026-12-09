
.DEFAULT_GOAL := help

UV := uv
PYTHON := $(UV) run python
CLAIM ?= CLM-SYN-001

.PHONY: help install run demo claim json test coverage \
        lint format fix check clean

help:
	@echo "DeepCore VeriClaim"
	@echo ""
	@echo "make install   Install project dependencies"
	@echo "make run       Process all synthetic claims"
	@echo "make demo      Run detailed demonstration"
	@echo "make claim     Process one claim (CLAIM=...)"
	@echo "make json      Print machine-readable results"
	@echo "make test      Run all tests"
	@echo "make coverage  Generate coverage report"
	@echo "make lint      Check code quality"
	@echo "make format    Format Python source"
	@echo "make fix       Fix lint and formatting issues"
	@echo "make check     Run lint and tests"
	@echo "make clean     Remove generated caches"

install:
	$(UV) sync --frozen

run:
	$(PYTHON) main.py

demo:
	$(PYTHON) main.py --verbose

claim:
	$(PYTHON) main.py --claim-id $(CLAIM) --verbose

json:
	$(PYTHON) main.py --json

test:
	$(UV) run pytest -v

coverage:
	$(UV) run pytest --cov=src --cov-report=term-missing \
		--cov-report=html

lint:
	$(UV) run ruff check src tests main.py

format:
	$(UV) run ruff format src tests main.py

fix:
	$(UV) run ruff check src tests main.py --fix
	$(UV) run ruff format src tests main.py

check: lint test

clean:
	rm -rf .pytest_cache .ruff_cache .mypy_cache
	rm -rf htmlcov .coverage
	find src tests -type d -name "__pycache__" \
		-prune -exec rm -rf {} +
