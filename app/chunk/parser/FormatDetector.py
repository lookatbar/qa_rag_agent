import magic
import mimetypes
from pathlib import Path
from enum import Enum

# 格式识别


class DocType(Enum):
    PDF = "pdf"
    WORD = "docx"
    EXCEL = "xlsx"
    PPT = "pptx"
    MARKDOWN = "markdown"
    HTML = "html"
    TXT = "txt"
    CSV = "csv"
    CODE = "code"
    IMAGE = "image"
    UNKNOWN = "unknown"

class FormatDetector:
    """多维度格式识别，防止伪装扩展名攻击"""
    
    def detect(self, file_path: bytes | str) -> DocType:
        # 1. 魔数识别（最可靠）
        mime = magic.from_buffer(file_path[:2048], mime=True) if isinstance(file_path, bytes) else magic.from_file(file_path, mime=True)
        
        # 2. 扩展名辅助
        ext = Path(str(file_path)).suffix.lower() if isinstance(file_path, str) else ""
        
        # MIME到DocType映射
        mime_map = {
            'application/pdf': DocType.PDF,
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document': DocType.WORD,
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': DocType.EXCEL,
            'application/vnd.openxmlformats-officedocument.presentationml.presentation': DocType.PPT,
            'text/markdown': DocType.MARKDOWN,
            'text/html': DocType.HTML,
            'text/plain': DocType.TXT,
            'text/csv': DocType.CSV,
            'image/': DocType.IMAGE,
        }
        
        for prefix, doc_type in mime_map.items():
            if mime.startswith(prefix) if prefix.endswith('/') else mime == prefix:
                return doc_type
        
        # 代码文件扩展名判断
        code_exts = {'.py', '.js', '.java', '.go', '.rs', '.cpp', '.c', '.h', '.ts', '.sql', '.sh'}
        if ext in code_exts:
            return DocType.CODE
            
        return DocType.UNKNOWN