"""
Enhanced Slack notification service
"""
from typing import Dict, Any, Optional, List
from slack_sdk import WebClient
import structlog

from app.db.models import SupportTicket, TicketStatus, TicketPriority
from app.core.config import settings

logger = structlog.get_logger()


class NotificationService:
    """Service for sending rich Slack notifications"""
    
    def __init__(self, slack_client: WebClient):
        self.slack_client = slack_client
        self.default_channel = settings.SLACK_SUPPORT_CHANNEL
        
        # Priority colors
        self.priority_colors = {
            TicketPriority.P0: "#FF0000",  # Red
            TicketPriority.P1: "#FF8C00",  # Dark Orange
            TicketPriority.P2: "#FFD700",  # Gold
            TicketPriority.P3: "#32CD32"   # Lime Green
        }
        
        # Status emojis
        self.status_emojis = {
            TicketStatus.OPEN: "🆕",
            TicketStatus.IN_PROGRESS: "⏳",
            TicketStatus.WAITING_FOR_RESPONSE: "⏸️",
            TicketStatus.RESOLVED: "✅",
            TicketStatus.CLOSED: "🔒"
        }
    
    async def send_ticket_created_notification(
        self,
        ticket: SupportTicket,
        channel: Optional[str] = None
    ) -> Dict[str, Any]:
        """Send notification for newly created ticket"""
        try:
            target_channel = channel or self.default_channel
            
            # Build rich message blocks
            blocks = self._build_ticket_blocks(ticket, is_new=True)
            
            # Add action buttons
            blocks.append({
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "View in Pheme"},
                        "url": f"https://pheme.autonomize.ai/tickets/{ticket.id}",
                        "style": "primary"
                    },
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "Take Ownership"},
                        "action_id": f"assign_ticket_{ticket.id}",
                        "value": str(ticket.id)
                    }
                ]
            })
            
            # Add JIRA link if available
            if hasattr(ticket, 'jira_issue_key') and ticket.jira_issue_key:
                blocks[-1]["elements"].insert(1, {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "View in JIRA"},
                    "url": f"{settings.JIRA_SERVER_URL}/browse/{ticket.jira_issue_key}"
                })
            
            # Send message
            response = self.slack_client.chat_postMessage(
                channel=target_channel,
                text=f"New ticket: {ticket.ticket_number} - {ticket.title}",
                blocks=blocks,
                unfurl_links=False,
                unfurl_media=False
            )
            
            # Update ticket with thread info
            if response["ok"]:
                ticket.slack_thread_ts = response["ts"]
                ticket.slack_channel_id = response["channel"]
            
            return {
                "success": True,
                "ts": response.get("ts"),
                "channel": response.get("channel")
            }
            
        except Exception as e:
            logger.error(
                "Failed to send ticket notification",
                ticket_id=ticket.id,
                error=str(e)
            )
            return {"success": False, "error": str(e)}
    
    async def update_thread_status(
        self,
        ticket: SupportTicket,
        old_status: TicketStatus,
        new_status: TicketStatus,
        changed_by: str
    ) -> Dict[str, Any]:
        """Update thread with status change"""
        if not ticket.slack_thread_ts or not ticket.slack_channel_id:
            return {"success": False, "error": "No Slack thread"}
        
        try:
            old_emoji = self.status_emojis.get(old_status, "")
            new_emoji = self.status_emojis.get(new_status, "")
            
            message = (
                f"Status changed: {old_emoji} {old_status.value} → "
                f"{new_emoji} {new_status.value}\n"
                f"Changed by: {changed_by}"
            )
            
            # Add resolution message
            if new_status == TicketStatus.RESOLVED:
                message += "\n🎉 This issue has been resolved!"
            elif new_status == TicketStatus.CLOSED:
                message += "\n📁 This ticket is now closed."
            
            response = self.slack_client.chat_postMessage(
                channel=ticket.slack_channel_id,
                thread_ts=ticket.slack_thread_ts,
                text=message,
                blocks=[
                    {
                        "type": "context",
                        "elements": [
                            {
                                "type": "mrkdwn",
                                "text": message
                            }
                        ]
                    }
                ]
            )
            
            return {"success": response["ok"]}
            
        except Exception as e:
            logger.error(
                "Failed to update thread status",
                ticket_id=ticket.id,
                error=str(e)
            )
            return {"success": False, "error": str(e)}
    
    async def send_sla_warning(
        self,
        ticket: SupportTicket,
        time_remaining_minutes: int
    ) -> Dict[str, Any]:
        """Send SLA warning notification"""
        try:
            hours = time_remaining_minutes // 60
            minutes = time_remaining_minutes % 60
            
            blocks = [
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": (
                            f"⚠️ *SLA Warning*\n"
                            f"Ticket {ticket.ticket_number} has {hours}h {minutes}m "
                            f"remaining before SLA breach"
                        )
                    }
                }
            ]
            
            # Add ticket details
            blocks.extend(self._build_ticket_blocks(ticket, is_new=False))
            
            # Send to assignee if available
            if ticket.assignee and ticket.assignee.slack_user_id:
                # DM the assignee
                self.slack_client.chat_postMessage(
                    channel=ticket.assignee.slack_user_id,
                    text=f"SLA Warning: {ticket.ticket_number}",
                    blocks=blocks
                )
            
            # Also post in thread
            if ticket.slack_thread_ts:
                self.slack_client.chat_postMessage(
                    channel=ticket.slack_channel_id,
                    thread_ts=ticket.slack_thread_ts,
                    text=f"⚠️ SLA Warning: {hours}h {minutes}m remaining",
                    blocks=blocks
                )
            
            return {"success": True}
            
        except Exception as e:
            logger.error(
                "Failed to send SLA warning",
                ticket_id=ticket.id,
                error=str(e)
            )
            return {"success": False, "error": str(e)}
    
    def _build_ticket_blocks(
        self,
        ticket: SupportTicket,
        is_new: bool = False
    ) -> List[Dict[str, Any]]:
        """Build message blocks for ticket"""
        blocks = []
        
        # Header
        status_emoji = self.status_emojis.get(ticket.status, "")
        header_text = f"{status_emoji} *{'New Ticket' if is_new else 'Ticket'}:* {ticket.ticket_number}"
        
        if hasattr(ticket, 'jira_issue_key') and ticket.jira_issue_key:
            header_text += f" | JIRA: {ticket.jira_issue_key}"
        
        blocks.append({
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": ticket.title,
                "emoji": True
            }
        })
        
        # Metadata section
        priority_color = self.priority_colors.get(ticket.priority, "#808080")
        
        fields = [
            {"type": "mrkdwn", "text": f"*Number:* {ticket.ticket_number}"},
            {"type": "mrkdwn", "text": f"*Priority:* {ticket.priority.value}"},
            {"type": "mrkdwn", "text": f"*Status:* {ticket.status.value}"},
            {"type": "mrkdwn", "text": f"*Category:* {ticket.category.value}"}
        ]
        
        if ticket.assignee:
            assignee_text = (
                f"<@{ticket.assignee.slack_user_id}>"
                if ticket.assignee.slack_user_id
                else ticket.assignee.full_name
            )
            fields.append({"type": "mrkdwn", "text": f"*Assignee:* {assignee_text}"})
        
        blocks.append({
            "type": "section",
            "fields": fields
        })
        
        # Description
        if ticket.description:
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Description:*\n{ticket.description[:500]}..."
                    if len(ticket.description) > 500
                    else f"*Description:*\n{ticket.description}"
                }
            })
        
        # Add color bar
        blocks.append({
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": f"Priority: <{priority_color}|■> {ticket.priority.value}"
                }
            ]
        })
        
        return blocks