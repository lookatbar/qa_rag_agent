from typing import List

class QualityChecker:
    """分块质量检查与修复"""
    
    def check_and_fix(self, chunks: List[Chunk], strategy: 'ChunkStrategy') -> List[Chunk]:
        """检查并修复质量问题"""
        chunks = self._remove_empty(chunks)
        chunks = self._fix_oversized(chunks, strategy)
        chunks = self._fix_undersized(chunks, strategy)
        chunks = self._detect_garbled(chunks)
        chunks = self._score_quality(chunks)
        return chunks
    
    def _remove_empty(self, chunks: List[Chunk]) -> List[Chunk]:
        """移除空chunk"""
        return [c for c in chunks if c.content.strip()]
    
    def _fix_oversized(self, chunks: List[Chunk], strategy: 'ChunkStrategy') -> List[Chunk]:
        """修复超大chunk"""
        max_len = strategy.max_chunk_length
        result = []
        
        for chunk in chunks:
            if len(chunk.content) > max_len:
                # 强制二次分割
                sub_strategy = ChunkStrategy(
                    name="fix_oversized",
                    splitter_type=SplitterType.RECURSIVE,
                    chunk_size=max_len,
                    chunk_overlap=50
                )
                sub_chunks = RecursiveSplitter().split(chunk.content, sub_strategy)
                for i, sub in enumerate(sub_chunks):
                    sub.metadata["fixed_from_oversized"] = True
                    sub.metadata["original_chunk"] = chunk.id
                    sub.parent_id = chunk.parent_id
                    result.append(sub)
            else:
                result.append(chunk)
        
        return result
    
    def _fix_undersized(self, chunks: List[Chunk], strategy: 'ChunkStrategy') -> List[Chunk]:
        """合并过短chunk"""
        min_len = strategy.min_chunk_length
        
        if len(chunks) < 2:
            return chunks
        
        merged = [chunks[0]]
        for chunk in chunks[1:]:
            if len(merged[-1].content) < min_len:
                # 合并到前一个
                merged[-1].content += "\n" + chunk.content
                merged[-1].end_pos = chunk.end_pos
                merged[-1].metadata["merged"] = True
                merged[-1].metadata["merged_with"] = chunk.id
            else:
                merged.append(chunk)
        
        return merged
    
    def _detect_garbled(self, chunks: List[Chunk]) -> List[Chunk]:
        """检测乱码"""
        garbled_marks = ['�', 'ï¿½', 'Ã', 'Â©', 'Â®']
        
        for chunk in chunks:
            if any(m in chunk.content for m in garbled_marks):
                chunk.quality_score *= 0.5
                chunk.metadata["garbled_detected"] = True
        
        return chunks
    
    def _score_quality(self, chunks: List[Chunk]) -> List[Chunk]:
        """计算质量分"""
        for chunk in chunks:
            score = 1.0
            
            # 长度合理性
            length = len(chunk.content)
            if length < 20:
                score *= 0.3
            elif length > 4000:
                score *= 0.7
            
            # 信息密度
            words = len(chunk.content.split())
            if words > 0:
                density = len(set(chunk.content.split())) / words
                score *= (0.5 + density * 0.5)
            
            # 结构完整性
            if chunk.content.count('(') != chunk.content.count(')'):
                score *= 0.9
            if chunk.content.count('[') != chunk.content.count(']'):
                score *= 0.9
            if chunk.content.count('{') != chunk.content.count('}'):
                score *= 0.9
            if chunk.content.count('"') % 2 != 0:
                score *= 0.9
            
            chunk.quality_score = round(max(0.0, min(1.0, score)), 2)
        
        return chunks