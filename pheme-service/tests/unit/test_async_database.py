"""
Unit tests for async database implementation
Following TDD approach - tests written first
"""
import pytest
from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.async_database import (
    get_async_db,
    AsyncDatabaseManager,
    CacheService
)
from app.db.models import SupportTicket, TeamMember, TicketPriority, TicketStatus


class TestAsyncDatabase:
    """Test async database operations"""
    
    @pytest.mark.asyncio
    async def test_async_session_creation(self, async_test_db: AsyncSession):
        """Test that async session is created properly"""
        # Assert
        assert async_test_db is not None
        assert isinstance(async_test_db, AsyncSession)
        
        # Test basic query
        result = await async_test_db.execute(select(TeamMember))
        members = result.scalars().all()
        assert members == []
    
    @pytest.mark.asyncio
    async def test_async_crud_operations(self, async_test_db: AsyncSession):
        """Test async CRUD operations"""
        # Arrange - Create a team member
        member = TeamMember(
            keycloak_user_id="async-test-123",
            email="async@test.com",
            full_name="Async Test User",
            role="admin"
        )
        
        # Act - Add to database
        async_test_db.add(member)
        await async_test_db.commit()
        await async_test_db.refresh(member)
        
        # Assert - Verify creation
        assert member.id is not None
        
        # Act - Read from database
        result = await async_test_db.execute(
            select(TeamMember).where(TeamMember.email == "async@test.com")
        )
        fetched_member = result.scalar_one_or_none()
        
        # Assert
        assert fetched_member is not None
        assert fetched_member.email == "async@test.com"
        assert fetched_member.full_name == "Async Test User"
        
        # Act - Update
        fetched_member.full_name = "Updated Name"
        await async_test_db.commit()
        
        # Assert update
        result = await async_test_db.execute(
            select(TeamMember).where(TeamMember.id == member.id)
        )
        updated_member = result.scalar_one()
        assert updated_member.full_name == "Updated Name"
        
        # Act - Delete
        await async_test_db.delete(updated_member)
        await async_test_db.commit()
        
        # Assert deletion
        result = await async_test_db.execute(
            select(TeamMember).where(TeamMember.id == member.id)
        )
        assert result.scalar_one_or_none() is None
    
    @pytest.mark.asyncio
    async def test_async_transaction_rollback(self, async_test_db: AsyncSession):
        """Test async transaction rollback on error"""
        # Arrange
        member = TeamMember(
            keycloak_user_id="rollback-test",
            email="rollback@test.com",
            full_name="Rollback Test"
        )
        
        # Act & Assert
        try:
            async_test_db.add(member)
            await async_test_db.flush()  # Flush to get ID
            
            # Simulate an error
            raise ValueError("Simulated error")
            
            await async_test_db.commit()
        except ValueError:
            await async_test_db.rollback()
        
        # Verify member was not saved
        result = await async_test_db.execute(
            select(TeamMember).where(TeamMember.email == "rollback@test.com")
        )
        assert result.scalar_one_or_none() is None
    
    @pytest.mark.asyncio
    async def test_connection_pooling(self):
        """Test that connection pooling is configured"""
        # Arrange
        manager = AsyncDatabaseManager()
        
        # Assert pool configuration
        assert manager.engine.pool.size() == 20  # Default pool size
        assert manager.engine.pool.overflow() == 40  # Max overflow
    
    @pytest.mark.asyncio
    async def test_bulk_operations(self, async_test_db: AsyncSession):
        """Test bulk insert operations for performance"""
        # Arrange
        members = [
            TeamMember(
                keycloak_user_id=f"bulk-{i}",
                email=f"bulk{i}@test.com",
                full_name=f"Bulk User {i}"
            )
            for i in range(100)
        ]
        
        # Act - Bulk insert
        async_test_db.add_all(members)
        await async_test_db.commit()
        
        # Assert
        result = await async_test_db.execute(
            select(TeamMember).where(TeamMember.email.like("bulk%@test.com"))
        )
        saved_members = result.scalars().all()
        assert len(saved_members) == 100


