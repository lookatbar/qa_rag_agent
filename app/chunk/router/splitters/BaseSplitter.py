from abc import ABC, abstractmethod
from typing import Dict, Any, List
from app.chunk.router.enum import ChunkStrategy   



class BaseSplitter(ABC):
    """分块器抽象基类"""
    
    @abstractmethod
    def split(self, text: str, strategy: ChunkStrategy) -> List[Dict[str, Any]]:
        pass

