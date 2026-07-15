# Refactored context inside src/vault.py
import uuid
import logging
from typing import Dict, Any, List, Optional
from psycopg_pool import ConnectionPool
from qdrant_client import QdrantClient

from memory_vault.storage.postgres_mtm import PostgresMidTermAdapter 
from memory_vault.storage.qdrant_ltm import QdrantLongTermAdapter 

logger = logging.getLogger("thenet.memory.vault") 

class AgentMemoryVault: 
    """
    The master orchestrator for an agent's quadripartite memory ecosystem.
    Encapsulates and isolates MTM and LTM operations for a specific agent instance .
    """

    def __init__( 
        self, 
        agent_id: str, 
        session_id: uuid.UUID, 
        pg_pool: ConnectionPool, 
        qdrant_client: QdrantClient,
        vector_size: int = 1536
    ): 
        self.agent_id = agent_id.lower() 
        self.session_id = session_id 
        
        self._mtm = PostgresMidTermAdapter(agent_id=self.agent_id, session_id=str(self.session_id), pool=pg_pool) 
        self._ltm = QdrantLongTermAdapter(agent_id=self.agent_id, client=qdrant_client, vector_size=vector_size) 
        
        logger.info(f"MemoryVault initialized and isolated for agent instance: {self.agent_id}") 

    def commit_session_objective(self, objective_key: str, status: str, artifacts: Dict[str, Any]) -> bool: 
        return self._mtm.commit(key=objective_key, payload={"status": status, "artifacts": artifacts}) 

    def recall_session_objective(self, objective_key: str) -> Optional[Dict[str, Any]]: 
        return self._mtm.recall(key=objective_key) 

    def commit_episodic_experience(self, fact_id: uuid.UUID, embedding: List[float], metadata: Dict[str, Any]) -> bool: 
        """Injects a pre-processed memory concept into the isolated collection."""
        payload = { 
            "vector": embedding, 
            "metadata": metadata 
        } 
        return self._ltm.commit(key=str(fact_id), payload=payload) 

    def recall_associative_experiences( 
        self, 
        query_embedding: List[float], 
        tags: Optional[List[str]] = None,
        limit: int = 5, 
        threshold: float = 0.70
    ) -> List[Dict[str, Any]]: 
        return self._ltm.recall( 
            key="", 
            vector=query_embedding, 
            limit=limit, 
            score_threshold=threshold, 
            tags=tags 
        ) 

    def terminate_agent_silos(self) -> bool: 
        """Destroys both relational rows and vector namespaces belonging to this agent identity."""
        mtm_ok = self._mtm.purge() 
        ltm_ok = self._ltm.purge() 
        return mtm_ok and ltm_ok 

    @property 
    def identity_frame(self) -> Dict[str, Any]: 
        return { 
            "agent_id": self.agent_id, 
            "session_id": str(self.session_id), 
            "ltm_namespace": self._ltm.collection_name 
        } 