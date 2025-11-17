"""
Notification tasks for Slack integration
"""
from typing import Dict, Any
from datetime import datetime, timedelta
from celery import Task
import structlog

from app.tasks.celery_app import celery_app
from app.db.database import get_db_session
from app.db.models import SupportTicket, TicketPriority, NotificationQueue
from app.integrations.slack.notifications import NotificationService
from app.integrations.slack.client import get_slack_client
from app.core.config import settings

logger = structlog.get_logger()


@celery_app.task(bind=True, name='app.tasks.notification_tasks.send_slack_notification')
def send_slack_notification(
    self: Task,
    ticket_id: int,
    notification_type: str = "created"
) -> Dict[str, Any]:
    """
    Send Slack notification for ticket events
    """
    try:
        with get_db_session() as db:
            # Get ticket
            ticket = db.query(SupportTicket).get(ticket_id)
            
            if not ticket:
                return {"success": False, "error": "Ticket not found"}
            
            # Initialize notification service
            slack_client = get_slack_client()
            notification_service = NotificationService(slack_client)
            
            # Send notification based on type
            if notification_type == "created":
                result = notification_service.send_ticket_created_notification(ticket)
            elif notification_type == "status_changed":
                # Get old status from context (passed in task args)
                old_status = self.request.kwargs.get("old_status")
                new_status = ticket.status
                changed_by = self.request.kwargs.get("changed_by", "System")
                result = notification_service.update_thread_status(
                    ticket, old_status, new_status, changed_by
                )
            elif notification_type == "assigned":
                result = notification_service.send_assignment_notification(ticket)
            elif notification_type == "resolved":
                result = notification_service.send_resolution_notification(ticket)
            else:
                result = {"success": False, "error": f"Unknown notification type: {notification_type}"}
            
            if result.get("success"):
                logger.info(
                    "Slack notification sent",
                    ticket_id=ticket_id,
                    type=notification_type
                )
            else:
                logger.error(
                    "Failed to send Slack notification",
                    ticket_id=ticket_id,
                    type=notification_type,
                    error=result.get("error")
                )
            
            return result
            
    except Exception as exc:
        logger.error(
            "Error sending Slack notification",
            ticket_id=ticket_id,
            error=str(exc)
        )
        
        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=30 * (self.request.retries + 1))


@celery_app.task(name='app.tasks.notification_tasks.send_sla_warning')
def send_sla_warning(ticket_id: int) -> Dict[str, Any]:
    """
    Send SLA warning notification
    """
    try:
        with get_db_session() as db:
            # Get ticket
            ticket = db.query(SupportTicket).get(ticket_id)
            
            if not ticket:
                return {"success": False, "error": "Ticket not found"}
            
            # Calculate time remaining
            if not ticket.due_at:
                return {"success": False, "error": "No SLA deadline set"}
            
            time_remaining = ticket.due_at - datetime.utcnow()
            time_remaining_minutes = int(time_remaining.total_seconds() / 60)
            
            # Don't send if already breached or too far away
            if time_remaining_minutes < 0:
                return {"success": False, "error": "SLA already breached"}
            
            if time_remaining_minutes > 120:  # More than 2 hours
                return {"success": False, "error": "Too early for warning"}
            
            # Initialize notification service
            slack_client = get_slack_client()
            notification_service = NotificationService(slack_client)
            
            # Send warning
            result = notification_service.send_sla_warning(ticket, time_remaining_minutes)
            
            result["time_remaining"] = time_remaining_minutes
            
            if result.get("success"):
                logger.info(
                    "SLA warning sent",
                    ticket_id=ticket_id,
                    time_remaining=time_remaining_minutes
                )
            else:
                logger.error(
                    "Failed to send SLA warning",
                    ticket_id=ticket_id,
                    error=result.get("error")
                )
            
            return result
            
    except Exception as e:
        logger.error(
            "Error sending SLA warning",
            ticket_id=ticket_id,
            error=str(e)
        )
        return {"success": False, "error": str(e)}


@celery_app.task(name='app.tasks.notification_tasks.process_notification_queue')
def process_notification_queue() -> Dict[str, Any]:
    """
    Process queued notifications
    """
    result = {
        "processed": 0,
        "errors": []
    }
    
    try:
        with get_db_session() as db:
            # Get pending notifications from queue table
            notifications = db.query(NotificationQueue).filter(
                NotificationQueue.status == "pending"
            ).limit(100).all()
            
            for notification in notifications:
                try:
                    # Dispatch notification based on type
                    if notification.type == "ticket_created":
                        send_slack_notification.delay(
                            notification.payload.get("ticket_id"),
                            "created"
                        )
                    elif notification.type == "status_changed":
                        send_slack_notification.delay(
                            notification.payload.get("ticket_id"),
                            "status_changed",
                            **notification.payload
                        )
                    elif notification.type == "sla_warning":
                        send_sla_warning.delay(
                            notification.payload.get("ticket_id")
                        )
                    
                    # Mark as processed
                    notification.status = "processed"
                    notification.processed_at = datetime.utcnow()
                    result["processed"] += 1
                    
                except Exception as e:
                    notification.status = "failed"
                    notification.error_message = str(e)
                    result["errors"].append({
                        "notification_id": notification.id,
                        "error": str(e)
                    })
            
            db.commit()
            
            logger.info(
                "Notification queue processed",
                processed=result["processed"],
                errors=len(result["errors"])
            )
            
    except Exception as e:
        logger.error(
            "Error processing notification queue",
            error=str(e)
        )
        result["errors"].append(str(e))
    
    return result