from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, extract
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta, date
import structlog

from app.core.database import get_db
from app.core.auth import get_current_active_user
from app.db.models import (
    SupportTicket, TeamMember, TicketStatus, TicketPriority,
    RotationAssignment, SupportMetrics
)

router = APIRouter()
logger = structlog.get_logger()


@router.get("/overview")
async def get_analytics_overview(
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze"),
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(get_current_active_user)
):
    """Get support analytics overview for the specified period"""
    
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Basic ticket counts
    total_tickets = db.query(SupportTicket).filter(
        SupportTicket.created_at >= start_date
    ).count()
    
    resolved_tickets = db.query(SupportTicket).filter(
        and_(
            SupportTicket.created_at >= start_date,
            SupportTicket.status == TicketStatus.RESOLVED
        )
    ).count()
    
    closed_tickets = db.query(SupportTicket).filter(
        and_(
            SupportTicket.created_at >= start_date,
            SupportTicket.status == TicketStatus.CLOSED
        )
    ).count()
    
    open_tickets = db.query(SupportTicket).filter(
        SupportTicket.status.in_([TicketStatus.OPEN, TicketStatus.IN_PROGRESS])
    ).count()
    
    # Priority breakdown
    priority_stats = (
        db.query(
            SupportTicket.priority,
            func.count(SupportTicket.id).label('count')
        )
        .filter(SupportTicket.created_at >= start_date)
        .group_by(SupportTicket.priority)
        .all()
    )
    
    priority_breakdown = {str(priority): count for priority, count in priority_stats}
    
    # Response time metrics (in hours)
    response_times = (
        db.query(
            func.extract('epoch', SupportTicket.first_response_at - SupportTicket.created_at) / 3600
        )
        .filter(
            and_(
                SupportTicket.created_at >= start_date,
                SupportTicket.first_response_at.isnot(None)
            )
        )
        .all()
    )
    
    avg_response_time = None
    if response_times:
        times = [float(rt[0]) for rt in response_times if rt[0] is not None]
        avg_response_time = sum(times) / len(times) if times else None
    
    # Resolution time metrics (in hours)
    resolution_times = (
        db.query(
            func.extract('epoch', SupportTicket.resolved_at - SupportTicket.created_at) / 3600
        )
        .filter(
            and_(
                SupportTicket.created_at >= start_date,
                SupportTicket.resolved_at.isnot(None)
            )
        )
        .all()
    )
    
    avg_resolution_time = None
    if resolution_times:
        times = [float(rt[0]) for rt in resolution_times if rt[0] is not None]
        avg_resolution_time = sum(times) / len(times) if times else None
    
    # SLA compliance
    sla_breaches = db.query(SupportTicket).filter(
        and_(
            SupportTicket.created_at >= start_date,
            SupportTicket.due_at < datetime.utcnow(),
            SupportTicket.resolved_at.is_(None)
        )
    ).count()
    
    sla_compliance_rate = 100.0
    if total_tickets > 0:
        sla_compliance_rate = ((total_tickets - sla_breaches) / total_tickets) * 100
    
    # Team performance
    team_stats = (
        db.query(
            TeamMember.full_name,
            func.count(SupportTicket.id).label('tickets_assigned'),
            func.count(func.nullif(SupportTicket.resolved_at, None)).label('tickets_resolved')
        )
        .join(SupportTicket, TeamMember.id == SupportTicket.assignee_id)
        .filter(SupportTicket.created_at >= start_date)
        .group_by(TeamMember.id, TeamMember.full_name)
        .all()
    )
    
    team_performance = [
        {
            "name": name,
            "tickets_assigned": assigned,
            "tickets_resolved": resolved,
            "resolution_rate": (resolved / assigned * 100) if assigned > 0 else 0
        }
        for name, assigned, resolved in team_stats
    ]
    
    return {
        "period": {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "days": days
        },
        "ticket_summary": {
            "total_created": total_tickets,
            "resolved": resolved_tickets,
            "closed": closed_tickets,
            "currently_open": open_tickets,
            "resolution_rate": (resolved_tickets / total_tickets * 100) if total_tickets > 0 else 0
        },
        "priority_breakdown": priority_breakdown,
        "performance_metrics": {
            "avg_response_time_hours": round(avg_response_time, 2) if avg_response_time else None,
            "avg_resolution_time_hours": round(avg_resolution_time, 2) if avg_resolution_time else None,
            "sla_compliance_rate": round(sla_compliance_rate, 2),
            "sla_breaches": sla_breaches
        },
        "team_performance": team_performance
    }


