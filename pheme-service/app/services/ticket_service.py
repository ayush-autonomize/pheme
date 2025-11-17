from sqlalchemy.orm import Session
from sqlalchemy import desc, asc, and_, or_, func
from typing import Optional, List
from datetime import datetime, timedelta
import structlog

from app.db.models import (
    SupportTicket, TicketConversation, TeamMember, RotationAssignment,
    TicketStatus, TicketPriority, TicketCategory
)
from app.schemas.ticket import (
    TicketCreate, TicketUpdate, TicketResponse, TicketListResponse
)
from app.core.config import settings

logger = structlog.get_logger()


class TicketService:
    def __init__(self, db: Session):
        self.db = db

    def _generate_ticket_number(self) -> str:
        """Generate unique ticket number (PHM-001, PHM-002, etc.)"""
        latest_ticket = (
            self.db.query(SupportTicket)
            .order_by(desc(SupportTicket.id))
            .first()
        )
        
        next_number = 1
        if latest_ticket:
            # Extract number from latest ticket (PHM-001 -> 1)
            try:
                last_number = int(latest_ticket.ticket_number.split('-')[1])
                next_number = last_number + 1
            except (IndexError, ValueError):
                next_number = 1
        
        return f"PHM-{next_number:03d}"

    def _calculate_sla_due_date(self, priority: TicketPriority, created_at: datetime) -> datetime:
        """Calculate SLA due date based on priority"""
        sla_minutes = {
            TicketPriority.P0: settings.DEFAULT_SLA_P0_MINUTES,
            TicketPriority.P1: settings.DEFAULT_SLA_P1_MINUTES,
            TicketPriority.P2: settings.DEFAULT_SLA_P2_MINUTES,
            TicketPriority.P3: settings.DEFAULT_SLA_P3_MINUTES,
        }
        
        minutes = sla_minutes.get(priority, settings.DEFAULT_SLA_P2_MINUTES)
        return created_at + timedelta(minutes=minutes)

    def _get_current_on_call_assignee(self) -> Optional[TeamMember]:
        """Get current on-call team member for auto-assignment"""
        now = datetime.utcnow()
        
        current_assignment = (
            self.db.query(RotationAssignment)
            .join(TeamMember)
            .filter(
                and_(
                    RotationAssignment.start_date <= now,
                    RotationAssignment.end_date >= now,
                    RotationAssignment.is_primary == True,
                    RotationAssignment.is_active == True,
                    TeamMember.is_active == True
                )
            )
            .first()
        )
        
        return current_assignment.team_member if current_assignment else None

    async def create_ticket(self, ticket_data: TicketCreate, creator: TeamMember) -> TicketResponse:
        """Create a new support ticket"""
        try:
            # Generate ticket number
            ticket_number = self._generate_ticket_number()
            
            # Calculate SLA due date
            created_at = datetime.utcnow()
            due_at = self._calculate_sla_due_date(ticket_data.priority, created_at)
            
            # Auto-assign if no assignee specified
            assignee_id = ticket_data.assignee_id
            if not assignee_id:
                on_call_member = self._get_current_on_call_assignee()
                if on_call_member:
                    assignee_id = on_call_member.id

            # Create ticket
            ticket = SupportTicket(
                ticket_number=ticket_number,
                title=ticket_data.title,
                description=ticket_data.description,
                priority=ticket_data.priority,
                category=ticket_data.category,
                created_by_id=creator.id,
                assignee_id=assignee_id,
                due_at=due_at,
                tags=",".join(ticket_data.tags) if ticket_data.tags else None
            )
            
            self.db.add(ticket)
            self.db.commit()
            self.db.refresh(ticket)
            
            # Add initial system message
            if assignee_id:
                assignee = self.db.query(TeamMember).filter(TeamMember.id == assignee_id).first()
                system_message = f"Ticket created and assigned to {assignee.full_name if assignee else 'Unknown'}"
            else:
                system_message = "Ticket created - awaiting assignment"
            
            conversation = TicketConversation(
                ticket_id=ticket.id,
                author_id=creator.id,
                message=system_message,
                is_system_message=True,
                is_internal=True
            )
            self.db.add(conversation)
            self.db.commit()
            
            logger.info(
                "Ticket created",
                ticket_id=ticket.id,
                ticket_number=ticket_number,
                creator_id=creator.id,
                assignee_id=assignee_id,
                priority=ticket_data.priority.value
            )
            
            return ticket
            
        except Exception as e:
            self.db.rollback()
            logger.error("Failed to create ticket", error=str(e))
            raise

    async def update_ticket(
        self, 
        ticket_id: int, 
        ticket_data: TicketUpdate, 
        updater: TeamMember
    ) -> Optional[TicketResponse]:
        """Update a support ticket"""
        ticket = self.db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()
        if not ticket:
            return None
        
        try:
            changes = []
            
            # Track changes for audit log
            if ticket_data.title and ticket_data.title != ticket.title:
                changes.append(f"Title: '{ticket.title}' → '{ticket_data.title}'")
                ticket.title = ticket_data.title
            
            if ticket_data.description and ticket_data.description != ticket.description:
                changes.append("Description updated")
                ticket.description = ticket_data.description
            
            if ticket_data.priority and ticket_data.priority != ticket.priority:
                changes.append(f"Priority: {ticket.priority.value} → {ticket_data.priority.value}")
                ticket.priority = ticket_data.priority
                # Recalculate SLA if priority changed
                ticket.due_at = self._calculate_sla_due_date(ticket_data.priority, ticket.created_at)
            
            if ticket_data.status and ticket_data.status != ticket.status:
                changes.append(f"Status: {ticket.status.value} → {ticket_data.status.value}")
                old_status = ticket.status
                ticket.status = ticket_data.status
                
                # Update timestamps based on status changes
                if ticket_data.status == TicketStatus.RESOLVED and old_status != TicketStatus.RESOLVED:
                    ticket.resolved_at = datetime.utcnow()
                elif ticket_data.status == TicketStatus.CLOSED and old_status != TicketStatus.CLOSED:
                    ticket.closed_at = datetime.utcnow()
            
            if ticket_data.category and ticket_data.category != ticket.category:
                changes.append(f"Category: {ticket.category.value} → {ticket_data.category.value}")
                ticket.category = ticket_data.category
            
            if ticket_data.assignee_id is not None and ticket_data.assignee_id != ticket.assignee_id:
                old_assignee = None
                new_assignee = None
                
                if ticket.assignee_id:
                    old_assignee = self.db.query(TeamMember).filter(TeamMember.id == ticket.assignee_id).first()
                
                if ticket_data.assignee_id:
                    new_assignee = self.db.query(TeamMember).filter(TeamMember.id == ticket_data.assignee_id).first()
                
                if old_assignee and new_assignee:
                    changes.append(f"Assignee: {old_assignee.full_name} → {new_assignee.full_name}")
                elif new_assignee:
                    changes.append(f"Assigned to: {new_assignee.full_name}")
                elif old_assignee:
                    changes.append(f"Unassigned from: {old_assignee.full_name}")
                
                ticket.assignee_id = ticket_data.assignee_id
            
            if ticket_data.tags is not None:
                new_tags = ",".join(ticket_data.tags) if ticket_data.tags else None
                if new_tags != ticket.tags:
                    changes.append("Tags updated")
                    ticket.tags = new_tags
            
            # Save changes
            if changes:
                self.db.commit()
                
                # Add audit log conversation
                audit_message = f"Ticket updated by {updater.full_name}:\n• " + "\n• ".join(changes)
                conversation = TicketConversation(
                    ticket_id=ticket_id,
                    author_id=updater.id,
                    message=audit_message,
                    is_system_message=True,
                    is_internal=True
                )
                self.db.add(conversation)
                self.db.commit()
                
                logger.info(
                    "Ticket updated",
                    ticket_id=ticket_id,
                    updater_id=updater.id,
                    changes=changes
                )
            
            self.db.refresh(ticket)
            return ticket
            
        except Exception as e:
            self.db.rollback()
            logger.error("Failed to update ticket", ticket_id=ticket_id, error=str(e))
            raise

    async def list_tickets(
        self,
        page: int = 1,
        size: int = 20,
        status_filter: Optional[TicketStatus] = None,
        priority_filter: Optional[TicketPriority] = None,
        assignee_id: Optional[int] = None,
        search: Optional[str] = None
    ) -> TicketListResponse:
        """List tickets with filtering and pagination"""
        
        query = self.db.query(SupportTicket)
        
        # Apply filters
        if status_filter:
            query = query.filter(SupportTicket.status == status_filter)
        
        if priority_filter:
            query = query.filter(SupportTicket.priority == priority_filter)
        
        if assignee_id:
            query = query.filter(SupportTicket.assignee_id == assignee_id)
        
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                or_(
                    SupportTicket.title.ilike(search_term),
                    SupportTicket.description.ilike(search_term),
                    SupportTicket.ticket_number.ilike(search_term)
                )
            )
        
        # Count total records
        total = query.count()
        
        # Apply pagination and ordering
        offset = (page - 1) * size
        tickets = (
            query
            .order_by(desc(SupportTicket.created_at))
            .offset(offset)
            .limit(size)
            .all()
        )
        
        has_next = offset + size < total
        
        return TicketListResponse(
            tickets=tickets,
            total=total,
            page=page,
            size=size,
            has_next=has_next
        )