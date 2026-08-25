from dataclasses import dataclass, field
from typing import Callable, Optional, Dict, Any, List, Union
from enum import Enum
import json

class SplitterType(Enum):
    RECURSIVE = "recursive"           # 递归字符分割
    MARKDOWN_HEADER = "markdown_header"  # Markdown标题分割
    CODE_AST = "code_ast"             # 代码AST分割
    QA_EXTRACTOR = "qa_extractor"     # QA对提取
    TABLE_AWARE = "table_aware"       # 表格感知分割
    SEMANTIC = "semantic"             # 语义分割
    REGEX = "regex"                   # 正则分割
    HIERARCHICAL = "hierarchical"     # 层级父子分割
    FIXED_SIZE = "fixed_size"         # 固定大小
    JSON_STRUCTURE = "json_structure" # JSON结构分割

@dataclass
class ChunkStrategy:
    """分片策略配置"""
    name: str                       # 策略标识名
    splitter_type: SplitterType
    chunk_size: int = 512
    chunk_overlap: int = 50
    separators: List[str] = field(default_factory=list)
    
    # 扩展参数（各策略特有）
    extra_params: Dict[str, Any] = field(default_factory=dict)
    
    # 质量阈值
    min_chunk_length: int = 10      # 最小chunk长度
    max_chunk_length: int = 8000    # 最大chunk长度
    target_token_count: int = 256   # 目标token数（用于动态调整）
    
    # 元数据注入
    inject_metadata: Dict[str, str] = field(default_factory=dict)
    
    # 后处理钩子
    post_processors: List[str] = field(default_factory=list)

@dataclass
class RouteRule:
    """路由规则"""
    # 匹配条件（支持多维度）
    doc_categories: List[str] = field(default_factory=list)      # 大类匹配
    doc_subcategories: List[str] = field(default_factory=list)   # 子类匹配
    file_extensions: List[str] = field(default_factory=list)     # 扩展名匹配
    mime_types: List[str] = field(default_factory=list)          # MIME匹配
    content_patterns: List[str] = field(default_factory=list)    # 内容正则匹配
    
    # 匹配优先级（数字越大越优先）
    priority: int = 0
    
    # 目标策略
    strategy_name: str = ""
    
    # 条件组合方式：any / all
    match_mode: str = "any"