from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date
from app.schemas.team import TeamMemberResponse


class RotationScheduleBase(BaseModel):
    name: str
    description: Optional[str] = None
    rotation_type: str = "weekly"


class RotationScheduleCreate(RotationScheduleBase):
    pass


class RotationScheduleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
    rotation_type: Optional[str] = None


class RotationAssignmentBase(BaseModel):
    start_date: datetime
    end_date: datetime
    is_primary: bool = True


class RotationAssignmentCreate(RotationAssignmentBase):
    team_member_id: int


class RotationAssignmentUpdate(BaseModel):
    team_member_id: Optional[int] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_primary: Optional[bool] = None
    is_active: Optional[bool] = None


class RotationAssignmentResponse(RotationAssignmentBase):
    id: int
    schedule_id: int
    team_member: TeamMemberResponse
    is_active: bool
    original_assignee: Optional[TeamMemberResponse] = None
    swap_reason: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class RotationScheduleResponse(RotationScheduleBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    assignments: List[RotationAssignmentResponse] = []

    class Config:
        from_attributes = True


class CurrentOnCallResponse(BaseModel):
    primary: Optional[TeamMemberResponse] = None
    secondary: Optional[TeamMemberResponse] = None
    schedule: RotationScheduleResponse
    assignment_start: datetime
    assignment_end: datetime


class OnCallCalendarResponse(BaseModel):
    date: date
    primary_assignee: Optional[TeamMemberResponse] = None
    secondary_assignee: Optional[TeamMemberResponse] = None


class WeeklyScheduleResponse(BaseModel):
    week_start: date
    week_end: date
    calendar: List[OnCallCalendarResponse]