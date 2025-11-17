"""
Unit tests for enhanced Slack features
Following TDD approach - tests written first
"""
import pytest
import json
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

from app.integrations.slack.modals import SlackModalBuilder, ModalHandler
from app.integrations.slack.events import SlackEventHandler
from app.integrations.slack.thread_monitor import ThreadMonitor
from app.db.models import SupportTicket, TeamMember, TicketPriority, TicketStatus


class TestSlackModalBuilder:
    """Test Slack modal/dialog creation"""
    
    def test_ticket_creation_modal(self):
        """Test building ticket creation modal"""
        # Arrange
        builder = SlackModalBuilder()
        
        # Act
        modal = builder.build_ticket_creation_modal()
        
        # Assert
        assert modal["type"] == "modal"
        assert modal["callback_id"] == "create_ticket_modal"
        assert "Create Support Ticket" in modal["title"]["text"]
        
        # Verify required fields
        blocks = modal["blocks"]
        assert len(blocks) >= 5  # Title, Description, Priority, JIRA Project, Assignee
        
        # Check title block
        title_block = next(b for b in blocks if b["block_id"] == "title_block")
        assert title_block["element"]["type"] == "plain_text_input"
        assert title_block["element"]["action_id"] == "title_input"
        
        # Check priority selector
        priority_block = next(b for b in blocks if b["block_id"] == "priority_block")
        assert priority_block["element"]["type"] == "static_select"
        assert len(priority_block["element"]["options"]) == 4  # P0-P3
        
        # Check JIRA project selector
        jira_block = next(b for b in blocks if b["block_id"] == "jira_project_block")
        assert jira_block["element"]["type"] == "external_select"
        assert jira_block.get("optional") is True
    
    def test_ticket_update_modal(self):
        """Test building ticket update modal"""
        # Arrange
        builder = SlackModalBuilder()
        ticket = Mock(
            ticket_number="PHM-001",
            title="Test Ticket",
            status=TicketStatus.OPEN,
            priority=TicketPriority.P2
        )
        
        # Act
        modal = builder.build_ticket_update_modal(ticket)
        
        # Assert
        assert modal["type"] == "modal"
        assert modal["callback_id"] == f"update_ticket_{ticket.ticket_number}"
        assert "Update Ticket PHM-001" in modal["title"]["text"]
        
        # Verify pre-filled values
        blocks = modal["blocks"]
        status_block = next(b for b in blocks if b["block_id"] == "status_block")
        assert status_block["element"]["initial_option"]["value"] == "open"
    
    def test_dynamic_options_provider(self):
        """Test dynamic options for external selects"""
        # Arrange
        builder = SlackModalBuilder()
        
        # Act - Get JIRA projects
        projects = builder.get_jira_project_options("TEST")
        
        # Assert
        assert isinstance(projects, dict)
        assert "options" in projects
        assert len(projects["options"]) > 0
        assert projects["options"][0]["text"]["type"] == "plain_text"
        assert "value" in projects["options"][0]
    
    def test_modal_validation(self):
        """Test modal input validation"""
        # Arrange
        builder = SlackModalBuilder()
        
        # Test data with missing required field
        submission = {
            "title_input": {"value": ""},  # Empty title
            "description_input": {"value": "Test description"},
            "priority_select": {"selected_option": {"value": "P2"}}
        }
        
        # Act
        errors = builder.validate_submission(submission)
        
        # Assert
        assert "title_input" in errors
        assert "Title is required" in errors["title_input"]


class TestModalHandler:
    """Test modal interaction handling"""
    
    @pytest.mark.asyncio
    async def test_handle_ticket_creation_submission(self, mock_slack_client, test_db):
        """Test handling ticket creation modal submission"""
        # Arrange
        handler = ModalHandler(mock_slack_client, test_db)
        
        payload = {
            "type": "view_submission",
            "view": {
                "id": "V123456",
                "callback_id": "create_ticket_modal",
                "state": {
                    "values": {
                        "title_block": {
                            "title_input": {"value": "New Test Issue"}
                        },
                        "description_block": {
                            "description_input": {"value": "Detailed description"}
                        },
                        "priority_block": {
                            "priority_select": {
                                "selected_option": {"value": "P1"}
                            }
                        },
                        "jira_project_block": {
                            "jira_project_select": {
                                "selected_option": {"value": "PROJ"}
                            }
                        },
                        "assignee_block": {
                            "assignee_select": {
                                "selected_user": "U123456"
                            }
                        }
                    }
                }
            },
            "user": {
                "id": "U789012",
                "name": "testuser"
            }
        }
        
        # Act
        response = await handler.handle_submission(payload)
        
        # Assert
        assert response["response_action"] == "clear"
        assert "ticket_created" in response
        assert response["ticket_created"]["title"] == "New Test Issue"
        assert response["ticket_created"]["priority"] == TicketPriority.P1
        
        # Verify notification sent
        mock_slack_client.chat_postMessage.assert_called()
    
    @pytest.mark.asyncio
    async def test_handle_modal_errors(self, mock_slack_client, test_db):
        """Test error handling in modal submission"""
        # Arrange
        handler = ModalHandler(mock_slack_client, test_db)
        
        # Invalid payload
        payload = {
            "type": "view_submission",
            "view": {
                "callback_id": "create_ticket_modal",
                "state": {"values": {}}  # Empty values
            }
        }
        
        # Act
        response = await handler.handle_submission(payload)
        
        # Assert
        assert response["response_action"] == "errors"
        assert "errors" in response
        assert len(response["errors"]) > 0


