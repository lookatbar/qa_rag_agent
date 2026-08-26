"""
app.chunk
=========

智能文档分片模块：自动识别文档类型 → 选择最优分片策略 → 动态分块。

对外暴露两套调用方式（功能等价）：

**便捷函数（无需实例化，推荐大多数场景）**

>>> from app.chunk import chunk_file, chunk_text, classify, parse_file
>>> result = chunk_file("/path/to/doc.pdf")
>>> result = chunk_text("一些文本内容", file_path="faq.md")

**可复用实例（需要自定义策略/规则、收集统计信息时使用）**

>>> from app.chunk import ChunkService
>>> service = ChunkService(enable_dynamic_tuning=True)
>>> service.register_strategy(name="my_strategy", splitter_type="recursive", ...)
>>> result = service.chunk_file("/path/to/doc.pdf")
>>> print(service.get_stats())
"""

from __future__ import annotations

# ---------------- 便捷函数（面向外部直接调用） ----------------
from app.chunk.chunk import (
    chunk_file,
    chunk_text,
    classify,
    parse_file,
    register_strategy,
    add_route_rule,
    list_strategies,
    list_rules,
    get_service_stats,
    reset_default_service,
)

# ---------------- 可复用服务实例 ----------------
from app.chunk.chunk import ChunkService

# ---------------- 常用枚举（便于调用方做类型匹配） ----------------
from app.chunk.classifier.emuns import DocCategory, DocSubCategory
from app.chunk.router.enum import SplitterType

# ---------------- 分类结果类型（做强类型提示时使用） ----------------
from app.chunk.classifier.emuns import ClassificationResult
from app.chunk.router.enum import ChunkStrategy, RouteRule

__all__ = [
    # 便捷函数
    "chunk_file",
    "chunk_text",
    "classify",
    "parse_file",
    "register_strategy",
    "add_route_rule",
    "list_strategies",
    "list_rules",
    "get_service_stats",
    "reset_default_service",
    # 可复用服务
    "ChunkService",
    # 枚举
    "DocCategory",
    "DocSubCategory",
    "SplitterType",
    # 数据结构
    "ClassificationResult",
    "ChunkStrategy",
    "RouteRule",
]
