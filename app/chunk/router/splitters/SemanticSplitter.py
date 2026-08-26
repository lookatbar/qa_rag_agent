from app.chunk.router.splitters.BaseSplitter import BaseSplitter
from typing import List, Dict
from app.chunk.router.enum import ChunkStrategy   
from langchain_openai import OpenAIEmbeddings
from langchain_experimental.text_splitter import SemanticChunker

class SemanticSplitter(BaseSplitter):
    """语义分割（基于Embedding相似度）"""
    
    def __init__(self):
        self._embedder = None
    
    def split(self, text: str, strategy: ChunkStrategy) -> List[Dict]:
        if self._embedder is None:
            self._embedder = OpenAIEmbeddings()
        
        threshold = strategy.extra_params.get('breakpoint_threshold', 85)
        buffer_size = strategy.extra_params.get('buffer_size', 1)
        
        splitter = SemanticChunker(
            self._embedder,
            breakpoint_threshold_type="percentile",
            breakpoint_threshold_amount=threshold,
            buffer_size=buffer_size
        )
        
        docs = splitter.create_documents([text])
        return [
            {
                'content': doc.page_content,
                'metadata': doc.metadata
            }
            for doc in docs
        ]
