from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum


#内容提取层 ：解析前先定义统一的输出结构，所有解析器都输出此格式

class ElementType(Enum):
    TEXT = "text"           # 普通段落
    HEADING = "heading"     # 标题（带层级）
    TABLE = "table"         # 表格
    LIST = "list"           # 列表
    CODE = "code"           # 代码块
    IMAGE = "image"         # 图片（含OCR文本）
    FORMULA = "formula"     # 数学公式
    QUOTE = "quote"         # 引用块
    PAGE_BREAK = "page_break"
    FOOTER = "footer"
    HEADER = "header"

@dataclass
class DocumentElement:
    type: ElementType
    content: str
    level: int = 0              # 标题层级 / 列表层级
    metadata: Dict[str, Any] = field(default_factory=dict)
    bbox: Optional[tuple] = None  # 边界框 (x1, y1, x2, y2)
    page_num: int = 0
    children: List['DocumentElement'] = field(default_factory=list)

@dataclass
class ParsedDocument:
    title: str = ""
    elements: List[DocumentElement] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    raw_text: str = ""          # 纯文本备份
    tables: List[List[List[str]]] = field(default_factory=list)  # 结构化表格
    quality_score: float = 0.0   # 解析质量评分
    parsing_errors: List[str] = field(default_factory=list)