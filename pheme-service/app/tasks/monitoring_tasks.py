"""
Monitoring and metrics tasks
"""
from typing import Dict, Any
from datetime import datetime, timedelta
from sqlalchemy import func
import structlog

from app.tasks.celery_app import celery_app
from app.db.database import get_db_session
from app.db.models import (
    SupportTicket, TicketStatus, TicketPriority,
    SupportMetrics, TicketConversation
)
from app.integrations.slack.thread_monitor import ThreadMonitor
from app.integrations.slack.client import get_slack_client
from app.core.config import settings

logger = structlog.get_logger()


@celery_app.task(name='app.tasks.monitoring_tasks.monitor_slack_threads')
def monitor_slack_threads() -> Dict[str, Any]:
    """
    Monitor Slack threads for updates
    """
    result = {
        "checked": 0,
        "updated": 0,
        "errors": 0
    }
    
    try:
        with get_db_session() as db:
            # Initialize thread monitor
            slack_client = get_slack_client()
            thread_monitor = ThreadMonitor(db, slack_client)
            
            # Monitor all active threads
            monitor_result = thread_monitor.monitor_all_threads()
            
            result.update(monitor_result)
            
            logger.info(
                "Thread monitoring completed",
                checked=result["checked"],
                updated=result["updated"],
                errors=result["errors"]
            )
            
    except Exception as e:
        logger.error(
            "Error monitoring Slack threads",
            error=str(e)
        )
        result["errors"] += 1
    
    return result


@celery_app.task(name='app.tasks.monitoring_tasks.check_sla_compliance')
def check_sla_compliance() -> Dict[str, Any]:
    """
    Check SLA compliance and send warnings
    """
    result = {
        "checked": 0,
        "warnings_sent": 0,
        "breaches": 0
    }
    
    try:
        with get_db_session() as db:
            # Get open tickets with SLA deadlines
            tickets = db.query(SupportTicket).filter(
                SupportTicket.status.in_([TicketStatus.OPEN, TicketStatus.IN_PROGRESS]),
                SupportTicket.due_at.isnot(None)
            ).all()
            
            result["checked"] = len(tickets)
            now = datetime.utcnow()
            
            for ticket in tickets:
                time_remaining = ticket.due_at - now
                time_remaining_minutes = int(time_remaining.total_seconds() / 60)
                
                if time_remaining_minutes < 0:
                    # SLA breached
                    result["breaches"] += 1
                    
                    # Mark as breached if not already
                    if not hasattr(ticket, 'sla_breached') or not ticket.sla_breached:
                        ticket.sla_breached = True
                        db.commit()
                        
                        # Send breach notification
                        from app.tasks.notification_tasks import send_slack_notification
                        send_slack_notification.delay(
                            ticket.id,
                            "sla_breach"
                        )
                        
                elif time_remaining_minutes <= 120:  # 2 hours warning threshold
                    # Send warning
                    from app.tasks.notification_tasks import send_sla_warning
                    send_sla_warning.delay(ticket.id)
                    result["warnings_sent"] += 1
            
            logger.info(
                "SLA compliance check completed",
                checked=result["checked"],
                warnings=result["warnings_sent"],
                breaches=result["breaches"]
            )
            
    except Exception as e:
        logger.error(
            "Error checking SLA compliance",
            error=str(e)
        )
    
    return result


