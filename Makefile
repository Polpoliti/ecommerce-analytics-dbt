.DEFAULT_GOAL := help
DBT := cd dbt && uv run dbt
DBT_ARGS := --project-dir . --profiles-dir .

help:  ## Show the available commands
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-8s %s\n", $$1, $$2}'

setup:  ## Install dependencies and git hooks
	uv sync
	uv run pre-commit install

data:  ## Download and verify the raw datasets
	uv run python -m ecommerce.ingest

build:  ## Build every dbt model and run every dbt test
	$(DBT) build $(DBT_ARGS)

export:  ## Export the analytics marts for the dashboard
	uv run python -m ecommerce.export

ab:  ## Run the A/B test analysis
	uv run python -m ecommerce.abtest

all: data build export ab  ## Full pipeline: data, models, exports, A/B results

docs-check:  ## Fail if any model column has no description
	$(DBT) docs generate $(DBT_ARGS)
	uv run python -m ecommerce.docs_coverage

docs:  ## Generate and serve the dbt docs (lineage graph) on port 8080
	$(DBT) docs generate $(DBT_ARGS)
	$(DBT) docs serve $(DBT_ARGS) --port 8080

run:  ## Start the dashboard on http://localhost:8501
	uv run streamlit run app/streamlit_app.py

test:  ## Run the Python tests
	uv run pytest

lint:  ## Lint and check formatting (Python and SQL)
	uv run ruff check .
	uv run ruff format --check .
	uv run sqlfluff lint dbt/models dbt/tests

format:  ## Auto-fix lint and formatting
	uv run ruff check --fix .
	uv run ruff format .
	uv run sqlfluff fix dbt/models dbt/tests

clean:  ## Remove the warehouse and dbt build outputs
	rm -rf warehouse/*.duckdb dbt/target dbt/logs

.PHONY: help setup data build export ab all docs-check docs run test lint format clean
