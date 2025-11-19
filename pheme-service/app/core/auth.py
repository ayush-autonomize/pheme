from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from sqlalchemy.orm import Session
import httpx
import structlog
from typing import Optional, Dict, Any
from functools import lru_cache

from app.core.config import settings
from app.core.database import get_db
from app.db.models import TeamMember
from app.schemas.team import TeamMemberResponse

logger = structlog.get_logger()

security = HTTPBearer()


class AuthenticationError(Exception):
    pass


class AuthorizationError(Exception):
    pass


@lru_cache()
def get_keycloak_public_key() -> str:
    """Get Keycloak's public key for JWT verification (cached)"""
    try:
        url = f"{settings.KEYCLOAK_SERVER_URL}/realms/{settings.KEYCLOAK_REALM}"
        with httpx.Client() as client:
            response = client.get(url)
            response.raise_for_status()
            realm_info = response.json()
            return f"-----BEGIN PUBLIC KEY-----\n{realm_info['public_key']}\n-----END PUBLIC KEY-----"
    except Exception as e:
        logger.error("Failed to fetch Keycloak public key", error=str(e))
        raise AuthenticationError("Failed to fetch authentication configuration")


def verify_token(token: str) -> Dict[str, Any]:
    """Verify JWT token against Keycloak"""
    try:
        # Get public key
        public_key = get_keycloak_public_key()
        
        # Verify and decode token
        payload = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            audience=settings.KEYCLOAK_CLIENT_ID,
            issuer=f"{settings.KEYCLOAK_SERVER_URL}/realms/{settings.KEYCLOAK_REALM}"
        )
        
        return payload
    
    except JWTError as e:
        logger.warning("Invalid JWT token", error=str(e))
        raise AuthenticationError("Invalid authentication token")
    except Exception as e:
        logger.error("Token verification failed", error=str(e))
        raise AuthenticationError("Authentication verification failed")


def get_current_user_from_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> TeamMember:
    """Extract current user from JWT token"""
    try:
        # Verify token
        payload = verify_token(credentials.credentials)
        
        # Extract user info
        keycloak_user_id = payload.get("sub")
        if not keycloak_user_id:
            raise AuthenticationError("Invalid token: missing user ID")
        
        # Find user in database
        user = db.query(TeamMember).filter(
            TeamMember.keycloak_user_id == keycloak_user_id,
            TeamMember.is_active == True
        ).first()
        
        if not user:
            # Auto-create user if they don't exist but have valid token
            email = payload.get("email")
            name = payload.get("name") or payload.get("preferred_username", "Unknown User")
            
            if email:
                user = TeamMember(
                    keycloak_user_id=keycloak_user_id,
                    email=email,
                    full_name=name
                )
                db.add(user)
                db.commit()
                db.refresh(user)
                logger.info("Auto-created user from Keycloak", user_id=keycloak_user_id, email=email)
            else:
                raise AuthenticationError("User not found and insufficient info to auto-create")
        
        return user
        
    except AuthenticationError:
        raise
    except Exception as e:
        logger.error("Failed to get current user", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_current_active_user(
    current_user: TeamMember = Depends(get_current_user_from_token)
) -> TeamMember:
    """Get current active user (wrapper for additional checks)"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user"
        )
    return current_user


def require_role(*required_roles: str):
    """Decorator to require specific roles"""
    def role_checker(current_user: TeamMember = Depends(get_current_active_user)) -> TeamMember:
        if current_user.role.value not in required_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required role: {' or '.join(required_roles)}"
            )
        return current_user
    return role_checker


# Common role dependencies
require_admin = require_role("admin")
require_support_agent = require_role("admin", "support_agent")
require_any_role = require_role("admin", "support_agent", "viewer")

# Aliases for backward compatibility
get_current_user = get_current_active_user