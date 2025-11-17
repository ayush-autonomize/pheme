"""
Async database implementation with connection pooling and caching
"""
from typing import Optional, Any, Callable
import json
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker,
    AsyncEngine
)
from redis.asyncio import Redis
import structlog

from app.core.config import settings

logger = structlog.get_logger()


class AsyncDatabaseManager:
    """Manages async database connections with pooling"""
    
    def __init__(self):
        # Convert sync URL to async URL
        database_url = settings.DATABASE_URL
        if database_url.startswith("postgresql://"):
            database_url = database_url.replace("postgresql://", "postgresql+asyncpg://")
        elif database_url.startswith("sqlite://"):
            database_url = database_url.replace("sqlite://", "sqlite+aiosqlite://")
        
        # Create async engine with connection pooling
        self.engine: AsyncEngine = create_async_engine(
            database_url,
            pool_size=20,  # Number of connections to maintain in pool
            max_overflow=40,  # Maximum overflow connections
            pool_pre_ping=True,  # Test connections before using
            pool_recycle=3600,  # Recycle connections after 1 hour
            echo=False,  # Set to True for SQL debugging
            future=True
        )
        
        # Create async session factory
        self.async_session = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False
        )
    
    async def close(self):
        """Close all database connections"""
        await self.engine.dispose()
    
    @asynccontextmanager
    async def session(self):
        """Provide a transactional scope for database operations"""
        async with self.async_session() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()


# Global database manager instance
db_manager = AsyncDatabaseManager()


async def get_async_db() -> AsyncSession:
    """
    Dependency to get async database session
    Usage in FastAPI:
        @app.get("/items")
        async def get_items(db: AsyncSession = Depends(get_async_db)):
            result = await db.execute(select(Item))
            return result.scalars().all()
    """
    async with db_manager.async_session() as session:
        try:
            yield session
        finally:
            await session.close()


class CacheService:
    """Redis cache service for async operations"""
    
    def __init__(self):
        self.redis: Optional[Redis] = None
        self._initialize_redis()
    
    def _initialize_redis(self):
        """Initialize Redis connection"""
        try:
            self.redis = Redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                max_connections=50,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True,
                health_check_interval=30
            )
        except Exception as e:
            logger.warning(f"Redis initialization failed: {e}")
            self.redis = None
    
    async def get_or_set(
        self, 
        key: str, 
        fetch_func: Callable, 
        ttl: int = 300
    ) -> Any:
        """
        Cache-aside pattern implementation
        
        Args:
            key: Cache key
            fetch_func: Async function to fetch data if not cached
            ttl: Time to live in seconds (default 5 minutes)
        
        Returns:
            Cached or fetched data
        """
        if not self.redis:
            # If Redis is not available, always fetch fresh data
            return await fetch_func()
        
        try:
            # Try to get from cache
            cached = await self.redis.get(key)
            if cached:
                logger.debug(f"Cache hit for key: {key}")
                return json.loads(cached)
            
            # Cache miss - fetch data
            logger.debug(f"Cache miss for key: {key}")
            data = await fetch_func()
            
            # Store in cache
            await self.redis.setex(
                key,
                ttl,
                json.dumps(data, default=str)  # Handle datetime serialization
            )
            
            return data
            
        except Exception as e:
            logger.error(f"Cache error for key {key}: {e}")
            # Fall back to fetching data
            return await fetch_func()
    
    async def invalidate(self, pattern: str):
        """
        Invalidate cache entries matching pattern
        
        Args:
            pattern: Redis pattern (e.g., "ticket:*", "user:123:*")
        """
        if not self.redis:
            return
        
        try:
            cursor = '0'
            while cursor != 0:
                cursor, keys = await self.redis.scan(
                    cursor=cursor,
                    match=pattern,
                    count=100
                )
                
                if keys:
                    await self.redis.delete(*keys)
                    logger.info(f"Invalidated {len(keys)} cache entries matching {pattern}")
                
                # Convert cursor to string for next iteration
                cursor = str(cursor) if cursor else '0'
                if cursor == '0':
                    break
                    
        except Exception as e:
            logger.error(f"Cache invalidation error for pattern {pattern}: {e}")
    
    async def set(self, key: str, value: Any, ttl: int = 300):
        """Set a cache value directly"""
        if not self.redis:
            return
        
        try:
            await self.redis.setex(
                key,
                ttl,
                json.dumps(value, default=str)
            )
        except Exception as e:
            logger.error(f"Cache set error for key {key}: {e}")
    
    async def get(self, key: str) -> Optional[Any]:
        """Get a cache value directly"""
        if not self.redis:
            return None
        
        try:
            cached = await self.redis.get(key)
            return json.loads(cached) if cached else None
        except Exception as e:
            logger.error(f"Cache get error for key {key}: {e}")
            return None
    
    async def delete(self, key: str):
        """Delete a specific cache key"""
        if not self.redis:
            return
        
        try:
            await self.redis.delete(key)
        except Exception as e:
            logger.error(f"Cache delete error for key {key}: {e}")
    
    async def close(self):
        """Close Redis connection"""
        if self.redis:
            await self.redis.close()


# Global cache service instance
cache = CacheService()


# Cleanup function for graceful shutdown
async def cleanup_connections():
    """Clean up database and cache connections"""
    await db_manager.close()
    await cache.close()
    logger.info("Database and cache connections closed")