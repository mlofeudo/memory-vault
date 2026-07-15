import logging
from typing import Dict, Any, List, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from memory_vault.interfaces import MemoryPort
from memory_vault.exceptions import StorageConnectionError, MemoryIsolationViolation

logger = logging.getLogger("thenet.memory.ltm")

class QdrantLongTermAdapter(MemoryPort):
    """
    Manages long-term semantic embeddings and episodic memory structures.
    Enforces absolute runtime partitioning using isolated agent collections[cite: 5].
    """
    def __init__(self, agent_id: str, client: QdrantClient, vector_size: int = 1536):
        self.agent_id = agent_id.lower()
        self.client = client
        self.collection_name = f"ltm_isolated_{self.agent_id}"
        self.vector_size = vector_size
        self._ensure_collection_provisioned()

    def _ensure_collection_provisioned(self) -> None:
        """Guarantees physical existence of the isolated vector namespace[cite: 5]."""
        try:
            if not self.client.collection_exists(self.collection_name):
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(size=self.vector_size, distance=Distance.COSINE)
                )
        except Exception as e:
            raise StorageConnectionError("Qdrant vector engine unreachable.") from e

    def commit(self, key: str, payload: Dict[str, Any]) -> bool:
        vector = payload.get("vector")
        metadata = payload.get("metadata", {})
        if not vector or len(vector) != self.vector_size:
            return False

        metadata["assigned_agent_id"] = self.agent_id
        try:
            self.client.upsert(
                collection_name=self.collection_name,
                points=[PointStruct(id=key, vector=vector, payload=metadata)]
            )
            return True
        except Exception:
            return False

    def recall(self, key: str, **kwargs: Any) -> List[Dict[str, Any]]:
        """
        Complex recall engine supporting semantic searching + metadata tagging filters.
        """
        query_vector: Optional[List[float]] = kwargs.get("vector")
        limit: int = kwargs.get("limit", 5)
        threshold: float = kwargs.get("score_threshold", 0.70)
        tags: Optional[List[str]] = kwargs.get("tags")  # Dynamic hybrid classification array

        if not query_vector or len(query_vector) != self.vector_size:
            return []

        # Goal 3: Build dynamic metadata filtering queries
        query_filter = None
        if tags:
            query_filter = Filter(
                must=[
                    FieldCondition(key="tags", match=MatchValue(value=tag)) for tag in tags
                ]
            )

        try:
            search_results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                query_filter=query_filter,
                limit=limit,
                score_threshold=threshold
            )
            
            extracted_memories = []
            for point in search_results:
                if point.payload and point.payload.get("assigned_agent_id") == self.agent_id:
                    extracted_memories.append({
                        "id": point.id,
                        "score": point.score,
                        "content": point.payload
                    })
                elif point.payload:
                    raise MemoryIsolationViolation("Cross-agent data breach detected during recall.")
            return extracted_memories
        except Exception as e:
            logger.error(f"Complex recall query dropped: {e}")
            return []

    def purge(self) -> bool:
        """Goal 1: Demolishes the physical collection to clear space on Meleys hardware."""
        try:
            return self.client.delete_collection(collection_name=self.collection_name)
        except Exception:
            return False