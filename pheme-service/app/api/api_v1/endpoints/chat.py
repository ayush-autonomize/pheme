"""
WebSocket chat endpoint for AI chatbot
"""
from typing import Dict, Any, Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
import json
import structlog
import asyncio
from datetime import datetime

from app.core.database import get_db
from app.ai.chatbot import PhemeChatbot
from app.ai.mcp_tools import MCPToolManager
from app.core.auth import get_current_user

logger = structlog.get_logger()

router = APIRouter()

# Active WebSocket connections
active_connections: Dict[str, WebSocket] = {}

# Chatbot instance (singleton)
_chatbot_instance: Optional[PhemeChatbot] = None


def get_chatbot(db: AsyncSession) -> PhemeChatbot:
    """Get or create chatbot instance"""
    global _chatbot_instance
    if _chatbot_instance is None:
        tool_manager = MCPToolManager(db_session=db)
        _chatbot_instance = PhemeChatbot(tool_manager=tool_manager)
    return _chatbot_instance


class ConnectionManager:
    """Manages WebSocket connections"""
    
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.user_sessions: Dict[str, str] = {}  # user_id -> session_id
    
    async def connect(self, websocket: WebSocket, user_id: str, session_id: str):
        """Accept and register connection"""
        await websocket.accept()
        self.active_connections[session_id] = websocket
        self.user_sessions[user_id] = session_id
        logger.info(f"User {user_id} connected with session {session_id}")
    
    def disconnect(self, session_id: str):
        """Remove connection"""
        if session_id in self.active_connections:
            del self.active_connections[session_id]
            # Find and remove user session
            for user_id, sid in list(self.user_sessions.items()):
                if sid == session_id:
                    del self.user_sessions[user_id]
                    logger.info(f"User {user_id} disconnected from session {session_id}")
                    break
    
    async def send_message(self, session_id: str, message: Dict[str, Any]):
        """Send message to specific connection"""
        if session_id in self.active_connections:
            websocket = self.active_connections[session_id]
            await websocket.send_json(message)
    
    async def broadcast(self, message: Dict[str, Any]):
        """Broadcast message to all connections"""
        for session_id, websocket in self.active_connections.items():
            try:
                await websocket.send_json(message)
            except Exception as e:
                logger.error(f"Error broadcasting to session {session_id}: {e}")


# Global connection manager
connection_manager = ConnectionManager()


