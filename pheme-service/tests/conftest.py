"""
Pytest configuration and fixtures for Pheme tests
"""
import pytest
import asyncio
from typing import AsyncGenerator, Generator
from unittest.mock import Mock, AsyncMock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from fastapi.testclient import TestClient
from datetime import datetime, timedelta

# Import models and app
from app.db.models import Base, TeamMember, SupportTicket, TicketPriority, TicketStatus
from app.core.config import settings
from app.main import app


# Override settings for testing
settings.DATABASE_URL = "sqlite:///:memory:"
settings.REDIS_URL = "redis://localhost:6379/15"  # Use test database


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
def test_db():
    """Create a test database for each test function."""
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
async def async_test_db() -> AsyncGenerator[AsyncSession, None]:
    """Create an async test database for each test function."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False}
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    AsyncTestingSessionLocal = async_sessionmaker(
        engine, 
        class_=AsyncSession, 
        expire_on_commit=False
    )
    
    async with AsyncTestingSessionLocal() as session:
        yield session
    
    await engine.dispose()


@pytest.fixture(scope="function")
def client(test_db):
    """Create a test client for the FastAPI app."""
    def override_get_db():
        try:
            yield test_db
        finally:
            pass
    
    from app.core.database import get_db
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


@pytest.fixture
def sample_team_member(test_db) -> TeamMember:
    """Create a sample team member for testing."""
    member = TeamMember(
        keycloak_user_id="test-user-123",
        email="test@example.com",
        full_name="Test User",
        role="support_agent",
        is_active=True,
        slack_user_id="U123456",
        timezone="UTC"
    )
    test_db.add(member)
    test_db.commit()
    test_db.refresh(member)
    return member


@pytest.fixture
def sample_ticket(test_db, sample_team_member) -> SupportTicket:
    """Create a sample ticket for testing."""
    ticket = SupportTicket(
        ticket_number="PHM-001",
        title="Test Ticket",
        description="This is a test ticket description",
        priority=TicketPriority.P2,
        status=TicketStatus.OPEN,
        created_by_id=sample_team_member.id,
        assignee_id=sample_team_member.id,
        due_at=datetime.utcnow() + timedelta(hours=24)
    )
    test_db.add(ticket)
    test_db.commit()
    test_db.refresh(ticket)
    return ticket


@pytest.fixture
def mock_jira_client():
    """Mock JIRA client for testing."""
    mock = Mock()
    mock.create_issue = Mock(return_value=Mock(
        key="PROJ-123",
        id="12345",
        fields=Mock()
    ))
    mock.issue = Mock(return_value=Mock(
        key="PROJ-123",
        fields=Mock(
            summary="Test Issue",
            description="Test Description",
            status=Mock(name="Open")
        )
    ))
    mock.search_issues = Mock(return_value=[])
    mock.transitions = Mock(return_value=[
        {"id": "11", "name": "In Progress"},
        {"id": "21", "name": "Done"}
    ])
    return mock


@pytest.fixture
def mock_slack_client():
    """Mock Slack client for testing."""
    mock = Mock()
    mock.chat_postMessage = Mock(return_value={
        "ok": True,
        "ts": "1234567890.123456",
        "channel": "C123456"
    })
    mock.views_open = Mock(return_value={"ok": True})
    return mock


@pytest.fixture
def mock_redis_client():
    """Mock Redis client for testing."""
    mock = AsyncMock()
    mock.get = AsyncMock(return_value=None)
    mock.set = AsyncMock(return_value=True)
    mock.setex = AsyncMock(return_value=True)
    mock.delete = AsyncMock(return_value=1)
    mock.scan = AsyncMock(return_value=(0, []))
    return mock


@pytest.fixture
def mock_celery_app():
    """Mock Celery app for testing."""
    mock = Mock()
    mock.send_task = Mock(return_value=Mock(id="task-123"))
    return mock


@pytest.fixture
def auth_headers():
    """Generate auth headers for testing."""
    return {
        "Authorization": "Bearer test-token",
        "Content-Type": "application/json"
    }


@pytest.fixture
def slack_headers():
    """Generate Slack webhook headers for testing."""
    return {
        "X-Slack-Request-Timestamp": str(int(datetime.utcnow().timestamp())),
        "X-Slack-Signature": "v0=test_signature"
    }