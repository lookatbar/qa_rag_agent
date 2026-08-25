class VectorStoreAdapter:
    """分块结果适配到向量存储"""
    
    def __init__(self, vector_store):
        self.store = vector_store
    
    def ingest(self, result: ChunkingResult):
        """将分块结果写入向量存储"""
        from langchain_core.documents import Document
        
        documents = []
        for chunk in result.chunks:
            # 跳过父块（仅索引子块）
            if chunk.type == ChunkType.PARENT:
                continue
            
            doc = Document(
                page_content=chunk.content,
                metadata={
                    **chunk.metadata,
                    "chunk_id": chunk.id,
                    "chunk_type": chunk.type.value,
                    "chunk_index": chunk.index,
                    "quality_score": chunk.quality_score,
                    "char_count": chunk.char_count,
                    "token_count": chunk.token_count,
                }
            )
            documents.append(doc)
        
        # 批量写入
        if documents:
            self.store.add_documents(documents)
        
        return {
            "ingested_count": len(documents),
            "skipped_parents": sum(1 for c in result.chunks if c.type == ChunkType.PARENT),
            "avg_quality": sum(c.quality_score for c in result.chunks) / max(len(result.chunks), 1)
        }