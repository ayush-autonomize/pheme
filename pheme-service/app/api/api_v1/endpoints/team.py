from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import structlog

from app.core.database import get_db
from app.core.auth import get_current_active_user, require_admin
from app.db.models import TeamMember
from app.schemas.team import (
    TeamMemberCreate, TeamMemberUpdate, TeamMemberResponse, TeamMemberListResponse
)

router = APIRouter()
logger = structlog.get_logger()


@router.get("/", response_model=TeamMemberListResponse)
async def list_team_members(
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(get_current_active_user)
):
    """List all team members"""
    query = db.query(TeamMember)
    
    if not include_inactive:
        query = query.filter(TeamMember.is_active == True)
    
    members = query.order_by(TeamMember.full_name).all()
    
    return TeamMemberListResponse(
        members=members,
        total=len(members)
    )


@router.post("/", response_model=TeamMemberResponse, status_code=status.HTTP_201_CREATED)
async def create_team_member(
    member_data: TeamMemberCreate,
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(require_admin)
):
    """Create a new team member (Admin only)"""
    
    # Check if user already exists
    existing_user = db.query(TeamMember).filter(
        or_(
            TeamMember.keycloak_user_id == member_data.keycloak_user_id,
            TeamMember.email == member_data.email
        )
    ).first()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Team member already exists with this Keycloak ID or email"
        )
    
    try:
        member = TeamMember(
            keycloak_user_id=member_data.keycloak_user_id,
            email=member_data.email,
            full_name=member_data.full_name,
            role=member_data.role,
            slack_user_id=member_data.slack_user_id,
            timezone=member_data.timezone
        )
        
        db.add(member)
        db.commit()
        db.refresh(member)
        
        logger.info(
            "Team member created",
            member_id=member.id,
            email=member.email,
            created_by=current_user.id
        )
        
        return member
        
    except Exception as e:
        db.rollback()
        logger.error("Failed to create team member", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create team member"
        )


@router.get("/{member_id}", response_model=TeamMemberResponse)
async def get_team_member(
    member_id: int,
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(get_current_active_user)
):
    """Get a specific team member"""
    member = db.query(TeamMember).filter(TeamMember.id == member_id).first()
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team member not found"
        )
    
    return member


@router.put("/{member_id}", response_model=TeamMemberResponse)
async def update_team_member(
    member_id: int,
    member_data: TeamMemberUpdate,
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(require_admin)
):
    """Update a team member (Admin only)"""
    member = db.query(TeamMember).filter(TeamMember.id == member_id).first()
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team member not found"
        )
    
    try:
        # Update fields if provided
        if member_data.full_name is not None:
            member.full_name = member_data.full_name
        
        if member_data.role is not None:
            member.role = member_data.role
        
        if member_data.is_active is not None:
            member.is_active = member_data.is_active
        
        if member_data.slack_user_id is not None:
            member.slack_user_id = member_data.slack_user_id
        
        if member_data.timezone is not None:
            member.timezone = member_data.timezone
        
        db.commit()
        db.refresh(member)
        
        logger.info(
            "Team member updated",
            member_id=member_id,
            updated_by=current_user.id
        )
        
        return member
        
    except Exception as e:
        db.rollback()
        logger.error("Failed to update team member", member_id=member_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update team member"
        )


@router.delete("/{member_id}")
async def deactivate_team_member(
    member_id: int,
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(require_admin)
):
    """Deactivate a team member (soft delete)"""
    member = db.query(TeamMember).filter(TeamMember.id == member_id).first()
    
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team member not found"
        )
    
    if member.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate yourself"
        )
    
    try:
        member.is_active = False
        db.commit()
        
        logger.info(
            "Team member deactivated",
            member_id=member_id,
            deactivated_by=current_user.id
        )
        
        return {"message": "Team member deactivated successfully"}
        
    except Exception as e:
        db.rollback()
        logger.error("Failed to deactivate team member", member_id=member_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to deactivate team member"
        )