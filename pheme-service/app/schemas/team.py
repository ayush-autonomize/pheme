from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime
from app.db.models import TeamMemberRole


class TeamMemberBase(BaseModel):
    email: EmailStr
    full_name: str
    role: TeamMemberRole = TeamMemberRole.SUPPORT_AGENT
    slack_user_id: Optional[str] = None
    timezone: str = "UTC"


class TeamMemberCreate(TeamMemberBase):
    keycloak_user_id: str


class TeamMemberUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[TeamMemberRole] = None
    is_active: Optional[bool] = None
    slack_user_id: Optional[str] = None
    timezone: Optional[str] = None


class TeamMemberResponse(TeamMemberBase):
    id: int
    keycloak_user_id: str
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TeamMemberListResponse(BaseModel):
    members: List[TeamMemberResponse]
    total: int