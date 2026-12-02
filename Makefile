.PHONY: install test lint run docker

install:
	pip install -e ".[dev]"

test:
	pytest -q

lint:
	ruff check .

run:
	teachbot serve --reload

docker:
	docker compose up --build
