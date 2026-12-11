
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
	@echo "make api       Start the REST API server"
	@echo "make dashboard Start the investigation dashboard"
	@echo "make evaluate  Run evaluation and robustness benchmarks"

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
	$(UV) run ruff check src tests dashboard evaluation main.py

format:
	$(UV) run ruff format src tests dashboard evaluation main.py

fix:
	$(UV) run ruff check src tests dashboard evaluation main.py --fix
	$(UV) run ruff format src tests dashboard evaluation main.py

check: lint test

clean:
	rm -rf .pytest_cache .ruff_cache .mypy_cache
	rm -rf htmlcov .coverage
	find src tests -type d -name "__pycache__" \
		-prune -exec rm -rf {} +
.PHONY: api dashboard evaluate train-vision evaluate-vision evaluate-holdout

evaluate-holdout:
	$(UV) run python -m evaluation.generate_holdout
	$(UV) run python -m evaluation.holdout_benchmark

train-vision:
	$(UV) run python scripts/train_damage.py

evaluate-vision:
	$(UV) run python scripts/evaluate_damage.py
evaluate:
	$(UV) run python -m evaluation.benchmark
dashboard:
	$(UV) run python -m streamlit run dashboard/app.py
api:
	$(UV) run uvicorn src.api:app --host 127.0.0.1 --port 8000
.PHONY: frontend frontend-install frontend-build

frontend-install:
	cd frontend && npm ci

frontend:
	cd frontend && npm run dev

frontend-build:
	cd frontend && npm run build

.PHONY: frontend frontend-install frontend-build

frontend-install:
	cd frontend && npm ci

frontend:
	cd frontend && npm run dev

frontend-build:
	cd frontend && npm run build
