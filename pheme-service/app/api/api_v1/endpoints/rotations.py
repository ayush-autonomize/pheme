from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from typing import Optional, List
from datetime import datetime, date, timedelta
import structlog

from app.core.database import get_db
from app.core.auth import get_current_active_user, require_support_agent, require_admin
from app.db.models import RotationSchedule, RotationAssignment, TeamMember
from app.schemas.rotation import (
    RotationScheduleCreate, RotationScheduleUpdate, RotationScheduleResponse,
    RotationAssignmentCreate, RotationAssignmentUpdate, RotationAssignmentResponse,
    CurrentOnCallResponse, WeeklyScheduleResponse, OnCallCalendarResponse
)

router = APIRouter()
logger = structlog.get_logger()


@router.get("/current", response_model=CurrentOnCallResponse)
async def get_current_on_call(
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(get_current_active_user)
):
    """Get current on-call team member(s)"""
    now = datetime.utcnow()
    
    # Find current primary on-call
    primary_assignment = (
        db.query(RotationAssignment)
        .join(RotationSchedule)
        .join(TeamMember)
        .filter(
            and_(
                RotationAssignment.start_date <= now,
                RotationAssignment.end_date >= now,
                RotationAssignment.is_primary == True,
                RotationAssignment.is_active == True,
                RotationSchedule.is_active == True,
                TeamMember.is_active == True
            )
        )
        .first()
    )
    
    # Find current secondary on-call
    secondary_assignment = (
        db.query(RotationAssignment)
        .join(RotationSchedule)
        .join(TeamMember)
        .filter(
            and_(
                RotationAssignment.start_date <= now,
                RotationAssignment.end_date >= now,
                RotationAssignment.is_primary == False,
                RotationAssignment.is_active == True,
                RotationSchedule.is_active == True,
                TeamMember.is_active == True
            )
        )
        .first()
    )
    
    if not primary_assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No current on-call assignment found"
        )
    
    return CurrentOnCallResponse(
        primary=primary_assignment.team_member,
        secondary=secondary_assignment.team_member if secondary_assignment else None,
        schedule=primary_assignment.schedule,
        assignment_start=primary_assignment.start_date,
        assignment_end=primary_assignment.end_date
    )


