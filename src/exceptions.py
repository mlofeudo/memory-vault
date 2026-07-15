class MemoryVaultError(Exception):
    """Base exception for all isolated memory sub-system failures."""
    pass

class StorageConnectionError(MemoryVaultError):
    """Raised when underlying database pools (Postgres/Qdrant) time out."""
    pass

class MemoryIsolationViolation(MemoryVaultError):
    """Raised if an operation attempts to breach agent_id sandbox boundaries."""
    pass