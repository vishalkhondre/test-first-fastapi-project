#!/bin/sh
set -eu

ruff check app tests
ruff format --check app tests
pytest -q --cov --cov-report=term-missing
