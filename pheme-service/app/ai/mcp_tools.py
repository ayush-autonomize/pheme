"""
MCP (Model Context Protocol) tool management
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import structlog

from app.db.models import SupportTicket, TicketPriority, TicketStatus, TicketCategory
from app.integrations.slack.client import get_slack_client

logger = structlog.get_logger()


class MCPToolManager:
    """Manages MCP tools for AI chatbot"""
    
    def __init__(
        self,
        db_session: Optional[AsyncSession] = None,
        slack_client=None
    ):
        self.db = db_session
        self.slack_client = slack_client or (get_slack_client() if db_session else None)
        self.tools = self._register_tools()
    
    def _register_tools(self) -> Dict[str, Dict[str, Any]]:
        """Register available tools"""
        return {
            "create_ticket": {
                "name": "create_ticket",
                "description": "Create a new support ticket",
                "parameters": {
                    "title": {"type": "string", "required": True},
                    "description": {"type": "string", "required": True},
                    "priority": {"type": "string", "enum": ["P0", "P1", "P2", "P3"], "required": True},
                    "category": {"type": "string", "enum": ["bug", "feature_request", "question", "incident"], "required": False},
                    "assignee_email": {"type": "string", "required": False},
                    "notify_slack": {"type": "boolean", "required": False}
                },
                "handler": self._create_ticket
            },
            "search_tickets": {
                "name": "search_tickets",
                "description": "Search for existing tickets",
                "parameters": {
                    "query": {"type": "string", "required": True},
                    "status": {"type": "string", "enum": ["open", "in_progress", "resolved", "closed"], "required": False},
                    "priority": {"type": "string", "enum": ["P0", "P1", "P2", "P3"], "required": False},
                    "limit": {"type": "integer", "default": 10, "required": False}
                },
                "handler": self._search_tickets
            },
            "update_ticket_status": {
                "name": "update_ticket_status",
                "description": "Update ticket status",
                "parameters": {
                    "ticket_number": {"type": "string", "required": True},
                    "status": {"type": "string", "enum": ["open", "in_progress", "waiting_for_response", "resolved", "closed"], "required": True},
                    "comment": {"type": "string", "required": False}
                },
                "handler": self._update_ticket_status
            },
            "get_ticket_details": {
                "name": "get_ticket_details",
                "description": "Get detailed information about a ticket",
                "parameters": {
                    "ticket_number": {"type": "string", "required": True}
                },
                "handler": self._get_ticket_details
            },
            "add_comment": {
                "name": "add_comment",
                "description": "Add a comment to a ticket",
                "parameters": {
                    "ticket_number": {"type": "string", "required": True},
                    "comment": {"type": "string", "required": True},
                    "is_internal": {"type": "boolean", "default": False, "required": False}
                },
                "handler": self._add_comment
            }
        }
    
    async def list_tools(self) -> List[Dict[str, Any]]:
        """List available tools"""
        return [
            {
                "name": tool_name,
                "description": tool_info["description"],
                "parameters": tool_info["parameters"]
            }
            for tool_name, tool_info in self.tools.items()
        ]
    
    async def execute_tool(
        self,
        tool_name: str,
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute a tool with given parameters"""
        if tool_name not in self.tools:
            raise ValueError(f"Unknown tool: {tool_name}")
        
        tool = self.tools[tool_name]
        
        # Validate required parameters
        for param_name, param_info in tool["parameters"].items():
            if param_info.get("required", False) and param_name not in parameters:
                raise ValueError(f"Missing required parameter: {param_name}")
        
        # Execute tool handler
        handler = tool["handler"]
        return await handler(parameters)
    
    async def _create_ticket(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new support ticket"""
        if not self.db:
            return {"success": False, "error": "Database not configured"}
        
        try:
            # Generate ticket number
            ticket_count = await self.db.scalar(
                select(SupportTicket).count()
            )
            ticket_number = f"PHM-{ticket_count + 1:03d}"
            
            # Create ticket
            ticket = SupportTicket(
                ticket_number=ticket_number,
                title=params["title"],
                description=params["description"],
                priority=TicketPriority[params["priority"]],
                category=TicketCategory[params.get("category", "question").upper()],
                status=TicketStatus.OPEN,
                created_by_id=1,  # System user
                created_at=datetime.utcnow()
            )
            
            # Calculate SLA
            sla_hours = {
                TicketPriority.P0: 1,
                TicketPriority.P1: 4,
                TicketPriority.P2: 24,
                TicketPriority.P3: 72
            }
            from datetime import timedelta
            ticket.due_at = ticket.created_at + timedelta(
                hours=sla_hours[ticket.priority]
            )
            
            self.db.add(ticket)
            await self.db.commit()
            await self.db.refresh(ticket)
            
            result = {
                "success": True,
                "ticket_id": ticket.id,
                "ticket_number": ticket.ticket_number,
                "due_at": ticket.due_at.isoformat()
            }
            
            # Send Slack notification if requested
            if params.get("notify_slack") and self.slack_client:
                try:
                    from app.integrations.slack.notifications import NotificationService
                    notif_service = NotificationService(self.slack_client)
                    slack_result = await notif_service.send_ticket_created_notification(ticket)
                    result["slack_notified"] = slack_result.get("success", False)
                except Exception as e:
                    logger.error(f"Failed to send Slack notification: {e}")
                    result["slack_notified"] = False
            
            return result
            
        except Exception as e:
            logger.error(f"Error creating ticket: {e}")
            return {"success": False, "error": str(e)}
    
    async def _search_tickets(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Search for tickets"""
        if not self.db:
            return {"success": False, "error": "Database not configured"}
        
        try:
            query = select(SupportTicket)
            
            # Add search filter
            search_term = params["query"].lower()
            query = query.where(
                (SupportTicket.title.ilike(f"%{search_term}%")) |
                (SupportTicket.description.ilike(f"%{search_term}%")) |
                (SupportTicket.ticket_number.ilike(f"%{search_term}%"))
            )
            
            # Add status filter
            if "status" in params:
                status = TicketStatus[params["status"].upper()]
                query = query.where(SupportTicket.status == status)
            
            # Add priority filter
            if "priority" in params:
                priority = TicketPriority[params["priority"]]
                query = query.where(SupportTicket.priority == priority)
            
            # Limit results
            limit = params.get("limit", 10)
            query = query.limit(limit)
            
            # Execute query
            result = await self.db.execute(query)
            tickets = result.scalars().all()
            
            return {
                "success": True,
                "tickets": [
                    {
                        "ticket_id": t.id,
                        "ticket_number": t.ticket_number,
                        "title": t.title,
                        "status": t.status.value,
                        "priority": t.priority.value,
                        "created_at": t.created_at.isoformat()
                    }
                    for t in tickets
                ]
            }
            
        except Exception as e:
            logger.error(f"Error searching tickets: {e}")
            return {"success": False, "error": str(e)}
    
    async def _update_ticket_status(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Update ticket status"""
        if not self.db:
            return {"success": False, "error": "Database not configured"}
        
        try:
            # Find ticket
            ticket = await self.db.scalar(
                select(SupportTicket).where(
                    SupportTicket.ticket_number == params["ticket_number"]
                )
            )
            
            if not ticket:
                return {"success": False, "error": "Ticket not found"}
            
            # Update status
            old_status = ticket.status
            new_status = TicketStatus[params["status"].upper()]
            ticket.status = new_status
            
            # Set resolution/close times
            if new_status == TicketStatus.RESOLVED and not ticket.resolved_at:
                ticket.resolved_at = datetime.utcnow()
            elif new_status == TicketStatus.CLOSED and not ticket.closed_at:
                ticket.closed_at = datetime.utcnow()
            
            await self.db.commit()
            
            # Add comment if provided
            if "comment" in params:
                from app.db.models import TicketConversation
                conversation = TicketConversation(
                    ticket_id=ticket.id,
                    author_id=1,  # System user
                    message=f"Status changed from {old_status.value} to {new_status.value}: {params['comment']}",
                    is_system_message=True
                )
                self.db.add(conversation)
                await self.db.commit()
            
            return {
                "success": True,
                "ticket_id": ticket.id,
                "old_status": old_status.value,
                "new_status": new_status.value
            }
            
        except Exception as e:
            logger.error(f"Error updating ticket status: {e}")
            return {"success": False, "error": str(e)}
    
    async def _get_ticket_details(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get ticket details"""
        if not self.db:
            return {"success": False, "error": "Database not configured"}
        
        try:
            ticket = await self.db.scalar(
                select(SupportTicket).where(
                    SupportTicket.ticket_number == params["ticket_number"]
                )
            )
            
            if not ticket:
                return {"success": False, "error": "Ticket not found"}
            
            return {
                "success": True,
                "ticket": {
                    "id": ticket.id,
                    "ticket_number": ticket.ticket_number,
                    "title": ticket.title,
                    "description": ticket.description,
                    "status": ticket.status.value,
                    "priority": ticket.priority.value,
                    "category": ticket.category.value if ticket.category else None,
                    "created_at": ticket.created_at.isoformat(),
                    "resolved_at": ticket.resolved_at.isoformat() if ticket.resolved_at else None,
                    "closed_at": ticket.closed_at.isoformat() if ticket.closed_at else None,
                    "due_at": ticket.due_at.isoformat() if ticket.due_at else None,
                    "jira_issue_key": ticket.jira_issue_key,
                    "slack_thread_ts": ticket.slack_thread_ts
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting ticket details: {e}")
            return {"success": False, "error": str(e)}
    
    async def _add_comment(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Add comment to ticket"""
        if not self.db:
            return {"success": False, "error": "Database not configured"}
        
        try:
            # Find ticket
            ticket = await self.db.scalar(
                select(SupportTicket).where(
                    SupportTicket.ticket_number == params["ticket_number"]
                )
            )
            
            if not ticket:
                return {"success": False, "error": "Ticket not found"}
            
            # Add comment
            from app.db.models import TicketConversation
            conversation = TicketConversation(
                ticket_id=ticket.id,
                author_id=1,  # System user
                message=params["comment"],
                is_internal=params.get("is_internal", False)
            )
            
            self.db.add(conversation)
            await self.db.commit()
            await self.db.refresh(conversation)
            
            return {
                "success": True,
                "comment_id": conversation.id,
                "ticket_id": ticket.id
            }
            
        except Exception as e:
            logger.error(f"Error adding comment: {e}")
            return {"success": False, "error": str(e)}