"""
对外公共 API：文档分片服务
========================================

基于「文档分类 → 策略路由 → 动态分块」流水线，封装以下能力：

    1. chunk_file()          ——  从文件路径一键完成：解析 → 分类 → 路由 → 分块
    2. chunk_text()          ——  对已有的文本字符串执行：分类 → 路由 → 分块
    3. classify()            ——  单独的文档分类（不做分块，输出分类结果）
    4. parse_file()          ——  单独的文档解析（不做分类和分块，返回解析结构）
    5. register_strategy()   ——  运行时注册自定义分片策略
    6. add_route_rule()      ——  运行时添加路由规则（文档类型 → 策略映射）
    7. list_strategies()     ——  列出当前所有可用的分片策略
    8. ChunkService          ——  可复用的服务实例（持有配置、统计和扩展策略）

典型用法
--------
>>> from app.chunk import chunk_file, chunk_text, ChunkService
>>>
>>> # 方式一：直接调用函数（最简洁）
>>> result = chunk_file("./docs/员工手册.pdf")
>>> print(result["doc_type"], result["chunk_count"])
>>> print(result["chunks"][0]["content"])
>>>
>>> # 方式二：创建可复用实例（支持自定义策略、调参）
>>> service = ChunkService(enable_dynamic_tuning=True)
>>> service.register_strategy(name="my_code", ...)
>>> result = service.chunk_text(code_str, file_path="demo.py")
"""

from __future__ import annotations

import os
import time
from dataclasses import asdict
from typing import Any, Dict, List, Optional, Union

# ---------------------------------------------------------------------------
# 内部模块
# ---------------------------------------------------------------------------
from app.chunk.parser.DocumentParserFactory import DocumentParserFactory
from app.chunk.parser.ParsedDocument import ParsedDocument

from app.chunk.classifier.emuns import DocCategory, DocSubCategory, ClassificationResult
from app.chunk.classifier.AdaptiveDocumentClassifier import AdaptiveDocumentClassifier
from app.chunk.classifier.ClassificationPipeline import ClassificationPipeline

from app.chunk.router.enum import ChunkStrategy, SplitterType, RouteRule
from app.chunk.router.StrategyRegistry import StrategyRegistry
from app.chunk.router.StrategyRouter import StrategyRouter
from app.chunk.router.SplitterEngine import SplitterEngine
from app.chunk.router.DynamicParameterTuner import DynamicParameterTuner
from app.config.config import settings


