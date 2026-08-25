from app.chunk.router.splitters.BaseSplitter import BaseSplitter
from langchain_text_splitters import RecursiveCharacterTextSplitter
from typing import List, Dict
from app.chunk.router.enum import ChunkStrategy   

class RecursiveSplitter(BaseSplitter):
    """递归字符分割"""
    
    def split(self, text: str, strategy: ChunkStrategy) -> List[Dict]:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=strategy.chunk_size,
            chunk_overlap=strategy.chunk_overlap,
            separators=strategy.separators or ["\n\n", "\n", "。", "；", " ", ""]
        )
        docs = splitter.create_documents([text])
        return [
            {
                'content': doc.page_content,
                'metadata': doc.metadata
            }
            for doc in docs
        ]

