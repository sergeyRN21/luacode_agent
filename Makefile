.PHONY: install test run dev docker-clean docker-up docker-down benchmark lint

# Installation
install:
	pip install -r requirements.txt
	cd web && npm install

# Testing
test:
	pytest tests/ -v

test-cov:
	pytest tests/ --cov=src --cov-report=term-missing

# Running
run-cli:
	python src/main.py

run-api:
	python -m uvicorn src.api:app --reload --port 8000

run-web:
	cd web && npm run dev

# Development
dev:
	@echo "Starting API and Web in development mode..."
	@echo "API: http://localhost:8000"
	@echo "Web: http://localhost:3000"
	python -m uvicorn src.api:app --reload --port 8000 &
	cd web && npm run dev

# Docker
docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

docker-clean:
	docker-compose down -v --rmi all

# Benchmark
benchmark:
	python examples/benchmark.py --output results.json

benchmark-local:
	python examples/benchmark.py --local --output results-local.json

# Linting
lint:
	python -m py_compile src/*.py

# Help
help:
	@echo "LocalScript - Available commands:"
	@echo ""
	@echo "  install        - Install dependencies"
	@echo "  test           - Run tests"
	@echo "  test-cov       - Run tests with coverage"
	@echo "  run-cli        - Run CLI mode"
	@echo "  run-api        - Run API server"
	@echo "  run-web        - Run web UI"
	@echo "  dev            - Run API + Web in dev mode"
	@echo "  docker-build   - Build Docker images"
	@echo "  docker-up      - Start Docker containers"
	@echo "  docker-down    - Stop Docker containers"
	@echo "  docker-logs    - View Docker logs"
	@echo "  docker-clean   - Clean Docker resources"
	@echo "  benchmark      - Run benchmark suite"
	@echo "  benchmark-local - Run benchmark with local model"
	@echo "  lint           - Lint Python files"
	@echo "  help           - Show this help"
