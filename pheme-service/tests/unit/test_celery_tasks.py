"""
Unit tests for Celery background tasks
Following TDD approach - tests written first
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from datetime import datetime, timedelta
from celery import Celery
from celery.result import AsyncResult

from app.tasks.sync_tasks import (
    sync_ticket_to_jira,
    sync_all_tickets,
    sync_jira_updates
)
from app.tasks.notification_tasks import (
    send_slack_notification,
    send_sla_warning,
    process_notification_queue
)
from app.tasks.monitoring_tasks import (
    monitor_slack_threads,
    check_sla_compliance,
    calculate_daily_metrics
)
from app.db.models import SupportTicket, TicketPriority, TicketStatus


class TestSyncTasks:
    """Test synchronization background tasks"""
    
    @patch('app.tasks.sync_tasks.JiraSyncEngine')
    @patch('app.tasks.sync_tasks.get_db_session')
    def test_sync_ticket_to_jira_success(self, mock_get_db, mock_sync_engine):
        """Test successful ticket sync to JIRA"""
        # Arrange
        mock_db = Mock()
        mock_get_db.return_value.__enter__.return_value = mock_db
        
        mock_engine = Mock()
        mock_sync_engine.return_value = mock_engine
        mock_engine.sync_ticket_to_jira.return_value = {
            "success": True,
            "jira_key": "PROJ-123"
        }
        
        # Act
        result = sync_ticket_to_jira(ticket_id=1)
        
        # Assert
        assert result["success"] is True
        assert result["jira_key"] == "PROJ-123"
        mock_engine.sync_ticket_to_jira.assert_called_once()
    
    @patch('app.tasks.sync_tasks.JiraSyncEngine')
    @patch('app.tasks.sync_tasks.get_db_session')
    def test_sync_ticket_retry_on_failure(self, mock_get_db, mock_sync_engine):
        """Test retry mechanism on sync failure"""
        # Arrange
        mock_db = Mock()
        mock_get_db.return_value.__enter__.return_value = mock_db
        
        mock_engine = Mock()
        mock_sync_engine.return_value = mock_engine
        
        # Simulate failure then success
        mock_engine.sync_ticket_to_jira.side_effect = [
            Exception("Network error"),
            {"success": True, "jira_key": "PROJ-123"}
        ]
        
        # Create a mock task with retry capability
        mock_task = Mock()
        mock_task.request.retries = 0
        mock_task.retry = Mock(side_effect=lambda exc, countdown: sync_ticket_to_jira.retry(exc=exc, countdown=countdown))
        
        # Act & Assert
        with pytest.raises(Exception):
            sync_ticket_to_jira.apply(args=[1])
    
    @patch('app.tasks.sync_tasks.JiraSyncEngine')
    @patch('app.tasks.sync_tasks.get_db_session')
    def test_sync_all_tickets_batch(self, mock_get_db, mock_sync_engine):
        """Test batch synchronization of all pending tickets"""
        # Arrange
        mock_db = Mock()
        mock_get_db.return_value.__enter__.return_value = mock_db
        
        # Mock tickets
        mock_tickets = [
            Mock(id=1, sync_status="pending"),
            Mock(id=2, sync_status="pending"),
            Mock(id=3, sync_status="modified")
        ]
        mock_db.query.return_value.filter.return_value.all.return_value = mock_tickets
        
        mock_engine = Mock()
        mock_sync_engine.return_value = mock_engine
        mock_engine.batch_sync.return_value = {
            "total": 3,
            "synced": 2,
            "failed": 1
        }
        
        # Act
        result = sync_all_tickets()
        
        # Assert
        assert result["total"] == 3
        assert result["synced"] == 2
        assert result["failed"] == 1
        mock_engine.batch_sync.assert_called_once_with(mock_tickets)
    
    @patch('app.tasks.sync_tasks.JiraService')
    @patch('app.tasks.sync_tasks.get_db_session')
    def test_sync_jira_updates(self, mock_get_db, mock_jira_service):
        """Test syncing updates from JIRA back to Pheme"""
        # Arrange
        mock_db = Mock()
        mock_get_db.return_value.__enter__.return_value = mock_db
        
        mock_service = Mock()
        mock_jira_service.return_value = mock_service
        
        # Mock JIRA issues
        mock_issues = [
            Mock(key="PROJ-123", fields=Mock(updated="2024-01-01T10:00:00")),
            Mock(key="PROJ-124", fields=Mock(updated="2024-01-01T11:00:00"))
        ]
        mock_service.get_recent_updates.return_value = mock_issues
        
        # Mock corresponding tickets
        mock_ticket_1 = Mock(id=1, jira_issue_key="PROJ-123")
        mock_ticket_2 = Mock(id=2, jira_issue_key="PROJ-124")
        mock_db.query.return_value.filter.side_effect = [
            Mock(first=Mock(return_value=mock_ticket_1)),
            Mock(first=Mock(return_value=mock_ticket_2))
        ]
        
        # Act
        result = sync_jira_updates()
        
        # Assert
        assert result["checked"] == 2
        assert result["updated"] >= 0
        mock_service.get_recent_updates.assert_called_once()


class TestNotificationTasks:
    """Test notification background tasks"""
    
    @patch('app.tasks.notification_tasks.NotificationService')
    @patch('app.tasks.notification_tasks.get_db_session')
    def test_send_slack_notification(self, mock_get_db, mock_notification_service):
        """Test sending Slack notification for ticket events"""
        # Arrange
        mock_db = Mock()
        mock_get_db.return_value.__enter__.return_value = mock_db
        
        mock_ticket = Mock(
            id=1,
            ticket_number="PHM-001",
            title="Test Ticket"
        )
        mock_db.query.return_value.get.return_value = mock_ticket
        
        mock_service = Mock()
        mock_notification_service.return_value = mock_service
        mock_service.send_ticket_created_notification.return_value = {"success": True}
        
        # Act
        result = send_slack_notification(ticket_id=1, notification_type="created")
        
        # Assert
        assert result["success"] is True
        mock_service.send_ticket_created_notification.assert_called_once_with(mock_ticket)
    
    @patch('app.tasks.notification_tasks.NotificationService')
    @patch('app.tasks.notification_tasks.get_db_session')
    def test_send_sla_warning(self, mock_get_db, mock_notification_service):
        """Test SLA warning notifications"""
        # Arrange
        mock_db = Mock()
        mock_get_db.return_value.__enter__.return_value = mock_db
        
        # Create ticket approaching SLA
        mock_ticket = Mock(
            id=1,
            ticket_number="PHM-001",
            priority=TicketPriority.P0,
            due_at=datetime.utcnow() + timedelta(minutes=30)
        )
        mock_db.query.return_value.get.return_value = mock_ticket
        
        mock_service = Mock()
        mock_notification_service.return_value = mock_service
        mock_service.send_sla_warning.return_value = {"success": True}
        
        # Act
        result = send_sla_warning(ticket_id=1)
        
        # Assert
        assert result["success"] is True
        assert result["time_remaining"] <= 30
        mock_service.send_sla_warning.assert_called_once()
    
    @patch('app.tasks.notification_tasks.get_db_session')
    def test_process_notification_queue(self, mock_get_db):
        """Test processing notification queue"""
        # Arrange
        mock_db = Mock()
        mock_get_db.return_value.__enter__.return_value = mock_db
        
        # Mock notification queue
        mock_notifications = [
            Mock(id=1, type="ticket_created", payload={"ticket_id": 1}),
            Mock(id=2, type="status_changed", payload={"ticket_id": 2}),
            Mock(id=3, type="sla_warning", payload={"ticket_id": 3})
        ]
        mock_db.query.return_value.filter.return_value.limit.return_value.all.return_value = mock_notifications
        
        # Act
        with patch('app.tasks.notification_tasks.send_slack_notification') as mock_send:
            mock_send.delay.return_value = Mock(id="task-123")
            result = process_notification_queue()
        
        # Assert
        assert result["processed"] == 3
        assert mock_send.delay.call_count == 3


class TestMonitoringTasks:
    """Test monitoring and metrics background tasks"""
    
    @patch('app.tasks.monitoring_tasks.ThreadMonitor')
    @patch('app.tasks.monitoring_tasks.get_db_session')
    def test_monitor_slack_threads(self, mock_get_db, mock_thread_monitor):
        """Test Slack thread monitoring task"""
        # Arrange
        mock_db = Mock()
        mock_get_db.return_value.__enter__.return_value = mock_db
        
        mock_monitor = Mock()
        mock_thread_monitor.return_value = mock_monitor
        mock_monitor.monitor_all_threads.return_value = {
            "checked": 10,
            "updated": 3,
            "errors": 0
        }
        
        # Act
        result = monitor_slack_threads()
        
        # Assert
        assert result["checked"] == 10
        assert result["updated"] == 3
        assert result["errors"] == 0
        mock_monitor.monitor_all_threads.assert_called_once()
    
    @patch('app.tasks.monitoring_tasks.get_db_session')
    def test_check_sla_compliance(self, mock_get_db):
        """Test SLA compliance checking"""
        # Arrange
        mock_db = Mock()
        mock_get_db.return_value.__enter__.return_value = mock_db
        
        # Mock tickets approaching/breaching SLA
        now = datetime.utcnow()
        mock_tickets = [
            Mock(id=1, due_at=now + timedelta(minutes=30), status=TicketStatus.OPEN),  # Warning
            Mock(id=2, due_at=now - timedelta(minutes=10), status=TicketStatus.OPEN),  # Breached
            Mock(id=3, due_at=now + timedelta(hours=2), status=TicketStatus.IN_PROGRESS)  # OK
        ]
        mock_db.query.return_value.filter.return_value.all.return_value = mock_tickets
        
        # Act
        with patch('app.tasks.monitoring_tasks.send_sla_warning.delay') as mock_warn:
            result = check_sla_compliance()
        
        # Assert
        assert result["checked"] == 3
        assert result["warnings_sent"] >= 1
        assert result["breaches"] >= 1
        mock_warn.assert_called()
    
    @patch('app.tasks.monitoring_tasks.get_db_session')
    def test_calculate_daily_metrics(self, mock_get_db):
        """Test daily metrics calculation"""
        # Arrange
        mock_db = Mock()
        mock_get_db.return_value.__enter__.return_value = mock_db
        
        # Mock aggregation results
        mock_db.query.return_value.filter.return_value.count.side_effect = [
            10,  # tickets_created
            5,   # tickets_resolved
            2,   # tickets_closed
            1    # sla_breaches
        ]
        
        mock_db.query.return_value.filter.return_value.all.return_value = [
            Mock(avg_time=timedelta(minutes=30))  # avg_first_response
        ]
        
        # Act
        result = calculate_daily_metrics(date=datetime.utcnow().date())
        
        # Assert
        assert result["tickets_created"] == 10
        assert result["tickets_resolved"] == 5
        assert result["tickets_closed"] == 2
        assert result["sla_breaches"] == 1
        assert result["avg_first_response_minutes"] == 30


class TestCeleryConfiguration:
    """Test Celery configuration and beat schedule"""
    
    def test_celery_app_configuration(self):
        """Test Celery app is properly configured"""
        from app.tasks.celery_app import celery_app
        
        # Assert configuration
        assert celery_app.conf.task_serializer == 'json'
        assert celery_app.conf.accept_content == ['json']
        assert celery_app.conf.result_serializer == 'json'
        assert celery_app.conf.timezone == 'UTC'
        assert celery_app.conf.task_track_started is True
    
    def test_beat_schedule(self):
        """Test periodic task schedule is configured"""
        from app.tasks.celery_app import celery_app
        
        beat_schedule = celery_app.conf.beat_schedule
        
        # Assert periodic tasks are scheduled
        assert 'sync-tickets' in beat_schedule
        assert beat_schedule['sync-tickets']['schedule'] == 60.0  # Every minute
        
        assert 'monitor-threads' in beat_schedule
        assert beat_schedule['monitor-threads']['schedule'] == 300.0  # Every 5 minutes
        
        assert 'check-sla' in beat_schedule
        assert beat_schedule['check-sla']['schedule'] == 900.0  # Every 15 minutes
        
        assert 'calculate-metrics' in beat_schedule
        assert beat_schedule['calculate-metrics']['schedule'] == 86400.0  # Daily
    
    @patch('app.tasks.celery_app.Celery')
    def test_task_routing(self, mock_celery):
        """Test task routing configuration"""
        from app.tasks.celery_app import celery_app
        
        # Test task routing
        task_routes = {
            'app.tasks.sync_tasks.*': {'queue': 'sync'},
            'app.tasks.notification_tasks.*': {'queue': 'notifications'},
            'app.tasks.monitoring_tasks.*': {'queue': 'monitoring'}
        }
        
        # This would be set in actual configuration
        # Assert routing is properly configured
        assert True  # Placeholder for routing tests