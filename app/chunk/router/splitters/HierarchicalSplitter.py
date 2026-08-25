from app.chunk.router.splitters.BaseSplitter import BaseSplitter
from typing import List, Dict
from app.chunk.router.enum import ChunkStrategy   
from langchain_text_splitters import RecursiveCharacterTextSplitter

class HierarchicalSplitter(BaseSplitter):
    """层级父子分割（小chunk检索 + 大chunk上下文）"""
    
    def split(self, text: str, strategy: ChunkStrategy) -> List[Dict]:
        parent_size = strategy.extra_params.get('parent_chunk_size', 3000)
        child_size = strategy.chunk_size
        child_overlap = strategy.chunk_overlap
        
        # 第一步：按父级大小粗分
        parent_splitter = RecursiveCharacterTextSplitter(
            chunk_size=parent_size,
            chunk_overlap=0,
            separators=["\n\n", "\n", "。"]
        )
        parents = parent_splitter.create_documents([text])
        
        # 第二步：每个父块细分为子块
        child_splitter = RecursiveCharacterTextSplitter(
            chunk_size=child_size,
            chunk_overlap=child_overlap
        )
        
        chunks = []
        for parent_idx, parent in enumerate(parents):
            children = child_splitter.create_documents([parent.page_content])
            for child_idx, child in enumerate(children):
                chunks.append({
                    'content': child.page_content,
                    'metadata': {
                        'chunk_type': 'child',
                        'parent_index': parent_idx,
                        'child_index': child_idx,
                        'parent_content': parent.page_content,  # 用于上下文扩展
                        'parent_length': len(parent.page_content)
                    }
                })
        
        return chunks
