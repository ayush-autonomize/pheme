"""
Unit tests for JIRA integration service
Following TDD approach - tests written first
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timedelta

from app.integrations.jira.service import JiraService, JiraFieldMapper
from app.integrations.jira.sync import JiraSyncEngine
from app.db.models import SupportTicket, TeamMember, TicketPriority, TicketStatus, TicketCategory


class TestJiraFieldMapper:
    """Test JIRA field mapping functionality"""
    
    def test_map_priority_to_jira(self):
        """Test mapping Pheme priority to JIRA priority"""
        # Arrange
        mapper = JiraFieldMapper()
        
        # Act & Assert
        assert mapper.map_priority_to_jira(TicketPriority.P0) == "Critical"
        assert mapper.map_priority_to_jira(TicketPriority.P1) == "High"
        assert mapper.map_priority_to_jira(TicketPriority.P2) == "Medium"
        assert mapper.map_priority_to_jira(TicketPriority.P3) == "Low"
    
    def test_map_priority_from_jira(self):
        """Test mapping JIRA priority to Pheme priority"""
        # Arrange
        mapper = JiraFieldMapper()
        
        # Act & Assert
        assert mapper.map_priority_from_jira("Critical") == TicketPriority.P0
        assert mapper.map_priority_from_jira("Highest") == TicketPriority.P0
        assert mapper.map_priority_from_jira("High") == TicketPriority.P1
        assert mapper.map_priority_from_jira("Medium") == TicketPriority.P2
        assert mapper.map_priority_from_jira("Low") == TicketPriority.P3
        assert mapper.map_priority_from_jira("Lowest") == TicketPriority.P3
        assert mapper.map_priority_from_jira("Unknown") == TicketPriority.P2  # Default
    
    def test_map_status_to_jira(self):
        """Test mapping Pheme status to JIRA status"""
        # Arrange
        mapper = JiraFieldMapper()
        
        # Act & Assert
        assert mapper.map_status_to_jira(TicketStatus.OPEN) == "To Do"
        assert mapper.map_status_to_jira(TicketStatus.IN_PROGRESS) == "In Progress"
        assert mapper.map_status_to_jira(TicketStatus.WAITING_FOR_RESPONSE) == "Waiting"
        assert mapper.map_status_to_jira(TicketStatus.RESOLVED) == "Done"
        assert mapper.map_status_to_jira(TicketStatus.CLOSED) == "Closed"
    
    def test_map_category_to_issue_type(self):
        """Test mapping Pheme category to JIRA issue type"""
        # Arrange
        mapper = JiraFieldMapper()
        
        # Act & Assert
        assert mapper.map_category_to_issue_type(TicketCategory.BUG) == "Bug"
        assert mapper.map_category_to_issue_type(TicketCategory.FEATURE_REQUEST) == "Story"
        assert mapper.map_category_to_issue_type(TicketCategory.INCIDENT) == "Incident"
        assert mapper.map_category_to_issue_type(TicketCategory.QUESTION) == "Task"
        assert mapper.map_category_to_issue_type(TicketCategory.MAINTENANCE) == "Task"
    
    def test_map_ticket_to_jira_fields(self, sample_ticket):
        """Test complete ticket to JIRA field mapping"""
        # Arrange
        mapper = JiraFieldMapper()
        sample_ticket.title = "Test Issue"
        sample_ticket.description = "Test Description"
        sample_ticket.priority = TicketPriority.P1
        sample_ticket.category = TicketCategory.BUG
        
        # Act
        fields = mapper.map_ticket_to_jira_fields(sample_ticket, project_key="TEST")
        
        # Assert
        assert fields["project"]["key"] == "TEST"
        assert f"[{sample_ticket.ticket_number}]" in fields["summary"]
        assert sample_ticket.description in fields["description"]
        assert fields["priority"]["name"] == "High"
        assert fields["issuetype"]["name"] == "Bug"
        assert "pheme-sync" in fields["labels"]
        assert f"pheme-{sample_ticket.ticket_number}" in fields["labels"]


class TestJiraService:
    """Test JIRA service operations"""
    
    @pytest.mark.asyncio
    async def test_create_issue(self, mock_jira_client, sample_ticket):
        """Test creating JIRA issue from Pheme ticket"""
        # Arrange
        service = JiraService(mock_jira_client)
        sample_ticket.assignee = TeamMember(email="test@example.com", full_name="Test User")
        
        # Act
        result = await service.create_issue(sample_ticket)
        
        # Assert
        assert result["key"] == "PROJ-123"
        assert result["id"] == "12345"
        assert "url" in result
        mock_jira_client.create_issue.assert_called_once()
        
        # Verify fields passed to JIRA
        call_args = mock_jira_client.create_issue.call_args
        fields = call_args[1]["fields"]
        assert fields["project"]["key"] == "PROJ"
        assert sample_ticket.ticket_number in fields["summary"]
    
    @pytest.mark.asyncio
    async def test_create_issue_with_custom_fields(self, mock_jira_client, sample_ticket):
        """Test creating issue with custom field mapping"""
        # Arrange
        custom_field_mapping = {
            "customfield_10001": "pheme_ticket_id",
            "customfield_10002": "sla_due_date"
        }
        service = JiraService(mock_jira_client, custom_field_mapping=custom_field_mapping)
        
        # Act
        result = await service.create_issue(sample_ticket)
        
        # Assert
        call_args = mock_jira_client.create_issue.call_args
        fields = call_args[1]["fields"]
        assert fields["customfield_10001"] == sample_ticket.id
        assert fields["customfield_10002"] == sample_ticket.due_at.isoformat()
    
    @pytest.mark.asyncio
    async def test_update_issue(self, mock_jira_client):
        """Test updating JIRA issue"""
        # Arrange
        service = JiraService(mock_jira_client)
        updates = {
            "priority": TicketPriority.P0,
            "status": TicketStatus.IN_PROGRESS,
            "assignee": TeamMember(email="new@example.com")
        }
        
        # Act
        await service.update_issue("PROJ-123", updates)
        
        # Assert
        mock_jira_client.issue.assert_called_with("PROJ-123")
        mock_jira_client.transitions.assert_called()
    
    @pytest.mark.asyncio
    async def test_sync_comments(self, mock_jira_client, sample_ticket):
        """Test syncing comments from Pheme to JIRA"""
        # Arrange
        service = JiraService(mock_jira_client)
        comments = [
            Mock(
                message="Test comment 1",
                author=Mock(full_name="User 1"),
                is_system_message=False
            ),
            Mock(
                message="System message",
                author=Mock(full_name="System"),
                is_system_message=True
            ),
            Mock(
                message="Test comment 2",
                author=Mock(full_name="User 2"),
                is_system_message=False
            )
        ]
        
        # Act
        await service.sync_comments(sample_ticket.id, "PROJ-123", comments)
        
        # Assert
        # System messages should be skipped
        assert mock_jira_client.add_comment.call_count == 2
        
        # Verify comment format
        calls = mock_jira_client.add_comment.call_args_list
        assert "*User 1* (from Pheme):" in str(calls[0])
        assert "Test comment 1" in str(calls[0])
    
    @pytest.mark.asyncio
    async def test_get_issue(self, mock_jira_client):
        """Test fetching issue from JIRA"""
        # Arrange
        service = JiraService(mock_jira_client)
        
        # Act
        issue = await service.get_issue("PROJ-123")
        
        # Assert
        assert issue.key == "PROJ-123"
        assert issue.fields.summary == "Test Issue"
        mock_jira_client.issue.assert_called_with("PROJ-123")
    
    @pytest.mark.asyncio
    async def test_search_recent_updates(self, mock_jira_client):
        """Test searching for recently updated issues"""
        # Arrange
        service = JiraService(mock_jira_client)
        mock_jira_client.search_issues.return_value = [
            Mock(key="PROJ-123", fields=Mock(updated="2024-01-01T10:00:00")),
            Mock(key="PROJ-124", fields=Mock(updated="2024-01-01T11:00:00"))
        ]
        
        # Act
        issues = await service.get_recent_updates(hours=1)
        
        # Assert
        assert len(issues) == 2
        assert issues[0].key == "PROJ-123"
        
        # Verify JQL query
        call_args = mock_jira_client.search_issues.call_args
        jql = call_args[0][0]
        assert "updated >=" in jql
    
    @pytest.mark.asyncio
    async def test_handle_jira_webhook(self, mock_jira_client):
        """Test processing JIRA webhook events"""
        # Arrange
        service = JiraService(mock_jira_client)
        webhook_data = {
            "webhookEvent": "jira:issue_updated",
            "issue": {
                "key": "PROJ-123",
                "fields": {
                    "summary": "Updated Summary",
                    "priority": {"name": "Critical"},
                    "status": {"name": "In Progress"}
                }
            },
            "changelog": {
                "items": [
                    {
                        "field": "priority",
                        "fromString": "High",
                        "toString": "Critical"
                    }
                ]
            }
        }
        
        # Act
        changes = await service.process_webhook(webhook_data)
        
        # Assert
        assert changes["issue_key"] == "PROJ-123"
        assert changes["priority"] == TicketPriority.P0
        assert "changelog" in changes


class TestJiraSyncEngine:
    """Test bidirectional sync engine"""
    
    @pytest.mark.asyncio
    async def test_sync_pheme_to_jira(self, async_test_db, mock_jira_client, sample_ticket):
        """Test syncing tickets from Pheme to JIRA"""
        # Arrange
        engine = JiraSyncEngine(async_test_db, mock_jira_client)
        sample_ticket.sync_status = "pending"
        sample_ticket.jira_issue_key = None
        
        # Act
        result = await engine.sync_ticket_to_jira(sample_ticket)
        
        # Assert
        assert result["success"] is True
        assert result["jira_key"] == "PROJ-123"
        assert sample_ticket.jira_issue_key == "PROJ-123"
        assert sample_ticket.sync_status == "synced"
    
    @pytest.mark.asyncio
    async def test_sync_jira_to_pheme(self, async_test_db, mock_jira_client, sample_ticket):
        """Test syncing updates from JIRA to Pheme"""
        # Arrange
        engine = JiraSyncEngine(async_test_db, mock_jira_client)
        sample_ticket.jira_issue_key = "PROJ-123"
        
        jira_issue = Mock(
            key="PROJ-123",
            fields=Mock(
                priority=Mock(name="Critical"),
                status=Mock(name="In Progress"),
                assignee=Mock(emailAddress="new@example.com")
            )
        )
        
        # Act
        result = await engine.sync_from_jira(jira_issue, sample_ticket)
        
        # Assert
        assert result["success"] is True
        assert sample_ticket.priority == TicketPriority.P0
        assert sample_ticket.status == TicketStatus.IN_PROGRESS
        assert sample_ticket.last_jira_sync_at is not None
    
    @pytest.mark.asyncio
    async def test_conflict_resolution(self, async_test_db, sample_ticket):
        """Test conflict resolution when both systems have changes"""
        # Arrange
        engine = JiraSyncEngine(async_test_db)
        
        pheme_changes = {
            "priority": TicketPriority.P1,
            "updated_at": datetime.utcnow()
        }
        
        jira_changes = {
            "priority": TicketPriority.P2,
            "updated_at": datetime.utcnow() - timedelta(minutes=5)
        }
        
        # Act - Last write wins
        resolved = engine.resolve_conflict(pheme_changes, jira_changes)
        
        # Assert - Pheme wins because it has newer timestamp
        assert resolved["priority"] == TicketPriority.P1
    
    @pytest.mark.asyncio
    async def test_batch_sync(self, async_test_db, mock_jira_client):
        """Test batch synchronization of multiple tickets"""
        # Arrange
        engine = JiraSyncEngine(async_test_db, mock_jira_client)
        
        # Create multiple tickets
        tickets = []
        for i in range(10):
            ticket = SupportTicket(
                ticket_number=f"PHM-{i:03d}",
                title=f"Test Ticket {i}",
                description=f"Description {i}",
                sync_status="pending" if i < 5 else "synced",
                jira_issue_key=None if i < 5 else f"PROJ-{i}"
            )
            tickets.append(ticket)
        
        # Act
        results = await engine.batch_sync(tickets)
        
        # Assert
        assert results["total"] == 10
        assert results["synced"] >= 5
        assert results["failed"] == 0
    
    @pytest.mark.asyncio
    async def test_sync_with_retry(self, async_test_db, mock_jira_client, sample_ticket):
        """Test sync with retry on failure"""
        # Arrange
        engine = JiraSyncEngine(async_test_db, mock_jira_client)
        
        # Simulate failure then success
        mock_jira_client.create_issue.side_effect = [
            Exception("Network error"),
            Mock(key="PROJ-123", id="12345")
        ]
        
        # Act
        result = await engine.sync_ticket_to_jira(sample_ticket, max_retries=2)
        
        # Assert
        assert result["success"] is True
        assert result["retries"] == 1
        assert mock_jira_client.create_issue.call_count == 2