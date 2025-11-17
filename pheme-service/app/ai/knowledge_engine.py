"""
Knowledge retrieval and indexing engine with Qdrant integration
"""
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
import os
import asyncio
import numpy as np
from dataclasses import dataclass
import structlog
from pydantic_settings import BaseSettings

from .embeddings.sentence_transformer import SentenceTransformerEmbedding
from .embeddings.openai_embeddings import OpenAIEmbedding
from .embeddings.fastembed_sparse import FastEmbedSparse
from .vector_stores.qdrant_store import QdrantVectorStore

logger = structlog.get_logger()


class RAGSettings(BaseSettings):
    """RAG configuration settings"""
    # Qdrant settings
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    qdrant_grpc_port: int = 6334
    qdrant_api_key: Optional[str] = None
    qdrant_collection: str = "pheme_knowledge"
    qdrant_use_grpc: bool = True
    
    # Embedding settings
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    sparse_model: str = "Qdrant/bm25"
    embedding_dimension: int = 384
    use_gpu_for_embeddings: bool = False
    
    # OpenAI settings (optional)
    openai_api_key: Optional[str] = None
    use_openai_embeddings: bool = False
    
    # RAG settings
    chunk_size: int = 512
    chunk_overlap: int = 50
    max_context_length: int = 4096
    search_top_k: int = 10
    hybrid_search_alpha: float = 0.7  # Weight for dense vs sparse
    
    class Config:
        env_file = ".env"


@dataclass
class Document:
    """Represents a document in the knowledge base"""
    content: str
    source: str
    type: str
    title: str = ""
    metadata: Dict[str, Any] = None
    id: Optional[str] = None
    timestamp: Optional[datetime] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


