"""
Integration tests for the complete Pheme system
Testing end-to-end workflows
"""
import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
import json

from app.db.models import (
    SupportTicket, TicketStatus, TicketPriority, 
    TeamMember, TicketConversation
)
from app.ai.chatbot import PhemeChatbot
from app.ai.mcp_tools import MCPToolManager
from app.integrations.jira.sync_engine import JiraSyncEngine
from app.integrations.slack.notifications import NotificationService
from app.tasks import sync_tasks, notification_tasks, monitoring_tasks


class TestEndToEndTicketFlow:
    """Test complete ticket lifecycle"""
    
    @pytest.mark.asyncio
    async def test_ticket_creation_through_chatbot(self, async_test_db):
        """Test creating ticket via AI chatbot"""
        # Arrange
        async with async_test_db as db:
            tool_manager = MCPToolManager(db_session=db)
            chatbot = PhemeChatbot(tool_manager=tool_manager)
            
            # Act - User asks to create a ticket
            response = await chatbot.process_message(
                "Create a ticket for database connection timeout issue",
                "test-session-001"
            )
            
            # Assert
            assert response["tool_used"] == "create_ticket"
            assert response["tool_result"]["success"] is True
            assert "PHM-" in response["tool_result"]["ticket_number"]
            
            # Verify ticket in database
            ticket = await db.scalar(
                select(SupportTicket).where(
                    SupportTicket.ticket_number == response["tool_result"]["ticket_number"]
                )
            )
            assert ticket is not None
            assert "database connection timeout" in ticket.title.lower()
    
    @pytest.mark.asyncio
    async def test_slack_to_jira_sync_flow(
        self,
        async_test_db,
        mock_slack_client,
        mock_jira_client
    ):
        """Test ticket flow from Slack to JIRA"""
        # Arrange
        async with async_test_db as db:
            # Create ticket from Slack
            ticket = SupportTicket(
                ticket_number="PHM-100",
                title="Production API Error",
                description="500 errors on /api/users endpoint",
                priority=TicketPriority.P0,
                status=TicketStatus.OPEN,
                created_by_id=1
            )
            db.add(ticket)
            await db.commit()
            
            # Mock JIRA issue creation
            mock_issue = Mock()
            mock_issue.key = "PROJ-999"
            mock_issue.id = "10999"
            mock_jira_client.create_issue.return_value = mock_issue
            
            # Act - Send Slack notification
            notif_service = NotificationService(mock_slack_client)
            slack_result = await notif_service.send_ticket_created_notification(ticket)
            
            # Act - Sync to JIRA
            sync_engine = JiraSyncEngine(db)
            sync_engine.jira_service.client = mock_jira_client
            jira_result = await sync_engine.sync_ticket_to_jira(ticket)
            
            # Assert
            assert slack_result["success"] is True
            assert jira_result["success"] is True
            assert ticket.jira_issue_key == "PROJ-999"
            assert ticket.slack_thread_ts is not None
    
    @pytest.mark.asyncio
    async def test_bidirectional_sync(self, async_test_db, mock_jira_client):
        """Test bidirectional sync between Pheme and JIRA"""
        # Arrange
        async with async_test_db as db:
            # Create ticket with JIRA link
            ticket = SupportTicket(
                ticket_number="PHM-200",
                title="Original Title",
                status=TicketStatus.OPEN,
                jira_issue_key="PROJ-200",
                last_jira_sync_at=datetime.utcnow() - timedelta(hours=1),
                created_by_id=1
            )
            db.add(ticket)
            await db.commit()
            
            # Mock JIRA update
            mock_issue = Mock()
            mock_issue.key = "PROJ-200"
            mock_issue.fields.summary = "Updated Title from JIRA"
            mock_issue.fields.status = Mock(name="In Progress")
            mock_issue.fields.updated = datetime.utcnow().isoformat()
            
            mock_jira_client.search_issues.return_value = [mock_issue]
            
            # Act - Sync from JIRA
            sync_engine = JiraSyncEngine(db)
            sync_engine.jira_service.client = mock_jira_client
            result = await sync_engine.sync_from_jira()
            
            # Assert
            assert result["updated"] == 1
            await db.refresh(ticket)
            assert ticket.title == "Updated Title from JIRA"
            assert ticket.status == TicketStatus.IN_PROGRESS
    
    @pytest.mark.asyncio
    async def test_sla_monitoring_and_alerts(self, async_test_db):
        """Test SLA monitoring and alert generation"""
        # Arrange
        async with async_test_db as db:
            # Create P0 ticket approaching SLA
            ticket = SupportTicket(
                ticket_number="PHM-300",
                title="Critical Production Issue",
                priority=TicketPriority.P0,
                status=TicketStatus.OPEN,
                created_at=datetime.utcnow(),
                due_at=datetime.utcnow() + timedelta(minutes=30),  # 30 mins left
                created_by_id=1
            )
            db.add(ticket)
            await db.commit()
            
            # Act - Check SLA compliance
            with patch('app.tasks.notification_tasks.send_sla_warning.delay') as mock_warn:
                result = monitoring_tasks.check_sla_compliance()
            
            # Assert
            assert result["warnings_sent"] >= 1
            mock_warn.assert_called()
    
    @pytest.mark.asyncio
    async def test_ai_knowledge_search_and_response(self, async_test_db):
        """Test AI chatbot knowledge search"""
        # Arrange
        chatbot = PhemeChatbot()
        
        # Index test documentation
        await chatbot.knowledge_engine.index_documents([
            {
                "content": "To scale Genesis, set PARALLEL_WORKERS=10 and KAFKA_BATCH_SIZE=100",
                "source": "scaling_guide.md",
                "type": "documentation"
            },
            {
                "content": "Genesis uses Kafka for message queueing with configurable batch processing",
                "source": "architecture.md",
                "type": "documentation"
            }
        ])
        
        # Act - Ask about scaling
        response = await chatbot.process_message(
            "How do I scale Genesis platform?",
            "test-session-002"
        )
        
        # Assert
        assert "PARALLEL_WORKERS" in response["message"]
        assert len(response.get("sources", [])) > 0
        assert any("scaling" in s["source"] for s in response["sources"])
    
    @pytest.mark.asyncio
    async def test_celery_task_chain(self, async_test_db):
        """Test Celery task execution chain"""
        # Arrange
        with patch('app.tasks.sync_tasks.JiraSyncEngine') as mock_sync:
            mock_sync.return_value.sync_ticket_to_jira.return_value = {
                "success": True,
                "jira_key": "PROJ-400"
            }
            
            # Act - Execute sync task
            result = sync_tasks.sync_ticket_to_jira(ticket_id=1)
            
            # Assert
            assert result["success"] is True
            assert result["jira_key"] == "PROJ-400"
    
    @pytest.mark.asyncio
    async def test_websocket_chat_session(self):
        """Test WebSocket chat session"""
        from fastapi.testclient import TestClient
        from app.main import app
        
        with TestClient(app) as client:
            with client.websocket_connect("/ws/chat/test-session") as websocket:
                # Send message
                websocket.send_json({
                    "type": "message",
                    "message": "Hello, I need help"
                })
                
                # Receive response
                data = websocket.receive_json()
                assert data["type"] in ["system", "message"]
                
                # Send command
                websocket.send_json({
                    "type": "command",
                    "command": "help"
                })
                
                # Receive help text
                data = websocket.receive_json()
                assert "Available commands" in data.get("message", "")


