"""
Slack modal/dialog builders and handlers
Implements rich interactive UI components
"""
from typing import Dict, Any, List, Optional
from slack_sdk import WebClient
from sqlalchemy.orm import Session
import structlog

from app.db.models import SupportTicket, TeamMember, TicketPriority, TicketStatus, TicketCategory
from app.services.ticket_service import TicketService

logger = structlog.get_logger()


class SlackModalBuilder:
    """Builds Slack modal/dialog components"""
    
    def build_ticket_creation_modal(self) -> Dict[str, Any]:
        """Build modal for ticket creation"""
        return {
            "type": "modal",
            "callback_id": "create_ticket_modal",
            "title": {
                "type": "plain_text",
                "text": "Create Support Ticket"
            },
            "submit": {
                "type": "plain_text",
                "text": "Create Ticket"
            },
            "close": {
                "type": "plain_text",
                "text": "Cancel"
            },
            "blocks": [
                {
                    "type": "input",
                    "block_id": "title_block",
                    "element": {
                        "type": "plain_text_input",
                        "action_id": "title_input",
                        "placeholder": {
                            "type": "plain_text",
                            "text": "Brief description of the issue"
                        },
                        "min_length": 3,
                        "max_length": 200
                    },
                    "label": {
                        "type": "plain_text",
                        "text": "Title"
                    }
                },
                {
                    "type": "input",
                    "block_id": "description_block",
                    "element": {
                        "type": "plain_text_input",
                        "multiline": True,
                        "action_id": "description_input",
                        "placeholder": {
                            "type": "plain_text",
                            "text": "Provide detailed information about the issue"
                        },
                        "min_length": 10,
                        "max_length": 3000
                    },
                    "label": {
                        "type": "plain_text",
                        "text": "Description"
                    }
                },
                {
                    "type": "input",
                    "block_id": "priority_block",
                    "element": {
                        "type": "static_select",
                        "action_id": "priority_select",
                        "placeholder": {
                            "type": "plain_text",
                            "text": "Select priority level"
                        },
                        "options": [
                            {
                                "text": {
                                    "type": "plain_text",
                                    "text": "🔴 P0 - Critical (1hr SLA)",
                                    "emoji": True
                                },
                                "value": "P0"
                            },
                            {
                                "text": {
                                    "type": "plain_text",
                                    "text": "🟠 P1 - High (4hr SLA)",
                                    "emoji": True
                                },
                                "value": "P1"
                            },
                            {
                                "text": {
                                    "type": "plain_text",
                                    "text": "🟡 P2 - Normal (24hr SLA)",
                                    "emoji": True
                                },
                                "value": "P2"
                            },
                            {
                                "text": {
                                    "type": "plain_text",
                                    "text": "🟢 P3 - Low (72hr SLA)",
                                    "emoji": True
                                },
                                "value": "P3"
                            }
                        ],
                        "initial_option": {
                            "text": {
                                "type": "plain_text",
                                "text": "🟡 P2 - Normal (24hr SLA)",
                                "emoji": True
                            },
                            "value": "P2"
                        }
                    },
                    "label": {
                        "type": "plain_text",
                        "text": "Priority"
                    }
                },
                {
                    "type": "input",
                    "block_id": "category_block",
                    "element": {
                        "type": "static_select",
                        "action_id": "category_select",
                        "placeholder": {
                            "type": "plain_text",
                            "text": "Select category"
                        },
                        "options": [
                            {"text": {"type": "plain_text", "text": "🐛 Bug"}, "value": "bug"},
                            {"text": {"type": "plain_text", "text": "✨ Feature Request"}, "value": "feature_request"},
                            {"text": {"type": "plain_text", "text": "❓ Question"}, "value": "question"},
                            {"text": {"type": "plain_text", "text": "🚨 Incident"}, "value": "incident"},
                            {"text": {"type": "plain_text", "text": "🔧 Maintenance"}, "value": "maintenance"},
                            {"text": {"type": "plain_text", "text": "🔑 Access Request"}, "value": "access_request"}
                        ]
                    },
                    "label": {
                        "type": "plain_text",
                        "text": "Category"
                    }
                },
                {
                    "type": "input",
                    "block_id": "jira_project_block",
                    "element": {
                        "type": "external_select",
                        "action_id": "jira_project_select",
                        "placeholder": {
                            "type": "plain_text",
                            "text": "Select JIRA project (optional)"
                        },
                        "min_query_length": 0
                    },
                    "label": {
                        "type": "plain_text",
                        "text": "JIRA Project"
                    },
                    "optional": True
                },
                {
                    "type": "input",
                    "block_id": "assignee_block",
                    "element": {
                        "type": "users_select",
                        "action_id": "assignee_select",
                        "placeholder": {
                            "type": "plain_text",
                            "text": "Auto-assign to on-call"
                        }
                    },
                    "label": {
                        "type": "plain_text",
                        "text": "Assign To"
                    },
                    "optional": True
                }
            ]
        }
    
    def build_ticket_update_modal(self, ticket: SupportTicket) -> Dict[str, Any]:
        """Build modal for ticket update"""
        return {
            "type": "modal",
            "callback_id": f"update_ticket_{ticket.ticket_number}",
            "title": {
                "type": "plain_text",
                "text": f"Update Ticket {ticket.ticket_number}"
            },
            "submit": {
                "type": "plain_text",
                "text": "Update Ticket"
            },
            "blocks": [
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Current Title:* {ticket.title}"
                    }
                },
                {
                    "type": "input",
                    "block_id": "status_block",
                    "element": {
                        "type": "static_select",
                        "action_id": "status_select",
                        "options": [
                            {"text": {"type": "plain_text", "text": "🆕 Open"}, "value": "open"},
                            {"text": {"type": "plain_text", "text": "⏳ In Progress"}, "value": "in_progress"},
                            {"text": {"type": "plain_text", "text": "⏸️ Waiting"}, "value": "waiting_for_response"},
                            {"text": {"type": "plain_text", "text": "✅ Resolved"}, "value": "resolved"},
                            {"text": {"type": "plain_text", "text": "🔒 Closed"}, "value": "closed"}
                        ],
                        "initial_option": {
                            "text": {"type": "plain_text", "text": self._get_status_display(ticket.status)},
                            "value": ticket.status.value
                        }
                    },
                    "label": {
                        "type": "plain_text",
                        "text": "Status"
                    }
                },
                {
                    "type": "input",
                    "block_id": "comment_block",
                    "element": {
                        "type": "plain_text_input",
                        "multiline": True,
                        "action_id": "comment_input",
                        "placeholder": {
                            "type": "plain_text",
                            "text": "Add a comment (optional)"
                        }
                    },
                    "label": {
                        "type": "plain_text",
                        "text": "Comment"
                    },
                    "optional": True
                }
            ]
        }
    
    def _get_status_display(self, status: TicketStatus) -> str:
        """Get display text for status"""
        status_map = {
            TicketStatus.OPEN: "🆕 Open",
            TicketStatus.IN_PROGRESS: "⏳ In Progress",
            TicketStatus.WAITING_FOR_RESPONSE: "⏸️ Waiting",
            TicketStatus.RESOLVED: "✅ Resolved",
            TicketStatus.CLOSED: "🔒 Closed"
        }
        return status_map.get(status, status.value)
    
    def get_jira_project_options(self, query: str) -> Dict[str, Any]:
        """Get JIRA project options for external select"""
        # This would fetch from JIRA API
        # For now, return mock data
        projects = [
            {"text": {"type": "plain_text", "text": "Platform (PLAT)"}, "value": "PLAT"},
            {"text": {"type": "plain_text", "text": "Infrastructure (INFRA)"}, "value": "INFRA"},
            {"text": {"type": "plain_text", "text": "Backend (BE)"}, "value": "BE"},
            {"text": {"type": "plain_text", "text": "Frontend (FE)"}, "value": "FE"}
        ]
        
        if query:
            projects = [p for p in projects if query.lower() in p["text"]["text"].lower()]
        
        return {"options": projects}
    
    def validate_submission(self, submission: Dict[str, Any]) -> Dict[str, str]:
        """Validate modal submission"""
        errors = {}
        
        # Check required title
        title_value = submission.get("title_input", {}).get("value", "").strip()
        if not title_value:
            errors["title_input"] = "Title is required"
        elif len(title_value) < 3:
            errors["title_input"] = "Title must be at least 3 characters"
        
        # Check required description
        desc_value = submission.get("description_input", {}).get("value", "").strip()
        if not desc_value:
            errors["description_input"] = "Description is required"
        elif len(desc_value) < 10:
            errors["description_input"] = "Description must be at least 10 characters"
        
        return errors


