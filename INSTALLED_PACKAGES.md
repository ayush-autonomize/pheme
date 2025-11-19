# Backend (pheme-service) - Installed Packages

## Summary
- **Total Packages**: 200+
- **Package Manager**: UV (with Poetry compatibility)
- **Python Version**: 3.13
- **Installation Date**: November 18, 2025

## Core Framework & Web Server
- `fastapi==0.121.2` - Modern web framework
- `uvicorn==0.38.0` - ASGI web server
- `uvloop==0.22.1` - High-performance event loop
- `httptools==0.7.1` - Fast HTTP request parser
- `starlette==0.49.3` - ASGI toolkit
- `httpx==0.28.1` - HTTP client
- `aiohttp==3.13.2` - Async HTTP client/server

## Database & ORM
- `sqlalchemy==2.0.44` - SQL toolkit and ORM
- `alembic==1.17.2` - Database migration tool
- `asyncpg==0.30.0` - PostgreSQL async driver
- `aiosqlite==0.21.0` - SQLite async driver
- `psycopg2-binary` (implicit) - PostgreSQL driver

## Data Validation & Serialization
- `pydantic==2.12.4` - Data validation using Python type hints
- `pydantic-settings==2.12.0` - Pydantic settings management
- `pydantic-core==2.41.5` - Core validation engine
- `orjson==3.11.4` - Fast JSON serialization
- `ormsgpack==1.12.0` - MessagePack serialization

## Redis & Caching
- `redis==5.2.1` - Redis client
- `aioredis==2.0.1` - Async Redis client
- `cachetools==6.2.2` - Caching utilities

## Task Queue (Celery)
- `celery==5.5.3` - Distributed task queue
- `kombu==5.5.4` - Messaging library for Celery
- `billiard==4.2.3` - Process pool for Celery
- `vine==5.1.0` - Celery utilities
- `amqp==5.3.1` - AMQP protocol library

## Integration - JIRA
- `jira==3.10.5` - JIRA Python client

## Integration - Slack
- `slack-sdk==3.38.0` - Slack Python SDK

## Authentication & Security
- `python-keycloak==5.8.1` - Keycloak client
- `python-jose==3.5.0` - JWT implementation
- `cryptography==46.0.3` - Cryptography library
- `bcrypt==5.0.0` - Password hashing
- `passlib==1.7.4` - Password utilities
- `jwcrypto==1.5.6` - JWT/JWE utilities
- `pyasn1==0.6.1` - ASN.1 library
- `pyasn1-modules==0.4.2` - ASN.1 modules
- `rsa==4.9.1` - RSA cryptography
- `ecdsa==0.19.1` - ECDSA cryptography
- `pycparser==2.23` - C parser

## AI/ML & Embeddings
- `openai==2.8.1` - OpenAI API client
- `anthropic==0.73.0` - Anthropic/Claude API client
- `langchain==1.0.7` - LLM framework
- `langchain-core==1.0.5` - LangChain core
- `langgraph==1.0.3` - Graph-based AI framework
- `langgraph-sdk==0.2.9` - LangGraph SDK
- `langgraph-checkpoint==3.0.1` - LangGraph checkpointing
- `langgraph-prebuilt==1.0.4` - Pre-built LangGraph components
- `langsmith==0.4.43` - LangSmith tracing
- `sentence-transformers==5.1.2` - Sentence embeddings
- `fastembed==0.7.3` - Fast embedding model
- `torch==2.9.1` - PyTorch deep learning
- `transformers==4.57.1` - Hugging Face Transformers
- `tokenizers==0.22.1` - Fast tokenizers
- `tiktoken==0.12.0` - OpenAI tokenizer
- `scikit-learn==1.7.2` - Machine learning
- `numpy==2.3.5` - Numerical computing
- `scipy==1.16.3` - Scientific computing

## Vector Search & Knowledge Base
- `qdrant-client==1.16.0` - Qdrant vector database client
- `chromadb==1.3.4` - Chroma vector database

## Monitoring & Logging
- `structlog==25.5.0` - Structured logging
- `prometheus-client==0.23.1` - Prometheus metrics
- `opentelemetry-api==1.38.0` - OpenTelemetry API
- `opentelemetry-sdk==1.38.0` - OpenTelemetry SDK
- `opentelemetry-instrumentation==0.59b0` - OpenTelemetry instrumentation
- `opentelemetry-instrumentation-fastapi==0.59b0` - FastAPI instrumentation
- `opentelemetry-instrumentation-asgi==0.59b0` - ASGI instrumentation
- `opentelemetry-exporter-otlp-proto-grpc==1.38.0` - OTLP gRPC exporter
- `sentry-sdk==2.44.0` - Error tracking
- `elastic-apm==6.24.0` - Elastic APM monitoring
- `loguru==0.7.3` - Advanced logging
- `coloredlogs==15.0.1` - Colored log output
- `ecs-logging==2.2.0` - ECS log formatting

## Testing & Development
- `pytest==9.0.1` - Testing framework
- `pytest-asyncio==1.3.0` - Async pytest support
- `pytest-cov==7.0.0` - Coverage plugin
- `pytest-mock==3.15.1` - Mocking plugin
- `pytest-xdist==3.8.0` - Parallel testing
- `coverage==7.11.3` - Code coverage
- `factory-boy==3.3.3` - Test factories
- `faker==38.0.0` - Fake data generation

## Code Quality
- `ruff==0.14.5` - Fast Python linter/formatter
- `mypy==1.18.2` - Static type checker
- `pre-commit==4.4.0` - Git hooks framework
- `black` (via ruff) - Code formatter

