from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc, and_, or_
from typing import Optional, List
from datetime import datetime, timedelta
import structlog

from app.core.database import get_db
from app.core.auth import get_current_active_user, require_support_agent
from app.db.models import (
    SupportTicket, TicketConversation, TeamMember, 
    TicketStatus, TicketPriority, TicketCategory
)
from app.schemas.ticket import (
    TicketCreate, TicketUpdate, TicketResponse, TicketListResponse,
    ConversationCreate, TicketConversationResponse
)
from app.services.ticket_service import TicketService

router = APIRouter()
logger = structlog.get_logger()


@router.post("/", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
async def create_ticket(
    ticket_data: TicketCreate,
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(require_support_agent)
):
    """Create a new support ticket"""
    try:
        ticket_service = TicketService(db)
        ticket = await ticket_service.create_ticket(ticket_data, current_user)
        return ticket
    except Exception as e:
        logger.error("Failed to create ticket", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create ticket"
        )


@router.get("/", response_model=TicketListResponse)
async def list_tickets(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status_filter: Optional[TicketStatus] = None,
    priority_filter: Optional[TicketPriority] = None,
    assignee_id: Optional[int] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(get_current_active_user)
):
    """List support tickets with filtering and pagination"""
    try:
        ticket_service = TicketService(db)
        result = await ticket_service.list_tickets(
            page=page,
            size=size,
            status_filter=status_filter,
            priority_filter=priority_filter,
            assignee_id=assignee_id,
            search=search
        )
        return result
    except Exception as e:
        logger.error("Failed to list tickets", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve tickets"
        )


@router.get("/{ticket_id}", response_model=TicketResponse)
async def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(get_current_active_user)
):
    """Get a specific support ticket"""
    ticket = db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )
    return ticket


@router.put("/{ticket_id}", response_model=TicketResponse)
async def update_ticket(
    ticket_id: int,
    ticket_data: TicketUpdate,
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(require_support_agent)
):
    """Update a support ticket"""
    try:
        ticket_service = TicketService(db)
        ticket = await ticket_service.update_ticket(ticket_id, ticket_data, current_user)
        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ticket not found"
            )
        return ticket
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to update ticket", ticket_id=ticket_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update ticket"
        )


@router.post("/{ticket_id}/conversations", response_model=TicketConversationResponse)
async def add_conversation(
    ticket_id: int,
    conversation_data: ConversationCreate,
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(require_support_agent)
):
    """Add a conversation/comment to a ticket"""
    ticket = db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )
    
    try:
        conversation = TicketConversation(
            ticket_id=ticket_id,
            author_id=current_user.id,
            message=conversation_data.message,
            is_internal=conversation_data.is_internal
        )
        
        db.add(conversation)
        
        # Update first response time if this is the first response
        if not ticket.first_response_at and not conversation_data.is_internal:
            ticket.first_response_at = datetime.utcnow()
        
        db.commit()
        db.refresh(conversation)
        
        logger.info(
            "Added conversation to ticket",
            ticket_id=ticket_id,
            user_id=current_user.id,
            is_internal=conversation_data.is_internal
        )
        
        return conversation
    except Exception as e:
        db.rollback()
        logger.error("Failed to add conversation", ticket_id=ticket_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to add conversation"
        )


@router.post("/{ticket_id}/assign")
async def assign_ticket(
    ticket_id: int,
    assignee_id: int,
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(require_support_agent)
):
    """Assign a ticket to a team member"""
    ticket = db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )
    
    assignee = db.query(TeamMember).filter(
        TeamMember.id == assignee_id,
        TeamMember.is_active == True
    ).first()
    if not assignee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignee not found or inactive"
        )
    
    try:
        old_assignee_id = ticket.assignee_id
        ticket.assignee_id = assignee_id
        
        # Add system message
        system_message = f"Ticket assigned to {assignee.full_name}"
        if old_assignee_id:
            old_assignee = db.query(TeamMember).filter(TeamMember.id == old_assignee_id).first()
            if old_assignee:
                system_message = f"Ticket reassigned from {old_assignee.full_name} to {assignee.full_name}"
        
        conversation = TicketConversation(
            ticket_id=ticket_id,
            author_id=current_user.id,
            message=system_message,
            is_system_message=True,
            is_internal=True
        )
        
        db.add(conversation)
        db.commit()
        
        logger.info(
            "Ticket assigned",
            ticket_id=ticket_id,
            assignee_id=assignee_id,
            assigned_by=current_user.id
        )
        
        return {"message": "Ticket assigned successfully"}
    except Exception as e:
        db.rollback()
        logger.error("Failed to assign ticket", ticket_id=ticket_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to assign ticket"
        )


@router.get("/my/assigned", response_model=TicketListResponse)
async def get_my_assigned_tickets(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(get_current_active_user)
):
    """Get tickets assigned to the current user"""
    try:
        ticket_service = TicketService(db)
        result = await ticket_service.list_tickets(
            page=page,
            size=size,
            assignee_id=current_user.id
        )
        return result
    except Exception as e:
        logger.error("Failed to get assigned tickets", user_id=current_user.id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve assigned tickets"
        )