class KnowledgeEngine:
    """RAG-based knowledge retrieval engine with Qdrant"""
    
    def __init__(self, settings: Optional[RAGSettings] = None):
        self.settings = settings or RAGSettings()
        self.dense_embedding = None
        self.sparse_embedding = None
        self.vector_store = None
        self._initialized = False
    
    async def initialize(self):
        """Initialize the knowledge engine components"""
        if self._initialized:
            return
        
        try:
            # Initialize dense embedding model
            if self.settings.use_openai_embeddings and self.settings.openai_api_key:
                logger.info("Using OpenAI embeddings")
                self.dense_embedding = OpenAIEmbedding(
                    api_key=self.settings.openai_api_key,
                    model_name="text-embedding-ada-002"
                )
            else:
                logger.info(f"Using SentenceTransformer: {self.settings.embedding_model}")
                self.dense_embedding = SentenceTransformerEmbedding(
                    model_name=self.settings.embedding_model,
                    use_gpu=self.settings.use_gpu_for_embeddings
                )
            
            # Initialize sparse embedding model
            logger.info(f"Using sparse model: {self.settings.sparse_model}")
            self.sparse_embedding = FastEmbedSparse(
                model_name=self.settings.sparse_model
            )
            
            # Initialize Qdrant vector store
            logger.info("Initializing Qdrant vector store")
            self.vector_store = QdrantVectorStore(
                host=self.settings.qdrant_host,
                port=self.settings.qdrant_port,
                grpc_port=self.settings.qdrant_grpc_port,
                api_key=self.settings.qdrant_api_key,
                use_grpc=self.settings.qdrant_use_grpc,
                collection_name=self.settings.qdrant_collection,
                embedding_dimension=self.dense_embedding.embedding_dimension
            )
            
            # Initialize collection
            await self.vector_store.initialize_collection(recreate=False)
            
            self._initialized = True
            logger.info("Knowledge engine initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing knowledge engine: {e}")
            raise
    
    async def index_documents(self, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Index documents into the knowledge base"""
        await self.initialize()
        
        try:
            # Convert to Document objects
            doc_objects = []
            for doc_data in documents:
                doc = Document(
                    content=doc_data.get("content", ""),
                    source=doc_data.get("source", "unknown"),
                    type=doc_data.get("type", "document"),
                    title=doc_data.get("title", ""),
                    metadata=doc_data.get("metadata", {}),
                    id=doc_data.get("id")
                )
                doc_objects.append(doc)
            
            # Chunk documents if needed
            chunked_docs = await self._chunk_documents(doc_objects)
            
            # Generate embeddings
            texts = [doc.content for doc in chunked_docs]
            
            # Generate dense embeddings
            dense_embeddings = await self.dense_embedding.embed_batch_with_cache(texts)
            
            # Generate sparse embeddings
            sparse_embeddings = await self.sparse_embedding.embed_batch(texts)
            
            # Prepare documents for Qdrant
            qdrant_docs = []
            for doc in chunked_docs:
                qdrant_docs.append({
                    "id": doc.id,
                    "content": doc.content,
                    "source": doc.source,
                    "type": doc.type,
                    "title": doc.title,
                    "metadata": doc.metadata,
                    "timestamp": doc.timestamp.isoformat() if doc.timestamp else None
                })
            
            # Upsert to Qdrant
            success = await self.vector_store.upsert_documents(
                documents=qdrant_docs,
                dense_embeddings=dense_embeddings,
                sparse_embeddings=sparse_embeddings
            )
            
            return {
                "success": success,
                "indexed": len(chunked_docs),
                "original_documents": len(documents)
            }
            
        except Exception as e:
            logger.error(f"Error indexing documents: {e}")
            return {
                "success": False,
                "error": str(e),
                "indexed": 0
            }
    
    async def index_rca(self, rca_doc: Dict[str, Any]) -> Dict[str, Any]:
        """Index RCA document"""
        try:
            # Format RCA content
            content = f"""
            Incident: {rca_doc.get('title', 'Unknown')}
            Incident ID: {rca_doc.get('incident_id', 'Unknown')}
            Severity: {rca_doc.get('severity', 'Unknown')}
            
            Root Cause:
            {rca_doc.get('root_cause', 'Not specified')}
            
            Resolution:
            {rca_doc.get('resolution', 'Not specified')}
            
            Lessons Learned:
            {', '.join(rca_doc.get('lessons_learned', []))}
            
            Prevention Measures:
            {', '.join(rca_doc.get('prevention_measures', []))}
            """
            
            doc = {
                "content": content.strip(),
                "source": f"RCA-{rca_doc.get('incident_id', 'unknown')}",
                "type": "rca",
                "title": rca_doc.get('title', 'RCA Document'),
                "metadata": {
                    "incident_id": rca_doc.get("incident_id"),
                    "severity": rca_doc.get("severity"),
                    "date": rca_doc.get("date", datetime.utcnow().isoformat())
                },
                "id": f"rca_{rca_doc.get('incident_id', 'unknown')}"
            }
            
            # Index the document
            result = await self.index_documents([doc])
            
            return {
                "success": result["success"],
                "document_id": doc["id"]
            }
            
        except Exception as e:
            logger.error(f"Error indexing RCA: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def search(
        self,
        query: str,
        k: int = None,
        filter_type: Optional[str] = None,
        use_hybrid: bool = True
    ) -> List[Dict[str, Any]]:
        """Search knowledge base with hybrid or semantic search"""
        await self.initialize()
        
        k = k or self.settings.search_top_k
        
        try:
            # Generate query embeddings
            query_dense = await self.dense_embedding.embed_with_cache(query)
            
            # Build filter conditions
            filter_conditions = {}
            if filter_type:
                filter_conditions["type"] = filter_type
            
            if use_hybrid:
                # Generate sparse embedding for hybrid search
                query_sparse = await self.sparse_embedding.embed_text(query)
                
                # Perform hybrid search
                results = await self.vector_store.hybrid_search(
                    query_dense=query_dense,
                    query_sparse=query_sparse,
                    limit=k,
                    filter_conditions=filter_conditions if filter_conditions else None,
                    fusion_method="rrf"
                )
            else:
                # Semantic search only
                results = await self.vector_store.semantic_search(
                    query_embedding=query_dense,
                    limit=k,
                    filter_conditions=filter_conditions if filter_conditions else None
                )
            
            # Format results
            formatted_results = []
            for r in results:
                formatted_results.append({
                    "content": r["content"],
                    "source": r["source"],
                    "type": r["type"],
                    "title": r["title"],
                    "relevance": r["score"],
                    "metadata": r.get("metadata", {})
                })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Error searching knowledge base: {e}")
            return []
    
    async def semantic_search(self, query: str, k: int = None) -> List[Dict[str, Any]]:
        """Perform semantic search using dense embeddings only"""
        return await self.search(query, k, use_hybrid=False)
    
    async def hybrid_search(self, query: str, k: int = None) -> List[Dict[str, Any]]:
        """Perform hybrid search combining dense and sparse"""
        return await self.search(query, k, use_hybrid=True)
    
    async def find_similar_tickets(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """Find similar support tickets"""
        # Search for documents of type 'ticket'
        results = await self.search(
            query=query,
            k=k,
            filter_type="ticket",
            use_hybrid=True
        )
        
        # Format as tickets
        tickets = []
        for r in results:
            tickets.append({
                "ticket_number": r.get("source", "Unknown"),
                "title": r.get("title", ""),
                "content": r.get("content", ""),
                "similarity": r.get("relevance", 0.0),
                "metadata": r.get("metadata", {})
            })
        
        return tickets
    
    async def _chunk_documents(
        self,
        documents: List[Document],
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None
    ) -> List[Document]:
        """Chunk documents into smaller pieces for better retrieval"""
        chunk_size = chunk_size or self.settings.chunk_size
        chunk_overlap = chunk_overlap or self.settings.chunk_overlap
        
        chunked_docs = []
        
        for doc in documents:
            # Skip if content is already small
            if len(doc.content) <= chunk_size:
                chunked_docs.append(doc)
                continue
            
            # Chunk the content
            content = doc.content
            chunks = []
            
            # Simple chunking by character count
            # In production, use sentence-aware chunking
            for i in range(0, len(content), chunk_size - chunk_overlap):
                chunk = content[i:i + chunk_size]
                chunks.append(chunk)
            
            # Create Document for each chunk
            for i, chunk in enumerate(chunks):
                chunk_doc = Document(
                    content=chunk,
                    source=doc.source,
                    type=doc.type,
                    title=doc.title,
                    metadata={
                        **doc.metadata,
                        "chunk_index": i,
                        "total_chunks": len(chunks),
                        "original_id": doc.id
                    },
                    id=f"{doc.id}_chunk_{i}" if doc.id else None,
                    timestamp=doc.timestamp
                )
                chunked_docs.append(chunk_doc)
        
        return chunked_docs
    
    async def get_statistics(self) -> Dict[str, Any]:
        """Get knowledge base statistics"""
        await self.initialize()
        
        try:
            # Get Qdrant collection info
            collection_info = await self.vector_store.get_collection_info()
            
            # Get embedding cache stats
            dense_cache_stats = self.dense_embedding.get_cache_stats()
            
            return {
                "collection": collection_info,
                "embedding_cache": dense_cache_stats,
                "settings": {
                    "chunk_size": self.settings.chunk_size,
                    "embedding_model": self.settings.embedding_model,
                    "sparse_model": self.settings.sparse_model,
                    "hybrid_search_alpha": self.settings.hybrid_search_alpha
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return {}
    
    async def close(self):
        """Close connections and cleanup"""
        if self.vector_store:
            await self.vector_store.close()
        
        if hasattr(self.dense_embedding, 'clear_cache'):
            self.dense_embedding.clear_cache()
        
        self._initialized = False
        logger.info("Knowledge engine closed")