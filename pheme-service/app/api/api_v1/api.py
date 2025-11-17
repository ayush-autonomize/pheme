from fastapi import APIRouter

from app.api.api_v1.endpoints import tickets, rotations, team, auth, analytics, slack, chat

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(tickets.router, prefix="/tickets", tags=["tickets"])
api_router.include_router(rotations.router, prefix="/rotations", tags=["rotations"])
api_router.include_router(team.router, prefix="/team", tags=["team"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(slack.router, prefix="/slack", tags=["slack"])
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])