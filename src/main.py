import uuid
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from qdrant_client import QdrantClient
from psycopg_pool import ConnectionPool

from memory_vault.vault import AgentMemoryVault
from memory_vault.utils.embeddings import ClusterInferenceDispatcher

app = FastAPI(title="TheNet Memory Vault API", version="1.0.0")

# Lazy connections setup targeting cluster hardware configurations
PG_POOL = ConnectionPool(conninfo="postgresql://postgres:secret@localhost:5432/thenet")
QDRANT_CLIENT = QdrantClient(url="http://10.10.2.x:6333")
DISPATCHER = ClusterInferenceDispatcher()

class MemoryQuery(BaseModel):
    agent_id: str
    session_id: uuid.UUID
    embedding: List[float]
    tags: Optional[List[str]] = None
    contextual_intent: str

@app.post("/api/memory/recall")
def recall_and_reconstruct(query: MemoryQuery):
    """Executes high-density hybrid recall + synthesis processing via Sheepstealer."""
    vault = AgentMemoryVault(
        agent_id=query.agent_id,
        session_id=query.session_id,
        pg_pool=PG_POOL,
        qdrant_client=QDRANT_CLIENT
    )
    
    # 1. Fetch raw fragmented nodes from database
    raw_nodes = vault.recall_associative_experiences(
        query_embedding=query.embedding,
        tags=query.tags,
        limit=4
    )
    
    if not raw_nodes:
        return {"reconstructed_memory": "No related historical traces found."}
        
    # 2. Re-synthesize using the localized inference model
    consolidated_story = DISPATCHER.execute_memory_reconstruction(
        fragmented_memories=raw_nodes,
        contextual_intent=query.contextual_intent
    )
    
    return {"reconstructed_memory": consolidated_story}