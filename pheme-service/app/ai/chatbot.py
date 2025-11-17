"""
AI-powered chatbot for Pheme support system
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio
import json
import re
import structlog

from app.ai.knowledge_engine import KnowledgeEngine
from app.ai.mcp_tools import MCPToolManager
from app.ai.conversation_manager import ConversationManager

logger = structlog.get_logger()


class PhemeChatbot:
    """AI chatbot with RAG and tool execution capabilities"""
    
    def __init__(
        self,
        knowledge_engine: Optional[KnowledgeEngine] = None,
        tool_manager: Optional[MCPToolManager] = None,
        conversation_manager: Optional[ConversationManager] = None,
        llm_client: Optional[Any] = None
    ):
        self.knowledge_engine = knowledge_engine or KnowledgeEngine()
        self.tool_manager = tool_manager or MCPToolManager()
        self.conversation_manager = conversation_manager or ConversationManager()
        self.llm_client = llm_client or self._init_llm_client()
    
    def _init_llm_client(self):
        """Initialize LLM client (mock for now)"""
        # In production, use OpenAI, Anthropic, etc.
        class MockLLMClient:
            async def generate(
                self,
                messages: List[Dict[str, str]],
                temperature: float = 0.7
            ) -> str:
                # Mock response generation
                last_message = messages[-1]["content"] if messages else ""
                
                if "deploy" in last_message.lower():
                    return "To deploy Genesis platform, you need Docker and Kubernetes. First, ensure Docker is installed and running. Then set up a Kubernetes cluster..."
                elif "create" in last_message.lower() and "ticket" in last_message.lower():
                    return "I'll create a support ticket for you. Based on your description, this seems to be a high-priority issue."
                elif "hello" in last_message.lower() or "hi" in last_message.lower():
                    return "Hello! I'm the Pheme AI assistant. I can help you with platform documentation, create support tickets, search for similar issues, and answer questions about the Genesis platform. How can I assist you today?"
                else:
                    return "I can help you with that. Let me search for relevant information in our knowledge base."
        
        return MockLLMClient()
    
    async def process_message(
        self,
        message: str,
        session_id: str,
        user_metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Process user message and generate response"""
        try:
            # Add message to conversation history
            await self.conversation_manager.add_message(
                session_id,
                "user",
                message,
                user_metadata
            )
            
            # Get conversation context
            context = await self.conversation_manager.get_context(session_id)
            
            # Detect intent
            intent = await self._detect_intent(message)
            
            # Handle based on intent
            if intent.get("intent") == "create_ticket":
                response = await self._handle_ticket_creation(intent.get("entities", {}))
            elif intent.get("intent") == "search_knowledge":
                response = await self._handle_knowledge_search(message)
            elif intent.get("intent") == "search_tickets":
                response = await self._handle_ticket_search(message)
            else:
                response = await self._handle_general_query(message, context)
            
            # Add response to conversation history
            await self.conversation_manager.add_message(
                session_id,
                "assistant",
                response.get("message", ""),
                {"intent": intent}
            )
            
            # Add context flag
            response["context_used"] = len(context) > 0
            
            return response
            
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            return {
                "message": "I encountered an error processing your request. Please try again.",
                "error": str(e)
            }
    
    async def _detect_intent(self, message: str) -> Dict[str, Any]:
        """Detect user intent from message"""
        message_lower = message.lower()
        
        # Ticket creation patterns
        if any(word in message_lower for word in ["create ticket", "new ticket", "report issue", "file bug"]):
            # Extract entities
            entities = {
                "title": self._extract_title(message),
                "priority": self._extract_priority(message),
                "category": self._extract_category(message)
            }
            return {"intent": "create_ticket", "entities": entities}
        
        # Knowledge search patterns
        elif any(word in message_lower for word in ["how to", "what is", "explain", "documentation"]):
            return {"intent": "search_knowledge"}
        
        # Ticket search patterns
        elif any(word in message_lower for word in ["find ticket", "search ticket", "similar issues"]):
            return {"intent": "search_tickets"}
        
        # Tool execution patterns
        elif "update ticket" in message_lower or "change status" in message_lower:
            return {"intent": "update_ticket"}
        
        # Default to general query
        return {"intent": "general"}
    
    def _extract_title(self, message: str) -> str:
        """Extract title from message"""
        # Look for quoted text
        match = re.search(r'"([^"]+)"', message)
        if match:
            return match.group(1)
        
        # Look for text after keywords
        patterns = [
            r"create (?:a )?ticket (?:for |about )?(.+)",
            r"report (?:an? )?issue (?:with |about )?(.+)",
            r"file (?:a )?bug (?:for |about )?(.+)"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, message.lower())
            if match:
                return match.group(1).strip()
        
        # Default to truncated message
        return message[:100]
    
    def _extract_priority(self, message: str) -> str:
        """Extract priority from message"""
        message_lower = message.lower()
        
        if any(word in message_lower for word in ["critical", "urgent", "emergency", "p0"]):
            return "P0"
        elif any(word in message_lower for word in ["high", "important", "p1"]):
            return "P1"
        elif any(word in message_lower for word in ["low", "minor", "p3"]):
            return "P3"
        else:
            return "P2"  # Default to normal priority
    
    def _extract_category(self, message: str) -> str:
        """Extract category from message"""
        message_lower = message.lower()
        
        if any(word in message_lower for word in ["bug", "error", "broken", "fix"]):
            return "bug"
        elif any(word in message_lower for word in ["feature", "enhancement", "add", "new"]):
            return "feature_request"
        elif any(word in message_lower for word in ["incident", "outage", "down"]):
            return "incident"
        else:
            return "question"
    
    async def _handle_ticket_creation(self, entities: Dict[str, Any]) -> Dict[str, Any]:
        """Handle ticket creation intent"""
        # Use MCP tool to create ticket
        tool_result = await self.tool_manager.execute_tool(
            "create_ticket",
            {
                "title": entities.get("title", "New support request"),
                "description": entities.get("description", entities.get("title", "")),
                "priority": entities.get("priority", "P2"),
                "category": entities.get("category", "question"),
                "notify_slack": True
            }
        )
        
        if tool_result.get("success"):
            message = f"I've created ticket {tool_result['ticket_number']} for you. It's due by {tool_result.get('due_at', 'N/A')}."
            if tool_result.get("slack_notified"):
                message += " The team has been notified via Slack."
        else:
            message = f"I couldn't create the ticket: {tool_result.get('error', 'Unknown error')}"
        
        return {
            "message": message,
            "tool_used": "create_ticket",
            "tool_result": tool_result
        }
    
    async def _handle_knowledge_search(self, query: str) -> Dict[str, Any]:
        """Handle knowledge search intent"""
        # Search knowledge base
        results = await self.knowledge_engine.search(query, k=3)
        
        if results:
            # Generate response with context
            context = "\n\n".join([r["content"] for r in results])
            messages = [
                {"role": "system", "content": "You are a helpful support assistant. Answer based on the provided context."},
                {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {query}"}
            ]
            
            response = await self._generate_response(messages)
            
            return {
                "message": response,
                "sources": results
            }
        else:
            return {
                "message": "I couldn't find specific information about that. Could you provide more details?",
                "sources": []
            }
    
    async def _handle_ticket_search(self, query: str) -> Dict[str, Any]:
        """Handle ticket search intent"""
        # Find similar tickets
        similar_tickets = await self.knowledge_engine.find_similar_tickets(query)
        
        if similar_tickets:
            message = "I found these similar tickets:\n"
            for ticket in similar_tickets[:3]:
                message += f"- {ticket['ticket_number']}: {ticket['title']} (similarity: {ticket['similarity']:.0%})\n"
            
            return {
                "message": message,
                "similar_tickets": similar_tickets
            }
        else:
            return {
                "message": "I couldn't find any similar tickets.",
                "similar_tickets": []
            }
    
    async def _handle_general_query(
        self,
        query: str,
        context: List[Dict[str, str]]
    ) -> Dict[str, Any]:
        """Handle general queries"""
        # Search knowledge base for context
        kb_results = await self.knowledge_engine.search(query, k=3)
        
        # Build message context
        messages = [
            {"role": "system", "content": "You are Pheme AI, a helpful support assistant for the Genesis platform."}
        ]
        
        # Add conversation context
        for msg in context[-4:]:  # Last 4 messages
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
        
        # Add current query with knowledge base context
        if kb_results:
            kb_context = "\n".join([r["content"] for r in kb_results[:2]])
            messages.append({
                "role": "user",
                "content": f"Relevant information:\n{kb_context}\n\nUser query: {query}"
            })
        else:
            messages.append({
                "role": "user",
                "content": query
            })
        
        # Generate response
        response = await self._generate_response(messages)
        
        result = {
            "message": response
        }
        
        if kb_results:
            result["sources"] = kb_results
        
        # Check for similar tickets
        similar_tickets = await self.knowledge_engine.find_similar_tickets(query)
        if similar_tickets:
            result["similar_tickets"] = similar_tickets
        
        return result
    
    async def _generate_response(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7
    ) -> str:
        """Generate response using LLM"""
        try:
            response = await self.llm_client.generate(messages, temperature)
            return response
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return "I'm having trouble generating a response. Please try again."
    
    async def search_knowledge(self, query: str) -> List[Dict[str, Any]]:
        """Direct knowledge search"""
        return await self.knowledge_engine.search(query)
    
    async def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """Get summary of a chat session"""
        return await self.conversation_manager.get_session_summary(session_id)
    
    async def clear_session(self, session_id: str) -> None:
        """Clear a chat session"""
        await self.conversation_manager.clear_session(session_id)
    
    async def export_session(self, session_id: str) -> str:
        """Export session as JSON"""
        return await self.conversation_manager.export_session(session_id)
    
    async def get_available_tools(self) -> List[Dict[str, Any]]:
        """Get list of available MCP tools"""
        return await self.tool_manager.list_tools()