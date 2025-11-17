"""
Conversation context management for chatbot
"""
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from collections import defaultdict
import asyncio
import json


class ConversationManager:
    """Manages conversation context and history"""
    
    def __init__(
        self,
        max_context_length: int = 10,
        session_timeout: timedelta = timedelta(hours=24)
    ):
        self.max_context_length = max_context_length
        self.session_timeout = session_timeout
        self.sessions: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self.session_timestamps: Dict[str, datetime] = {}
        self._lock = asyncio.Lock()
    
    async def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Add a message to conversation history"""
        async with self._lock:
            message = {
                "role": role,
                "content": content,
                "timestamp": datetime.utcnow().isoformat(),
                "metadata": metadata or {}
            }
            
            self.sessions[session_id].append(message)
            self.session_timestamps[session_id] = datetime.utcnow()
            
            # Trim to max context length
            if len(self.sessions[session_id]) > self.max_context_length:
                self.sessions[session_id] = self.sessions[session_id][-self.max_context_length:]
    
    async def get_context(
        self,
        session_id: str,
        include_metadata: bool = False
    ) -> List[Dict[str, Any]]:
        """Get conversation context for a session"""
        async with self._lock:
            # Check if session exists
            if session_id not in self.sessions:
                return []
            
            # Check if session is expired
            if session_id in self.session_timestamps:
                last_activity = self.session_timestamps[session_id]
                if datetime.utcnow() - last_activity > self.session_timeout:
                    # Session expired, clear it
                    del self.sessions[session_id]
                    del self.session_timestamps[session_id]
                    return []
            
            # Return context
            context = self.sessions[session_id].copy()
            
            # Remove metadata if not requested
            if not include_metadata:
                for msg in context:
                    msg = {k: v for k, v in msg.items() if k != "metadata"}
            
            return context
    
    async def clear_session(self, session_id: str) -> None:
        """Clear a session's conversation history"""
        async with self._lock:
            if session_id in self.sessions:
                del self.sessions[session_id]
            if session_id in self.session_timestamps:
                del self.session_timestamps[session_id]
    
    async def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """Get summary of a conversation session"""
        context = await self.get_context(session_id)
        
        if not context:
            return {
                "session_id": session_id,
                "message_count": 0,
                "status": "empty_or_expired"
            }
        
        return {
            "session_id": session_id,
            "message_count": len(context),
            "first_message": context[0]["timestamp"] if context else None,
            "last_message": context[-1]["timestamp"] if context else None,
            "status": "active"
        }
    
    async def export_session(self, session_id: str) -> str:
        """Export session as JSON string"""
        context = await self.get_context(session_id, include_metadata=True)
        return json.dumps(context, indent=2)
    
    async def import_session(self, session_id: str, context_json: str) -> None:
        """Import session from JSON string"""
        async with self._lock:
            context = json.loads(context_json)
            self.sessions[session_id] = context
            self.session_timestamps[session_id] = datetime.utcnow()
    
    async def cleanup_expired_sessions(self) -> int:
        """Remove expired sessions"""
        async with self._lock:
            expired = []
            now = datetime.utcnow()
            
            for session_id, last_activity in self.session_timestamps.items():
                if now - last_activity > self.session_timeout:
                    expired.append(session_id)
            
            for session_id in expired:
                del self.sessions[session_id]
                del self.session_timestamps[session_id]
            
            return len(expired)