@router.get("/schedule", response_model=WeeklyScheduleResponse)
async def get_weekly_schedule(
    week_start: Optional[date] = Query(None, description="Start date of the week (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(get_current_active_user)
):
    """Get weekly on-call schedule"""
    
    # Default to current week if not specified
    if not week_start:
        today = date.today()
        week_start = today - timedelta(days=today.weekday())  # Monday of current week
    
    week_end = week_start + timedelta(days=6)  # Sunday
    
    # Convert to datetime for querying
    start_datetime = datetime.combine(week_start, datetime.min.time())
    end_datetime = datetime.combine(week_end, datetime.max.time())
    
    # Get all assignments for the week
    assignments = (
        db.query(RotationAssignment)
        .join(TeamMember)
        .filter(
            and_(
                or_(
                    and_(
                        RotationAssignment.start_date <= start_datetime,
                        RotationAssignment.end_date >= start_datetime
                    ),
                    and_(
                        RotationAssignment.start_date <= end_datetime,
                        RotationAssignment.end_date >= end_datetime
                    ),
                    and_(
                        RotationAssignment.start_date >= start_datetime,
                        RotationAssignment.end_date <= end_datetime
                    )
                ),
                RotationAssignment.is_active == True,
                TeamMember.is_active == True
            )
        )
        .all()
    )
    
    # Build calendar for each day
    calendar = []
    current_date = week_start
    
    for i in range(7):  # 7 days in a week
        day_start = datetime.combine(current_date, datetime.min.time())
        day_end = datetime.combine(current_date, datetime.max.time())
        
        primary_assignee = None
        secondary_assignee = None
        
        for assignment in assignments:
            if (assignment.start_date <= day_start and assignment.end_date >= day_end):
                if assignment.is_primary:
                    primary_assignee = assignment.team_member
                else:
                    secondary_assignee = assignment.team_member
        
        calendar.append(OnCallCalendarResponse(
            date=current_date,
            primary_assignee=primary_assignee,
            secondary_assignee=secondary_assignee
        ))
        
        current_date += timedelta(days=1)
    
    return WeeklyScheduleResponse(
        week_start=week_start,
        week_end=week_end,
        calendar=calendar
    )


@router.get("/schedules", response_model=List[RotationScheduleResponse])
async def list_rotation_schedules(
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(get_current_active_user)
):
    """List all rotation schedules"""
    query = db.query(RotationSchedule)
    
    if not include_inactive:
        query = query.filter(RotationSchedule.is_active == True)
    
    schedules = query.order_by(RotationSchedule.name).all()
    return schedules


@router.post("/schedules", response_model=RotationScheduleResponse, status_code=status.HTTP_201_CREATED)
async def create_rotation_schedule(
    schedule_data: RotationScheduleCreate,
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(require_admin)
):
    """Create a new rotation schedule (Admin only)"""
    try:
        schedule = RotationSchedule(
            name=schedule_data.name,
            description=schedule_data.description,
            rotation_type=schedule_data.rotation_type
        )
        
        db.add(schedule)
        db.commit()
        db.refresh(schedule)
        
        logger.info(
            "Rotation schedule created",
            schedule_id=schedule.id,
            name=schedule_data.name,
            created_by=current_user.id
        )
        
        return schedule
        
    except Exception as e:
        db.rollback()
        logger.error("Failed to create rotation schedule", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create rotation schedule"
        )


@router.post("/schedules/{schedule_id}/assignments", response_model=RotationAssignmentResponse)
async def create_rotation_assignment(
    schedule_id: int,
    assignment_data: RotationAssignmentCreate,
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(require_support_agent)
):
    """Create a new rotation assignment"""
    
    # Verify schedule exists
    schedule = db.query(RotationSchedule).filter(
        RotationSchedule.id == schedule_id,
        RotationSchedule.is_active == True
    ).first()
    
    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rotation schedule not found"
        )
    
    # Verify team member exists
    team_member = db.query(TeamMember).filter(
        TeamMember.id == assignment_data.team_member_id,
        TeamMember.is_active == True
    ).first()
    
    if not team_member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team member not found"
        )
    
    # Check for overlapping assignments
    overlapping = (
        db.query(RotationAssignment)
        .filter(
            and_(
                RotationAssignment.schedule_id == schedule_id,
                RotationAssignment.is_primary == assignment_data.is_primary,
                RotationAssignment.is_active == True,
                or_(
                    and_(
                        RotationAssignment.start_date <= assignment_data.start_date,
                        RotationAssignment.end_date >= assignment_data.start_date
                    ),
                    and_(
                        RotationAssignment.start_date <= assignment_data.end_date,
                        RotationAssignment.end_date >= assignment_data.end_date
                    ),
                    and_(
                        RotationAssignment.start_date >= assignment_data.start_date,
                        RotationAssignment.end_date <= assignment_data.end_date
                    )
                )
            )
        )
        .first()
    )
    
    if overlapping:
        role_type = "primary" if assignment_data.is_primary else "secondary"
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Overlapping {role_type} assignment found for this time period"
        )
    
    try:
        assignment = RotationAssignment(
            schedule_id=schedule_id,
            team_member_id=assignment_data.team_member_id,
            start_date=assignment_data.start_date,
            end_date=assignment_data.end_date,
            is_primary=assignment_data.is_primary
        )
        
        db.add(assignment)
        db.commit()
        db.refresh(assignment)
        
        logger.info(
            "Rotation assignment created",
            assignment_id=assignment.id,
            schedule_id=schedule_id,
            team_member_id=assignment_data.team_member_id,
            created_by=current_user.id
        )
        
        return assignment
        
    except Exception as e:
        db.rollback()
        logger.error("Failed to create rotation assignment", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create rotation assignment"
        )


@router.put("/assignments/{assignment_id}", response_model=RotationAssignmentResponse)
async def update_rotation_assignment(
    assignment_id: int,
    assignment_data: RotationAssignmentUpdate,
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(require_support_agent)
):
    """Update a rotation assignment"""
    assignment = db.query(RotationAssignment).filter(
        RotationAssignment.id == assignment_id
    ).first()
    
    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rotation assignment not found"
        )
    
    try:
        # Update fields if provided
        if assignment_data.team_member_id is not None:
            # Verify new team member exists
            team_member = db.query(TeamMember).filter(
                TeamMember.id == assignment_data.team_member_id,
                TeamMember.is_active == True
            ).first()
            
            if not team_member:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Team member not found"
                )
            
            assignment.team_member_id = assignment_data.team_member_id
        
        if assignment_data.start_date is not None:
            assignment.start_date = assignment_data.start_date
        
        if assignment_data.end_date is not None:
            assignment.end_date = assignment_data.end_date
        
        if assignment_data.is_primary is not None:
            assignment.is_primary = assignment_data.is_primary
        
        if assignment_data.is_active is not None:
            assignment.is_active = assignment_data.is_active
        
        db.commit()
        db.refresh(assignment)
        
        logger.info(
            "Rotation assignment updated",
            assignment_id=assignment_id,
            updated_by=current_user.id
        )
        
        return assignment
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error("Failed to update rotation assignment", assignment_id=assignment_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update rotation assignment"
        )