## HTTP & Networking
- `requests==2.32.5` - HTTP client
- `requests-toolbelt==1.0.0` - HTTP utilities
- `requests-oauthlib==2.0.0` - OAuth for requests
- `urllib3==2.5.0` - HTTP client
- `dnspython==2.8.0` - DNS library
- `certifi==2025.11.12` - SSL certificates
- `oauthlib==3.3.1` - OAuth implementation

## Data Processing & Serialization
- `python-multipart==0.0.20` - Multipart form data
- `python-dateutil==2.9.0.post0` - Date utilities
- `pytz` (implicit) - Timezone support
- `tzdata==2025.2` - Timezone database

## Utilities & Helpers
- `python-dotenv==1.2.1` - .env file support
- `tenacity==9.1.2` - Retry library
- `backoff==2.2.1` - Backoff utilities
- `decorator==5.2.1` - Decorator utilities
- `email-validator==2.3.0` - Email validation
- `durationpy==0.10` - Duration parsing
- `defusedxml==0.7.1` - Safe XML parsing
- `jsonschema==4.25.1` - JSON schema validation
- `jsonpatch==1.33` - JSON patch library
- `jsonpointer==3.0.0` - JSON pointer library
- `yaml==6.0.3` - YAML parsing
- `click==8.3.1` - CLI framework
- `click-plugins==1.1.1.2` - Click plugins
- `click-didyoumean==0.3.1` - Click suggestions
- `click-repl==0.3.0` - Click REPL
- `typer==0.20.0` - CLI framework (Pydantic based)
- `watchdog==6.0.0` - File monitoring
- `watchfiles==1.1.1` - File change detection
- `markdown-it-py==4.0.0` - Markdown parser
- `mdurl==0.1.2` - URL parsing
- `rich==14.2.0` - Rich terminal output

## Kubernetes & Container Orchestration
- `kubernetes==33.1.0` - Kubernetes Python client

## Dependency Management
- `setuptools==80.9.0` - Package building
- `build==1.3.0` - Python package builder
- `pyproject-hooks==1.2.0` - Build backend hooks
- `importlib-metadata==8.7.0` - Package metadata
- `importlib-resources==6.5.2` - Package resources
- `pathspec==0.12.1` - Path pattern matching
- `cfgv==3.4.0` - Config validation
- `filelock==3.20.0` - File locking
- `virtualenv==20.35.4` - Virtual environment
- `shellingham==1.5.4` - Shell detection

## Optional/Future Features
- `grpcio==1.76.0` - gRPC support
- `protobuf==6.33.1` - Protocol buffers
- `pillow==11.3.0` - Image processing (for future features)
- `markdown` - Markdown support

## Technical Dependencies
- `anyio==4.11.0` - Async support
- `sniffio==1.3.1` - Async library detection
- `async-timeout==5.0.1` - Async timeouts
- `async-property==0.2.2` - Async properties
- `attrs==25.4.0` - Class utilities
- `aiosignal==1.4.0` - Async signals
- `frozenlist==1.8.0` - Frozen lists
- `multidict==6.7.0` - Multi-value dicts
- `yarl==1.22.0` - URL utilities
- `traitlets==5.14.3` - Configuration traits
- `propcache==0.4.1` - Property caching
- `wrapt==1.17.3` - Wrapper utilities
- `executing==2.2.1` - Code execution tracking
- `asttokens==3.0.1` - AST token utilities
- `pure-eval==0.2.3` - Pure evaluation
- `jedi==0.19.2` - Code completion
- `parso==0.8.5` - Python parser
- `ipython==9.7.0` - Interactive Python
- `ipdb==0.13.13` - IPython debugger
- `prompt-toolkit==3.0.52` - CLI toolkit
- `pygments==2.19.2` - Syntax highlighting
- `matplotlib-inline==0.2.1` - Inline plots
- `sympy==1.14.0` - Symbolic math
- `mpmath==1.3.0` - Multiple precision math
- `xxhash==3.6.0` - Fast hashing
- `mmh3==5.2.0` - Murmur hash
- `py-rust-stemmers==0.1.5` - Rust stemmers

## Package Metadata
- `pheme-service==1.0.0` - Current project

---

## Installation Commands Used

### Using UV (Recommended)
```bash
cd pheme-service
uv sync
```

### Using UV with specific groups
```bash
uv pip install -e ".[dev,ai,monitoring]"
```

### Check all installed packages
```bash
uv pip list
uv pip list --format freeze | sort
```

---

## Dependency Groups (from pyproject.toml)

### Main Dependencies
- FastAPI, SQLAlchemy, Redis, Celery
- JIRA, Slack integrations
- Keycloak authentication
- Pydantic for validation

### Dev Dependencies
- pytest, pytest-asyncio, pytest-cov, pytest-xdist
- ruff, mypy, pre-commit
- ipython, ipdb, watchdog

### AI Dependencies
- OpenAI, Anthropic, LangChain
- Sentence Transformers, FastEmbed
- PyTorch, Transformers, Scikit-learn
- Qdrant, ChromaDB

### Monitoring Dependencies
- Sentry, Elastic APM
- Prometheus, OpenTelemetry
- Structlog, Loguru

---

## Environment Details
- **Python**: 3.13
- **Virtual Environment**: `.venv/`
- **Lock File**: `uv.lock`
- **Build System**: Hatchling

## Notes
- ⚠️ Warning: `tool.uv.dev-dependencies` is deprecated; use `dependency-groups.dev` instead
- All packages are compatible with Python 3.9+
- Most packages support async operations
- OpenTelemetry uses beta versions (0.59b0)
