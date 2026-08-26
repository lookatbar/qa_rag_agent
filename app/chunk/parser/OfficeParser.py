from docx import Document as DocxDocument
from docx.table import Table  # noqa: F401  保留给外部引用/扩展
import openpyxl
from pptx import Presentation
from app.chunk.parser.ParsedDocument import ParsedDocument
from app.chunk.parser.ParsedDocument import DocumentElement
from app.chunk.parser.ParsedDocument import ElementType


class OfficeParser:
    """Office 文档解析（Word / Excel / PowerPoint）。"""

    # ------------------------------------------------------------------
    # Word
    # ------------------------------------------------------------------
    def parse_word(self, file_path: str) -> ParsedDocument:
        doc = ParsedDocument()
        docx = DocxDocument(file_path)

        # 元数据
        doc.title = docx.core_properties.title or ""
        doc.metadata["author"] = docx.core_properties.author or ""
        doc.metadata["source_file"] = file_path
        doc.metadata["format"] = "docx"

        # 段落
        for para in docx.paragraphs:
            text = para.text.strip()
            if not text:
                continue

            style = para.style.name if para.style else "Normal"

            if style.startswith("Heading"):
                level = int(style.replace("Heading ", "")) if " " in style else 1
                doc.elements.append(
                    DocumentElement(
                        type=ElementType.HEADING,
                        content=text,
                        level=level,
                    )
                )
            elif para.style and "List" in style:
                doc.elements.append(
                    DocumentElement(
                        type=ElementType.LIST,
                        content=text,
                        level=self._get_list_level(para),
                    )
                )
            else:
                doc.elements.append(
                    DocumentElement(type=ElementType.TEXT, content=text)
                )

        # 表格
        for table in docx.tables:
            table_data = []
            for row in table.rows:
                row_data = [cell.text for cell in row.cells]
                table_data.append(row_data)

            doc.tables.append(table_data)
            doc.elements.append(
                DocumentElement(
                    type=ElementType.TABLE,
                    content=str(table_data),
                    metadata={"table_data": table_data},
                )
            )

        doc.raw_text = self._to_raw_text(doc.elements)
        doc.quality_score = self._calculate_quality(doc)
        return doc

    # ------------------------------------------------------------------
    # Excel
    # ------------------------------------------------------------------
    def parse_excel(self, file_path: str) -> ParsedDocument:
        doc = ParsedDocument()
        doc.metadata["source_file"] = file_path
        doc.metadata["format"] = "xlsx"
        wb = openpyxl.load_workbook(file_path, data_only=True)

        for sheet_name in wb.sheetnames:
            sheet = wb[sheet_name]
            sheet_data = []

            for row in sheet.iter_rows(values_only=True):
                sheet_data.append(
                    [str(cell) if cell is not None else "" for cell in row]
                )

            # 每个 Sheet 之前插入一个 HEADING，方便后续按标题/层级分块
            doc.elements.append(
                DocumentElement(
                    type=ElementType.HEADING,
                    content=f"Sheet: {sheet_name}",
                    level=1,
                    metadata={"sheet_name": sheet_name},
                )
            )
            doc.elements.append(
                DocumentElement(
                    type=ElementType.TABLE,
                    content=f"Sheet: {sheet_name}\n{str(sheet_data)}",
                    metadata={
                        "sheet_name": sheet_name,
                        "table_data": sheet_data,
                        "headers": sheet_data[0] if sheet_data else [],
                        "row_count": len(sheet_data),
                        "col_count": len(sheet_data[0]) if sheet_data else 0,
                    },
                )
            )
            doc.tables.append(sheet_data)

        doc.raw_text = self._to_raw_text(doc.elements)
        doc.quality_score = self._calculate_quality(doc)
        return doc

    # ------------------------------------------------------------------
    # PowerPoint
    # ------------------------------------------------------------------
    def parse_ppt(self, file_path: str) -> ParsedDocument:
        doc = ParsedDocument()
        doc.metadata["source_file"] = file_path
        doc.metadata["format"] = "pptx"
        prs = Presentation(file_path)

        doc.metadata["slide_count"] = len(prs.slides)
        if prs.core_properties:
            doc.title = getattr(prs.core_properties, "title", None) or ""
            doc.metadata["author"] = getattr(prs.core_properties, "author", None) or ""

        for slide_num, slide in enumerate(prs.slides, 1):
            slide_texts = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_texts.append(shape.text.strip())

            if slide_texts:
                # 每页以「第 N 页」作为虚拟标题，保留页级结构
                doc.elements.append(
                    DocumentElement(
                        type=ElementType.HEADING,
                        content=f"第 {slide_num} 页",
                        level=1,
                        page_num=slide_num,
                    )
                )
                doc.elements.append(
                    DocumentElement(
                        type=ElementType.TEXT,
                        content="\n".join(slide_texts),
                        page_num=slide_num,
                        metadata={"slide_layout": slide.slide_layout.name},
                    )
                )

        doc.raw_text = self._to_raw_text(doc.elements)
        doc.quality_score = self._calculate_quality(doc)
        return doc

    # ------------------------------------------------------------------
    # 辅助方法
    # ------------------------------------------------------------------
    @staticmethod
    def _get_list_level(para) -> int:
        """推断 Word 列表层级。"""
        try:
            # python-docx 里可用 paragraph_format.level；取不到时兜底 1
            return int(para.paragraph_format.level or 0) + 1
        except Exception:  # pragma: no cover
            return 1

    @staticmethod
    def _to_raw_text(elements) -> str:
        """
        按元素类型汇聚为纯文本备份，风格与 PDFParser._to_raw_text 保持一致：
          * HEADING 用 # / ## 前缀
          * LIST 用 “- ” 前缀
          * TABLE 输出 [表格] 占位（完整结构在 tables / element.metadata.table_data）
          * IMAGE 直接保留其描述
          * 其他类型直接输出 content
        """
        lines: list[str] = []
        for elem in elements:
            t = elem.type
            if t == ElementType.HEADING:
                level = max(1, int(elem.level or 1))
                lines.append(f"{'#' * level} {elem.content}")
            elif t == ElementType.LIST:
                lines.append(f"- {elem.content}")
            elif t == ElementType.TABLE:
                lines.append("[表格]")
            elif t == ElementType.IMAGE:
                lines.append(elem.content)
            elif t == ElementType.CODE:
                lines.append(elem.content)
            elif t == ElementType.QUOTE:
                lines.append(elem.content)
            elif t == ElementType.FORMULA:
                lines.append(elem.content)
            else:  # TEXT / FOOTER / HEADER / 其他
                if elem.content:
                    lines.append(elem.content)
        return "\n\n".join(line for line in lines if line != "")

    @staticmethod
    def _calculate_quality(doc: ParsedDocument) -> float:
        """与 PDFParser 同口径：根据元素长度、空内容粗略打分。"""
        if not doc.elements:
            return 0.0
        scores: list[float] = []
        for elem in doc.elements:
            length = len(elem.content)
            if length >= 1000:
                scores.append(0.5)
            elif length < 3:
                scores.append(0.3)
            else:
                scores.append(1.0)
        return sum(scores) / len(scores) if scores else 0.0