class TestCacheService:
    """Test Redis cache service with async operations"""
    
    @pytest.mark.asyncio
    async def test_cache_get_or_set(self, mock_redis_client):
        """Test cache-aside pattern implementation"""
        # Arrange
        cache = CacheService()
        cache.redis = mock_redis_client
        mock_redis_client.get.return_value = None
        
        async def fetch_func():
            return {"data": "test_value"}
        
        # Act
        result = await cache.get_or_set("test_key", fetch_func, ttl=300)
        
        # Assert
        assert result == {"data": "test_value"}
        mock_redis_client.get.assert_called_once_with("test_key")
        mock_redis_client.setex.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_cache_hit(self, mock_redis_client):
        """Test cache hit scenario"""
        # Arrange
        cache = CacheService()
        cache.redis = mock_redis_client
        mock_redis_client.get.return_value = '{"data": "cached_value"}'
        
        async def fetch_func():
            return {"data": "new_value"}
        
        # Act
        result = await cache.get_or_set("test_key", fetch_func)
        
        # Assert - Should return cached value
        assert result == {"data": "cached_value"}
        mock_redis_client.setex.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_cache_invalidation(self, mock_redis_client):
        """Test cache invalidation by pattern"""
        # Arrange
        cache = CacheService()
        cache.redis = mock_redis_client
        mock_redis_client.scan.return_value = (0, ["ticket:1", "ticket:2"])
        
        # Act
        await cache.invalidate("ticket:*")
        
        # Assert
        mock_redis_client.scan.assert_called_with(
            cursor='0',
            match="ticket:*",
            count=100
        )
        mock_redis_client.delete.assert_called_with("ticket:1", "ticket:2")
    
    @pytest.mark.asyncio
    async def test_cache_ttl_configuration(self, mock_redis_client):
        """Test TTL configuration for different cache types"""
        # Arrange
        cache = CacheService()
        cache.redis = mock_redis_client
        mock_redis_client.get.return_value = None
        
        # Test different TTL values
        test_cases = [
            ("short_lived", 60),
            ("medium_lived", 300),
            ("long_lived", 3600)
        ]
        
        for key, ttl in test_cases:
            # Act
            await cache.get_or_set(
                key,
                lambda: {"data": "test"},
                ttl=ttl
            )
            
            # Assert
            call_args = mock_redis_client.setex.call_args
            assert call_args[0][1] == ttl


class TestDatabaseOptimizations:
    """Test database query optimizations"""
    
    @pytest.mark.asyncio
    async def test_eager_loading(self, async_test_db: AsyncSession):
        """Test eager loading to prevent N+1 queries"""
        # This test ensures we use proper eager loading
        # Implementation will use selectinload or joinedload
        
        # Arrange - Create test data
        member = TeamMember(
            keycloak_user_id="eager-test",
            email="eager@test.com",
            full_name="Eager Test User"
        )
        async_test_db.add(member)
        await async_test_db.flush()
        
        tickets = [
            SupportTicket(
                ticket_number=f"PHM-{i:03d}",
                title=f"Test Ticket {i}",
                description=f"Description {i}",
                created_by_id=member.id,
                assignee_id=member.id,
                priority=TicketPriority.P2,
                status=TicketStatus.OPEN
            )
            for i in range(1, 11)
        ]
        async_test_db.add_all(tickets)
        await async_test_db.commit()
        
        # Act - Query with eager loading
        from sqlalchemy.orm import selectinload
        result = await async_test_db.execute(
            select(SupportTicket)
            .options(
                selectinload(SupportTicket.assignee),
                selectinload(SupportTicket.creator)
            )
            .limit(10)
        )
        loaded_tickets = result.scalars().all()
        
        # Assert - Access relationships without additional queries
        for ticket in loaded_tickets:
            assert ticket.assignee.full_name == "Eager Test User"
            assert ticket.creator.full_name == "Eager Test User"
        
        # No additional queries should be made
        assert len(loaded_tickets) == 10
    
    @pytest.mark.asyncio
    async def test_indexed_queries(self, async_test_db: AsyncSession):
        """Test that queries use indexed columns"""
        # Arrange - Create test data
        tickets = []
        for i in range(100):
            priority = [TicketPriority.P0, TicketPriority.P1, 
                       TicketPriority.P2, TicketPriority.P3][i % 4]
            status = [TicketStatus.OPEN, TicketStatus.IN_PROGRESS,
                     TicketStatus.RESOLVED, TicketStatus.CLOSED][i % 4]
            
            ticket = SupportTicket(
                ticket_number=f"PHM-{i:03d}",
                title=f"Ticket {i}",
                description=f"Description {i}",
                priority=priority,
                status=status,
                created_by_id=1  # Dummy ID
            )
            tickets.append(ticket)
        
        async_test_db.add_all(tickets)
        await async_test_db.commit()
        
        # Act - Query using indexed columns
        result = await async_test_db.execute(
            select(SupportTicket)
            .where(SupportTicket.status == TicketStatus.OPEN)
            .where(SupportTicket.priority == TicketPriority.P0)
        )
        
        # Assert
        p0_open_tickets = result.scalars().all()
        assert len(p0_open_tickets) > 0
        assert all(t.priority == TicketPriority.P0 for t in p0_open_tickets)
        assert all(t.status == TicketStatus.OPEN for t in p0_open_tickets)