"""
Synchronization tasks for JIRA integration
"""
from typing import Dict, Any, List
from datetime import datetime, timedelta
from celery import Task
from sqlalchemy.orm import Session
import structlog

from app.tasks.celery_app import celery_app
from app.db.database import get_db_session
from app.db.models import SupportTicket, TicketStatus
from app.integrations.jira.sync_engine import JiraSyncEngine
from app.integrations.jira.service import JiraService
from app.core.config import settings

logger = structlog.get_logger()


@celery_app.task(bind=True, name='app.tasks.sync_tasks.sync_ticket_to_jira')
def sync_ticket_to_jira(self: Task, ticket_id: int) -> Dict[str, Any]:
    """
    Sync a single ticket to JIRA
    """
    try:
        with get_db_session() as db:
            # Get ticket
            ticket = db.query(SupportTicket).filter(
                SupportTicket.id == ticket_id
            ).first()
            
            if not ticket:
                return {"success": False, "error": "Ticket not found"}
            
            # Initialize sync engine
            sync_engine = JiraSyncEngine(db)
            
            # Sync to JIRA
            result = sync_engine.sync_ticket_to_jira(ticket)
            
            if result.get("success"):
                # Update ticket with JIRA info
                ticket.jira_issue_key = result.get("jira_key")
                ticket.jira_issue_id = result.get("jira_id")
                ticket.last_jira_sync_at = datetime.utcnow()
                ticket.sync_status = "synced"
                db.commit()
                
                logger.info(
                    "Ticket synced to JIRA",
                    ticket_id=ticket_id,
                    jira_key=result.get("jira_key")
                )
            else:
                ticket.sync_status = "failed"
                db.commit()
                
                logger.error(
                    "Failed to sync ticket to JIRA",
                    ticket_id=ticket_id,
                    error=result.get("error")
                )
            
            return result
            
    except Exception as exc:
        logger.error(
            "Error syncing ticket to JIRA",
            ticket_id=ticket_id,
            error=str(exc)
        )
        
        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=60 * (self.request.retries + 1))


@celery_app.task(name='app.tasks.sync_tasks.sync_all_tickets')
def sync_all_tickets() -> Dict[str, Any]:
    """
    Sync all pending tickets to JIRA
    """
    result = {
        "total": 0,
        "synced": 0,
        "failed": 0,
        "errors": []
    }
    
    try:
        with get_db_session() as db:
            # Get tickets needing sync
            tickets = db.query(SupportTicket).filter(
                SupportTicket.sync_status.in_(["pending", "modified"])
            ).all()
            
            result["total"] = len(tickets)
            
            # Initialize sync engine
            sync_engine = JiraSyncEngine(db)
            
            # Batch sync
            batch_result = sync_engine.batch_sync(tickets)
            
            result["synced"] = batch_result.get("synced", 0)
            result["failed"] = batch_result.get("failed", 0)
            
            logger.info(
                "Batch sync completed",
                total=result["total"],
                synced=result["synced"],
                failed=result["failed"]
            )
            
    except Exception as e:
        logger.error(
            "Error in batch sync",
            error=str(e)
        )
        result["errors"].append(str(e))
    
    return result


@celery_app.task(name='app.tasks.sync_tasks.sync_jira_updates')
def sync_jira_updates() -> Dict[str, Any]:
    """
    Pull updates from JIRA and sync to Pheme
    """
    result = {
        "checked": 0,
        "updated": 0,
        "errors": []
    }
    
    try:
        with get_db_session() as db:
            # Initialize JIRA service
            jira_service = JiraService()
            
            # Get recent updates from JIRA (last 2 hours)
            since = datetime.utcnow() - timedelta(hours=2)
            recent_issues = jira_service.get_recent_updates(since)
            
            result["checked"] = len(recent_issues)
            
            for issue in recent_issues:
                # Find corresponding ticket
                ticket = db.query(SupportTicket).filter(
                    SupportTicket.jira_issue_key == issue.key
                ).first()
                
                if ticket:
                    # Check if JIRA was updated more recently
                    jira_updated = datetime.fromisoformat(
                        issue.fields.updated.replace('Z', '+00:00')
                    )
                    
                    if not ticket.last_jira_sync_at or jira_updated > ticket.last_jira_sync_at:
                        # Update ticket from JIRA
                        update_result = _update_ticket_from_jira(db, ticket, issue)
                        if update_result:
                            result["updated"] += 1
            
            logger.info(
                "JIRA sync completed",
                checked=result["checked"],
                updated=result["updated"]
            )
            
    except Exception as e:
        logger.error(
            "Error syncing JIRA updates",
            error=str(e)
        )
        result["errors"].append(str(e))
    
    return result


def _update_ticket_from_jira(db: Session, ticket: SupportTicket, jira_issue) -> bool:
    """
    Update ticket fields from JIRA issue
    """
    try:
        # Map JIRA status to Pheme status
        status_mapping = {
            "To Do": TicketStatus.OPEN,
            "In Progress": TicketStatus.IN_PROGRESS,
            "Waiting for Customer": TicketStatus.WAITING_FOR_RESPONSE,
            "Resolved": TicketStatus.RESOLVED,
            "Done": TicketStatus.RESOLVED,
            "Closed": TicketStatus.CLOSED
        }
        
        jira_status = jira_issue.fields.status.name
        if jira_status in status_mapping:
            ticket.status = status_mapping[jira_status]
        
        # Update other fields
        if hasattr(jira_issue.fields, 'summary'):
            ticket.title = jira_issue.fields.summary
        
        if hasattr(jira_issue.fields, 'description'):
            ticket.description = jira_issue.fields.description or ticket.description
        
        # Update resolution times
        if jira_status in ["Resolved", "Done", "Closed"]:
            if not ticket.resolved_at:
                ticket.resolved_at = datetime.utcnow()
            if jira_status == "Closed" and not ticket.closed_at:
                ticket.closed_at = datetime.utcnow()
        
        ticket.last_jira_sync_at = datetime.utcnow()
        db.commit()
        
        return True
        
    except Exception as e:
        logger.error(
            "Error updating ticket from JIRA",
            ticket_id=ticket.id,
            jira_key=jira_issue.key,
            error=str(e)
        )
        db.rollback()
        return False