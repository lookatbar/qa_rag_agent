from typing import Dict, List, Any, Optional
import time
from app.chunk.chunking.enums import ChunkingResult, Chunk, ChunkType


class ChunkingEngine:
    """分块引擎主控"""

    def __init__(self, embedding_model=None, tokenizer=None):
        self.splitters: Dict[str, "BaseSplitter"] = {}
        self.preprocessors: List["BasePreprocessor"] = []
        self.postprocessors: List["BasePostprocessor"] = []
        #self.quality_checker = QualityChecker()
        self.tokenizer = tokenizer  # 可选：tiktoken / huggingface tokenizer
        self.embedding_model = embedding_model

        self._register_default_splitters()
        self._register_default_processors()

    def chunk(
        self,
        text: str,
        strategy: "ChunkStrategy",
        doc_id: str = "",
        doc_metadata: Dict[str, Any] = None,
    ) -> ChunkingResult:
        """
        主入口：执行完整的分块流水线
        """
        doc_metadata = doc_metadata or {}
        start_time = time.time()

        # 1. 预处理
        processed_text, structure_marks = self._preprocess(text, strategy)

        # 2. 获取分块器
        splitter = self._get_splitter(strategy.splitter_type.value)

        # 3. 执行分块
        raw_chunks = splitter.split(processed_text, strategy, structure_marks)

        # 4. 后处理
        chunks = self._postprocess(raw_chunks, strategy)

        # 5. 质量检查与修复
        chunks = self.quality_checker.check_and_fix(chunks, strategy)

        # 6. 元数据注入
        chunks = self._inject_metadata(chunks, doc_id, doc_metadata, strategy)

        # 7. 计算统计信息
        result = self._build_result(doc_id, chunks, strategy, text, start_time)

        return result

    def _preprocess(self, text: str, strategy: "ChunkStrategy") -> tuple:
        """预处理流水线"""
        structure_marks = []
        for processor in self.preprocessors:
            text, marks = processor.process(text, strategy)
            structure_marks.extend(marks)
        return text, structure_marks

    def _postprocess(
        self, chunks: List[Chunk], strategy: "ChunkStrategy"
    ) -> List[Chunk]:
        """后处理流水线"""
        for processor in self.postprocessors:
            chunks = processor.process(chunks, strategy)
        return chunks

    def _inject_metadata(
        self,
        chunks: List[Chunk],
        doc_id: str,
        doc_metadata: Dict,
        strategy: "ChunkStrategy",
    ) -> List[Chunk]:
        """注入元数据"""
        for chunk in chunks:
            chunk.metadata.update(
                {
                    "doc_id": doc_id,
                    "strategy": strategy.name,
                    "splitter": strategy.splitter_type.value,
                    **doc_metadata,
                }
            )
            # 计算token数
            if self.tokenizer:
                chunk.token_count = len(self.tokenizer.encode(chunk.content))
            chunk.char_count = len(chunk.content)
        return chunks

    def _build_result(
        self,
        doc_id: str,
        chunks: List[Chunk],
        strategy: "ChunkStrategy",
        original_text: str,
        start_time: float,
    ) -> ChunkingResult:
        """构建结果"""
        total_chars = len(original_text)
        avg_size = sum(c.char_count for c in chunks) / max(len(chunks), 1)

        # 质量报告
        quality_report = {
            "processing_time_ms": round((time.time() - start_time) * 1000, 2),
            "total_chunks": len(chunks),
            "empty_chunks": sum(1 for c in chunks if not c.content.strip()),
            "oversized_chunks": sum(
                1 for c in chunks if c.char_count > strategy.max_chunk_length
            ),
            "undersized_chunks": sum(
                1 for c in chunks if c.char_count < strategy.min_chunk_length
            ),
            "avg_quality_score": sum(c.quality_score for c in chunks)
            / max(len(chunks), 1),
        }

        return ChunkingResult(
            doc_id=doc_id,
            chunks=chunks,
            strategy_name=strategy.name,
            total_chars=total_chars,
            avg_chunk_size=avg_size,
            quality_report=quality_report,
        )

    def register_splitter(self, name: str, splitter: "BaseSplitter"):
        self.splitters[name] = splitter

    def _get_splitter(self, name: str) -> "BaseSplitter":
        if name not in self.splitters:
            raise KeyError(f"未知分块器: {name}")
        return self.splitters[name]

    def _register_default_splitters(self):
        """注册默认分块器"""
        self.register_splitter("recursive", RecursiveSplitter())
        self.register_splitter("markdown_header", MarkdownHeaderSplitter())
        self.register_splitter("semantic", SemanticSplitter(self.embedding_model))
        self.register_splitter("code_ast", CodeASTSplitter())
        self.register_splitter("qa_extractor", QASplitter())
        self.register_splitter("table_aware", TableAwareSplitter())
        self.register_splitter("hierarchical", HierarchicalSplitter())
        self.register_splitter("fixed_size", FixedSizeSplitter())
        self.register_splitter("sentence", SentenceSplitter())

    def _register_default_processors(self):
        """注册默认处理器"""
        self.preprocessors = [
            WhitespaceNormalizer(),
            EncodingFixer(),
            StructureMarker(),
        ]
        self.postprocessors = [OverlapInjector(), Deduplicator(), ShortChunkMerger()]
