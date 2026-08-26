class ShortChunkMerger(BasePostprocessor):
    """合并相邻短chunk"""
    def process(self, chunks: List[Chunk], strategy: 'ChunkStrategy') -> List[Chunk]:
        min_size = strategy.min_chunk_length * 2  # 合并阈值
        
        if len(chunks) < 2:
            return chunks
        
        merged = [chunks[0]]
        for chunk in chunks[1:]:
            if len(merged[-1].content) + len(chunk.content) < min_size:
                merged[-1].content += "\n\n" + chunk.content
                merged[-1].end_pos = chunk.end_pos
                merged[-1].metadata["merged_chunks"] = merged[-1].metadata.get("merged_chunks", 0) + 1
            else:
                merged.append(chunk)
        
        return merged