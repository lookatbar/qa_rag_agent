class BasePreprocessor(ABC):
    @abstractmethod
    def process(self, text: str, strategy: 'ChunkStrategy') -> tuple:
        """返回 (处理后文本, 结构标记列表)"""
        pass
