"""
JIRA integration service for Pheme
Implements bidirectional sync with JIRA
"""
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from jira import JIRA
import structlog

from app.core.config import settings
from app.db.models import SupportTicket, TeamMember, TicketPriority, TicketStatus, TicketCategory

logger = structlog.get_logger()


class JiraFieldMapper:
    """Maps fields between Pheme and JIRA"""
    
    def map_priority_to_jira(self, priority: TicketPriority) -> str:
        """Map Pheme priority to JIRA priority"""
        mapping = {
            TicketPriority.P0: "Critical",
            TicketPriority.P1: "High",
            TicketPriority.P2: "Medium",
            TicketPriority.P3: "Low"
        }
        return mapping.get(priority, "Medium")
    
    def map_priority_from_jira(self, jira_priority: str) -> TicketPriority:
        """Map JIRA priority to Pheme priority"""
        mapping = {
            "critical": TicketPriority.P0,
            "highest": TicketPriority.P0,
            "high": TicketPriority.P1,
            "medium": TicketPriority.P2,
            "normal": TicketPriority.P2,
            "low": TicketPriority.P3,
            "lowest": TicketPriority.P3
        }
        return mapping.get(jira_priority.lower(), TicketPriority.P2)
    
    def map_status_to_jira(self, status: TicketStatus) -> str:
        """Map Pheme status to JIRA status"""
        mapping = {
            TicketStatus.OPEN: "To Do",
            TicketStatus.IN_PROGRESS: "In Progress",
            TicketStatus.WAITING_FOR_RESPONSE: "Waiting",
            TicketStatus.RESOLVED: "Done",
            TicketStatus.CLOSED: "Closed"
        }
        return mapping.get(status, "To Do")
    
    def map_status_from_jira(self, jira_status: str) -> TicketStatus:
        """Map JIRA status to Pheme status"""
        mapping = {
            "to do": TicketStatus.OPEN,
            "open": TicketStatus.OPEN,
            "in progress": TicketStatus.IN_PROGRESS,
            "waiting": TicketStatus.WAITING_FOR_RESPONSE,
            "done": TicketStatus.RESOLVED,
            "resolved": TicketStatus.RESOLVED,
            "closed": TicketStatus.CLOSED
        }
        return mapping.get(jira_status.lower(), TicketStatus.OPEN)
    
    def map_category_to_issue_type(self, category: TicketCategory) -> str:
        """Map Pheme category to JIRA issue type"""
        mapping = {
            TicketCategory.BUG: "Bug",
            TicketCategory.FEATURE_REQUEST: "Story",
            TicketCategory.QUESTION: "Task",
            TicketCategory.INCIDENT: "Incident",
            TicketCategory.MAINTENANCE: "Task",
            TicketCategory.ACCESS_REQUEST: "Task"
        }
        return mapping.get(category, "Task")
    
    def map_ticket_to_jira_fields(
        self, 
        ticket: SupportTicket,
        project_key: str = "PROJ"
    ) -> Dict[str, Any]:
        """Map Pheme ticket to JIRA fields"""
        fields = {
            "project": {"key": project_key},
            "summary": f"[{ticket.ticket_number}] {ticket.title}",
            "description": self._format_description(ticket),
            "issuetype": {"name": self.map_category_to_issue_type(ticket.category)},
            "priority": {"name": self.map_priority_to_jira(ticket.priority)},
            "labels": ["pheme-sync", f"pheme-{ticket.ticket_number}"],
            "components": [{"name": "Platform-Support"}]
        }
        
        # Add assignee if available
        if ticket.assignee and hasattr(ticket.assignee, 'email'):
            fields["assignee"] = {"emailAddress": ticket.assignee.email}
        
        return fields
    
    def _format_description(self, ticket: SupportTicket) -> str:
        """Format ticket description for JIRA"""
        description = f"{ticket.description}\n\n"
        description += "----\n"
        description += f"*Pheme Ticket Details:*\n"
        description += f"- Ticket Number: {ticket.ticket_number}\n"
        description += f"- Created: {ticket.created_at}\n"
        description += f"- Priority: {ticket.priority.value}\n"
        description += f"- Category: {ticket.category.value}\n"
        
        if hasattr(ticket, 'creator') and ticket.creator:
            description += f"- Creator: {ticket.creator.full_name}\n"
        
        if hasattr(ticket, 'assignee') and ticket.assignee:
            description += f"- Assignee: {ticket.assignee.full_name}\n"
        
        description += f"\n[View in Pheme|https://pheme.autonomize.ai/tickets/{ticket.id}]"
        
        return description