@celery_app.task(name='app.tasks.monitoring_tasks.calculate_daily_metrics')
def calculate_daily_metrics(date: datetime = None) -> Dict[str, Any]:
    """
    Calculate daily support metrics
    """
    if date is None:
        date = datetime.utcnow().date()
    
    result = {}
    
    try:
        with get_db_session() as db:
            # Define time range
            start_time = datetime.combine(date, datetime.min.time())
            end_time = start_time + timedelta(days=1)
            
            # Tickets created
            result["tickets_created"] = db.query(SupportTicket).filter(
                SupportTicket.created_at >= start_time,
                SupportTicket.created_at < end_time
            ).count()
            
            # Tickets resolved
            result["tickets_resolved"] = db.query(SupportTicket).filter(
                SupportTicket.resolved_at >= start_time,
                SupportTicket.resolved_at < end_time
            ).count()
            
            # Tickets closed
            result["tickets_closed"] = db.query(SupportTicket).filter(
                SupportTicket.closed_at >= start_time,
                SupportTicket.closed_at < end_time
            ).count()
            
            # SLA breaches
            result["sla_breaches"] = db.query(SupportTicket).filter(
                SupportTicket.created_at >= start_time,
                SupportTicket.created_at < end_time,
                SupportTicket.due_at < func.now(),
                SupportTicket.status != TicketStatus.CLOSED
            ).count()
            
            # Average first response time
            response_times = db.query(
                func.avg(
                    func.extract('epoch', 
                        SupportTicket.first_response_at - SupportTicket.created_at
                    )
                )
            ).filter(
                SupportTicket.created_at >= start_time,
                SupportTicket.created_at < end_time,
                SupportTicket.first_response_at.isnot(None)
            ).scalar()
            
            if response_times:
                result["avg_first_response_minutes"] = int(response_times / 60)
            else:
                result["avg_first_response_minutes"] = 0
            
            # Calculate SLA compliance rate
            total_tickets = result["tickets_created"]
            if total_tickets > 0:
                compliance_rate = ((total_tickets - result["sla_breaches"]) / total_tickets) * 100
                result["sla_compliance_rate"] = int(compliance_rate)
            else:
                result["sla_compliance_rate"] = 100
            
            # Store metrics
            metrics = SupportMetrics(
                date=start_time,
                metric_type='daily_summary',
                tickets_created=result["tickets_created"],
                tickets_resolved=result["tickets_resolved"],
                tickets_closed=result["tickets_closed"],
                avg_first_response_time=result["avg_first_response_minutes"],
                sla_breaches=result["sla_breaches"],
                sla_compliance_rate=result["sla_compliance_rate"]
            )
            
            db.add(metrics)
            db.commit()
            
            logger.info(
                "Daily metrics calculated",
                date=str(date),
                metrics=result
            )
            
    except Exception as e:
        logger.error(
            "Error calculating daily metrics",
            date=str(date),
            error=str(e)
        )
        result["error"] = str(e)
    
    return result


@celery_app.task(name='app.tasks.monitoring_tasks.cleanup_old_data')
def cleanup_old_data(days_to_keep: int = 90) -> Dict[str, Any]:
    """
    Clean up old data to maintain database performance
    """
    result = {
        "conversations_deleted": 0,
        "metrics_deleted": 0,
        "errors": []
    }
    
    try:
        with get_db_session() as db:
            cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
            
            # Delete old conversations from closed tickets
            old_conversations = db.query(TicketConversation).join(
                SupportTicket
            ).filter(
                SupportTicket.status == TicketStatus.CLOSED,
                SupportTicket.closed_at < cutoff_date
            ).count()
            
            if old_conversations > 0:
                db.query(TicketConversation).join(
                    SupportTicket
                ).filter(
                    SupportTicket.status == TicketStatus.CLOSED,
                    SupportTicket.closed_at < cutoff_date
                ).delete(synchronize_session=False)
                
                result["conversations_deleted"] = old_conversations
            
            # Delete old metrics (keep only monthly summaries after 90 days)
            old_metrics = db.query(SupportMetrics).filter(
                SupportMetrics.created_at < cutoff_date,
                SupportMetrics.metric_type != 'monthly_summary'
            ).count()
            
            if old_metrics > 0:
                db.query(SupportMetrics).filter(
                    SupportMetrics.created_at < cutoff_date,
                    SupportMetrics.metric_type != 'monthly_summary'
                ).delete(synchronize_session=False)
                
                result["metrics_deleted"] = old_metrics
            
            db.commit()
            
            logger.info(
                "Old data cleanup completed",
                conversations_deleted=result["conversations_deleted"],
                metrics_deleted=result["metrics_deleted"]
            )
            
    except Exception as e:
        logger.error(
            "Error cleaning up old data",
            error=str(e)
        )
        result["errors"].append(str(e))
    
    return result