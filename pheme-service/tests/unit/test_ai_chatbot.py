"""
Unit tests for AI chatbot functionality
Following TDD approach - tests written first
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from datetime import datetime
import json

from app.ai.chatbot import PhemeChatbot
from app.ai.knowledge_engine import KnowledgeEngine
from app.ai.mcp_tools import MCPToolManager
from app.ai.conversation_manager import ConversationManager
from app.db.models import SupportTicket, KnowledgeBaseArticle


class TestPhemeChatbot:
    """Test AI chatbot core functionality"""
    
    @pytest.mark.asyncio
    async def test_chatbot_initialization(self):
        """Test chatbot initialization with components"""
        # Arrange
        mock_knowledge_engine = Mock(spec=KnowledgeEngine)
        mock_tool_manager = Mock(spec=MCPToolManager)
        mock_conversation_manager = Mock(spec=ConversationManager)
        
        # Act
        chatbot = PhemeChatbot(
            knowledge_engine=mock_knowledge_engine,
            tool_manager=mock_tool_manager,
            conversation_manager=mock_conversation_manager
        )
        
        # Assert
        assert chatbot.knowledge_engine == mock_knowledge_engine
        assert chatbot.tool_manager == mock_tool_manager
        assert chatbot.conversation_manager == mock_conversation_manager
    
    @pytest.mark.asyncio
    async def test_process_user_message(self):
        """Test processing user message with RAG"""
        # Arrange
        chatbot = PhemeChatbot()
        user_message = "How do I deploy the Genesis platform?"
        session_id = "session-123"
        
        # Mock knowledge retrieval
        mock_docs = [
            {
                "content": "Genesis deployment requires Docker and Kubernetes...",
                "source": "deployment_guide.md",
                "relevance": 0.95
            }
        ]
        chatbot.knowledge_engine.search = AsyncMock(return_value=mock_docs)
        
        # Mock LLM response
        chatbot._generate_response = AsyncMock(
            return_value="To deploy Genesis platform, you need Docker and Kubernetes..."
        )
        
        # Act
        response = await chatbot.process_message(user_message, session_id)
        
        # Assert
        assert response["message"] is not None
        assert "Docker" in response["message"]
        assert response["sources"] == mock_docs
        chatbot.knowledge_engine.search.assert_called_once_with(user_message)
    
    @pytest.mark.asyncio
    async def test_tool_execution_create_ticket(self):
        """Test executing MCP tool to create ticket"""
        # Arrange
        chatbot = PhemeChatbot()
        user_message = "Create a ticket for database connection issue"
        session_id = "session-456"
        
        # Mock intent detection
        chatbot._detect_intent = AsyncMock(return_value={
            "intent": "create_ticket",
            "entities": {
                "title": "Database connection issue",
                "priority": "P1",
                "category": "incident"
            }
        })
        
        # Mock tool execution
        chatbot.tool_manager.execute_tool = AsyncMock(return_value={
            "success": True,
            "ticket_id": 123,
            "ticket_number": "PHM-123"
        })
        
        # Act
        response = await chatbot.process_message(user_message, session_id)
        
        # Assert
        assert response["tool_used"] == "create_ticket"
        assert response["tool_result"]["success"] is True
        assert response["tool_result"]["ticket_number"] == "PHM-123"
        chatbot.tool_manager.execute_tool.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_conversation_context_management(self):
        """Test maintaining conversation context"""
        # Arrange
        chatbot = PhemeChatbot()
        session_id = "session-789"
        
        # First message
        await chatbot.process_message("What is Genesis?", session_id)
        
        # Mock conversation history
        chatbot.conversation_manager.get_context = AsyncMock(return_value=[
            {"role": "user", "content": "What is Genesis?"},
            {"role": "assistant", "content": "Genesis is an AI platform..."}
        ])
        
        # Second message with context
        response = await chatbot.process_message("How do I install it?", session_id)
        
        # Assert context was used
        chatbot.conversation_manager.get_context.assert_called_with(session_id)
        assert response["context_used"] is True
    
    @pytest.mark.asyncio
    async def test_search_knowledge_base(self):
        """Test searching knowledge base for answers"""
        # Arrange
        chatbot = PhemeChatbot()
        query = "How to configure Kafka batch size?"
        
        # Mock knowledge search
        chatbot.knowledge_engine.search = AsyncMock(return_value=[
            {
                "content": "Set KAFKA_BATCH_SIZE=100 for optimal performance",
                "source": "kafka_config.md",
                "relevance": 0.98
            }
        ])
        
        # Act
        results = await chatbot.search_knowledge(query)
        
        # Assert
        assert len(results) == 1
        assert "KAFKA_BATCH_SIZE" in results[0]["content"]
        assert results[0]["relevance"] > 0.9
    
    @pytest.mark.asyncio
    async def test_suggest_similar_tickets(self):
        """Test suggesting similar tickets"""
        # Arrange
        chatbot = PhemeChatbot()
        user_message = "Having issues with document processing speed"
        
        # Mock similar ticket search
        chatbot.knowledge_engine.find_similar_tickets = AsyncMock(return_value=[
            {
                "ticket_number": "PHM-100",
                "title": "Slow document processing",
                "similarity": 0.92
            },
            {
                "ticket_number": "PHM-087",
                "title": "Performance issues with OCR",
                "similarity": 0.85
            }
        ])
        
        # Act
        response = await chatbot.process_message(user_message, "session-001")
        
        # Assert
        assert "similar_tickets" in response
        assert len(response["similar_tickets"]) == 2
        assert response["similar_tickets"][0]["ticket_number"] == "PHM-100"


class TestKnowledgeEngine:
    """Test knowledge retrieval and indexing"""
    
    @pytest.mark.asyncio
    async def test_index_documentation(self):
        """Test indexing platform documentation"""
        # Arrange
        knowledge_engine = KnowledgeEngine()
        docs = [
            {
                "content": "Genesis uses Kafka for message queueing",
                "source": "architecture.md",
                "type": "documentation"
            }
        ]
        
        # Act
        result = await knowledge_engine.index_documents(docs)
        
        # Assert
        assert result["indexed"] == 1
        assert result["success"] is True
    
    @pytest.mark.asyncio
    async def test_index_rca_documents(self):
        """Test indexing RCA documents"""
        # Arrange
        knowledge_engine = KnowledgeEngine()
        rca_doc = {
            "incident_id": "INC-001",
            "title": "Database Connection Pool Exhaustion",
            "root_cause": "Improper connection closing",
            "resolution": "Implemented connection pooling with proper cleanup",
            "lessons_learned": ["Always use context managers", "Monitor pool metrics"]
        }
        
        # Act
        result = await knowledge_engine.index_rca(rca_doc)
        
        # Assert
        assert result["success"] is True
        assert result["document_id"] is not None
    
    @pytest.mark.asyncio
    async def test_semantic_search(self):
        """Test semantic search with embeddings"""
        # Arrange
        knowledge_engine = KnowledgeEngine()
        
        # Mock vector search
        knowledge_engine.vector_store.similarity_search = AsyncMock(return_value=[
            {
                "content": "To scale Genesis, increase PARALLEL_WORKERS",
                "metadata": {"source": "scaling.md"},
                "score": 0.95
            }
        ])
        
        # Act
        results = await knowledge_engine.search("How to scale Genesis?", k=5)
        
        # Assert
        assert len(results) > 0
        assert "PARALLEL_WORKERS" in results[0]["content"]
        assert results[0]["score"] > 0.9
    
    @pytest.mark.asyncio
    async def test_hybrid_search(self):
        """Test hybrid search (keyword + semantic)"""
        # Arrange
        knowledge_engine = KnowledgeEngine()
        query = "Kafka batch size configuration"
        
        # Mock both search types
        knowledge_engine.keyword_search = AsyncMock(return_value=[
            {"content": "KAFKA_BATCH_SIZE=100", "source": "config.md", "score": 1.0}
        ])
        knowledge_engine.semantic_search = AsyncMock(return_value=[
            {"content": "Batch processing improves throughput", "source": "guide.md", "score": 0.8}
        ])
        
        # Act
        results = await knowledge_engine.hybrid_search(query)
        
        # Assert
        assert len(results) == 2
        assert any("KAFKA_BATCH_SIZE" in r["content"] for r in results)
        assert any("throughput" in r["content"] for r in results)


class TestMCPToolManager:
    """Test MCP tool integration"""
    
    @pytest.mark.asyncio
    async def test_list_available_tools(self):
        """Test listing available MCP tools"""
        # Arrange
        tool_manager = MCPToolManager()
        
        # Act
        tools = await tool_manager.list_tools()
        
        # Assert
        assert len(tools) > 0
        assert "create_ticket" in [t["name"] for t in tools]
        assert "search_tickets" in [t["name"] for t in tools]
        assert "update_ticket_status" in [t["name"] for t in tools]
    
    @pytest.mark.asyncio
    async def test_execute_create_ticket_tool(self, async_test_db):
        """Test executing create ticket tool"""
        # Arrange
        tool_manager = MCPToolManager(db_session=async_test_db)
        tool_params = {
            "title": "Test Issue",
            "description": "Test description",
            "priority": "P2",
            "category": "question"
        }
        
        # Act
        result = await tool_manager.execute_tool("create_ticket", tool_params)
        
        # Assert
        assert result["success"] is True
        assert "ticket_id" in result
        assert "ticket_number" in result
    
    @pytest.mark.asyncio
    async def test_execute_search_tickets_tool(self, async_test_db):
        """Test executing search tickets tool"""
        # Arrange
        async with async_test_db as db:
            # Create test tickets
            ticket1 = SupportTicket(
                ticket_number="PHM-001",
                title="Database issue",
                description="Connection timeout",
                created_by_id=1
            )
            ticket2 = SupportTicket(
                ticket_number="PHM-002",
                title="API error",
                description="500 error on endpoint",
                created_by_id=1
            )
            db.add_all([ticket1, ticket2])
            await db.commit()
        
        tool_manager = MCPToolManager(db_session=async_test_db)
        
        # Act
        result = await tool_manager.execute_tool(
            "search_tickets",
            {"query": "database"}
        )
        
        # Assert
        assert result["success"] is True
        assert len(result["tickets"]) == 1
        assert result["tickets"][0]["ticket_number"] == "PHM-001"
    
    @pytest.mark.asyncio
    async def test_tool_validation(self):
        """Test tool parameter validation"""
        # Arrange
        tool_manager = MCPToolManager()
        
        # Act & Assert - Missing required parameter
        with pytest.raises(ValueError, match="Missing required parameter"):
            await tool_manager.execute_tool("create_ticket", {"title": "Test"})
        
        # Act & Assert - Invalid tool name
        with pytest.raises(ValueError, match="Unknown tool"):
            await tool_manager.execute_tool("invalid_tool", {})
    
    @pytest.mark.asyncio
    async def test_tool_with_slack_notification(self, mock_slack_client):
        """Test tool execution with Slack notification"""
        # Arrange
        tool_manager = MCPToolManager(slack_client=mock_slack_client)
        
        # Mock Slack response
        mock_slack_client.chat_postMessage = AsyncMock(
            return_value={"ok": True, "ts": "1234567890.123456"}
        )
        
        # Act
        result = await tool_manager.execute_tool(
            "create_ticket",
            {
                "title": "Test with notification",
                "description": "Test",
                "priority": "P1",
                "notify_slack": True
            }
        )
        
        # Assert
        assert result["success"] is True
        assert result["slack_notified"] is True
        mock_slack_client.chat_postMessage.assert_called_once()


class TestConversationManager:
    """Test conversation context management"""
    
    @pytest.mark.asyncio
    async def test_store_conversation(self):
        """Test storing conversation history"""
        # Arrange
        manager = ConversationManager()
        session_id = "test-session"
        
        # Act
        await manager.add_message(session_id, "user", "Hello")
        await manager.add_message(session_id, "assistant", "Hi! How can I help?")
        
        context = await manager.get_context(session_id)
        
        # Assert
        assert len(context) == 2
        assert context[0]["role"] == "user"
        assert context[0]["content"] == "Hello"
        assert context[1]["role"] == "assistant"
    
    @pytest.mark.asyncio
    async def test_context_window_limit(self):
        """Test context window size limit"""
        # Arrange
        manager = ConversationManager(max_context_length=4)
        session_id = "test-session"
        
        # Add 6 messages
        for i in range(6):
            await manager.add_message(
                session_id,
                "user" if i % 2 == 0 else "assistant",
                f"Message {i}"
            )
        
        # Act
        context = await manager.get_context(session_id)
        
        # Assert - Should only keep last 4 messages
        assert len(context) == 4
        assert context[0]["content"] == "Message 2"
        assert context[-1]["content"] == "Message 5"
    
    @pytest.mark.asyncio
    async def test_session_expiry(self):
        """Test session expiration after inactivity"""
        # Arrange
        from datetime import timedelta
        manager = ConversationManager(session_timeout=timedelta(hours=1))
        session_id = "test-session"
        
        # Add message
        await manager.add_message(session_id, "user", "Test")
        
        # Simulate time passing
        with patch('app.ai.conversation_manager.datetime') as mock_datetime:
            mock_datetime.utcnow.return_value = datetime.utcnow() + timedelta(hours=2)
            
            # Act
            context = await manager.get_context(session_id)
        
        # Assert - Session should be expired
        assert len(context) == 0
    
    @pytest.mark.asyncio
    async def test_clear_session(self):
        """Test clearing session context"""
        # Arrange
        manager = ConversationManager()
        session_id = "test-session"
        
        # Add messages
        await manager.add_message(session_id, "user", "Hello")
        await manager.add_message(session_id, "assistant", "Hi!")
        
        # Act
        await manager.clear_session(session_id)
        context = await manager.get_context(session_id)
        
        # Assert
        assert len(context) == 0