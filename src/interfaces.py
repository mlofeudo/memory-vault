from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional

class MemoryPort(ABC):
    """
    Abstract interface defining the strict cryptographic boundary 
    for isolated agent memory operations.
    """

    @abstractmethod
    def commit(self, key: str, payload: Dict[str, Any]) -> bool:
        """
        Persists a clean memory frame into the target database tier.
        """
        pass

    @abstractmethod
    def recall(self, key: str, **kwargs: Any) -> Any:
        """
        Retrieves memory records matching the structural coordinates or vectors.
        """
        pass

    @abstractmethod
    def purge(self) -> bool:
        """
        Completely obliterates the data silo associated with the assigned agent context.
        """
        pass