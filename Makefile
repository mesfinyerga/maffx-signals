# MaffFx Trading Signals Bot Makefile

.PHONY: help install setup test run clean backup docker-build docker-run

help:
	@echo "MaffFx Trading Signals Bot - Available Commands:"
	@echo ""
	@echo "  install     - Install dependencies"
	@echo "  setup       - Run initial setup"
	@echo "  test        - Run tests"
	@echo "  run         - Run the bot"
	@echo "  clean       - Clean temporary files"
	@echo "  backup      - Create database backup"
	@echo "  docker-build - Build Docker image"
	@echo "  docker-run  - Run with Docker Compose"
	@echo ""

install:
	pip install -r requirements.txt

install-dev:
	pip install -r requirements-dev.txt

setup:
	python scripts/setup.py

init-db:
	python scripts/init_db.py

test:
	pytest tests/ -v

test-cov:
	pytest tests/ --cov=. --cov-report=html

run:
	python main.py

run-dev:
	python scripts/run.py

clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type f -name "*.log" -delete
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf dist
	rm -rf build
	rm -rf *.egg-info

backup:
	python scripts/backup_db.py backup

docker-build:
	docker build -t maffx-signals .

docker-run:
	docker-compose up -d

docker-stop:
	docker-compose down

docker-logs:
	docker-compose logs -f maffx-bot

format:
	black .
	isort .

lint:
	flake8 .
	mypy .

pre-commit:
	pre-commit run --all-files
