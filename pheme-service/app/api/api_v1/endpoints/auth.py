from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import structlog

from app.core.database import get_db
from app.core.auth import get_current_active_user
from app.db.models import TeamMember
from app.schemas.team import TeamMemberResponse

router = APIRouter()
logger = structlog.get_logger()


@router.get("/me", response_model=TeamMemberResponse)
async def get_current_user_info(
    current_user: TeamMember = Depends(get_current_active_user)
):
    """Get current user information"""
    return current_user


@router.post("/refresh")
async def refresh_token(
    current_user: TeamMember = Depends(get_current_active_user)
):
    """Refresh authentication token (handled by frontend with Keycloak)"""
    return {
        "message": "Token refresh should be handled by frontend with Keycloak",
        "user_id": current_user.id
    }