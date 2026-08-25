from app.chunk.router.splitters.BaseSplitter import BaseSplitter
from langchain_text_splitters import MarkdownHeaderTextSplitter
from typing import List, Dict
from app.chunk.router.enum import ChunkStrategy   


class MarkdownHeaderSplitter(BaseSplitter):
    """Markdown标题分割"""
    
    def split(self, text: str, strategy: ChunkStrategy) -> List[Dict]:
        headers = strategy.extra_params.get('header_levels', ["#", "##", "###"])
        headers_to_split = [(h, f"Header {i+1}") for i, h in enumerate(headers)]
        
        splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=headers_to_split,
            strip_headers=False
        )
        docs = splitter.split_text(text)
        return [
            {
                'content': doc.page_content,
                'metadata': {
                    **doc.metadata,
                    'headers': {k: v for k, v in doc.metadata.items() if k.startswith('Header')}
                }
            }
            for doc in docs
        ]