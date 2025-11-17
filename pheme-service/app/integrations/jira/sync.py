"""
JIRA synchronization engine for bidirectional sync
"""
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
import structlog

from app.db.models import SupportTicket, TicketStatus
from app.integrations.jira.service import JiraService

logger = structlog.get_logger()


class JiraSyncEngine:
    """Engine for bidirectional synchronization between Pheme and JIRA"""
    
    def __init__(
        self,
        db_session: AsyncSession,
        jira_client: Optional[Any] = None
    ):
        """
        Initialize sync engine
        
        Args:
            db_session: Async database session
            jira_client: Optional JIRA client (for testing)
        """
        self.db = db_session
        self.jira_service = JiraService(jira_client) if jira_client else JiraService()
        self.sync_interval = 60  # seconds
    
    async def sync_ticket_to_jira(
        self,
        ticket: SupportTicket,
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """
        Sync a single ticket to JIRA
        
        Args:
            ticket: Pheme ticket to sync
            max_retries: Maximum retry attempts
        
        Returns:
            Result dictionary with success status
        """
        retries = 0
        last_error = None
        
        while retries < max_retries:
            try:
                if not ticket.jira_issue_key:
                    # Create new JIRA issue
                    result = await self.jira_service.create_issue(ticket)
                    
                    # Update ticket with JIRA info
                    ticket.jira_issue_key = result["key"]
                    ticket.jira_issue_id = result["id"]
                    ticket.last_jira_sync_at = datetime.utcnow()
                    ticket.sync_status = "synced"
                    
                    await self.db.commit()
                    
                    return {
                        "success": True,
                        "jira_key": result["key"],
                        "operation": "created",
                        "retries": retries
                    }
                else:
                    # Update existing JIRA issue
                    changes = self._detect_changes(ticket)
                    
                    if changes:
                        await self.jira_service.update_issue(
                            ticket.jira_issue_key,
                            changes
                        )
                        
                        ticket.last_jira_sync_at = datetime.utcnow()
                        ticket.sync_status = "synced"
                        await self.db.commit()
                    
                    return {
                        "success": True,
                        "jira_key": ticket.jira_issue_key,
                        "operation": "updated",
                        "retries": retries
                    }
                    
            except Exception as e:
                last_error = e
                retries += 1
                logger.warning(
                    "Sync attempt failed",
                    ticket_id=ticket.id,
                    attempt=retries,
                    error=str(e)
                )
                
                if retries < max_retries:
                    # Exponential backoff
                    await asyncio.sleep(2 ** retries)
        
        # All retries exhausted
        ticket.sync_status = "failed"
        await self.db.commit()
        
        return {
            "success": False,
            "error": str(last_error),
            "retries": retries
        }
    
    async def sync_from_jira(
        self,
        jira_issue: Any,
        ticket: SupportTicket
    ) -> Dict[str, Any]:
        """
        Sync updates from JIRA to Pheme
        
        Args:
            jira_issue: JIRA issue object
            ticket: Corresponding Pheme ticket
        
        Returns:
            Result dictionary
        """
        try:
            fields = jira_issue.fields
            updated = False
            
            # Map and update priority
            if hasattr(fields, 'priority'):
                new_priority = self.jira_service.mapper.map_priority_from_jira(
                    fields.priority.name
                )
                if ticket.priority != new_priority:
                    ticket.priority = new_priority
                    updated = True
            
            # Map and update status
            if hasattr(fields, 'status'):
                new_status = self.jira_service.mapper.map_status_from_jira(
                    fields.status.name
                )
                if ticket.status != new_status:
                    ticket.status = new_status
                    updated = True
            
            # Update assignee if changed
            if hasattr(fields, 'assignee') and fields.assignee:
                # This would need user mapping logic
                pass
            
            if updated:
                ticket.last_jira_sync_at = datetime.utcnow()
                await self.db.commit()
            
            return {
                "success": True,
                "updated": updated,
                "jira_key": jira_issue.key
            }
            
        except Exception as e:
            logger.error(
                "Failed to sync from JIRA",
                jira_key=jira_issue.key,
                ticket_id=ticket.id,
                error=str(e)
            )
            return {
                "success": False,
                "error": str(e)
            }
    
    async def batch_sync(self, tickets: List[SupportTicket]) -> Dict[str, Any]:
        """
        Batch sync multiple tickets
        
        Args:
            tickets: List of tickets to sync
        
        Returns:
            Summary of sync results
        """
        results = {
            "total": len(tickets),
            "synced": 0,
            "failed": 0,
            "skipped": 0
        }
        
        for ticket in tickets:
            # Skip already synced tickets
            if ticket.sync_status == "synced" and ticket.jira_issue_key:
                results["skipped"] += 1
                continue
            
            # Only sync pending tickets
            if ticket.sync_status == "pending":
                result = await self.sync_ticket_to_jira(ticket)
                
                if result["success"]:
                    results["synced"] += 1
                else:
                    results["failed"] += 1
            else:
                results["skipped"] += 1
        
        logger.info(
            "Batch sync completed",
            total=results["total"],
            synced=results["synced"],
            failed=results["failed"],
            skipped=results["skipped"]
        )
        
        return results
    
    def resolve_conflict(
        self,
        pheme_changes: Dict[str, Any],
        jira_changes: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Resolve conflicts between Pheme and JIRA changes
        
        Args:
            pheme_changes: Changes from Pheme
            jira_changes: Changes from JIRA
        
        Returns:
            Resolved changes (last-write-wins strategy)
        """
        # Simple last-write-wins strategy
        pheme_time = pheme_changes.get("updated_at", datetime.min)
        jira_time = jira_changes.get("updated_at", datetime.min)
        
        if pheme_time > jira_time:
            logger.info("Conflict resolved: Pheme wins", 
                       pheme_time=pheme_time, 
                       jira_time=jira_time)
            return pheme_changes
        else:
            logger.info("Conflict resolved: JIRA wins",
                       pheme_time=pheme_time,
                       jira_time=jira_time)
            return jira_changes
    
    def _detect_changes(self, ticket: SupportTicket) -> Dict[str, Any]:
        """
        Detect changes in ticket that need to be synced
        
        Args:
            ticket: Pheme ticket
        
        Returns:
            Dictionary of changes
        """
        changes = {}
        
        # Check if ticket was modified after last sync
        if ticket.last_jira_sync_at and ticket.updated_at:
            if ticket.updated_at <= ticket.last_jira_sync_at:
                return changes  # No changes
        
        # Add changed fields
        changes["priority"] = ticket.priority
        changes["status"] = ticket.status
        
        if ticket.assignee:
            changes["assignee"] = ticket.assignee
        
        return changes
    
    async def start_continuous_sync(self):
        """Start continuous synchronization loop"""
        logger.info("Starting continuous JIRA sync")
        
        while True:
            try:
                await self._sync_cycle()
                await asyncio.sleep(self.sync_interval)
            except Exception as e:
                logger.error("Sync cycle error", error=str(e))
                await asyncio.sleep(30)  # Back off on error
    
    async def _sync_cycle(self):
        """Perform one sync cycle"""
        # Sync Pheme → JIRA
        pending_tickets = await self.db.execute(
            select(SupportTicket).where(
                SupportTicket.sync_status.in_(["pending", "modified"])
            )
        )
        tickets = pending_tickets.scalars().all()
        
        if tickets:
            await self.batch_sync(tickets)
        
        # Sync JIRA → Pheme
        recent_issues = await self.jira_service.get_recent_updates(hours=1)
        
        for issue in recent_issues:
            # Find corresponding Pheme ticket
            result = await self.db.execute(
                select(SupportTicket).where(
                    SupportTicket.jira_issue_key == issue.key
                )
            )
            ticket = result.scalar_one_or_none()
            
            if ticket:
                await self.sync_from_jira(issue, ticket)