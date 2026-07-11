# China Fund Top10 - Makefile (like Maven lifecycle for Python)
.PHONY: install test test-cov security run clean lint

# Install dependencies (like mvn install)
install:
	pip install -r requirements.txt

# Run tests (like mvn test)
test:
	python3 -m pytest tests/ -v

# Run tests with coverage (like mvn verify with jacoco)
test-cov:
	python3 -m pytest tests/ --cov=src --cov-report=term-missing --cov-report=html

# Security scan (like mvn spotbugs/pmd)
security:
	bandit -r src/ -f json -o bandit-report.json 2>/dev/null || bandit -r src/ || true
	pip install safety 2>/dev/null; safety check 2>/dev/null || echo "Safety check skipped (needs API key)"

# Run the web app locally
run:
	uvicorn src.web:app --reload --host 0.0.0.0 --port 8000

# Clean generated files
clean:
	rm -rf __pycache__ .pytest_cache htmlcov .coverage bandit-report.json
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

# Lint and format check
lint:
	python3 -m pip install flake8 black 2>/dev/null
	python3 -m flake8 src/ --max-line-length=100 || true

# Full CI pipeline (like mvn verify)
ci: install test-cov security

# Run in production mode
run-prod:
	uvicorn src.web:app --host 0.0.0.0 --port 8000
