from typing import Dict, Any, List
from app.chunk.router.enum import SplitterType, ChunkStrategy
from app.chunk.router.splitters.BaseSplitter import BaseSplitter
from app.chunk.router.splitters.RecursiveSplitter import RecursiveSplitter
from app.chunk.router.splitters.MarkdownHeaderSplitter import MarkdownHeaderSplitter
from app.chunk.router.splitters.CodeASTSplitter import CodeASTSplitter
from app.chunk.router.splitters.QASplitter import QASplitter
from app.chunk.router.splitters.TableAwareSplitter import TableAwareSplitter
from app.chunk.router.splitters.SemanticSplitter import SemanticSplitter
from app.chunk.router.splitters.RegexSplitter import RegexSplitter
from app.chunk.router.splitters.HierarchicalSplitter import HierarchicalSplitter
from app.chunk.router.splitters.JsonStructureSplitter import JsonStructureSplitter

class SplitterEngine:
    """分块执行引擎"""
    
    def __init__(self):
        self._splitters: Dict[SplitterType, BaseSplitter] = {
            SplitterType.RECURSIVE: RecursiveSplitter(),
            SplitterType.MARKDOWN_HEADER: MarkdownHeaderSplitter(),
            SplitterType.CODE_AST: CodeASTSplitter(),
            SplitterType.QA_EXTRACTOR: QASplitter(),
            SplitterType.TABLE_AWARE: TableAwareSplitter(),
            SplitterType.SEMANTIC: SemanticSplitter(),
            SplitterType.REGEX: RegexSplitter(),
            SplitterType.HIERARCHICAL: HierarchicalSplitter(),
            SplitterType.JSON_STRUCTURE: JsonStructureSplitter(),
        }
    
    def execute(self, text: str, strategy: ChunkStrategy, 
                metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        执行分块
        """
        splitter = self._splitters.get(strategy.splitter_type)
        if not splitter:
            raise ValueError(f"未实现的分块器: {strategy.splitter_type}")
        
        # 执行分块
        chunks = splitter.split(text, strategy)
        
        # 质量过滤
        chunks = self._quality_filter(chunks, strategy)
        
        # 注入元数据
        if metadata:
            chunks = self._inject_metadata(chunks, metadata, strategy)
        
        # 后处理
        for processor in strategy.post_processors:
            chunks = self._run_post_processor(processor, chunks)
        
        return chunks
    
    def _quality_filter(self, chunks: List[Dict], strategy: ChunkStrategy) -> List[Dict]:
        """质量过滤"""
        filtered = []
        for chunk in chunks:
            content = chunk.get('content', '')
            if strategy.min_chunk_length <= len(content) <= strategy.max_chunk_length:
                filtered.append(chunk)
        return filtered
    
    def _inject_metadata(self, chunks: List[Dict], metadata: Dict, 
                         strategy: ChunkStrategy) -> List[Dict]:
        """注入元数据"""
        for chunk in chunks:
            chunk['metadata'] = {
                **metadata,
                **chunk.get('metadata', {}),
                **strategy.inject_metadata,
                'splitter_type': strategy.splitter_type.value,
                'strategy_name': strategy.name
            }
        return chunks
    
    def _run_post_processor(self, processor_name: str, chunks: List[Dict]) -> List[Dict]:
        """运行后处理器"""
        processors = {
            'dedup': self._dedup_processor,
            'merge_short': self._merge_short_processor,
            'add_summary': self._summary_processor,
        }
        processor = processors.get(processor_name)
        if processor:
            return processor(chunks)
        return chunks
    
    def _dedup_processor(self, chunks: List[Dict]) -> List[Dict]:
        """去重处理器"""
        seen = set()
        result = []
        for chunk in chunks:
            key = hash(chunk['content'][:100])
            if key not in seen:
                seen.add(key)
                result.append(chunk)
        return result
    
    def _merge_short_processor(self, chunks: List[Dict]) -> List[Dict]:
        """合并过短chunk"""
        if len(chunks) < 2:
            return chunks
        
        merged = [chunks[0]]
        for chunk in chunks[1:]:
            if len(merged[-1]['content']) < 50:
                merged[-1]['content'] += "\n" + chunk['content']
                merged[-1]['metadata']['merged'] = True
            else:
                merged.append(chunk)
        return merged
    
    def _summary_processor(self, chunks: List[Dict]) -> List[Dict]:
        """为chunk添加摘要（可选，需LLM）"""
        # 实际实现需调用LLM
        return chunks