class TestComplexWorkflows:
    """Test complex multi-step workflows"""
    
    @pytest.mark.asyncio
    async def test_incident_resolution_workflow(self, async_test_db):
        """Test complete incident resolution workflow"""
        async with async_test_db as db:
            # Step 1: Create incident ticket
            ticket = SupportTicket(
                ticket_number="PHM-500",
                title="Database outage",
                priority=TicketPriority.P0,
                category="incident",
                status=TicketStatus.OPEN,
                created_by_id=1
            )
            db.add(ticket)
            await db.commit()
            
            # Step 2: Add investigation comments
            comment1 = TicketConversation(
                ticket_id=ticket.id,
                author_id=1,
                message="Investigating database connection pool exhaustion"
            )
            db.add(comment1)
            
            # Step 3: Update status to in progress
            ticket.status = TicketStatus.IN_PROGRESS
            ticket.first_response_at = datetime.utcnow()
            
            # Step 4: Add resolution
            comment2 = TicketConversation(
                ticket_id=ticket.id,
                author_id=1,
                message="Issue resolved: Increased connection pool size"
            )
            db.add(comment2)
            
            # Step 5: Mark as resolved
            ticket.status = TicketStatus.RESOLVED
            ticket.resolved_at = datetime.utcnow()
            
            await db.commit()
            
            # Assert workflow completion
            assert ticket.first_response_at is not None
            assert ticket.resolved_at is not None
            assert ticket.status == TicketStatus.RESOLVED
            
            # Verify SLA compliance
            response_time = (ticket.first_response_at - ticket.created_at).total_seconds() / 60
            assert response_time < 60  # P0 SLA is 1 hour
    
    @pytest.mark.asyncio
    async def test_knowledge_base_learning(self, async_test_db):
        """Test AI learning from resolved tickets"""
        # Arrange
        chatbot = PhemeChatbot()
        
        # Index RCA document
        await chatbot.knowledge_engine.index_rca({
            "incident_id": "INC-001",
            "title": "Database Connection Pool Exhaustion",
            "root_cause": "Default pool size too small for production load",
            "resolution": "Increased pool size from 10 to 100 connections",
            "lessons_learned": [
                "Monitor connection pool metrics",
                "Set alerts for pool utilization > 80%"
            ]
        })
        
        # Act - Ask about similar issue
        response = await chatbot.process_message(
            "We're seeing database connection errors",
            "test-session-003"
        )
        
        # Assert - Should reference the RCA
        assert any(
            "connection pool" in source.get("content", "").lower()
            for source in response.get("sources", [])
        )
    
    @pytest.mark.asyncio
    async def test_multi_channel_notification(
        self,
        async_test_db,
        mock_slack_client,
        mock_jira_client
    ):
        """Test notifications across multiple channels"""
        async with async_test_db as db:
            # Create high-priority ticket
            ticket = SupportTicket(
                ticket_number="PHM-600",
                title="Security vulnerability detected",
                priority=TicketPriority.P0,
                category="incident",
                status=TicketStatus.OPEN,
                created_by_id=1
            )
            db.add(ticket)
            await db.commit()
            
            # Mock notification services
            results = []
            
            # Slack notification
            notif_service = NotificationService(mock_slack_client)
            slack_result = await notif_service.send_ticket_created_notification(
                ticket,
                channel="#security"
            )
            results.append(("slack", slack_result))
            
            # JIRA sync
            sync_engine = JiraSyncEngine(db)
            sync_engine.jira_service.client = mock_jira_client
            jira_result = await sync_engine.sync_ticket_to_jira(ticket)
            results.append(("jira", jira_result))
            
            # Assert all channels notified
            for channel, result in results:
                assert result["success"] is True, f"{channel} notification failed"


