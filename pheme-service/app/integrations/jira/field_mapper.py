"""
Field mapping between Pheme and JIRA
"""
from typing import Dict, Any
from app.db.models import TicketPriority, TicketStatus, TicketCategory


class JiraFieldMapper:
    """Maps fields between Pheme and JIRA"""
    
    def __init__(self):
        # Priority mapping
        self.priority_to_jira = {
            TicketPriority.P0: "Critical",
            TicketPriority.P1: "High",
            TicketPriority.P2: "Medium",
            TicketPriority.P3: "Low"
        }
        
        self.jira_to_priority = {v: k for k, v in self.priority_to_jira.items()}
        
        # Status mapping
        self.status_to_jira = {
            TicketStatus.OPEN: "To Do",
            TicketStatus.IN_PROGRESS: "In Progress",
            TicketStatus.WAITING_FOR_RESPONSE: "Waiting for Customer",
            TicketStatus.RESOLVED: "Resolved",
            TicketStatus.CLOSED: "Closed"
        }
        
        self.jira_to_status = {
            "To Do": TicketStatus.OPEN,
            "Open": TicketStatus.OPEN,
            "In Progress": TicketStatus.IN_PROGRESS,
            "Waiting for Customer": TicketStatus.WAITING_FOR_RESPONSE,
            "On Hold": TicketStatus.WAITING_FOR_RESPONSE,
            "Resolved": TicketStatus.RESOLVED,
            "Done": TicketStatus.RESOLVED,
            "Closed": TicketStatus.CLOSED
        }
        
        # Category to issue type mapping
        self.category_to_issue_type = {
            TicketCategory.BUG: "Bug",
            TicketCategory.FEATURE_REQUEST: "Story",
            TicketCategory.QUESTION: "Task",
            TicketCategory.INCIDENT: "Bug",
            TicketCategory.MAINTENANCE: "Task",
            TicketCategory.ACCESS_REQUEST: "Service Request"
        }
        
        self.issue_type_to_category = {
            "Bug": TicketCategory.BUG,
            "Story": TicketCategory.FEATURE_REQUEST,
            "Task": TicketCategory.QUESTION,
            "Service Request": TicketCategory.ACCESS_REQUEST,
            "Epic": TicketCategory.FEATURE_REQUEST
        }
    
    def map_ticket_to_jira_fields(
        self,
        ticket,
        project_key: str,
        assignee_account_id: str = None
    ) -> Dict[str, Any]:
        """Map Pheme ticket to JIRA fields"""
        fields = {
            "project": {"key": project_key},
            "summary": ticket.title,
            "description": ticket.description,
            "priority": {"name": self.priority_to_jira.get(ticket.priority, "Medium")},
            "issuetype": {"name": self.category_to_issue_type.get(
                ticket.category,
                "Task"
            )}
        }
        
        # Add assignee if available
        if assignee_account_id:
            fields["assignee"] = {"accountId": assignee_account_id}
        elif hasattr(ticket, 'assignee') and ticket.assignee:
            # Try to map from assignee email or slack ID
            fields["assignee"] = {"emailAddress": ticket.assignee.email}
        
        # Add custom fields
        fields["customfield_10001"] = ticket.ticket_number  # Pheme ticket number
        
        # Add labels
        labels = []
        if hasattr(ticket, 'tags') and ticket.tags:
            labels.extend(ticket.tags.split(','))
        labels.append(f"pheme-{ticket.ticket_number}")
        fields["labels"] = labels
        
        return fields
    
    def map_jira_to_ticket_fields(self, jira_issue) -> Dict[str, Any]:
        """Map JIRA issue to Pheme ticket fields"""
        fields = {}
        
        if hasattr(jira_issue.fields, 'summary'):
            fields["title"] = jira_issue.fields.summary
        
        if hasattr(jira_issue.fields, 'description'):
            fields["description"] = jira_issue.fields.description or ""
        
        if hasattr(jira_issue.fields, 'priority'):
            priority_name = jira_issue.fields.priority.name
            fields["priority"] = self.jira_to_priority.get(
                priority_name,
                TicketPriority.P2
            )
        
        if hasattr(jira_issue.fields, 'status'):
            status_name = jira_issue.fields.status.name
            fields["status"] = self.jira_to_status.get(
                status_name,
                TicketStatus.OPEN
            )
        
        if hasattr(jira_issue.fields, 'issuetype'):
            issue_type = jira_issue.fields.issuetype.name
            fields["category"] = self.issue_type_to_category.get(
                issue_type,
                TicketCategory.QUESTION
            )
        
        # Map assignee
        if hasattr(jira_issue.fields, 'assignee') and jira_issue.fields.assignee:
            fields["assignee_info"] = {
                "displayName": jira_issue.fields.assignee.displayName,
                "emailAddress": getattr(jira_issue.fields.assignee, 'emailAddress', None),
                "accountId": jira_issue.fields.assignee.accountId
            }
        
        return fields