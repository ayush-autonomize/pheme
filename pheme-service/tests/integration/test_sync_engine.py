"""
Integration tests for JIRA sync engine
Following TDD approach - tests written first
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
import json

from app.integrations.jira.sync_engine import JiraSyncEngine
from app.integrations.jira.service import JiraService
from app.db.models import SupportTicket, TicketPriority, TicketStatus, TeamMember


class TestJiraSyncEngine:
    """Test JIRA synchronization engine"""
    
    @pytest.mark.asyncio
    async def test_sync_new_ticket_to_jira(self, async_test_db, mock_jira_client):
        """Test creating new JIRA issue from ticket"""
        # Arrange
        async with async_test_db as db:
            # Create test ticket
            ticket = SupportTicket(
                ticket_number="PHM-001",
                title="Test Issue",
                description="Test description",
                priority=TicketPriority.P0,
                status=TicketStatus.OPEN,
                created_by_id=1
            )
            db.add(ticket)
            await db.commit()
            
            # Mock JIRA response
            mock_issue = Mock()
            mock_issue.key = "PROJ-123"
            mock_issue.id = "10001"
            mock_jira_client.create_issue.return_value = mock_issue
            
            # Act
            sync_engine = JiraSyncEngine(db)
            sync_engine.jira_service.client = mock_jira_client
            result = await sync_engine.sync_ticket_to_jira(ticket)
            
            # Assert
            assert result["success"] is True
            assert result["jira_key"] == "PROJ-123"
            assert result["jira_id"] == "10001"
            assert ticket.jira_issue_key == "PROJ-123"
            assert ticket.sync_status == "synced"
    
    @pytest.mark.asyncio
    async def test_update_existing_jira_issue(self, async_test_db, mock_jira_client):
        """Test updating existing JIRA issue"""
        # Arrange
        async with async_test_db as db:
            # Create ticket with existing JIRA issue
            ticket = SupportTicket(
                ticket_number="PHM-002",
                title="Updated Issue",
                description="Updated description",
                priority=TicketPriority.P1,
                status=TicketStatus.IN_PROGRESS,
                jira_issue_key="PROJ-124",
                jira_issue_id="10002",
                created_by_id=1
            )
            db.add(ticket)
            await db.commit()
            
            # Mock JIRA update
            mock_jira_client.issue.return_value = Mock(key="PROJ-124")
            
            # Act
            sync_engine = JiraSyncEngine(db)
            sync_engine.jira_service.client = mock_jira_client
            result = await sync_engine.sync_ticket_to_jira(ticket)
            
            # Assert
            assert result["success"] is True
            assert result["jira_key"] == "PROJ-124"
            mock_jira_client.issue.return_value.update.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_batch_sync_multiple_tickets(self, async_test_db, mock_jira_client):
        """Test batch synchronization of multiple tickets"""
        # Arrange
        async with async_test_db as db:
            # Create multiple tickets
            tickets = []
            for i in range(5):
                ticket = SupportTicket(
                    ticket_number=f"PHM-{i:03d}",
                    title=f"Test Issue {i}",
                    description=f"Description {i}",
                    priority=TicketPriority.P2,
                    status=TicketStatus.OPEN,
                    sync_status="pending",
                    created_by_id=1
                )
                tickets.append(ticket)
                db.add(ticket)
            await db.commit()
            
            # Mock JIRA responses
            mock_issues = []
            for i in range(5):
                mock_issue = Mock()
                mock_issue.key = f"PROJ-{100+i}"
                mock_issue.id = f"1000{i}"
                mock_issues.append(mock_issue)
            mock_jira_client.create_issue.side_effect = mock_issues
            
            # Act
            sync_engine = JiraSyncEngine(db)
            sync_engine.jira_service.client = mock_jira_client
            result = await sync_engine.batch_sync(tickets)
            
            # Assert
            assert result["total"] == 5
            assert result["synced"] == 5
            assert result["failed"] == 0
            for i, ticket in enumerate(tickets):
                assert ticket.jira_issue_key == f"PROJ-{100+i}"
                assert ticket.sync_status == "synced"
    
    @pytest.mark.asyncio
    async def test_sync_from_jira_updates(self, async_test_db, mock_jira_client):
        """Test syncing updates from JIRA to Pheme"""
        # Arrange
        async with async_test_db as db:
            # Create ticket with JIRA issue
            ticket = SupportTicket(
                ticket_number="PHM-100",
                title="Original Title",
                description="Original description",
                status=TicketStatus.OPEN,
                jira_issue_key="PROJ-200",
                last_jira_sync_at=datetime.utcnow() - timedelta(hours=2),
                created_by_id=1
            )
            db.add(ticket)
            await db.commit()
            
            # Mock JIRA issue with updates
            mock_issue = Mock()
            mock_issue.key = "PROJ-200"
            mock_issue.fields.summary = "Updated Title from JIRA"
            mock_issue.fields.description = "Updated description from JIRA"
            mock_issue.fields.status = Mock(name="In Progress")
            mock_issue.fields.updated = (datetime.utcnow() - timedelta(minutes=30)).isoformat()
            
            mock_jira_client.search_issues.return_value = [mock_issue]
            
            # Act
            sync_engine = JiraSyncEngine(db)
            sync_engine.jira_service.client = mock_jira_client
            result = await sync_engine.sync_from_jira()
            
            # Assert
            assert result["checked"] == 1
            assert result["updated"] == 1
            await db.refresh(ticket)
            assert ticket.title == "Updated Title from JIRA"
            assert ticket.status == TicketStatus.IN_PROGRESS
    
    @pytest.mark.asyncio
    async def test_conflict_resolution_last_write_wins(self, async_test_db, mock_jira_client):
        """Test conflict resolution with last-write-wins strategy"""
        # Arrange
        async with async_test_db as db:
            # Create ticket
            ticket = SupportTicket(
                ticket_number="PHM-300",
                title="Conflicting Title",
                status=TicketStatus.OPEN,
                jira_issue_key="PROJ-300",
                last_jira_sync_at=datetime.utcnow() - timedelta(hours=1),
                updated_at=datetime.utcnow(),
                created_by_id=1
            )
            db.add(ticket)
            await db.commit()
            
            # Mock JIRA issue with older update
            mock_issue = Mock()
            mock_issue.key = "PROJ-300"
            mock_issue.fields.updated = (datetime.utcnow() - timedelta(hours=2)).isoformat()
            
            # Act
            sync_engine = JiraSyncEngine(db)
            sync_engine.jira_service.client = mock_jira_client
            result = await sync_engine.resolve_conflict(ticket, mock_issue)
            
            # Assert - Pheme should win (more recent)
            assert result["winner"] == "pheme"
            assert result["action"] == "update_jira"
    
    @pytest.mark.asyncio
    async def test_field_mapping_bidirectional(self, async_test_db):
        """Test bidirectional field mapping between Pheme and JIRA"""
        # Arrange
        from app.integrations.jira.field_mapper import JiraFieldMapper
        mapper = JiraFieldMapper()
        
        ticket = SupportTicket(
            ticket_number="PHM-400",
            title="Test Mapping",
            description="Test description",
            priority=TicketPriority.P0,
            status=TicketStatus.IN_PROGRESS,
            category="bug",
            created_by_id=1
        )
        
        # Act - Map to JIRA
        jira_fields = mapper.map_ticket_to_jira_fields(ticket, "PROJ")
        
        # Assert JIRA fields
        assert jira_fields["project"]["key"] == "PROJ"
        assert jira_fields["summary"] == "Test Mapping"
        assert jira_fields["description"] == "Test description"
        assert jira_fields["priority"]["name"] == "Critical"
        assert jira_fields["issuetype"]["name"] == "Bug"
        
        # Act - Map back from JIRA
        mock_jira_issue = Mock()
        mock_jira_issue.fields.summary = "Updated from JIRA"
        mock_jira_issue.fields.description = "Updated description"
        mock_jira_issue.fields.priority = Mock(name="High")
        mock_jira_issue.fields.status = Mock(name="In Progress")
        mock_jira_issue.fields.issuetype = Mock(name="Bug")
        
        mapped_ticket = mapper.map_jira_to_ticket_fields(mock_jira_issue)
        
        # Assert Pheme fields
        assert mapped_ticket["title"] == "Updated from JIRA"
        assert mapped_ticket["description"] == "Updated description"
        assert mapped_ticket["priority"] == TicketPriority.P1
        assert mapped_ticket["status"] == TicketStatus.IN_PROGRESS
    
    @pytest.mark.asyncio
    async def test_handle_jira_webhooks(self, async_test_db):
        """Test handling JIRA webhook events"""
        # Arrange
        async with async_test_db as db:
            # Create ticket
            ticket = SupportTicket(
                ticket_number="PHM-500",
                title="Webhook Test",
                jira_issue_key="PROJ-500",
                status=TicketStatus.OPEN,
                created_by_id=1
            )
            db.add(ticket)
            await db.commit()
            
            # Create webhook payload
            webhook_payload = {
                "webhookEvent": "jira:issue_updated",
                "issue": {
                    "key": "PROJ-500",
                    "fields": {
                        "summary": "Updated via webhook",
                        "status": {"name": "Resolved"},
                        "updated": datetime.utcnow().isoformat()
                    }
                }
            }
            
            # Act
            sync_engine = JiraSyncEngine(db)
            result = await sync_engine.handle_webhook(webhook_payload)
            
            # Assert
            assert result["success"] is True
            assert result["action"] == "updated"
            await db.refresh(ticket)
            assert ticket.title == "Updated via webhook"
            assert ticket.status == TicketStatus.RESOLVED
    
    @pytest.mark.asyncio
    async def test_sync_attachments(self, async_test_db, mock_jira_client):
        """Test syncing attachments between Pheme and JIRA"""
        # Arrange
        async with async_test_db as db:
            from app.db.models import TicketAttachment
            
            # Create ticket with attachment
            ticket = SupportTicket(
                ticket_number="PHM-600",
                title="Attachment Test",
                jira_issue_key="PROJ-600",
                created_by_id=1
            )
            db.add(ticket)
            
            attachment = TicketAttachment(
                ticket=ticket,
                filename="test.pdf",
                file_path="/uploads/test.pdf",
                file_size=1024,
                content_type="application/pdf",
                uploaded_by_id=1
            )
            db.add(attachment)
            await db.commit()
            
            # Mock JIRA attachment upload
            mock_jira_client.add_attachment.return_value = Mock(
                id="attach-001",
                filename="test.pdf"
            )
            
            # Act
            sync_engine = JiraSyncEngine(db)
            sync_engine.jira_service.client = mock_jira_client
            result = await sync_engine.sync_attachments(ticket)
            
            # Assert
            assert result["synced"] == 1
            mock_jira_client.add_attachment.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_sync_comments_bidirectional(self, async_test_db, mock_jira_client):
        """Test bidirectional comment synchronization"""
        # Arrange
        async with async_test_db as db:
            from app.db.models import TicketConversation
            
            # Create ticket with conversation
            ticket = SupportTicket(
                ticket_number="PHM-700",
                title="Comment Test",
                jira_issue_key="PROJ-700",
                created_by_id=1
            )
            db.add(ticket)
            
            conversation = TicketConversation(
                ticket=ticket,
                author_id=1,
                message="Test comment from Pheme",
                is_internal=False
            )
            db.add(conversation)
            await db.commit()
            
            # Mock JIRA comment
            mock_comment = Mock()
            mock_comment.body = "Test comment from JIRA"
            mock_comment.author = Mock(displayName="JIRA User")
            mock_comment.created = datetime.utcnow().isoformat()
            
            mock_jira_client.comments.return_value = [mock_comment]
            
            # Act - Sync to JIRA
            sync_engine = JiraSyncEngine(db)
            sync_engine.jira_service.client = mock_jira_client
            
            result_to_jira = await sync_engine.sync_comments_to_jira(ticket)
            assert result_to_jira["synced"] == 1
            
            # Act - Sync from JIRA
            result_from_jira = await sync_engine.sync_comments_from_jira(ticket)
            assert result_from_jira["synced"] == 1
            
            # Assert new comment added
            comments = await db.query(TicketConversation).filter(
                TicketConversation.ticket_id == ticket.id
            ).all()
            assert len(comments) == 2  # Original + synced from JIRA