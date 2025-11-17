from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
import structlog
import hmac
import hashlib
import time
from typing import Dict, Any

from app.core.database import get_db
from app.core.config import settings
from app.services.slack_service import SlackService

router = APIRouter()
logger = structlog.get_logger()


def verify_slack_signature(request_body: bytes, timestamp: str, signature: str) -> bool:
    """Verify Slack request signature"""
    if not settings.SLACK_SIGNING_SECRET:
        logger.warning("Slack signing secret not configured")
        return True  # Skip verification in development
    
    # Check timestamp to prevent replay attacks
    if abs(time.time() - int(timestamp)) > 60 * 5:  # 5 minutes
        return False
    
    # Create signature
    sig_basestring = f"v0:{timestamp}:{request_body.decode('utf-8')}"
    expected_signature = 'v0=' + hmac.new(
        settings.SLACK_SIGNING_SECRET.encode(),
        sig_basestring.encode(),
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(expected_signature, signature)


@router.post("/commands")
async def handle_slack_commands(
    request: Request,
    db: Session = Depends(get_db)
):
    """Handle Slack slash commands"""
    
    # Get request body and headers
    body = await request.body()
    timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
    signature = request.headers.get("X-Slack-Signature", "")
    
    # Verify signature
    if not verify_slack_signature(body, timestamp, signature):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid signature"
        )
    
    try:
        # Parse form data
        form_data = {}
        for pair in body.decode().split('&'):
            if '=' in pair:
                key, value = pair.split('=', 1)
                form_data[key] = value.replace('+', ' ')
        
        # Initialize Slack service
        slack_service = SlackService(db)
        
        # Handle command
        response = await slack_service.handle_slash_command(form_data)
        
        logger.info(
            "Slack command handled",
            command=form_data.get("command"),
            user_id=form_data.get("user_id"),
            text=form_data.get("text")
        )
        
        return response
        
    except Exception as e:
        logger.error("Failed to handle Slack command", error=str(e))
        return {
            "response_type": "ephemeral",
            "text": "❌ An error occurred while processing your command. Please try again."
        }


@router.post("/interactions")
async def handle_slack_interactions(
    request: Request,
    db: Session = Depends(get_db)
):
    """Handle Slack interactive components (buttons, etc.)"""
    
    # Get request body and headers
    body = await request.body()
    timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
    signature = request.headers.get("X-Slack-Signature", "")
    
    # Verify signature
    if not verify_slack_signature(body, timestamp, signature):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid signature"
        )
    
    try:
        import json
        import urllib.parse
        
        # Parse form data
        form_data = {}
        for pair in body.decode().split('&'):
            if '=' in pair:
                key, value = pair.split('=', 1)
                form_data[key] = urllib.parse.unquote_plus(value)
        
        # Parse payload
        payload = json.loads(form_data.get("payload", "{}"))
        
        # Initialize Slack service
        slack_service = SlackService(db)
        
        # Handle interaction
        response = await slack_service.handle_button_interaction(payload)
        
        if response:
            logger.info(
                "Slack interaction handled",
                action_type=payload.get("type"),
                user_id=payload.get("user", {}).get("id")
            )
            return response
        else:
            return JSONResponse(content={}, status_code=200)
            
    except Exception as e:
        logger.error("Failed to handle Slack interaction", error=str(e))
        return {
            "response_type": "ephemeral",
            "text": "❌ An error occurred while processing your interaction. Please try again."
        }


@router.post("/events")
async def handle_slack_events(
    request: Request,
    db: Session = Depends(get_db)
):
    """Handle Slack Events API"""
    
    # Get request body and headers
    body = await request.body()
    timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
    signature = request.headers.get("X-Slack-Signature", "")
    
    # Verify signature
    if not verify_slack_signature(body, timestamp, signature):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid signature"
        )
    
    try:
        import json
        
        # Parse JSON payload
        payload = json.loads(body.decode())
        
        # Handle URL verification for Events API setup
        if payload.get("type") == "url_verification":
            return {"challenge": payload.get("challenge")}
        
        # Handle events
        event = payload.get("event", {})
        event_type = event.get("type")
        
        logger.info(
            "Slack event received",
            event_type=event_type,
            team_id=payload.get("team_id")
        )
        
        # Add event handling logic here as needed
        # For example: handle app mentions, direct messages, etc.
        
        return JSONResponse(content={}, status_code=200)
        
    except Exception as e:
        logger.error("Failed to handle Slack event", error=str(e))
        return JSONResponse(content={}, status_code=200)


@router.get("/install")
async def slack_app_install():
    """Slack app installation endpoint"""
    
    if not settings.KEYCLOAK_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Slack app not configured"
        )
    
    # Redirect to Slack OAuth
    oauth_url = (
        f"https://slack.com/oauth/v2/authorize"
        f"?client_id={settings.KEYCLOAK_CLIENT_ID}"
        f"&scope=commands,chat:write,users:read"
        f"&redirect_uri=https://pheme.autonomize.ai/api/v1/slack/oauth"
    )
    
    return {"oauth_url": oauth_url}


@router.get("/oauth")
async def slack_oauth_callback(
    code: str,
    state: str = None,
    error: str = None
):
    """Handle Slack OAuth callback"""
    
    if error:
        logger.error("Slack OAuth error", error=error)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"OAuth error: {error}"
        )
    
    try:
        # Exchange code for access token
        # This would normally store the token securely
        logger.info("Slack OAuth successful", code=code[:10] + "...")
        
        return {
            "message": "Slack app installed successfully!",
            "redirect_url": "https://pheme.autonomize.ai/dashboard"
        }
        
    except Exception as e:
        logger.error("Failed to complete Slack OAuth", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to complete installation"
        )