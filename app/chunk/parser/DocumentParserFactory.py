from app.chunk.parser.FormatDetector import FormatDetector
from app.chunk.parser.PDFParser import PDFParser
from app.chunk.parser.OfficeParser import OfficeParser
from app.chunk.parser.WebParser import WebParser
from app.chunk.parser.ParsedDocument import ParsedDocument
from app.chunk.parser.ParsedDocument import DocumentElement
from app.chunk.parser.ParsedDocument import ElementType
from app.chunk.parser.FormatDetector import DocType


class DocumentParserFactory:
    """解析器工厂，自动路由到对应解析器"""

    PARSERS = {
        DocType.PDF: PDFParser,
        DocType.WORD: OfficeParser,
        DocType.EXCEL: OfficeParser,
        DocType.PPT: OfficeParser,
        DocType.HTML: WebParser,
        DocType.MARKDOWN: WebParser,
    }

    def __init__(self):
        self.detector = FormatDetector()
        self._parser_instances = {}

    def parse(self, file_path: str) -> ParsedDocument:
        # 1. 检测格式
        doc_type = self.detector.detect(file_path)

        # 2. 获取解析器
        parser_class = self.PARSERS.get(doc_type)
        if not parser_class:
            # Fallback: 尝试作为纯文本读取
            return self._fallback_parse(file_path)

        # 3. 实例化（缓存）
        if doc_type not in self._parser_instances:
            self._parser_instances[doc_type] = parser_class()

        parser = self._parser_instances[doc_type]

        # 4. 调用对应方法
        if doc_type == DocType.PDF:
            return parser.parse(file_path)
        elif doc_type == DocType.WORD:
            return parser.parse_word(file_path)
        elif doc_type == DocType.EXCEL:
            return parser.parse_excel(file_path)
        elif doc_type == DocType.PPT:
            return parser.parse_ppt(file_path)
        elif doc_type in (DocType.HTML, DocType.MARKDOWN):
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            if doc_type == DocType.MARKDOWN:
                return parser.parse_markdown(content)
            return parser.parse_html(content)

    def _fallback_parse(self, file_path: str) -> ParsedDocument:
        """回退解析：按纯文本读取"""
        doc = ParsedDocument()
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            doc.elements = [DocumentElement(type=ElementType.TEXT, content=content)]
            doc.raw_text = content
        except UnicodeDecodeError:
            # 尝试其他编码
            for encoding in ["gbk", "latin-1", "cp1252"]:
                try:
                    with open(file_path, "r", encoding=encoding) as f:
                        content = f.read()
                    doc.elements = [
                        DocumentElement(type=ElementType.TEXT, content=content)
                    ]
                    doc.raw_text = content
                    break
                except:
                    continue
            else:
                doc.parsing_errors.append("无法解码文件")

        return doc
