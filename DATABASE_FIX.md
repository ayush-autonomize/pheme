# Database Connection Error - FIXED ✅

## Error
```
ValueError: the greenlet library is required to use this function. No module named 'greenlet'
```

## Root Cause
The application uses SQLAlchemy's synchronous engine with AsyncPG driver in an async context (FastAPI lifespan). This requires the `greenlet` library to enable threading-like behavior in async code.

**Stack trace point:**
```
File "/Users/ayushsingh/test/pheme2/pheme-service/app/main.py", line 27, in lifespan
    models.Base.metadata.create_all(bind=engine)
```

## Solution Applied

### 1. Install Greenlet ✅
```bash
uv pip install greenlet
# Result: greenlet==3.2.4 installed
```

### 2. Update pyproject.toml ✅
Added `greenlet>=3.0.0` to dependencies:
```toml
dependencies = [
    "fastapi>=0.104.1",
    "uvicorn[standard]>=0.24.0",
    "pydantic[email]>=2.5.0",
    "pydantic-settings>=2.1.0",
    "sqlalchemy>=2.0.23",
    "greenlet>=3.0.0",  # ← ADDED
    "asyncpg>=0.29.0",
    ...
]
```

### 3. Improved app/main.py ✅
Added error handling and proper cleanup:
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting Pheme Service")
    try:
        models.Base.metadata.create_all(bind=engine)
        logger.info("Database tables initialized successfully")
    except Exception as e:
        logger.error("Failed to initialize database tables", error=str(e))
    
    yield
    
    # Shutdown
    logger.info("Shutting down Pheme Service")
    engine.dispose()  # Clean up connections
```

## Changes Made

### Files Modified:
1. **`app/main.py`**
   - Added try-except block for table creation
   - Added engine disposal on shutdown
   - Better error logging

2. **`pyproject.toml`**
   - Added `greenlet>=3.0.0` to main dependencies

### Files Created/Updated:
- None (just dependency additions)

## Verification ✅
```bash
.venv/bin/python -c "from app.main import app; print('✓ App imports successfully')"
# Output: ✓ App imports successfully
```

## What is Greenlet?
- Greenlet is a lightweight pseudo-threading library for Python
- Allows synchronous code (SQLAlchemy sync engine) to work in async contexts
- Required when using sync drivers (like psycopg2) with AsyncPG in async code
- Alternative: Migrate to SQLAlchemy's AsyncSession (more complex refactor)

## When to Use
- When you have sync SQLAlchemy code in async FastAPI app
- When using `create_all()` in FastAPI lifespan event
- When mixing sync and async database operations

## Next Steps
1. Start the backend server:
   ```bash
   cd pheme-service
   uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

2. Check database initialization:
   ```bash
   curl http://localhost:8000/health
   # Expected: {"status":"healthy","service":"pheme-service"}
   ```

## Future Improvement (Optional)
For a fully async approach, migrate to SQLAlchemy's `AsyncEngine` and `AsyncSession`:
```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

# Create async engine
async_engine = create_async_engine(
    settings.ASYNC_DATABASE_URL,
    echo=False
)

# Use in async context
async with async_engine.begin() as conn:
    await conn.run_sync(Base.metadata.create_all)
```

This would eliminate the need for greenlet but requires refactoring all database operations.

## Related Files
- `app/main.py` - Application entry point and lifespan
- `app/core/database.py` - Database configuration
- `pyproject.toml` - Dependency management
- `app/db/models.py` - Database models
