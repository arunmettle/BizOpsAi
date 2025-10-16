PY = python
PIP = $(PY) -m pip

.PHONY: format lint type test migrate stamp revision seed

format:
	ruff --fix .
	black .
	isort .

lint:
	ruff .
	black --check .
	isort --check-only .

type:
	mypy .

test:
	pytest -q

migrate:
	alembic -c alembic.ini upgrade head

revision:
	alembic -c alembic.ini revision --autogenerate -m "auto"

stamp:
	alembic -c alembic.ini stamp head

seed:
	$(PY) -m app.scripts.seed
