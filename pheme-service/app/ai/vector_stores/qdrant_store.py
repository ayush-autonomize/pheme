"""
Qdrant vector store implementation with hybrid search support
"""
from typing import List, Dict, Any, Optional, Tuple
import uuid
from datetime import datetime
import numpy as np
from qdrant_client import AsyncQdrantClient, models
from qdrant_client.models import (
    Distance, VectorParams, SparseVectorParams, SparseIndexParams,
    PointStruct, Filter, FieldCondition, MatchValue,
    SearchRequest, SparseVector, NamedVector, NamedSparseVector,
    Batch, UpdateStatus, SearchParams, QuantizationSearchParams,
    CreateAliasOperation, DeleteAliasOperation
)
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

logger = structlog.get_logger()


class QdrantVectorStore:
    """Qdrant vector store with hybrid search capabilities"""
    
    def __init__(
        self,
        host: str = "localhost",
        port: int = 6333,
        grpc_port: int = 6334,
        api_key: Optional[str] = None,
        use_grpc: bool = True,
        collection_name: str = "pheme_knowledge",
        dense_vector_name: str = "dense",
        sparse_vector_name: str = "sparse",
        embedding_dimension: int = 384,
        distance_metric: Distance = Distance.COSINE
    ):
        self.collection_name = collection_name
        self.dense_vector_name = dense_vector_name
        self.sparse_vector_name = sparse_vector_name
        self.embedding_dimension = embedding_dimension
        self.distance_metric = distance_metric
        
        # Initialize async client
        if use_grpc:
            self.client = AsyncQdrantClient(
                host=host,
                grpc_port=grpc_port,
                api_key=api_key,
                prefer_grpc=True
            )
        else:
            self.client = AsyncQdrantClient(
                host=host,
                port=port,
                api_key=api_key,
                prefer_grpc=False
            )
        
        logger.info(
            f"Initialized Qdrant client",
            host=host,
            collection=collection_name,
            use_grpc=use_grpc
        )
    
    async def initialize_collection(self, recreate: bool = False) -> bool:
        """Initialize or create the collection with hybrid vectors"""
        try:
            exists = await self.client.collection_exists(self.collection_name)
            
            if exists and recreate:
                logger.info(f"Deleting existing collection: {self.collection_name}")
                await self.client.delete_collection(self.collection_name)
                exists = False
            
            if not exists:
                logger.info(f"Creating collection: {self.collection_name}")
                
                # Create collection with both dense and sparse vectors
                await self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config={
                        self.dense_vector_name: VectorParams(
                            size=self.embedding_dimension,
                            distance=self.distance_metric,
                            on_disk=False  # Keep in memory for speed
                        )
                    },
                    sparse_vectors_config={
                        self.sparse_vector_name: SparseVectorParams(
                            index=SparseIndexParams(
                                on_disk=False  # Keep in memory
                            )
                        )
                    },
                    on_disk_payload=False,  # Keep payload in memory
                    optimizers_config=models.OptimizersConfigDiff(
                        indexing_threshold=10000,
                        memmap_threshold=20000
                    )
                )
                
                # Create indexes on commonly searched fields
                await self.client.create_payload_index(
                    collection_name=self.collection_name,
                    field_name="source",
                    field_schema="keyword"
                )
                
                await self.client.create_payload_index(
                    collection_name=self.collection_name,
                    field_name="type",
                    field_schema="keyword"
                )
                
                await self.client.create_payload_index(
                    collection_name=self.collection_name,
                    field_name="timestamp",
                    field_schema="datetime"
                )
                
                logger.info(f"Collection {self.collection_name} created successfully")
                return True
            
            logger.info(f"Collection {self.collection_name} already exists")
            return True
            
        except Exception as e:
            logger.error(f"Error initializing collection: {e}")
            raise
    
    async def upsert_documents(
        self,
        documents: List[Dict[str, Any]],
        dense_embeddings: List[np.ndarray],
        sparse_embeddings: Optional[List[SparseVector]] = None,
        batch_size: int = 100
    ) -> bool:
        """Insert or update documents with their embeddings"""
        try:
            points = []
            
            for i, (doc, dense_emb) in enumerate(zip(documents, dense_embeddings)):
                # Generate unique ID if not provided
                point_id = doc.get("id", str(uuid.uuid4()))
                
                # Prepare vectors
                vectors = {
                    self.dense_vector_name: dense_emb.tolist()
                }
                
                # Add sparse vector if provided
                if sparse_embeddings and i < len(sparse_embeddings):
                    vectors[self.sparse_vector_name] = sparse_embeddings[i]
                
                # Prepare payload
                payload = {
                    "content": doc.get("content", ""),
                    "source": doc.get("source", "unknown"),
                    "type": doc.get("type", "document"),
                    "title": doc.get("title", ""),
                    "metadata": doc.get("metadata", {}),
                    "timestamp": doc.get("timestamp", datetime.utcnow().isoformat())
                }
                
                points.append(
                    PointStruct(
                        id=point_id,
                        vector=vectors,
                        payload=payload
                    )
                )
            
            # Upsert in batches
            for i in range(0, len(points), batch_size):
                batch = points[i:i + batch_size]
                
                await self.client.upsert(
                    collection_name=self.collection_name,
                    points=batch,
                    wait=True  # Wait for operation to complete
                )
                
                logger.debug(f"Upserted batch of {len(batch)} documents")
            
            logger.info(f"Successfully upserted {len(documents)} documents")
            return True
            
        except Exception as e:
            logger.error(f"Error upserting documents: {e}")
            raise
    
    async def hybrid_search(
        self,
        query_dense: np.ndarray,
        query_sparse: Optional[SparseVector] = None,
        limit: int = 10,
        filter_conditions: Optional[Dict[str, Any]] = None,
        fusion_method: str = "rrf"  # "rrf" or "dbsf"
    ) -> List[Dict[str, Any]]:
        """Perform hybrid search with dense and sparse vectors"""
        try:
            # Build filter if conditions provided
            search_filter = None
            if filter_conditions:
                search_filter = self._build_filter(filter_conditions)
            
            # Prepare prefetch queries
            prefetch = []
            
            # Dense vector search
            prefetch.append(
                models.Prefetch(
                    query=query_dense.tolist(),
                    using=self.dense_vector_name,
                    limit=limit * 2,  # Get more for fusion
                    filter=search_filter
                )
            )
            
            # Sparse vector search if provided
            if query_sparse:
                prefetch.append(
                    models.Prefetch(
                        query=query_sparse,
                        using=self.sparse_vector_name,
                        limit=limit * 2,
                        filter=search_filter
                    )
                )
            
            # Perform hybrid search with fusion
            if len(prefetch) > 1:
                # Use fusion for multiple vectors
                fusion = models.Fusion.RRF if fusion_method == "rrf" else models.Fusion.DBSF
                
                results = await self.client.query_points(
                    collection_name=self.collection_name,
                    prefetch=prefetch,
                    query=models.FusionQuery(fusion=fusion),
                    limit=limit,
                    with_payload=True,
                    with_vectors=False  # Don't return vectors to save bandwidth
                )
            else:
                # Single vector search (dense only)
                results = await self.client.search(
                    collection_name=self.collection_name,
                    query_vector=NamedVector(
                        name=self.dense_vector_name,
                        vector=query_dense.tolist()
                    ),
                    query_filter=search_filter,
                    limit=limit,
                    with_payload=True,
                    with_vectors=False
                )
            
            # Format results
            formatted_results = []
            for result in results:
                formatted_results.append({
                    "id": result.id,
                    "score": result.score if hasattr(result, 'score') else 0.0,
                    "content": result.payload.get("content", ""),
                    "source": result.payload.get("source", ""),
                    "type": result.payload.get("type", ""),
                    "title": result.payload.get("title", ""),
                    "metadata": result.payload.get("metadata", {}),
                    "timestamp": result.payload.get("timestamp", "")
                })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Error performing hybrid search: {e}")
            raise
    
    async def semantic_search(
        self,
        query_embedding: np.ndarray,
        limit: int = 10,
        filter_conditions: Optional[Dict[str, Any]] = None,
        score_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Perform semantic search using dense vectors only"""
        try:
            # Build filter
            search_filter = None
            if filter_conditions:
                search_filter = self._build_filter(filter_conditions)
            
            # Perform search
            results = await self.client.search(
                collection_name=self.collection_name,
                query_vector=NamedVector(
                    name=self.dense_vector_name,
                    vector=query_embedding.tolist()
                ),
                query_filter=search_filter,
                limit=limit,
                score_threshold=score_threshold,
                with_payload=True,
                with_vectors=False
            )
            
            # Format results
            formatted_results = []
            for result in results:
                formatted_results.append({
                    "id": result.id,
                    "score": result.score,
                    "content": result.payload.get("content", ""),
                    "source": result.payload.get("source", ""),
                    "type": result.payload.get("type", ""),
                    "title": result.payload.get("title", ""),
                    "metadata": result.payload.get("metadata", {}),
                    "timestamp": result.payload.get("timestamp", "")
                })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Error performing semantic search: {e}")
            raise
    
    async def keyword_search(
        self,
        query_sparse: SparseVector,
        limit: int = 10,
        filter_conditions: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Perform keyword search using sparse vectors only"""
        try:
            # Build filter
            search_filter = None
            if filter_conditions:
                search_filter = self._build_filter(filter_conditions)
            
            # Perform search
            results = await self.client.search(
                collection_name=self.collection_name,
                query_vector=NamedSparseVector(
                    name=self.sparse_vector_name,
                    vector=query_sparse
                ),
                query_filter=search_filter,
                limit=limit,
                with_payload=True,
                with_vectors=False
            )
            
            # Format results
            formatted_results = []
            for result in results:
                formatted_results.append({
                    "id": result.id,
                    "score": result.score,
                    "content": result.payload.get("content", ""),
                    "source": result.payload.get("source", ""),
                    "type": result.payload.get("type", ""),
                    "title": result.payload.get("title", ""),
                    "metadata": result.payload.get("metadata", {}),
                    "timestamp": result.payload.get("timestamp", "")
                })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Error performing keyword search: {e}")
            raise
    
    async def delete_documents(self, document_ids: List[str]) -> bool:
        """Delete documents by their IDs"""
        try:
            await self.client.delete(
                collection_name=self.collection_name,
                points_selector=models.PointIdsList(
                    points=document_ids
                ),
                wait=True
            )
            
            logger.info(f"Deleted {len(document_ids)} documents")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting documents: {e}")
            raise
    
    async def get_collection_info(self) -> Dict[str, Any]:
        """Get collection information and statistics"""
        try:
            info = await self.client.get_collection(self.collection_name)
            
            return {
                "name": self.collection_name,
                "points_count": info.points_count,
                "vectors_count": info.vectors_count,
                "indexed_vectors_count": info.indexed_vectors_count,
                "segments_count": info.segments_count,
                "status": info.status,
                "config": {
                    "dense_vector_size": self.embedding_dimension,
                    "distance": str(self.distance_metric),
                    "has_sparse_vectors": True
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting collection info: {e}")
            raise
    
    def _build_filter(self, conditions: Dict[str, Any]) -> Filter:
        """Build Qdrant filter from conditions"""
        must = []
        
        for field, value in conditions.items():
            if isinstance(value, list):
                # Multiple values - use match any
                must.append(
                    FieldCondition(
                        key=field,
                        match=models.MatchAny(any=value)
                    )
                )
            else:
                # Single value
                must.append(
                    FieldCondition(
                        key=field,
                        match=MatchValue(value=value)
                    )
                )
        
        return Filter(must=must)
    
    async def close(self):
        """Close the client connection"""
        await self.client.close()
        logger.info("Closed Qdrant client connection")