.PHONY: install migrate seed run test lint check

install:
	python -m pip install -e ".[dev]"

migrate:
	python manage.py migrate

seed:
	python manage.py ingest_public_datasets --source fixtures

run:
	python manage.py runserver

test:
	python -m pytest

lint:
	python -m ruff format --check .
	python -m ruff check .
	python manage.py check

check: lint test