class TestSlackEventHandler:
    """Test Slack event handling"""
    
    @pytest.mark.asyncio
    async def test_handle_message_in_thread(self, test_db, sample_ticket):
        """Test handling messages in tracked threads"""
        # Arrange
        handler = SlackEventHandler(test_db)
        sample_ticket.slack_thread_ts = "1234567890.123456"
        sample_ticket.slack_channel_id = "C123456"
        
        event = {
            "type": "message",
            "channel": "C123456",
            "thread_ts": "1234567890.123456",
            "ts": "1234567890.123457",
            "user": "U123456",
            "text": "This issue is now resolved"
        }
        
        # Act
        result = await handler.handle_message_event(event)
        
        # Assert
        assert result["conversation_added"] is True
        assert result["status_updated"] is True
        assert sample_ticket.status == TicketStatus.RESOLVED
    
    @pytest.mark.asyncio
    async def test_handle_app_mention(self, test_db, mock_slack_client):
        """Test handling app mentions"""
        # Arrange
        handler = SlackEventHandler(test_db)
        handler.slack_client = mock_slack_client
        
        event = {
            "type": "app_mention",
            "channel": "C123456",
            "ts": "1234567890.123456",
            "user": "U123456",
            "text": "<@U999999> create ticket for login issues"
        }
        
        # Act
        result = await handler.handle_app_mention(event)
        
        # Assert
        assert result["action"] == "create_ticket"
        assert "login issues" in result["parsed_title"]
        mock_slack_client.views_open.assert_called()
    
    @pytest.mark.asyncio
    async def test_handle_reaction_added(self, test_db, sample_ticket):
        """Test handling reaction events"""
        # Arrange
        handler = SlackEventHandler(test_db)
        sample_ticket.slack_thread_ts = "1234567890.123456"
        
        event = {
            "type": "reaction_added",
            "reaction": "white_check_mark",  # ✅
            "item": {
                "type": "message",
                "channel": "C123456",
                "ts": "1234567890.123456"
            },
            "user": "U123456"
        }
        
        # Act
        result = await handler.handle_reaction_event(event)
        
        # Assert
        assert result["status_updated"] is True
        assert sample_ticket.status == TicketStatus.RESOLVED
    
    @pytest.mark.asyncio
    async def test_auto_parse_ticket_keywords(self):
        """Test automatic ticket creation from keywords"""
        # Arrange
        handler = SlackEventHandler(Mock())
        
        test_messages = [
            ("BUG: Login page is broken", TicketCategory.BUG, TicketPriority.P1),
            ("urgent: Database is down", TicketCategory.INCIDENT, TicketPriority.P0),
            ("Feature request: Add dark mode", TicketCategory.FEATURE_REQUEST, TicketPriority.P3),
            ("HELP: How do I reset my password?", TicketCategory.QUESTION, TicketPriority.P2)
        ]
        
        for message, expected_category, expected_priority in test_messages:
            # Act
            parsed = handler.parse_message_for_ticket(message)
            
            # Assert
            assert parsed["category"] == expected_category
            assert parsed["priority"] == expected_priority


