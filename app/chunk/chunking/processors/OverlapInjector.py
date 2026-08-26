class OverlapInjector(BasePostprocessor):
    """精确注入overlap上下文"""
    def process(self, chunks: List[Chunk], strategy: 'ChunkStrategy') -> List[Chunk]:
        overlap = strategy.chunk_overlap
        if overlap <= 0 or len(chunks) < 2:
            return chunks
        
        for i in range(1, len(chunks)):
            prev_end = chunks[i-1].content[-overlap:]
            # 在metadata中记录overlap上下文，不修改content（避免重复存储）
            chunks[i].metadata["overlap_context"] = prev_end
        
        return chunks