from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.db.models import TicketPriority, TicketStatus, TicketCategory


class TicketBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=10)
    priority: TicketPriority = TicketPriority.P2
    category: TicketCategory = TicketCategory.QUESTION
    tags: Optional[List[str]] = None


class TicketCreate(TicketBase):
    assignee_id: Optional[int] = None


class TicketUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=255)
    description: Optional[str] = Field(None, min_length=10)
    priority: Optional[TicketPriority] = None
    status: Optional[TicketStatus] = None
    category: Optional[TicketCategory] = None
    assignee_id: Optional[int] = None
    tags: Optional[List[str]] = None


class TeamMemberInfo(BaseModel):
    id: int
    full_name: str
    email: str
    role: str

    class Config:
        from_attributes = True


class TicketConversationResponse(BaseModel):
    id: int
    message: str
    is_internal: bool
    is_system_message: bool
    author: TeamMemberInfo
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TicketResponse(TicketBase):
    id: int
    ticket_number: str
    status: TicketStatus
    created_at: datetime
    updated_at: Optional[datetime] = None
    first_response_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    due_at: Optional[datetime] = None
    
    creator: TeamMemberInfo
    assignee: Optional[TeamMemberInfo] = None
    conversations: List[TicketConversationResponse] = []

    class Config:
        from_attributes = True


class TicketListResponse(BaseModel):
    tickets: List[TicketResponse]
    total: int
    page: int
    size: int
    has_next: bool


class ConversationCreate(BaseModel):
    message: str = Field(..., min_length=1)
    is_internal: bool = False