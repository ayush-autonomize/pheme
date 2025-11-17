"""
Slack thread monitoring for automatic updates
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from slack_sdk import WebClient
import structlog

from app.db.models import SupportTicket, TicketStatus, TicketConversation

logger = structlog.get_logger()


class ThreadMonitor:
    """Monitors Slack threads for updates and syncs with tickets"""
    
    def __init__(self, db_session: Session, slack_client: WebClient):
        self.db = db_session
        self.slack_client = slack_client
        
        # Status detection patterns
        self.status_patterns = {
            TicketStatus.RESOLVED: [
                "resolved", "fixed", "solved", "issue is resolved",
                "problem is fixed", "this is fixed", "all set"
            ],
            TicketStatus.CLOSED: [
                "closing", "closed", "close this", "closing ticket"
            ],
            TicketStatus.IN_PROGRESS: [
                "working on", "looking into", "investigating",
                "in progress", "started", "on it"
            ],
            TicketStatus.WAITING_FOR_RESPONSE: [
                "need more info", "waiting for", "need information",
                "please provide", "can you share"
            ]
        }
    
    async def check_thread_updates(self, ticket: SupportTicket) -> List[Dict[str, Any]]:
        """Check for new messages in thread"""
        if not ticket.slack_thread_ts or not ticket.slack_channel_id:
            return []
        
        try:
            # Get thread messages
            response = self.slack_client.conversations_replies(
                channel=ticket.slack_channel_id,
                ts=ticket.slack_thread_ts,
                limit=100
            )
            
            messages = response.get("messages", [])
            
            # Filter out original message and get updates
            updates = []
            for msg in messages[1:]:  # Skip first message (original)
                update = {
                    "ts": msg["ts"],
                    "text": msg.get("text", ""),
                    "user": msg.get("user"),
                    "timestamp": datetime.fromtimestamp(float(msg["ts"]))
                }
                
                # Check for status change
                detected_status = self.detect_status_change(msg.get("text", ""))
                if detected_status:
                    update["status_change"] = detected_status
                
                updates.append(update)
            
            return updates
            
        except Exception as e:
            logger.error(
                "Failed to check thread updates",
                ticket_id=ticket.id,
                error=str(e)
            )
            return []
    
    async def sync_thread_to_ticket(
        self,
        ticket: SupportTicket,
        messages: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Sync thread messages to ticket conversations"""
        result = {
            "conversations_added": 0,
            "last_sync_ts": None
        }
        
        try:
            for msg in messages:
                # Check if conversation already exists
                existing = self.db.query(TicketConversation).filter(
                    TicketConversation.ticket_id == ticket.id,
                    TicketConversation.slack_ts == msg["ts"]
                ).first()
                
                if not existing:
                    # Add new conversation
                    conversation = TicketConversation(
                        ticket_id=ticket.id,
                        author_id=self._get_author_id(msg["user"]),
                        message=msg["text"],
                        slack_ts=msg["ts"],
                        is_internal=False
                    )
                    self.db.add(conversation)
                    result["conversations_added"] += 1
                
                result["last_sync_ts"] = msg["ts"]
            
            if result["conversations_added"] > 0:
                self.db.commit()
            
            return result
            
        except Exception as e:
            logger.error(
                "Failed to sync thread to ticket",
                ticket_id=ticket.id,
                error=str(e)
            )
            self.db.rollback()
            return result
    
    def detect_status_change(self, text: str) -> Optional[TicketStatus]:
        """Detect status change keywords in text"""
        if not text:
            return None
        
        text_lower = text.lower()
        
        for status, patterns in self.status_patterns.items():
            for pattern in patterns:
                if pattern in text_lower:
                    return status
        
        return None
    
    async def monitor_all_threads(self) -> Dict[str, Any]:
        """Monitor all active ticket threads"""
        result = {
            "checked": 0,
            "updated": 0,
            "errors": 0
        }
        
        # Get tickets with Slack threads
        tickets = self.db.query(SupportTicket).filter(
            SupportTicket.slack_thread_ts.isnot(None),
            SupportTicket.status.notin_([TicketStatus.CLOSED, TicketStatus.RESOLVED])
        ).all()
        
        for ticket in tickets:
            result["checked"] += 1
            
            try:
                updates = await self.check_thread_updates(ticket)
                
                if updates:
                    # Sync messages
                    sync_result = await self.sync_thread_to_ticket(ticket, updates)
                    
                    if sync_result["conversations_added"] > 0:
                        result["updated"] += 1
                    
                    # Check for status changes
                    for update in updates:
                        if "status_change" in update:
                            ticket.status = update["status_change"]
                            self.db.commit()
                            break
                            
            except Exception as e:
                logger.error(
                    "Failed to monitor thread",
                    ticket_id=ticket.id,
                    error=str(e)
                )
                result["errors"] += 1
        
        logger.info(
            "Thread monitoring completed",
            checked=result["checked"],
            updated=result["updated"],
            errors=result["errors"]
        )
        
        return result
    
    def _get_author_id(self, slack_user_id: str) -> int:
        """Get author ID from Slack user ID"""
        from app.db.models import TeamMember
        
        member = self.db.query(TeamMember).filter(
            TeamMember.slack_user_id == slack_user_id
        ).first()
        
        if not member:
            # Create placeholder member
            member = TeamMember(
                keycloak_user_id=f"slack-{slack_user_id}",
                email=f"{slack_user_id}@slack.com",
                full_name=f"Slack User",
                slack_user_id=slack_user_id
            )
            self.db.add(member)
            self.db.commit()
        
        return member.id