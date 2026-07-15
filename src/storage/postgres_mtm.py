import json
import logging
from typing import Dict, Any, Optional
from psycopg_pool import ConnectionPool
from memory_vault.interfaces import MemoryPort
from memory_vault.exceptions import StorageConnectionError

logger = logging.getLogger("thenet.memory.mtm")

class PostgresMidTermAdapter(MemoryPort):
    """
    Manages session mission parameters and intermediate task artifacts.
    Data is isolated per agent_id and session_id.
    """

    def __init__(self, agent_id: str, session_id: str, pool: ConnectionPool):
        self.agent_id = agent_id.lower()
        self.session_id = session_id
        self.pool = pool
        self._ensure_table_structure()

    def _ensure_table_structure(self) -> None:
        """Enforces physical relational schema optimization during initialization."""
        query = """
        CREATE TABLE IF NOT EXISTS agent_mtm_registry (
            agent_id VARCHAR(64) NOT NULL,
            session_id UUID NOT NULL,
            objective_key VARCHAR(128) NOT NULL,
            status VARCHAR(32) NOT NULL DEFAULT 'PENDING',
            artifacts JSONB DEFAULT '{}',
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (agent_id, session_id, objective_key)
        );
        CREATE INDEX IF NOT EXISTS idx_mtm_lookup ON agent_mtm_registry (agent_id, session_id);
        """
        try:
            with self.pool.connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query)
        except Exception as e:
            logger.critical(f"Failed to verify MTM storage tables: {e}")
            raise StorageConnectionError("Postgres cluster unreachable.") from e

    def commit(self, key: str, payload: Dict[str, Any]) -> bool:
        status = payload.get("status", "PROCESSING")
        artifacts = json.dumps(payload.get("artifacts", {}))

        query = """
        INSERT INTO agent_mtm_registry (agent_id, session_id, objective_key, status, artifacts, updated_at)
        VALUES (%s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
        ON CONFLICT (agent_id, session_id, objective_key) 
        DO UPDATE SET status = EXCLUDED.status, artifacts = EXCLUDED.artifacts, updated_at = CURRENT_TIMESTAMP;
        """
        try:
            with self.pool.connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, (self.agent_id, self.session_id, key, status, artifacts))
            return True
        except Exception as e:
            logger.error(f"MTM commit failure for key {key}: {e}")
            return False

    def recall(self, key: str, **kwargs: Any) -> Optional[Dict[str, Any]]:
        query = """
        SELECT status, artifacts FROM agent_mtm_registry 
        WHERE agent_id = %s AND session_id = %s AND objective_key = %s;
        """
        try:
            with self.pool.connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, (self.agent_id, self.session_id, key))
                    row = cur.fetchone()
                    if row:
                        return {"status": row[0], "artifacts": row[1]}
            return None
        except Exception as e:
            logger.error(f"MTM recall failure for key {key}: {e}")
            return None

    def purge(self) -> bool:
        """Goal 1: Targets and deletes all rows associated with this specific agent namespace."""
        query = "DELETE FROM agent_mtm_registry WHERE agent_id = %s;"
        try:
            with self.pool.connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(query, (self.agent_id,))
            return True
        except Exception:
            return False