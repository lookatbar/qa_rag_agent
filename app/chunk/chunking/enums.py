from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any, Callable
from enum import Enum
import hashlib
import time

class ChunkType(Enum):
    TEXT = "text"           # 普通文本
    HEADING = "heading"     # 标题块
    TABLE = "table"         # 表格块
    CODE = "code"           # 代码块
    QA_PAIR = "qa_pair"     # 问答对
    IMAGE_DESC = "image"    # 图片描述
    PARENT = "parent"       # 父块（仅用于层级索引）
    CHILD = "child"         # 子块（检索用）

@dataclass
class Chunk:
    id: str = field(default_factory=lambda: hashlib.md5(str(time.time()).encode()).hexdigest()[:16])
    content: str = ""
    type: ChunkType = ChunkType.TEXT
    index: int = 0                    # 在文档中的序号
    start_pos: int = 0                # 在原文中的起始位置
    end_pos: int = 0                  # 在原文中的结束位置
    metadata: Dict[str, Any] = field(default_factory=dict)
    parent_id: Optional[str] = None   # 父块ID（层级结构）
    children_ids: List[str] = field(default_factory=list)
    token_count: int = 0              # 预估token数
    char_count: int = 0               # 字符数
    quality_score: float = 1.0        # 质量评分 0-1
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "content": self.content,
            "type": self.type.value,
            "index": self.index,
            "start_pos": self.start_pos,
            "end_pos": self.end_pos,
            "metadata": self.metadata,
            "parent_id": self.parent_id,
            "children_ids": self.children_ids,
            "token_count": self.token_count,
            "char_count": self.char_count,
            "quality_score": self.quality_score
        }

@dataclass
class ChunkingResult:
    doc_id: str
    chunks: List[Chunk]
    strategy_name: str
    total_chars: int
    avg_chunk_size: float
    quality_report: Dict[str, Any] = field(default_factory=dict)