class TestThreadMonitor:
    """Test Slack thread monitoring"""
    
    @pytest.mark.asyncio
    async def test_monitor_thread_updates(self, test_db, mock_slack_client, sample_ticket):
        """Test monitoring thread for updates"""
        # Arrange
        monitor = ThreadMonitor(test_db, mock_slack_client)
        sample_ticket.slack_thread_ts = "1234567890.123456"
        sample_ticket.slack_channel_id = "C123456"
        
        # Mock thread replies
        mock_slack_client.conversations_replies.return_value = {
            "messages": [
                {
                    "ts": "1234567890.123456",
                    "text": "Original message"
                },
                {
                    "ts": "1234567890.123457",
                    "text": "Update: Working on this",
                    "user": "U123456"
                },
                {
                    "ts": "1234567890.123458",
                    "text": "Fixed! Issue resolved",
                    "user": "U789012"
                }
            ]
        }
        
        # Act
        updates = await monitor.check_thread_updates(sample_ticket)
        
        # Assert
        assert len(updates) == 2  # Excluding original message
        assert updates[0]["text"] == "Update: Working on this"
        assert updates[1]["status_change"] == TicketStatus.RESOLVED
    
    @pytest.mark.asyncio
    async def test_sync_thread_to_ticket(self, test_db, mock_slack_client, sample_ticket):
        """Test syncing thread messages to ticket conversations"""
        # Arrange
        monitor = ThreadMonitor(test_db, mock_slack_client)
        
        thread_messages = [
            {"ts": "1234567890.123457", "text": "First update", "user": "U123456"},
            {"ts": "1234567890.123458", "text": "Second update", "user": "U789012"}
        ]
        
        # Act
        result = await monitor.sync_thread_to_ticket(sample_ticket, thread_messages)
        
        # Assert
        assert result["conversations_added"] == 2
        assert result["last_sync_ts"] == "1234567890.123458"
    
    @pytest.mark.asyncio
    async def test_detect_status_keywords(self):
        """Test detection of status change keywords in messages"""
        # Arrange
        monitor = ThreadMonitor(Mock(), Mock())
        
        test_cases = [
            ("This is resolved", TicketStatus.RESOLVED),
            ("Issue is fixed!", TicketStatus.RESOLVED),
            ("Closing this ticket", TicketStatus.CLOSED),
            ("I'm working on it", TicketStatus.IN_PROGRESS),
            ("Started investigating", TicketStatus.IN_PROGRESS),
            ("Need more information", TicketStatus.WAITING_FOR_RESPONSE),
            ("Waiting for customer response", TicketStatus.WAITING_FOR_RESPONSE),
            ("Random message", None)
        ]
        
        for message, expected_status in test_cases:
            # Act
            detected_status = monitor.detect_status_change(message)
            
            # Assert
            assert detected_status == expected_status


class TestSlackNotifications:
    """Test enhanced Slack notifications"""
    
    @pytest.mark.asyncio
    async def test_send_rich_notification(self, mock_slack_client):
        """Test sending rich formatted notifications"""
        # Arrange
        from app.integrations.slack.notifications import NotificationService
        service = NotificationService(mock_slack_client)
        
        ticket = Mock(
            ticket_number="PHM-001",
            title="Test Issue",
            priority=TicketPriority.P0,
            status=TicketStatus.OPEN,
            assignee=Mock(slack_user_id="U123456"),
            jira_issue_key="PROJ-123"
        )
        
        # Act
        result = await service.send_ticket_created_notification(
            ticket,
            channel="#platform-support"
        )
        
        # Assert
        assert result["success"] is True
        
        call_args = mock_slack_client.chat_postMessage.call_args
        assert call_args[1]["channel"] == "#platform-support"
        
        blocks = call_args[1]["blocks"]
        assert any("PHM-001" in str(block) for block in blocks)
        assert any("PROJ-123" in str(block) for block in blocks)
        assert any("P0" in str(block) for block in blocks)
    
    @pytest.mark.asyncio
    async def test_update_thread_with_status(self, mock_slack_client, sample_ticket):
        """Test updating Slack thread with status changes"""
        # Arrange
        from app.integrations.slack.notifications import NotificationService
        service = NotificationService(mock_slack_client)
        
        sample_ticket.slack_thread_ts = "1234567890.123456"
        sample_ticket.slack_channel_id = "C123456"
        
        # Act
        result = await service.update_thread_status(
            sample_ticket,
            old_status=TicketStatus.OPEN,
            new_status=TicketStatus.IN_PROGRESS,
            changed_by="John Doe"
        )
        
        # Assert
        assert result["success"] is True
        
        call_args = mock_slack_client.chat_postMessage.call_args
        assert call_args[1]["channel"] == "C123456"
        assert call_args[1]["thread_ts"] == "1234567890.123456"
        assert "Status changed" in call_args[1]["text"]
        assert "John Doe" in call_args[1]["text"]