class ModalHandler:
    """Handles Slack modal interactions"""
    
    def __init__(self, slack_client: WebClient, db_session: Session):
        self.slack_client = slack_client
        self.db = db_session
        self.builder = SlackModalBuilder()
        self.ticket_service = TicketService(db_session)
    
    async def handle_submission(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle modal submission"""
        view = payload.get("view", {})
        callback_id = view.get("callback_id", "")
        
        if callback_id == "create_ticket_modal":
            return await self._handle_ticket_creation(payload)
        elif callback_id.startswith("update_ticket_"):
            return await self._handle_ticket_update(payload)
        
        return {"response_action": "clear"}
    
    async def _handle_ticket_creation(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle ticket creation from modal"""
        try:
            view = payload["view"]
            values = view["state"]["values"]
            user = payload["user"]
            
            # Validate submission
            errors = self.builder.validate_submission({
                "title_input": values.get("title_block", {}).get("title_input", {}),
                "description_input": values.get("description_block", {}).get("description_input", {})
            })
            
            if errors:
                return {
                    "response_action": "errors",
                    "errors": errors
                }
            
            # Extract values
            title = values["title_block"]["title_input"]["value"]
            description = values["description_block"]["description_input"]["value"]
            priority = values["priority_block"]["priority_select"]["selected_option"]["value"]
            category = values.get("category_block", {}).get("category_select", {}).get("selected_option", {}).get("value", "question")
            
            # Get user
            team_member = self.db.query(TeamMember).filter(
                TeamMember.slack_user_id == user["id"]
            ).first()
            
            if not team_member:
                # Create temporary user
                team_member = TeamMember(
                    keycloak_user_id=f"slack-{user['id']}",
                    email=f"{user['name']}@slack.com",
                    full_name=user.get("real_name", user["name"]),
                    slack_user_id=user["id"]
                )
                self.db.add(team_member)
                self.db.commit()
            
            # Create ticket
            from app.schemas.ticket import TicketCreate
            ticket_data = TicketCreate(
                title=title,
                description=description,
                priority=TicketPriority(priority),
                category=TicketCategory(category)
            )
            
            ticket = await self.ticket_service.create_ticket(ticket_data, team_member)
            
            # Send notification
            await self._send_ticket_notification(ticket)
            
            return {
                "response_action": "clear",
                "ticket_created": {
                    "ticket_number": ticket.ticket_number,
                    "title": ticket.title,
                    "priority": ticket.priority
                }
            }
            
        except Exception as e:
            logger.error("Failed to create ticket from modal", error=str(e))
            return {
                "response_action": "errors",
                "errors": {
                    "title_block": "Failed to create ticket. Please try again."
                }
            }
    
    async def _handle_ticket_update(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle ticket update from modal"""
        # Implementation for ticket update
        pass
    
    async def _send_ticket_notification(self, ticket: SupportTicket):
        """Send notification after ticket creation"""
        try:
            self.slack_client.chat_postMessage(
                channel="#platform-support",
                text=f"New ticket created: {ticket.ticket_number}",
                blocks=[
                    {
                        "type": "section",
                        "text": {
                            "type": "mrkdwn",
                            "text": f"*New Ticket:* {ticket.ticket_number}\n*Title:* {ticket.title}\n*Priority:* {ticket.priority.value}"
                        }
                    }
                ]
            )
        except Exception as e:
            logger.error("Failed to send notification", error=str(e))