# ===========================================================================
# 可复用的服务实例
# ===========================================================================
class ChunkService:
    """
    可复用的分片服务实例。

    相比直接调用 ``chunk_file`` / ``chunk_text`` 函数，实例方式的优势：
      * 可持有自定义策略 / 路由规则 / 配置
      * 内部组件（分类器、解析器、注册表）只初始化一次
      * 支持跨调用的统计信息
    """

    def __init__(
        self,
        *,
        enable_dynamic_tuning: bool = True,
        enable_classifier: bool = True,
        # ---- 分类器可选参数 ----
        llm_api_key: Optional[str] = None,
        llm_api_base_url: Optional[str] = None,
        bert_model_path: Optional[str] = None,
        l2_threshold: float = 0.75,
        l3_threshold: float = 0.70,
        review_threshold: float = 0.6,
    ) -> None:
        # 文档解析器
        self.parser_factory: DocumentParserFactory = DocumentParserFactory()

        # 分类器（可选关闭）
        self.classifier: Optional[AdaptiveDocumentClassifier] = None
        self.classification_pipeline: Optional[ClassificationPipeline] = None
        if enable_classifier:
            try:
                self.classifier = AdaptiveDocumentClassifier(
                    llm_api_key=llm_api_key,
                    llm_api_base_url=llm_api_base_url,
                    bert_model_path=bert_model_path,
                    l2_threshold=l2_threshold,
                    l3_threshold=l3_threshold,
                )
                self.classification_pipeline = ClassificationPipeline(
                    classifier=self.classifier,
                    review_threshold=review_threshold,
                )
            except Exception as exc:  # pragma: no cover - 环境缺失时降级
                import warnings
                warnings.warn(f"分类器初始化失败（将降级为仅基于扩展名分类）：{exc}")
                self.classifier = None
                self.classification_pipeline = None

        # 策略 & 路由
        self.registry: StrategyRegistry = StrategyRegistry()
        self.router: StrategyRouter = StrategyRouter(self.registry)
        self.splitter_engine: SplitterEngine = SplitterEngine()
        self.tuner: Optional[DynamicParameterTuner] = (
            DynamicParameterTuner() if enable_dynamic_tuning else None
        )

        # 统计
        self._stats: Dict[str, Any] = {
            "total_processed": 0,
            "strategy_usage": {},
            "avg_chunk_count": 0.0,
            "avg_latency_ms": 0.0,
        }

    # ------------------------------------------------------------------
    # 对外方法
    # ------------------------------------------------------------------
    def chunk_file(
        self,
        file_path: str,
        *,
        doc_type: Optional[Union[str, DocCategory]] = None,
        mime_type: str = "",
        metadata: Optional[Dict[str, Any]] = None,
        force_strategy: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        从文件路径完整执行分片流水线：

            文件解析 → 自动分类 → 策略路由 → 动态调参 → 分块

        Parameters
        ----------
        file_path:
            本地文件绝对/相对路径。
        doc_type:
            手动指定文档大类（字符串或 DocCategory 枚举），指定后将跳过自动分类。
            例如 ``"code"``、``"policy"``、``"faq"``、``"tabular"`` 等。
        mime_type:
            手动指定 MIME，留空则尝试自动检测。
        metadata:
            会被注入到每个 chunk 的 metadata 字段中。
        force_strategy:
            直接跳过路由，强制使用指定策略名（例如 ``"code_ast"`` / ``"faq_qa"``）。

        Returns
        -------
        dict
            结构参考模块文档中的 ``_build_public_result``。
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在：{file_path}")

        start = time.time()

        # Step 1: 解析文件
        parsed: ParsedDocument = self.parser_factory.parse(file_path)
        raw_text = parsed.raw_text or ""

        # 从解析结果抽取元数据（合并用户 metadata）
        extra_meta = {**(parsed.metadata or {})}
        extra_meta.setdefault("source_file", os.path.abspath(file_path))
        extra_meta.setdefault("file_name", os.path.basename(file_path))
        if parsed.title:
            extra_meta.setdefault("doc_title", parsed.title)
        if metadata:
            extra_meta.update(metadata)

        return self._chunk_common(
            text=raw_text,
            file_path=file_path,
            mime_type=mime_type,
            metadata=extra_meta,
            doc_type_override=doc_type,
            force_strategy=force_strategy,
            parsed_document=parsed,
            _start_time=start,
        )

    def chunk_text(
        self,
        text: str,
        *,
        file_path: str = "",
        doc_type: Optional[Union[str, DocCategory]] = None,
        mime_type: str = "",
        metadata: Optional[Dict[str, Any]] = None,
        force_strategy: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        对文本字符串执行分片流水线：自动分类 → 策略路由 → 动态调参 → 分块。

        Parameters
        ----------
        text:
            待分块的纯文本。
        file_path:
            可选；如果此文本来源于某文件，提供路径有助于分类 / 路由判断。
        doc_type:
            手动指定文档大类（跳过自动分类）。
        mime_type:
            可选 MIME。
        metadata:
            注入每个 chunk 的 metadata。
        force_strategy:
            强制使用指定策略名（跳过路由）。
        """
        if not isinstance(text, str) or not text.strip():
            return self._empty_result("empty_text")

        return self._chunk_common(
            text=text,
            file_path=file_path,
            mime_type=mime_type,
            metadata=metadata or {},
            doc_type_override=doc_type,
            force_strategy=force_strategy,
            parsed_document=None,
            _start_time=time.time(),
        )

    # ------------------------------------------------------------------
    # 单独：分类 / 解析
    # ------------------------------------------------------------------
    def classify(
        self,
        file_path: str = "",
        text: Optional[str] = None,
        mime_type: str = "",
    ) -> Dict[str, Any]:
        """
        仅执行文档分类，不做分块。

        返回：
        {
            "category": "technical",
            "sub_category": "api_doc" | None,
            "confidence": 0.92,
            "method": "rule" | "heuristic" | "bert" | "llm" | "fallback",
            "reasoning": "...",
            "suggested_strategy": "api_structured",
            "needs_review": False,
            "features": { ... }
        }
        """
        if not file_path and not text:
            raise ValueError("classify() 需要提供 file_path 或 text 参数之一")

        # 分类流水线（含低置信度审核判断）
        if self.classification_pipeline is not None and file_path:
            pipe_result = self.classification_pipeline.process(file_path, text)
            if pipe_result["status"] == "pending_review":
                cr: ClassificationResult = pipe_result["auto_classification"]
                return {
                    **_classification_result_to_dict(cr),
                    "needs_review": True,
                }
            cr = pipe_result["classification"]
            return {**_classification_result_to_dict(cr), "needs_review": False}

        # 降级：直接走自适应分类器
        if self.classifier is not None:
            cr = self.classifier.classify(
                file_path=file_path or "in-memory.txt",
                text=text,
                mime_type=mime_type or None,
            )
            needs_review = cr.confidence < (
                self.classification_pipeline.review_threshold
                if self.classification_pipeline
                else 0.6
            )
            return {**_classification_result_to_dict(cr), "needs_review": needs_review}

        # 再降级：基于扩展名 / 文件名的快速猜测
        guessed = _guess_doc_type_by_path(file_path)
        return {
            "category": guessed,
            "sub_category": None,
            "confidence": 0.3,
            "method": "extension_guess",
            "reasoning": "分类器未启用，仅按扩展名推断",
            "suggested_strategy": "default_recursive",
            "features": {},
            "needs_review": True,
        }

    def parse_file(self, file_path: str) -> Dict[str, Any]:
        """
        仅执行文档解析（不分类、不分块），返回解析结构。

        便于上层业务在分块前做自定义处理（如表格单独存储、图片描述注入等）。
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在：{file_path}")

        doc = self.parser_factory.parse(file_path)
        return {
            "title": doc.title,
            "raw_text": doc.raw_text,
            "metadata": doc.metadata,
            "elements": [
                {
                    "type": e.type.value,
                    "content": e.content,
                    "level": e.level,
                    "page_num": e.page_num,
                    "metadata": e.metadata,
                }
                for e in doc.elements
            ],
            "table_count": len(doc.tables),
            "quality_score": doc.quality_score,
            "parsing_errors": doc.parsing_errors,
        }

    # ------------------------------------------------------------------
    # 策略 & 路由扩展
    # ------------------------------------------------------------------
    def register_strategy(
        self,
        *,
        name: str,
        splitter_type: Union[str, SplitterType],
        chunk_size: int = 512,
        chunk_overlap: int = 50,
        separators: Optional[List[str]] = None,
        extra_params: Optional[Dict[str, Any]] = None,
        min_chunk_length: int = 10,
        max_chunk_length: int = 8000,
        as_default: bool = False,
    ) -> "ChunkService":
        """
        运行时注册自定义分片策略。示例::

            service.register_strategy(
                name="legal_doc",
                splitter_type="hierarchical",
                chunk_size=300,
                chunk_overlap=60,
                extra_params={
                    "parent_chunk_size": 2000,
                    "header_splitters": [("第.+条", 1)],
                },
            )
        """
        if isinstance(splitter_type, str):
            splitter_type = SplitterType(splitter_type)
        strategy = ChunkStrategy(
            name=name,
            splitter_type=splitter_type,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=separators or [],
            extra_params=extra_params or {},
            min_chunk_length=min_chunk_length,
            max_chunk_length=max_chunk_length,
        )
        self.registry.register(strategy)
        if as_default:
            self.registry.set_default(name)
        return self

    def add_route_rule(
        self,
        *,
        strategy_name: str,
        doc_categories: Optional[List[str]] = None,
        doc_subcategories: Optional[List[str]] = None,
        file_extensions: Optional[List[str]] = None,
        mime_types: Optional[List[str]] = None,
        content_patterns: Optional[List[str]] = None,
        priority: int = 50,
        match_mode: str = "any",
    ) -> "ChunkService":
        """添加自定义路由规则。匹配到后会优先使用指定策略。"""
        if strategy_name not in self.registry.list_strategies():
            raise ValueError(
                f"策略 {strategy_name} 尚未注册；"
                f"当前可用策略：{self.registry.list_strategies()}"
            )
        rule = RouteRule(
            doc_categories=doc_categories or [],
            doc_subcategories=doc_subcategories or [],
            file_extensions=file_extensions or [],
            mime_types=mime_types or [],
            content_patterns=content_patterns or [],
            priority=priority,
            strategy_name=strategy_name,
            match_mode=match_mode,
        )
        self.registry.add_rule(rule)
        # 清空路由器缓存，保证新规则生效
        self.router._match_cache.clear()  # noqa: SLF001
        return self

    def list_strategies(self) -> List[Dict[str, Any]]:
        """列出当前所有已注册的分片策略。"""
        result = []
        for name in self.registry.list_strategies():
            s = self.registry.get_strategy(name)
            result.append(
                {
                    "name": s.name,
                    "splitter_type": s.splitter_type.value,
                    "chunk_size": s.chunk_size,
                    "chunk_overlap": s.chunk_overlap,
                    "separators": s.separators,
                    "extra_params": s.extra_params,
                }
            )
        return result

    def list_rules(self) -> List[Dict[str, Any]]:
        """列出当前所有路由规则。"""
        return [
            {
                "doc_categories": r.doc_categories,
                "doc_subcategories": r.doc_subcategories,
                "file_extensions": r.file_extensions,
                "mime_types": r.mime_types,
                "content_patterns": r.content_patterns,
                "priority": r.priority,
                "strategy_name": r.strategy_name,
                "match_mode": r.match_mode,
            }
            for r in self.registry.list_rules()
        ]

    # ------------------------------------------------------------------
    # 统计
    # ------------------------------------------------------------------
    def get_stats(self) -> Dict[str, Any]:
        return {
            **self._stats,
            "classifier_stats": (
                self.classifier.get_stats() if self.classifier else None
            ),
        }

    # ------------------------------------------------------------------
    # 内部核心流水线
    # ------------------------------------------------------------------
    def _chunk_common(
        self,
        *,
        text: str,
        file_path: str,
        mime_type: str,
        metadata: Dict[str, Any],
        doc_type_override: Optional[Union[str, DocCategory]],
        force_strategy: Optional[str],
        parsed_document: Optional[ParsedDocument],
        _start_time: float,
    ) -> Dict[str, Any]:
        classification_dict: Optional[Dict[str, Any]] = None
        classification_obj: Optional[ClassificationResult] = None

        # --- 1. 分类（或使用指定类型） ---
        if force_strategy is None:
            if doc_type_override is not None:
                # 手动指定大类 → 构造最小可用分类对象，供路由匹配
                cat_value = (
                    doc_type_override.value
                    if isinstance(doc_type_override, DocCategory)
                    else str(doc_type_override)
                )
                classification_obj = ClassificationResult(
                    category=DocCategory(cat_value)
                    if cat_value in [e.value for e in DocCategory]
                    else DocCategory.UNKNOWN,
                    sub_category=None,
                    confidence=1.0,
                    method="manual_override",
                    features={},
                    reasoning="用户手动指定 doc_type",
                    suggested_strategy="default_recursive",
                )
                classification_dict = _classification_result_to_dict(
                    classification_obj
                )
            else:
                # 走自动分类
                try:
                    classify_res = self.classify(
                        file_path=file_path, text=text, mime_type=mime_type
                    )
                    classification_dict = classify_res
                    classification_obj = _dict_to_classification_result(classify_res)
                except Exception as exc:  # pragma: no cover
                    classification_dict = {
                        "category": "unknown",
                        "sub_category": None,
                        "confidence": 0.0,
                        "method": "error",
                        "reasoning": f"分类异常：{exc}",
                        "suggested_strategy": "default_recursive",
                        "features": {},
                        "needs_review": True,
                    }
                    classification_obj = None

        # --- 2. 选择策略 ---
        if force_strategy:
            if force_strategy not in self.registry.list_strategies():
                raise ValueError(
                    f"未知策略：{force_strategy}；"
                    f"可用策略：{self.registry.list_strategies()}"
                )
            strategy = self.registry.get_strategy(force_strategy)
        else:
            strategy = self.router.route(
                classification_obj,
                file_path=file_path,
                text_sample=text[:3000],
                mime_type=mime_type,
            )

        # --- 3. 动态调参 ---
        if self.tuner is not None:
            strategy = self.tuner.tune(text, strategy)

        # --- 4. 执行分块 ---
        chunks: List[Dict[str, Any]] = self.splitter_engine.execute(
            text, strategy, metadata=metadata
        )

        # --- 5. 质量 & 统计 ---
        quality = self._quick_quality_report(chunks, strategy, text)

        latency_ms = round((time.time() - _start_time) * 1000, 2)
        self._update_stats(strategy.name, len(chunks), latency_ms)

        return self._build_public_result(
            classification=classification_dict or {},
            strategy=strategy,
            chunks=chunks,
            quality=quality,
            file_path=file_path,
            parsed_document=parsed_document,
            latency_ms=latency_ms,
        )

    # ------------------------------------------------------------------
    # 辅助
    # ------------------------------------------------------------------
    @staticmethod
    def _quick_quality_report(
        chunks: List[Dict[str, Any]], strategy: ChunkStrategy, original_text: str
    ) -> Dict[str, Any]:
        total_chunks = len(chunks)
        char_counts = [len(c.get("content", "")) for c in chunks]
        empty = sum(1 for s in char_counts if s == 0)
        oversized = sum(1 for s in char_counts if s > strategy.max_chunk_length)
        undersized = sum(1 for s in char_counts if 0 < s < strategy.min_chunk_length)
        avg = sum(char_counts) / max(total_chunks, 1)
        return {
            "total_chunks": total_chunks,
            "empty_chunks": empty,
            "oversized_chunks": oversized,
            "undersized_chunks": undersized,
            "avg_chunk_chars": round(avg, 2),
            "original_chars": len(original_text),
            "min_chunk_length": strategy.min_chunk_length,
            "max_chunk_length": strategy.max_chunk_length,
        }

    def _update_stats(
        self, strategy_name: str, chunk_count: int, latency_ms: float
    ) -> None:
        s = self._stats
        s["total_processed"] += 1
        s["strategy_usage"][strategy_name] = (
            s["strategy_usage"].get(strategy_name, 0) + 1
        )
        total = s["total_processed"]
        s["avg_chunk_count"] = (
            s["avg_chunk_count"] * (total - 1) + chunk_count
        ) / total
        s["avg_latency_ms"] = (
            s["avg_latency_ms"] * (total - 1) + latency_ms
        ) / total

    @staticmethod
    def _build_public_result(
        *,
        classification: Dict[str, Any],
        strategy: ChunkStrategy,
        chunks: List[Dict[str, Any]],
        quality: Dict[str, Any],
        file_path: str,
        parsed_document: Optional[ParsedDocument],
        latency_ms: float,
    ) -> Dict[str, Any]:
        """统一对外返回结构。"""
        result: Dict[str, Any] = {
            # 文档识别
            "doc_type": classification.get("category", "unknown"),
            "doc_sub_type": classification.get("sub_category"),
            "classification_confidence": classification.get("confidence", 0.0),
            "classification_method": classification.get("method", ""),
            "needs_review": classification.get("needs_review", False),
            "classification_reasoning": classification.get("reasoning", ""),
            # 策略
            "strategy_used": strategy.name,
            "splitter_type": strategy.splitter_type.value,
            "parameters": {
                "chunk_size": strategy.chunk_size,
                "chunk_overlap": strategy.chunk_overlap,
                "separators": strategy.separators,
                "extra_params": strategy.extra_params,
            },
            # 分块结果
            "chunk_count": len(chunks),
            "chunks": chunks,
            # 质量报告
            "quality": quality,
            # 其他信息
            "file_path": file_path,
            "latency_ms": latency_ms,
        }
        if parsed_document is not None:
            result["parsed"] = {
                "title": parsed_document.title,
                "metadata": parsed_document.metadata,
                "table_count": len(parsed_document.tables),
                "parsing_errors": parsed_document.parsing_errors,
            }
        return result

    @staticmethod
    def _empty_result(reason: str) -> Dict[str, Any]:
        return {
            "doc_type": "unknown",
            "doc_sub_type": None,
            "classification_confidence": 0.0,
            "classification_method": "skip",
            "needs_review": False,
            "classification_reasoning": reason,
            "strategy_used": "none",
            "splitter_type": "none",
            "parameters": {},
            "chunk_count": 0,
            "chunks": [],
            "quality": {
                "total_chunks": 0,
                "empty_chunks": 0,
                "oversized_chunks": 0,
                "undersized_chunks": 0,
                "avg_chunk_chars": 0,
                "original_chars": 0,
            },
            "file_path": "",
            "latency_ms": 0.0,
        }


# ===========================================================================
# 模块级便捷函数（内部维护一个默认单例 ChunkService）
# ===========================================================================
_DEFAULT_SERVICE: Optional[ChunkService] = None


def _get_default_service() -> ChunkService:
    global _DEFAULT_SERVICE
    if _DEFAULT_SERVICE is None:
        _DEFAULT_SERVICE = ChunkService(
        llm_api_key = settings.llm_api_key,
        llm_api_base_url = settings.llm_base_url,
        bert_model_path = settings.chunk_bert_model_path,
        l2_threshold = settings.chunk_l2_threshold,
        l3_threshold = settings.chunk_l3_threshold,
        review_threshold = settings.chunk_review_threshold
    )
    return _DEFAULT_SERVICE


def chunk_file(
    file_path: str,
    *,
    doc_type: Optional[Union[str, DocCategory]] = None,
    mime_type: str = "",
    metadata: Optional[Dict[str, Any]] = None,
    force_strategy: Optional[str] = None,
) -> Dict[str, Any]:
    """
    从文件一键分片（便捷函数）。参数含义参见 :meth:`ChunkService.chunk_file`。
    """
    return _get_default_service().chunk_file(
        file_path,
        doc_type=doc_type,
        mime_type=mime_type,
        metadata=metadata,
        force_strategy=force_strategy,
    )


def chunk_text(
    text: str,
    *,
    file_path: str = "",
    doc_type: Optional[Union[str, DocCategory]] = None,
    mime_type: str = "",
    metadata: Optional[Dict[str, Any]] = None,
    force_strategy: Optional[str] = None,
) -> Dict[str, Any]:
    """
    对文本一键分片（便捷函数）。参数含义参见 :meth:`ChunkService.chunk_text`。
    """
    return _get_default_service().chunk_text(
        text,
        file_path=file_path,
        doc_type=doc_type,
        mime_type=mime_type,
        metadata=metadata,
        force_strategy=force_strategy,
    )


def classify(
    file_path: str = "",
    text: Optional[str] = None,
    mime_type: str = "",
) -> Dict[str, Any]:
    """仅执行文档分类。参数含义参见 :meth:`ChunkService.classify`。"""
    return _get_default_service().classify(
        file_path=file_path, text=text, mime_type=mime_type
    )


def parse_file(file_path: str) -> Dict[str, Any]:
    """仅执行文档解析。参数含义参见 :meth:`ChunkService.parse_file`。"""
    return _get_default_service().parse_file(file_path)


def register_strategy(
    *,
    name: str,
    splitter_type: Union[str, SplitterType],
    chunk_size: int = 512,
    chunk_overlap: int = 50,
    separators: Optional[List[str]] = None,
    extra_params: Optional[Dict[str, Any]] = None,
    min_chunk_length: int = 10,
    max_chunk_length: int = 8000,
    as_default: bool = False,
) -> ChunkService:
    """在默认单例上注册自定义策略。"""
    return _get_default_service().register_strategy(
        name=name,
        splitter_type=splitter_type,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=separators,
        extra_params=extra_params,
        min_chunk_length=min_chunk_length,
        max_chunk_length=max_chunk_length,
        as_default=as_default,
    )


def add_route_rule(
    *,
    strategy_name: str,
    doc_categories: Optional[List[str]] = None,
    doc_subcategories: Optional[List[str]] = None,
    file_extensions: Optional[List[str]] = None,
    mime_types: Optional[List[str]] = None,
    content_patterns: Optional[List[str]] = None,
    priority: int = 50,
    match_mode: str = "any",
) -> ChunkService:
    """在默认单例上添加路由规则。"""
    return _get_default_service().add_route_rule(
        strategy_name=strategy_name,
        doc_categories=doc_categories,
        doc_subcategories=doc_subcategories,
        file_extensions=file_extensions,
        mime_types=mime_types,
        content_patterns=content_patterns,
        priority=priority,
        match_mode=match_mode,
    )


def list_strategies() -> List[Dict[str, Any]]:
    """列出默认单例已注册的所有策略。"""
    return _get_default_service().list_strategies()


def list_rules() -> List[Dict[str, Any]]:
    """列出默认单例已配置的所有路由规则。"""
    return _get_default_service().list_rules()


def get_service_stats() -> Dict[str, Any]:
    """返回默认单例的运行统计。"""
    return _get_default_service().get_stats()


def reset_default_service() -> None:
    """清空默认单例（主要用于测试）。"""
    global _DEFAULT_SERVICE
    _DEFAULT_SERVICE = None


# ===========================================================================
# 私有辅助
# ===========================================================================
def _classification_result_to_dict(cr: ClassificationResult) -> Dict[str, Any]:
    """把内部分类结果 dataclass 转为可 JSON 序列化的 dict。"""

    def _val(x):
        return x.value if x is not None and hasattr(x, "value") else x

    return {
        "category": _val(cr.category),
        "sub_category": _val(cr.sub_category),
        "confidence": float(cr.confidence),
        "method": cr.method,
        "features": cr.features or {},
        "reasoning": cr.reasoning or "",
        "suggested_strategy": cr.suggested_strategy or "default_recursive",
    }


def _dict_to_classification_result(d: Dict[str, Any]) -> ClassificationResult:
    """反向构造（用于路由匹配阶段，路由内部会访问 category / sub_category 属性）。"""
    try:
        cat = DocCategory(d.get("category") or "unknown")
    except ValueError:
        cat = DocCategory.UNKNOWN

    sub = d.get("sub_category")
    sub_obj: Optional[DocSubCategory] = None
    if sub is not None:
        try:
            sub_obj = DocSubCategory(sub)
        except ValueError:
            sub_obj = None

    return ClassificationResult(
        category=cat,
        sub_category=sub_obj,
        confidence=float(d.get("confidence") or 0.0),
        method=d.get("method") or "",
        features=d.get("features") or {},
        reasoning=d.get("reasoning") or "",
        suggested_strategy=d.get("suggested_strategy") or "default_recursive",
    )


def _guess_doc_type_by_path(file_path: str) -> str:
    """极简扩展名猜测（分类器不可用时的最后兜底）。"""
    ext_map = {
        ".py": "code", ".js": "code", ".java": "code", ".go": "code",
        ".ts": "code", ".tsx": "code", ".sql": "code", ".c": "code",
        ".cpp": "code", ".h": "code",
        ".md": "technical", ".rst": "technical", ".txt": "unknown",
        ".pdf": "unknown",
        ".doc": "policy", ".docx": "policy",
        ".xls": "tabular", ".xlsx": "tabular", ".csv": "tabular",
        ".html": "technical", ".xml": "technical", ".json": "tabular",
        ".log": "log",
    }
    ext = os.path.splitext(file_path or "")[1].lower()
    return ext_map.get(ext, "unknown")
