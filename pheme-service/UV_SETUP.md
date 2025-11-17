# Pheme Service - UV & Ruff Setup Guide

This project uses **UV** for ultra-fast Python package management and **Ruff** for lightning-fast linting and formatting.

## 🚀 Quick Start

### 1. Install UV

UV is a blazing-fast Python package installer and resolver, written in Rust.

```bash
# Install UV (one-time setup)
make uv-setup

# Or manually:
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. Install Dependencies

```bash
# Install all dependencies with UV
make install

# Or manually:
uv pip sync pyproject.toml
uv pip install -e ".[dev,ai,monitoring]"
```

### 3. Set Up Pre-commit Hooks

```bash
# Install pre-commit hooks
make pre-commit-install

# Or manually:
uv run pre-commit install --install-hooks
uv run pre-commit install --hook-type commit-msg
```

## 📦 UV Commands

### Dependency Management

```bash
# Sync dependencies from pyproject.toml
make uv-sync

# Upgrade all dependencies
make uv-upgrade

# Add a new dependency
uv pip install package-name

# Add to pyproject.toml manually, then sync
uv pip sync pyproject.toml
```

### Virtual Environment

UV automatically manages virtual environments:

```bash
# Create a new virtual environment
uv venv

# Activate virtual environment (if needed)
source .venv/bin/activate  # Unix/macOS
# or
.venv\Scripts\activate  # Windows
```

## 🧹 Ruff - Linting & Formatting

Ruff is an extremely fast Python linter and formatter, written in Rust.

### Linting

```bash
# Run linter
make lint

# Fix auto-fixable issues
make lint-fix

# Or manually:
uv run ruff check app/ tests/
uv run ruff check --fix app/ tests/
```

### Formatting

```bash
# Format code
make format

# Check formatting without changes
make format-check

# Or manually:
uv run ruff format app/ tests/
uv run ruff format --check app/ tests/
```

## 🔧 Pre-commit Configuration

The project uses an optimized pre-commit configuration with:

- **Ruff** for linting and formatting (replaces Black, isort, flake8, and more)
- **Bandit** for security checks
- **MyPy** for type checking
- **Hadolint** for Dockerfile linting
- **SQLFluff** for SQL formatting
- **Prettier** for YAML/JSON/Markdown formatting
- **Detect-secrets** for preventing credential leaks

### Running Pre-commit

```bash
# Run on all files
make pre-commit-run

# Run on staged files only
git commit  # pre-commit runs automatically

# Update hooks to latest versions
make pre-commit-update
```

### Bypassing Pre-commit (Emergency Only!)

```bash
# Skip pre-commit hooks (use sparingly)
git commit --no-verify -m "Emergency fix"
```

## 🏃 Running the Application

### Development Mode

```bash
# Start development server with hot-reload
make dev

# Or manually:
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Production Mode

```bash
# Run with production settings
make prod-run

# Or manually:
uv run gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

## 🐳 Docker with UV

The project includes optimized Dockerfiles that use UV:

### Development Docker

```bash
# Start all services (uses Dockerfile.dev)
make docker-up

# This uses docker-compose.yml which references Dockerfile.dev
# Hot-reload is enabled, code changes reflect immediately
```

### Production Docker

```bash
# Build and run production containers
docker-compose -f docker-compose.prod.yml up -d

# This uses multi-stage Dockerfile for minimal image size
```

## 🧪 Testing

### Run All Tests

```bash
# Run tests with coverage
make test

# Or manually:
uv run pytest --cov=app --cov-report=html --cov-report=term -xvs
```

### Test Categories

```bash
# Unit tests only
make test-unit

# Integration tests only
make test-integration

# Watch mode (auto-rerun on changes)
make test-watch
```

## 🔍 Code Quality Checks

### Run All Checks

```bash
# Run linting, formatting, security, and tests
make check

# For CI/CD pipelines
make ci
```

### Individual Checks

```bash
# Security scanning
make security

# Type checking
uv run mypy app/

# Check for secrets
uv run detect-secrets scan
```

## 📊 Performance Benefits

### UV vs pip

- **10-100x faster** package installation
- **Parallel downloads** and extraction
- **Built-in caching** with intelligent invalidation
- **Rust-powered** performance

### Ruff vs Traditional Tools

- **10-100x faster** than Flake8
- **Replaces multiple tools**: Black, isort, pyupgrade, and more
- **Single configuration** in pyproject.toml
- **Automatic fixes** for most issues

## 🛠️ Configuration Files

### pyproject.toml

Central configuration for:
- Project metadata
- Dependencies
- UV settings
- Ruff rules
- MyPy settings
- pytest configuration
- Coverage settings

### .pre-commit-config.yaml

Pre-commit hooks configuration with:
- Optimized hook ordering
- Parallel execution where possible
- Smart caching
- CI/CD integration

## 🎯 Best Practices

1. **Always use UV commands** through Make or directly
2. **Run pre-commit before pushing** to avoid CI failures
3. **Keep dependencies updated** with `make uv-upgrade`
4. **Use Ruff's autofix** to save time on formatting
5. **Check coverage** to maintain >80% test coverage

## 🐛 Troubleshooting

### UV Installation Issues

```bash
# If UV is not found after installation
source $HOME/.cargo/env

# Add to your shell profile (.bashrc, .zshrc, etc.)
export PATH="$HOME/.cargo/bin:$PATH"
```

### Dependency Conflicts

```bash
# Clear UV cache
uv cache clean

# Reinstall dependencies
uv pip sync pyproject.toml --force-reinstall
```

### Pre-commit Failures

```bash
# Update pre-commit hooks
make pre-commit-update

# Clear pre-commit cache
pre-commit clean
pre-commit install --install-hooks
```

### Ruff Issues

```bash
# Clear Ruff cache
rm -rf .ruff_cache/

# Check Ruff version
uv run ruff --version

# Update Ruff
uv pip install --upgrade ruff
```

## 📚 Additional Resources

- [UV Documentation](https://github.com/astral-sh/uv)
- [Ruff Documentation](https://docs.astral.sh/ruff/)
- [Pre-commit Documentation](https://pre-commit.com/)
- [FastAPI Best Practices](https://fastapi.tiangolo.com/tutorial/)

---

For more information, see the main [README.md](README.md)