class JiraService:
    """Service for interacting with JIRA"""
    
    def __init__(
        self,
        jira_client: Optional[JIRA] = None,
        custom_field_mapping: Optional[Dict[str, str]] = None
    ):
        """
        Initialize JIRA service
        
        Args:
            jira_client: Optional JIRA client instance (for testing)
            custom_field_mapping: Optional custom field mapping
        """
        self.client = jira_client or self._create_client()
        self.mapper = JiraFieldMapper()
        self.project_key = getattr(settings, 'JIRA_PROJECT_KEY', 'PROJ')
        self.custom_field_mapping = custom_field_mapping or {}
    
    def _create_client(self) -> JIRA:
        """Create JIRA client instance"""
        return JIRA(
            server=settings.JIRA_SERVER_URL,
            basic_auth=(settings.JIRA_EMAIL, settings.JIRA_API_TOKEN)
        )
    
    async def create_issue(self, ticket: SupportTicket) -> Dict[str, Any]:
        """
        Create JIRA issue from Pheme ticket
        
        Args:
            ticket: Pheme support ticket
        
        Returns:
            Dict with issue key, id, and url
        """
        try:
            # Map fields
            fields = self.mapper.map_ticket_to_jira_fields(ticket, self.project_key)
            
            # Add custom fields
            if self.custom_field_mapping:
                for jira_field, pheme_attr in self.custom_field_mapping.items():
                    if pheme_attr == "pheme_ticket_id":
                        fields[jira_field] = ticket.id
                    elif pheme_attr == "sla_due_date" and ticket.due_at:
                        fields[jira_field] = ticket.due_at.isoformat()
            
            # Create issue
            issue = self.client.create_issue(fields=fields)
            
            # Add watcher if assignee exists
            if ticket.assignee and hasattr(ticket.assignee, 'email'):
                try:
                    self.client.add_watcher(issue.key, ticket.assignee.email)
                except Exception as e:
                    logger.warning(f"Failed to add watcher: {e}")
            
            result = {
                "key": issue.key,
                "id": issue.id,
                "url": f"{settings.JIRA_SERVER_URL}/browse/{issue.key}"
            }
            
            logger.info(
                "JIRA issue created",
                pheme_ticket_id=ticket.id,
                jira_key=issue.key
            )
            
            return result
            
        except Exception as e:
            logger.error(
                "Failed to create JIRA issue",
                pheme_ticket_id=ticket.id,
                error=str(e)
            )
            raise
    
    async def update_issue(self, jira_key: str, updates: Dict[str, Any]):
        """
        Update JIRA issue with changes from Pheme
        
        Args:
            jira_key: JIRA issue key
            updates: Dictionary of updates
        """
        try:
            issue = self.client.issue(jira_key)
            jira_updates = {}
            
            # Handle status transitions
            if "status" in updates:
                await self._transition_issue(issue, updates["status"])
            
            # Handle assignee update
            if "assignee" in updates:
                assignee = updates["assignee"]
                if hasattr(assignee, 'email'):
                    jira_updates["assignee"] = {"emailAddress": assignee.email}
            
            # Handle priority update
            if "priority" in updates:
                jira_updates["priority"] = {
                    "name": self.mapper.map_priority_to_jira(updates["priority"])
                }
            
            # Apply field updates
            if jira_updates:
                issue.update(fields=jira_updates)
            
            logger.info(
                "JIRA issue updated",
                jira_key=jira_key,
                updates=updates
            )
            
        except Exception as e:
            logger.error(
                "Failed to update JIRA issue",
                jira_key=jira_key,
                error=str(e)
            )
            raise
    
    async def _transition_issue(self, issue, new_status: TicketStatus):
        """Transition JIRA issue to new status"""
        target_status = self.mapper.map_status_to_jira(new_status)
        transitions = self.client.transitions(issue)
        
        for transition in transitions:
            if transition['name'].lower() == target_status.lower():
                self.client.transition_issue(issue, transition['id'])
                break
    
    async def sync_comments(
        self, 
        pheme_ticket_id: int,
        jira_key: str,
        comments: List[Any]
    ):
        """
        Sync comments from Pheme to JIRA
        
        Args:
            pheme_ticket_id: Pheme ticket ID
            jira_key: JIRA issue key
            comments: List of comment objects
        """
        try:
            issue = self.client.issue(jira_key)
            
            for comment in comments:
                # Skip system messages
                if hasattr(comment, 'is_system_message') and comment.is_system_message:
                    continue
                
                # Format comment
                author_name = comment.author.full_name if hasattr(comment.author, 'full_name') else "Unknown"
                comment_body = f"*{author_name}* (from Pheme):\n{comment.message}"
                
                # Add comment to JIRA
                self.client.add_comment(issue, comment_body)
            
            logger.info(
                "Comments synced to JIRA",
                pheme_ticket_id=pheme_ticket_id,
                jira_key=jira_key,
                comment_count=len(comments)
            )
            
        except Exception as e:
            logger.error(
                "Failed to sync comments",
                pheme_ticket_id=pheme_ticket_id,
                jira_key=jira_key,
                error=str(e)
            )
            raise
    
    async def get_issue(self, jira_key: str):
        """Get JIRA issue by key"""
        return self.client.issue(jira_key)
    
    async def get_recent_updates(self, hours: int = 1) -> List:
        """
        Get recently updated issues from JIRA
        
        Args:
            hours: Number of hours to look back
        
        Returns:
            List of updated issues
        """
        jql = f'project = {self.project_key} AND updated >= "-{hours}h"'
        return self.client.search_issues(jql, expand='changelog')
    
    async def process_webhook(self, webhook_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process JIRA webhook event
        
        Args:
            webhook_data: Webhook payload from JIRA
        
        Returns:
            Processed changes dictionary
        """
        event_type = webhook_data.get("webhookEvent")
        issue_data = webhook_data.get("issue", {})
        
        changes = {
            "issue_key": issue_data.get("key"),
            "event_type": event_type,
            "timestamp": datetime.utcnow()
        }
        
        # Extract field changes
        fields = issue_data.get("fields", {})
        
        if "priority" in fields:
            changes["priority"] = self.mapper.map_priority_from_jira(
                fields["priority"].get("name", "")
            )
        
        if "status" in fields:
            changes["status"] = self.mapper.map_status_from_jira(
                fields["status"].get("name", "")
            )
        
        # Include changelog if available
        if "changelog" in webhook_data:
            changes["changelog"] = webhook_data["changelog"]
        
        logger.info(
            "Processed JIRA webhook",
            event_type=event_type,
            issue_key=changes["issue_key"]
        )
        
        return changes