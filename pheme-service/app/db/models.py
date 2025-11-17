from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from datetime import datetime

from app.core.database import Base


class TicketPriority(str, enum.Enum):
    P0 = "P0"  # Critical - 1 hour SLA
    P1 = "P1"  # High - 4 hour SLA
    P2 = "P2"  # Normal - 24 hour SLA
    P3 = "P3"  # Low - 72 hour SLA


class TicketStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    WAITING_FOR_RESPONSE = "waiting_for_response"
    RESOLVED = "resolved"
    CLOSED = "closed"


class TicketCategory(str, enum.Enum):
    BUG = "bug"
    FEATURE_REQUEST = "feature_request"
    QUESTION = "question"
    INCIDENT = "incident"
    MAINTENANCE = "maintenance"
    ACCESS_REQUEST = "access_request"


class TeamMemberRole(str, enum.Enum):
    ADMIN = "admin"
    SUPPORT_AGENT = "support_agent"
    VIEWER = "viewer"


class TeamMember(Base):
    __tablename__ = "team_members"

    id = Column(Integer, primary_key=True, index=True)
    keycloak_user_id = Column(String(255), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(Enum(TeamMemberRole), default=TeamMemberRole.SUPPORT_AGENT)
    is_active = Column(Boolean, default=True)
    slack_user_id = Column(String(255), nullable=True)
    timezone = Column(String(50), default="UTC")
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    assigned_tickets = relationship("SupportTicket", foreign_keys="SupportTicket.assignee_id", back_populates="assignee")
    created_tickets = relationship("SupportTicket", foreign_keys="SupportTicket.created_by_id", back_populates="creator")
    rotation_assignments = relationship("RotationAssignment", back_populates="team_member")


class SupportTicket(Base):
    __tablename__ = "support_tickets"

    id = Column(Integer, primary_key=True, index=True)
    ticket_number = Column(String(20), unique=True, index=True, nullable=False)  # PHM-001, PHM-002, etc.
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    
    # Classification
    priority = Column(Enum(TicketPriority), default=TicketPriority.P2)
    status = Column(Enum(TicketStatus), default=TicketStatus.OPEN)
    category = Column(Enum(TicketCategory), default=TicketCategory.QUESTION)
    
    # Assignment
    created_by_id = Column(Integer, ForeignKey("team_members.id"), nullable=False)
    assignee_id = Column(Integer, ForeignKey("team_members.id"), nullable=True)
    
    # SLA tracking
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    first_response_at = Column(DateTime(timezone=True), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    closed_at = Column(DateTime(timezone=True), nullable=True)
    due_at = Column(DateTime(timezone=True), nullable=True)  # SLA deadline
    
    # External integrations
    slack_thread_ts = Column(String(255), nullable=True)  # Slack thread timestamp
    slack_channel_id = Column(String(255), nullable=True)
    jira_issue_key = Column(String(50), nullable=True, index=True)  # JIRA issue key (PROJ-123)
    jira_issue_id = Column(String(50), nullable=True)  # JIRA issue ID
    jira_project_key = Column(String(20), nullable=True)  # JIRA project key
    last_jira_sync_at = Column(DateTime(timezone=True), nullable=True)
    sync_status = Column(String(20), default="pending")  # pending, synced, failed, modified
    
    # Metadata
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    tags = Column(Text, nullable=True)  # JSON array of tags

    # Relationships
    creator = relationship("TeamMember", foreign_keys=[created_by_id], back_populates="created_tickets")
    assignee = relationship("TeamMember", foreign_keys=[assignee_id], back_populates="assigned_tickets")
    conversations = relationship("TicketConversation", back_populates="ticket", order_by="TicketConversation.created_at")
    attachments = relationship("TicketAttachment", back_populates="ticket")


class TicketConversation(Base):
    __tablename__ = "ticket_conversations"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("support_tickets.id"), nullable=False)
    author_id = Column(Integer, ForeignKey("team_members.id"), nullable=False)
    message = Column(Text, nullable=False)
    is_internal = Column(Boolean, default=False)  # Internal notes vs customer-facing
    is_system_message = Column(Boolean, default=False)  # Automated status updates
    slack_ts = Column(String(50), nullable=True, index=True)  # Slack timestamp for deduplication
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    ticket = relationship("SupportTicket", back_populates="conversations")
    author = relationship("TeamMember")


class TicketAttachment(Base):
    __tablename__ = "ticket_attachments"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("support_tickets.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)  # Path to stored file
    file_size = Column(Integer, nullable=False)  # Size in bytes
    content_type = Column(String(100), nullable=False)
    uploaded_by_id = Column(Integer, ForeignKey("team_members.id"), nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    ticket = relationship("SupportTicket", back_populates="attachments")
    uploaded_by = relationship("TeamMember")


class RotationSchedule(Base):
    __tablename__ = "rotation_schedules"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)  # "Weekly Platform Support"
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    rotation_type = Column(String(50), default="weekly")  # weekly, daily, custom
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    assignments = relationship("RotationAssignment", back_populates="schedule", order_by="RotationAssignment.start_date")


class RotationAssignment(Base):
    __tablename__ = "rotation_assignments"

    id = Column(Integer, primary_key=True, index=True)
    schedule_id = Column(Integer, ForeignKey("rotation_schedules.id"), nullable=False)
    team_member_id = Column(Integer, ForeignKey("team_members.id"), nullable=False)
    
    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True), nullable=False)
    is_primary = Column(Boolean, default=True)  # Primary vs Secondary on-call
    is_active = Column(Boolean, default=True)
    
    # Swap management
    original_assignee_id = Column(Integer, ForeignKey("team_members.id"), nullable=True)
    swap_reason = Column(String(255), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    schedule = relationship("RotationSchedule", back_populates="assignments")
    team_member = relationship("TeamMember", foreign_keys=[team_member_id], back_populates="rotation_assignments")
    original_assignee = relationship("TeamMember", foreign_keys=[original_assignee_id])


class SupportMetrics(Base):
    __tablename__ = "support_metrics"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime(timezone=True), nullable=False)
    metric_type = Column(String(100), nullable=False)  # daily_summary, weekly_summary, etc.
    
    # Ticket metrics
    tickets_created = Column(Integer, default=0)
    tickets_resolved = Column(Integer, default=0)
    tickets_closed = Column(Integer, default=0)
    
    # Response time metrics (in minutes)
    avg_first_response_time = Column(Integer, nullable=True)
    avg_resolution_time = Column(Integer, nullable=True)
    
    # SLA metrics
    sla_breaches = Column(Integer, default=0)
    sla_compliance_rate = Column(Integer, default=100)  # Percentage
    
    # Team metrics
    active_agents = Column(Integer, default=0)
    avg_tickets_per_agent = Column(Integer, default=0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class KnowledgeBaseArticle(Base):
    __tablename__ = "knowledge_base_articles"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    category = Column(String(100), nullable=False)
    tags = Column(Text, nullable=True)  # JSON array
    
    is_published = Column(Boolean, default=False)
    view_count = Column(Integer, default=0)
    
    created_by_id = Column(Integer, ForeignKey("team_members.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    created_by = relationship("TeamMember")


class NotificationQueue(Base):
    __tablename__ = "notification_queue"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(String(50), nullable=False)  # ticket_created, status_changed, etc.
    payload = Column(JSON, nullable=False)  # JSON payload
    status = Column(String(20), default="pending")  # pending, processed, failed
    processed_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())