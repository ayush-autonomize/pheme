"""
JIRA synchronization engine with async support
"""
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
import structlog
import json

from app.db.models import SupportTicket, TicketStatus, TicketConversation, TicketAttachment
from app.integrations.jira.service import JiraService
from app.integrations.jira.field_mapper import JiraFieldMapper

logger = structlog.get_logger()


class JiraSyncEngine:
    """Engine for bidirectional JIRA synchronization"""
    
    def __init__(self, db_session: AsyncSession):
        self.db = db_session
        self.jira_service = JiraService()
        self.field_mapper = JiraFieldMapper()
    
    async def sync_ticket_to_jira(self, ticket: SupportTicket) -> Dict[str, Any]:
        """
        Sync a single ticket to JIRA
        """
        try:
            if ticket.jira_issue_key:
                # Update existing issue
                result = await self.jira_service.update_issue(
                    ticket.jira_issue_key,
                    ticket
                )
            else:
                # Create new issue
                result = await self.jira_service.create_issue(ticket)
            
            if result.get("success"):
                # Update ticket with JIRA info
                ticket.jira_issue_key = result.get("jira_key")
                ticket.jira_issue_id = result.get("jira_id")
                ticket.last_jira_sync_at = datetime.utcnow()
                ticket.sync_status = "synced"
                await self.db.commit()
                
                return {
                    "success": True,
                    "jira_key": result.get("jira_key"),
                    "jira_id": result.get("jira_id")
                }
            else:
                return {
                    "success": False,
                    "error": result.get("error", "Unknown error")
                }
                
        except Exception as e:
            logger.error(
                "Failed to sync ticket to JIRA",
                ticket_id=ticket.id,
                error=str(e)
            )
            return {
                "success": False,
                "error": str(e)
            }
    
    async def batch_sync(self, tickets: List[SupportTicket]) -> Dict[str, Any]:
        """
        Batch sync multiple tickets to JIRA
        """
        result = {
            "total": len(tickets),
            "synced": 0,
            "failed": 0,
            "errors": []
        }
        
        for ticket in tickets:
            sync_result = await self.sync_ticket_to_jira(ticket)
            
            if sync_result.get("success"):
                result["synced"] += 1
            else:
                result["failed"] += 1
                result["errors"].append({
                    "ticket_id": ticket.id,
                    "error": sync_result.get("error")
                })
        
        return result
    
    async def sync_from_jira(self) -> Dict[str, Any]:
        """
        Sync recent updates from JIRA to Pheme
        """
        result = {
            "checked": 0,
            "updated": 0,
            "errors": []
        }
        
        try:
            # Get recent updates from JIRA
            since = datetime.utcnow() - timedelta(hours=2)
            jql = f"updated >= '{since.strftime('%Y-%m-%d %H:%M')}'"
            
            issues = self.jira_service.client.search_issues(jql)
            result["checked"] = len(issues)
            
            for issue in issues:
                # Find corresponding ticket
                stmt = select(SupportTicket).where(
                    SupportTicket.jira_issue_key == issue.key
                )
                ticket = await self.db.scalar(stmt)
                
                if ticket:
                    # Check if JIRA was updated more recently
                    jira_updated = datetime.fromisoformat(
                        issue.fields.updated.replace('Z', '+00:00')
                    )
                    
                    if not ticket.last_jira_sync_at or jira_updated > ticket.last_jira_sync_at:
                        # Update ticket from JIRA
                        await self._update_ticket_from_jira(ticket, issue)
                        result["updated"] += 1
            
        except Exception as e:
            logger.error("Error syncing from JIRA", error=str(e))
            result["errors"].append(str(e))
        
        return result
    
    async def _update_ticket_from_jira(
        self,
        ticket: SupportTicket,
        jira_issue
    ) -> None:
        """Update ticket fields from JIRA issue"""
        try:
            # Map JIRA fields to ticket
            mapped_fields = self.field_mapper.map_jira_to_ticket_fields(jira_issue)
            
            for field, value in mapped_fields.items():
                if hasattr(ticket, field):
                    setattr(ticket, field, value)
            
            ticket.last_jira_sync_at = datetime.utcnow()
            await self.db.commit()
            
        except Exception as e:
            logger.error(
                "Error updating ticket from JIRA",
                ticket_id=ticket.id,
                jira_key=jira_issue.key,
                error=str(e)
            )
            await self.db.rollback()
    
    async def resolve_conflict(
        self,
        ticket: SupportTicket,
        jira_issue
    ) -> Dict[str, Any]:
        """
        Resolve conflicts using last-write-wins strategy
        """
        # Get timestamps
        pheme_updated = ticket.updated_at or ticket.created_at
        jira_updated = datetime.fromisoformat(
            jira_issue.fields.updated.replace('Z', '+00:00')
        )
        
        if pheme_updated > jira_updated:
            # Pheme is newer
            return {
                "winner": "pheme",
                "action": "update_jira",
                "pheme_updated": pheme_updated.isoformat(),
                "jira_updated": jira_updated.isoformat()
            }
        else:
            # JIRA is newer
            return {
                "winner": "jira",
                "action": "update_pheme",
                "pheme_updated": pheme_updated.isoformat(),
                "jira_updated": jira_updated.isoformat()
            }
    
    async def handle_webhook(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle JIRA webhook events
        """
        try:
            event_type = payload.get("webhookEvent")
            issue_data = payload.get("issue", {})
            issue_key = issue_data.get("key")
            
            # Find corresponding ticket
            stmt = select(SupportTicket).where(
                SupportTicket.jira_issue_key == issue_key
            )
            ticket = await self.db.scalar(stmt)
            
            if not ticket:
                return {
                    "success": False,
                    "error": f"No ticket found for JIRA issue {issue_key}"
                }
            
            # Update ticket based on event
            if event_type in ["jira:issue_updated", "jira:issue_created"]:
                # Mock JIRA issue object for field mapper
                class MockIssue:
                    def __init__(self, fields_data):
                        self.fields = type('obj', (object,), fields_data)()
                        for key, value in fields_data.items():
                            if isinstance(value, dict) and 'name' in value:
                                setattr(self.fields, key, type('obj', (object,), value)())
                            else:
                                setattr(self.fields, key, value)
                
                mock_issue = MockIssue(issue_data.get("fields", {}))
                await self._update_ticket_from_jira(ticket, mock_issue)
                
                return {
                    "success": True,
                    "action": "updated",
                    "ticket_id": ticket.id
                }
            
            elif event_type == "jira:issue_deleted":
                # Unlink from JIRA
                ticket.jira_issue_key = None
                ticket.jira_issue_id = None
                ticket.sync_status = "unlinked"
                await self.db.commit()
                
                return {
                    "success": True,
                    "action": "unlinked",
                    "ticket_id": ticket.id
                }
            
            return {
                "success": False,
                "error": f"Unhandled event type: {event_type}"
            }
            
        except Exception as e:
            logger.error("Error handling JIRA webhook", error=str(e))
            return {
                "success": False,
                "error": str(e)
            }
    
    async def sync_attachments(self, ticket: SupportTicket) -> Dict[str, Any]:
        """
        Sync attachments between Pheme and JIRA
        """
        result = {
            "synced": 0,
            "failed": 0,
            "errors": []
        }
        
        try:
            # Get ticket attachments
            stmt = select(TicketAttachment).where(
                TicketAttachment.ticket_id == ticket.id
            )
            attachments = await self.db.scalars(stmt)
            
            for attachment in attachments:
                try:
                    # Upload to JIRA
                    with open(attachment.file_path, 'rb') as f:
                        jira_attachment = self.jira_service.client.add_attachment(
                            issue=ticket.jira_issue_key,
                            attachment=f,
                            filename=attachment.filename
                        )
                    result["synced"] += 1
                    
                except Exception as e:
                    result["failed"] += 1
                    result["errors"].append({
                        "attachment_id": attachment.id,
                        "error": str(e)
                    })
            
        except Exception as e:
            logger.error(
                "Error syncing attachments",
                ticket_id=ticket.id,
                error=str(e)
            )
            result["errors"].append(str(e))
        
        return result
    
    async def sync_comments_to_jira(self, ticket: SupportTicket) -> Dict[str, Any]:
        """
        Sync comments from Pheme to JIRA
        """
        result = {
            "synced": 0,
            "errors": []
        }
        
        try:
            # Get ticket conversations
            stmt = select(TicketConversation).where(
                TicketConversation.ticket_id == ticket.id,
                TicketConversation.is_internal == False
            )
            conversations = await self.db.scalars(stmt)
            
            for conversation in conversations:
                try:
                    # Add comment to JIRA
                    self.jira_service.client.add_comment(
                        ticket.jira_issue_key,
                        conversation.message
                    )
                    result["synced"] += 1
                    
                except Exception as e:
                    result["errors"].append({
                        "conversation_id": conversation.id,
                        "error": str(e)
                    })
            
        except Exception as e:
            logger.error(
                "Error syncing comments to JIRA",
                ticket_id=ticket.id,
                error=str(e)
            )
            result["errors"].append(str(e))
        
        return result
    
    async def sync_comments_from_jira(self, ticket: SupportTicket) -> Dict[str, Any]:
        """
        Sync comments from JIRA to Pheme
        """
        result = {
            "synced": 0,
            "errors": []
        }
        
        try:
            # Get JIRA comments
            jira_issue = self.jira_service.client.issue(
                ticket.jira_issue_key,
                expand='comments'
            )
            
            for comment in jira_issue.fields.comment.comments:
                # Check if comment already exists
                stmt = select(TicketConversation).where(
                    TicketConversation.ticket_id == ticket.id,
                    TicketConversation.message == comment.body
                )
                existing = await self.db.scalar(stmt)
                
                if not existing:
                    # Add new conversation
                    conversation = TicketConversation(
                        ticket_id=ticket.id,
                        author_id=1,  # System user
                        message=comment.body,
                        is_internal=False,
                        is_system_message=True
                    )
                    self.db.add(conversation)
                    result["synced"] += 1
            
            await self.db.commit()
            
        except Exception as e:
            logger.error(
                "Error syncing comments from JIRA",
                ticket_id=ticket.id,
                error=str(e)
            )
            result["errors"].append(str(e))
            await self.db.rollback()
        
        return result