@router.get("/trends")
async def get_analytics_trends(
    days: int = Query(30, ge=7, le=365, description="Number of days to analyze"),
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(get_current_active_user)
):
    """Get support trends over time"""
    
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    # Daily ticket creation trends
    daily_tickets = (
        db.query(
            func.date(SupportTicket.created_at).label('date'),
            func.count(SupportTicket.id).label('created'),
            func.count(func.nullif(SupportTicket.resolved_at, None)).label('resolved')
        )
        .filter(SupportTicket.created_at >= start_date)
        .group_by(func.date(SupportTicket.created_at))
        .order_by(func.date(SupportTicket.created_at))
        .all()
    )
    
    trends = [
        {
            "date": day.isoformat(),
            "tickets_created": created,
            "tickets_resolved": resolved
        }
        for day, created, resolved in daily_tickets
    ]
    
    # Weekly aggregates if period is longer than 60 days
    if days > 60:
        weekly_tickets = (
            db.query(
                func.date_trunc('week', SupportTicket.created_at).label('week'),
                func.count(SupportTicket.id).label('created'),
                func.count(func.nullif(SupportTicket.resolved_at, None)).label('resolved')
            )
            .filter(SupportTicket.created_at >= start_date)
            .group_by(func.date_trunc('week', SupportTicket.created_at))
            .order_by(func.date_trunc('week', SupportTicket.created_at))
            .all()
        )
        
        trends = [
            {
                "date": week.date().isoformat(),
                "tickets_created": created,
                "tickets_resolved": resolved
            }
            for week, created, resolved in weekly_tickets
        ]
    
    return {
        "period": {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "days": days
        },
        "granularity": "weekly" if days > 60 else "daily",
        "trends": trends
    }


@router.get("/workload")
async def get_team_workload(
    db: Session = Depends(get_db),
    current_user: TeamMember = Depends(get_current_active_user)
):
    """Get current team workload distribution"""
    
    # Current open tickets by assignee
    workload = (
        db.query(
            TeamMember.id,
            TeamMember.full_name,
            func.count(SupportTicket.id).label('open_tickets'),
            func.count(func.nullif(SupportTicket.priority == TicketPriority.P0, False)).label('p0_tickets'),
            func.count(func.nullif(SupportTicket.priority == TicketPriority.P1, False)).label('p1_tickets')
        )
        .outerjoin(SupportTicket, and_(
            TeamMember.id == SupportTicket.assignee_id,
            SupportTicket.status.in_([TicketStatus.OPEN, TicketStatus.IN_PROGRESS])
        ))
        .filter(TeamMember.is_active == True)
        .group_by(TeamMember.id, TeamMember.full_name)
        .order_by(TeamMember.full_name)
        .all()
    )
    
    # Current on-call status
    now = datetime.utcnow()
    on_call_assignments = (
        db.query(RotationAssignment)
        .join(TeamMember)
        .filter(
            and_(
                RotationAssignment.start_date <= now,
                RotationAssignment.end_date >= now,
                RotationAssignment.is_active == True,
                TeamMember.is_active == True
            )
        )
        .all()
    )
    
    on_call_members = {
        assignment.team_member_id: {
            "is_primary": assignment.is_primary,
            "start_date": assignment.start_date.isoformat(),
            "end_date": assignment.end_date.isoformat()
        }
        for assignment in on_call_assignments
    }
    
    team_workload = [
        {
            "team_member_id": member_id,
            "name": name,
            "open_tickets": open_tickets,
            "high_priority_tickets": p0_tickets + p1_tickets,
            "p0_tickets": p0_tickets,
            "p1_tickets": p1_tickets,
            "on_call_status": on_call_members.get(member_id)
        }
        for member_id, name, open_tickets, p0_tickets, p1_tickets in workload
    ]
    
    return {
        "team_workload": team_workload,
        "summary": {
            "total_open_tickets": sum(member["open_tickets"] for member in team_workload),
            "total_high_priority": sum(member["high_priority_tickets"] for member in team_workload),
            "active_team_members": len(team_workload)
        }
    }