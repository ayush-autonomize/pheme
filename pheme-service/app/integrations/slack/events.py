"""
Slack event handler for message and interaction events
"""
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from slack_sdk import WebClient
import re
import structlog

from app.db.models import SupportTicket, TeamMember, TicketStatus, TicketCategory, TicketPriority, TicketConversation
from app.integrations.slack.modals import SlackModalBuilder

logger = structlog.get_logger()


class SlackEventHandler:
    """Handles Slack events like messages, mentions, reactions"""
    
    def __init__(self, db_session: Session, slack_client: Optional[WebClient] = None):
        self.db = db_session
        self.slack_client = slack_client
        self.modal_builder = SlackModalBuilder()
        
        # Keywords for status detection
        self.status_keywords = {
            TicketStatus.RESOLVED: ["resolved", "fixed", "solved", "completed"],
            TicketStatus.CLOSED: ["closed", "closing", "close this"],
            TicketStatus.IN_PROGRESS: ["working on", "in progress", "investigating", "looking into"],
            TicketStatus.WAITING_FOR_RESPONSE: ["need more info", "waiting for", "need information"]
        }
        
        # Keywords for ticket creation
        self.ticket_keywords = {
            "bug": TicketCategory.BUG,
            "error": TicketCategory.BUG,
            "broken": TicketCategory.BUG,
            "feature": TicketCategory.FEATURE_REQUEST,
            "request": TicketCategory.FEATURE_REQUEST,
            "incident": TicketCategory.INCIDENT,
            "down": TicketCategory.INCIDENT,
            "help": TicketCategory.QUESTION,
            "how": TicketCategory.QUESTION
        }
        
        # Priority keywords
        self.priority_keywords = {
            "urgent": TicketPriority.P0,
            "critical": TicketPriority.P0,
            "emergency": TicketPriority.P0,
            "high": TicketPriority.P1,
            "important": TicketPriority.P1,
            "normal": TicketPriority.P2,
            "low": TicketPriority.P3
        }
    
    async def handle_message_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Handle message events"""
        result = {
            "conversation_added": False,
            "status_updated": False,
            "action_taken": None
        }
        
        # Check if message is in a tracked thread
        thread_ts = event.get("thread_ts") or event.get("ts")
        channel = event.get("channel")
        text = event.get("text", "")
        user = event.get("user")
        
        # Find ticket by thread
        ticket = self.db.query(SupportTicket).filter(
            SupportTicket.slack_thread_ts == thread_ts,
            SupportTicket.slack_channel_id == channel
        ).first()
        
        if ticket:
            # Add as conversation
            if user and text:
                conversation = TicketConversation(
                    ticket_id=ticket.id,
                    author_id=self._get_or_create_user(user).id,
                    message=text,
                    is_internal=False
                )
                self.db.add(conversation)
                self.db.commit()
                result["conversation_added"] = True
            
            # Check for status change keywords
            new_status = self._detect_status_in_message(text)
            if new_status and ticket.status != new_status:
                ticket.status = new_status
                self.db.commit()
                result["status_updated"] = True
        
        return result
    
    async def handle_app_mention(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Handle app mention events"""
        text = event.get("text", "")
        channel = event.get("channel")
        user = event.get("user")
        ts = event.get("ts")
        
        # Parse mention for intent
        if "create ticket" in text.lower():
            # Extract title from message
            title_match = re.search(r"create ticket (?:for |about )?(.+)", text, re.IGNORECASE)
            title = title_match.group(1) if title_match else "New ticket from Slack"
            
            # Open modal for ticket creation
            if self.slack_client:
                trigger_id = event.get("trigger_id")
                if trigger_id:
                    modal = self.modal_builder.build_ticket_creation_modal()
                    self.slack_client.views_open(
                        trigger_id=trigger_id,
                        view=modal
                    )
            
            return {
                "action": "create_ticket",
                "parsed_title": title
            }
        
        return {"action": None}
    
    async def handle_reaction_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Handle reaction added events"""
        reaction = event.get("reaction")
        item = event.get("item", {})
        user = event.get("user")
        
        result = {"status_updated": False}
        
        # Map reactions to status changes
        reaction_status_map = {
            "white_check_mark": TicketStatus.RESOLVED,  # ✅
            "heavy_check_mark": TicketStatus.RESOLVED,  # ✔️
            "x": TicketStatus.CLOSED,  # ❌
            "hourglass": TicketStatus.IN_PROGRESS,  # ⏳
            "eyes": TicketStatus.IN_PROGRESS  # 👀
        }
        
        if reaction in reaction_status_map:
            # Find ticket by thread
            ts = item.get("ts")
            channel = item.get("channel")
            
            ticket = self.db.query(SupportTicket).filter(
                SupportTicket.slack_thread_ts == ts,
                SupportTicket.slack_channel_id == channel
            ).first()
            
            if ticket:
                new_status = reaction_status_map[reaction]
                if ticket.status != new_status:
                    ticket.status = new_status
                    self.db.commit()
                    result["status_updated"] = True
        
        return result
    
    def parse_message_for_ticket(self, message: str) -> Dict[str, Any]:
        """Parse message for automatic ticket creation"""
        message_lower = message.lower()
        
        # Detect category
        category = TicketCategory.QUESTION  # Default
        for keyword, cat in self.ticket_keywords.items():
            if keyword in message_lower:
                category = cat
                break
        
        # Detect priority
        priority = TicketPriority.P2  # Default
        for keyword, pri in self.priority_keywords.items():
            if keyword in message_lower:
                priority = pri
                break
        
        # Special case for production issues
        if "production" in message_lower and ("down" in message_lower or "error" in message_lower):
            priority = TicketPriority.P0
            category = TicketCategory.INCIDENT
        
        return {
            "category": category,
            "priority": priority,
            "title": self._extract_title(message),
            "description": message
        }
    
    def _detect_status_in_message(self, text: str) -> Optional[TicketStatus]:
        """Detect status change keywords in message"""
        text_lower = text.lower()
        
        for status, keywords in self.status_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    return status
        
        return None
    
    def _extract_title(self, message: str) -> str:
        """Extract title from message"""
        # Remove common prefixes
        prefixes = ["bug:", "urgent:", "help:", "feature request:", "issue:"]
        title = message
        
        for prefix in prefixes:
            if title.lower().startswith(prefix):
                title = title[len(prefix):].strip()
                break
        
        # Truncate if too long
        if len(title) > 100:
            title = title[:97] + "..."
        
        return title
    
    def _get_or_create_user(self, slack_user_id: str) -> TeamMember:
        """Get or create team member from Slack user ID"""
        member = self.db.query(TeamMember).filter(
            TeamMember.slack_user_id == slack_user_id
        ).first()
        
        if not member:
            # Create basic member
            member = TeamMember(
                keycloak_user_id=f"slack-{slack_user_id}",
                email=f"{slack_user_id}@slack.com",
                full_name=f"Slack User {slack_user_id}",
                slack_user_id=slack_user_id
            )
            self.db.add(member)
            self.db.commit()
        
        return member