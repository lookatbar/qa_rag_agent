class BasePostprocessor(ABC):
    @abstractmethod
    def process(self, chunks: List[Chunk], strategy: 'ChunkStrategy') -> List[Chunk]:
        pass