class TestPerformanceAndScale:
    """Test system performance and scalability"""
    
    @pytest.mark.asyncio
    async def test_concurrent_ticket_creation(self, async_test_db):
        """Test creating multiple tickets concurrently"""
        async with async_test_db as db:
            tool_manager = MCPToolManager(db_session=db)
            
            # Create 10 tickets concurrently
            tasks = []
            for i in range(10):
                task = tool_manager.execute_tool(
                    "create_ticket",
                    {
                        "title": f"Test ticket {i}",
                        "description": f"Description {i}",
                        "priority": "P2"
                    }
                )
                tasks.append(task)
            
            # Execute concurrently
            results = await asyncio.gather(*tasks)
            
            # Assert all succeeded
            for result in results:
                assert result["success"] is True
                assert "ticket_number" in result
    
    @pytest.mark.asyncio
    async def test_knowledge_base_search_performance(self):
        """Test knowledge base search performance"""
        from app.ai.knowledge_engine import KnowledgeEngine
        engine = KnowledgeEngine()
        
        # Index 1000 documents
        docs = []
        for i in range(1000):
            docs.append({
                "content": f"Document {i}: Technical content about topic {i % 100}",
                "source": f"doc_{i}.md",
                "type": "documentation"
            })
        
        await engine.index_documents(docs)
        
        # Measure search time
        import time
        start = time.time()
        results = await engine.search("topic 42", k=10)
        elapsed = time.time() - start
        
        # Assert performance
        assert elapsed < 1.0  # Should complete within 1 second
        assert len(results) <= 10
    
    @pytest.mark.asyncio
    async def test_celery_batch_processing(self):
        """Test Celery batch task processing"""
        from app.tasks.sync_tasks import sync_all_tickets
        
        with patch('app.tasks.sync_tasks.JiraSyncEngine') as mock_sync:
            mock_sync.return_value.batch_sync.return_value = {
                "total": 50,
                "synced": 48,
                "failed": 2
            }
            
            # Execute batch sync
            result = sync_all_tickets()
            
            # Assert batch processing
            assert result["total"] == 50
            assert result["synced"] == 48
            assert result["failed"] == 2