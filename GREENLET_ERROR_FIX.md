# Greenlet Spawn Error - Root Cause & Proper Fix ✅

## The Error
```
greenlet_spawn has not been called; can't call await_only() here.
Was IO attempted in an unexpected place?
```

---

## 🔍 Why This Error Occurs

### **The Problem Chain:**

1. **FastAPI Lifespan is Async**
   - `@asynccontextmanager async def lifespan(app: FastAPI)` is a coroutine
   - It runs in the async event loop

2. **You Were Calling Sync Database Operations**
   ```python
   models.Base.metadata.create_all(bind=engine)  # ← SYNC operation
   ```

3. **SQLAlchemy Tried to Bridge Sync → Async**
   - SQLAlchemy detected sync code in async context
   - Tried to use greenlet to bridge the gap
   - But greenlet wasn't properly initialized for this use case

4. **The Result: Race Condition**
   - I/O was attempted before greenlet context was ready
   - Greenlet spawn hadn't been called yet
   - Error thrown

### **Visual Timeline:**
```
FastAPI startup (async)
    ↓
lifespan() called (async context)
    ↓
models.Base.metadata.create_all(bind=engine) (SYNC)
    ↓
SQLAlchemy tries greenlet.await_only()
    ↓
greenlet NOT ready yet ❌ ERROR
```

---

## ✅ The Proper Fix: Use Async Database Operations

Instead of trying to make sync code work in async context, use the right tool for the job: **SQLAlchemy's AsyncEngine**

### **What Changed:**

#### **Before (Wrong Way):**
```python
# Sync engine mixed in async context
engine = create_engine(settings.DATABASE_URL)

@asynccontextmanager
async def lifespan(app: FastAPI):
    models.Base.metadata.create_all(bind=engine)  # ❌ Sync in async
    yield
    engine.dispose()
```

#### **After (Correct Way):**
```python
# Async engine for async operations
async_engine = create_async_engine(
    settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://"),
    echo=False,
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()  # ✅ Async all the way
    yield
    await close_db()

async def init_db():
    """Properly initialize database in async context"""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
```

---

## 📝 Files Modified

### **1. app/core/database.py**
**What changed:**
- Added `create_async_engine` and `AsyncSession` imports
- Created `async_engine` specifically for async operations
- Added `init_db()` - async function to initialize tables properly
- Added `close_db()` - async function to close connections
- Added `get_async_db()` - async dependency for async endpoints

**Key addition:**
```python
async def init_db():
    """Initialize database tables - properly async"""
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
```

### **2. app/main.py**
**What changed:**
- Removed sync `engine` import
- Added `init_db` and `close_db` imports
- Updated lifespan to use async functions
- Made lifespan properly async

**Key change:**
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Pheme Service")
    try:
        await init_db()  # ✅ Now properly async
        logger.info("Database tables initialized successfully")
    except Exception as e:
        logger.error("Failed to initialize database tables", error=str(e))
    
    yield
    
    logger.info("Shutting down Pheme Service")
    try:
        await close_db()  # ✅ Now properly async
        logger.info("Database connections closed")
    except Exception as e:
        logger.error("Error closing database connections", error=str(e))
```

---

## 🎯 Why This Works

### **The Proper Timeline:**
```
FastAPI startup (async)
    ↓
lifespan() called (async context)
    ↓
await init_db() (ASYNC operation)
    ↓
async_engine.begin() creates async connection
    ↓
await conn.run_sync(Base.metadata.create_all) (Properly wrapped)
    ↓
✅ Success - greenlet context IS ready
```

### **Key Points:**

1. **No Greenlet Workaround Needed**
   - We're not forcing sync code into async context
   - We're using the async tools properly

2. **Proper Resource Management**
   - Connection lifecycle is managed correctly
   - Connections are closed properly on shutdown

3. **Database URL Conversion**
   ```python
   # Convert sync URL to async URL
   settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
   ```

4. **Separation of Concerns**
   - `engine` - for sync operations (e.g., tests, admin scripts)
   - `async_engine` - for async operations (FastAPI endpoints, startup)

---

## 📚 Backwards Compatibility

The fix maintains backwards compatibility:

- **Existing sync endpoints** still use `get_db()` with sync `SessionLocal`
- **New async endpoints** can use `get_async_db()` with `AsyncSessionLocal`
- **Alembic migrations** still use sync engine

```python
# Sync endpoint (existing code still works)
@app.post("/tickets")
def create_ticket(data: TicketCreate, db = Depends(get_db)):
    # Uses sync SessionLocal
    pass

# Async endpoint (new way)
@app.post("/tickets-async")
async def create_ticket_async(data: TicketCreate, db = Depends(get_async_db)):
    # Uses AsyncSessionLocal
    result = await db.execute(...)
    pass
```

---

## ✅ Verification

```bash
cd pheme-service
.venv/bin/python -c "from app.main import app; print('✓ App imports successfully')"
# Output: ✓ App imports successfully
```

Then start the server:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Expected output:
```
2025-11-18 18:24:21 [info     ] Starting Pheme Service
2025-11-18 18:24:21 [info     ] Database tables initialized successfully
INFO:     Application startup complete.
```

---

## 🔑 Key Takeaways

| Aspect | Before ❌ | After ✅ |
|--------|----------|---------|
| **Sync code in async context** | Yes (problematic) | No (proper async) |
| **Greenlet needed** | Yes (workaround) | No (real solution) |
| **Database initialization** | `create_all(bind=engine)` | `await init_db()` |
| **Connection cleanup** | `engine.dispose()` | `await close_db()` |
| **Error likelihood** | High | Very Low |

---

## 🚀 Next Steps

1. ✅ Changes applied to `app/core/database.py` and `app/main.py`
2. ✅ App imports successfully
3. → Start the server: `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`
4. → Check health: `curl http://localhost:8000/health`

---

## 📖 Reference

- [SQLAlchemy Async Docs](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [SQLAlchemy Greenlet Warning](https://docs.sqlalchemy.org/en/20/errors.html)
- [FastAPI Lifespan Docs](https://fastapi.tiangolo.com/advanced/events/#lifespan)