@router.websocket("/ws/chat/{session_id}")
async def websocket_chat(
    websocket: WebSocket,
    session_id: str,
    db: AsyncSession = Depends(get_db)
):
    """WebSocket endpoint for chat"""
    user_id = "anonymous"  # In production, get from auth token
    
    try:
        # Connect
        await connection_manager.connect(websocket, user_id, session_id)
        
        # Get chatbot instance
        chatbot = get_chatbot(db)
        
        # Send welcome message
        await connection_manager.send_message(session_id, {
            "type": "system",
            "message": "Connected to Pheme AI Assistant. How can I help you today?",
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Listen for messages
        while True:
            try:
                # Receive message
                data = await websocket.receive_json()
                
                # Handle different message types
                if data.get("type") == "message":
                    await handle_chat_message(session_id, data, chatbot, db)
                
                elif data.get("type") == "typing":
                    # Broadcast typing indicator
                    await connection_manager.send_message(session_id, {
                        "type": "typing",
                        "user": user_id,
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                elif data.get("type") == "command":
                    await handle_command(session_id, data, chatbot)
                
                elif data.get("type") == "ping":
                    # Respond to ping
                    await connection_manager.send_message(session_id, {
                        "type": "pong",
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
            except WebSocketDisconnect:
                break
            except json.JSONDecodeError:
                await connection_manager.send_message(session_id, {
                    "type": "error",
                    "message": "Invalid JSON format",
                    "timestamp": datetime.utcnow().isoformat()
                })
            except Exception as e:
                logger.error(f"Error handling message: {e}")
                await connection_manager.send_message(session_id, {
                    "type": "error",
                    "message": "An error occurred processing your message",
                    "timestamp": datetime.utcnow().isoformat()
                })
    
    finally:
        # Disconnect
        connection_manager.disconnect(session_id)


async def handle_chat_message(
    session_id: str,
    data: Dict[str, Any],
    chatbot: PhemeChatbot,
    db: AsyncSession
):
    """Handle chat message"""
    try:
        message = data.get("message", "")
        
        # Send typing indicator
        await connection_manager.send_message(session_id, {
            "type": "typing_start",
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Process message with chatbot
        response = await chatbot.process_message(
            message,
            session_id,
            user_metadata=data.get("metadata", {})
        )
        
        # Stop typing indicator
        await connection_manager.send_message(session_id, {
            "type": "typing_stop",
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Send response
        await connection_manager.send_message(session_id, {
            "type": "message",
            "message": response.get("message"),
            "sources": response.get("sources", []),
            "similar_tickets": response.get("similar_tickets", []),
            "tool_used": response.get("tool_used"),
            "tool_result": response.get("tool_result"),
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # If a ticket was created, send notification
        if response.get("tool_used") == "create_ticket" and response.get("tool_result", {}).get("success"):
            await connection_manager.send_message(session_id, {
                "type": "notification",
                "title": "Ticket Created",
                "message": f"Ticket {response['tool_result']['ticket_number']} has been created",
                "level": "success",
                "timestamp": datetime.utcnow().isoformat()
            })
        
    except Exception as e:
        logger.error(f"Error handling chat message: {e}")
        await connection_manager.send_message(session_id, {
            "type": "error",
            "message": "Failed to process message",
            "timestamp": datetime.utcnow().isoformat()
        })


async def handle_command(
    session_id: str,
    data: Dict[str, Any],
    chatbot: PhemeChatbot
):
    """Handle chat commands"""
    command = data.get("command")
    
    if command == "clear":
        # Clear session
        await chatbot.clear_session(session_id)
        await connection_manager.send_message(session_id, {
            "type": "system",
            "message": "Session cleared",
            "timestamp": datetime.utcnow().isoformat()
        })
    
    elif command == "export":
        # Export session
        export_data = await chatbot.export_session(session_id)
        await connection_manager.send_message(session_id, {
            "type": "export",
            "data": export_data,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    elif command == "tools":
        # List available tools
        tools = await chatbot.get_available_tools()
        await connection_manager.send_message(session_id, {
            "type": "tools",
            "tools": tools,
            "timestamp": datetime.utcnow().isoformat()
        })
    
    elif command == "help":
        # Send help message
        help_text = """
        Available commands:
        - /clear - Clear conversation history
        - /export - Export conversation as JSON
        - /tools - List available AI tools
        - /help - Show this help message
        
        You can ask me to:
        - Search documentation
        - Create support tickets
        - Find similar issues
        - Answer questions about the platform
        """
        await connection_manager.send_message(session_id, {
            "type": "system",
            "message": help_text.strip(),
            "timestamp": datetime.utcnow().isoformat()
        })
    
    else:
        await connection_manager.send_message(session_id, {
            "type": "error",
            "message": f"Unknown command: {command}",
            "timestamp": datetime.utcnow().isoformat()
        })


@router.post("/chat/message")
async def send_chat_message(
    request: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """REST endpoint for sending chat messages (non-WebSocket)"""
    try:
        session_id = request.get("session_id", f"rest_{current_user['id']}")
        message = request.get("message")
        
        if not message:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message is required"
            )
        
        # Get chatbot
        chatbot = get_chatbot(db)
        
        # Process message
        response = await chatbot.process_message(
            message,
            session_id,
            user_metadata={"user_id": current_user["id"]}
        )
        
        return {
            "success": True,
            "response": response
        }
        
    except Exception as e:
        logger.error(f"Error processing chat message: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process message"
        )


@router.get("/chat/session/{session_id}")
async def get_session_info(
    session_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get session information"""
    try:
        chatbot = _chatbot_instance
        if not chatbot:
            return {
                "session_id": session_id,
                "status": "not_initialized"
            }
        
        summary = await chatbot.get_session_summary(session_id)
        return summary
        
    except Exception as e:
        logger.error(f"Error getting session info: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get session information"
        )


@router.delete("/chat/session/{session_id}")
async def clear_session(
    session_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Clear a chat session"""
    try:
        chatbot = _chatbot_instance
        if chatbot:
            await chatbot.clear_session(session_id)
        
        return {
            "success": True,
            "message": "Session cleared"
        }
        
    except Exception as e:
        logger.error(f"Error clearing session: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to clear session"
        )