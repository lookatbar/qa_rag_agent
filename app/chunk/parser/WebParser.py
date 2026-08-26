from typing import List

from bs4 import BeautifulSoup, NavigableString
import markdown
from markdownify import markdownify as md  # noqa: F401  保留给扩展使用

from app.chunk.parser.ParsedDocument import ParsedDocument
from app.chunk.parser.ParsedDocument import DocumentElement
from app.chunk.parser.ParsedDocument import ElementType


class WebParser:
    """网页和 Markdown 解析。"""

    def parse_html(self, html_content: str, url: str = "") -> ParsedDocument:
        doc = ParsedDocument()
        doc.metadata["source_url"] = url
        doc.metadata["format"] = "html"

        soup = BeautifulSoup(html_content, "html.parser")

        # 移除脚本和装饰性节点
        for script in soup(["script", "style", "nav", "footer", "header", "noscript"]):
            script.decompose()

        # 提取标题
        title_tag = soup.find("title") or soup.find("h1")
        doc.title = title_tag.get_text(strip=True) if title_tag else ""

        # 递归解析 DOM
        body = soup.find("body") or soup
        doc.elements = self._parse_dom(body)

        doc.raw_text = self._to_raw_text(doc.elements)
        doc.quality_score = self._calculate_quality(doc)
        return doc

    def _parse_dom(self, element, level: int = 0) -> List[DocumentElement]:
        """递归解析 DOM 树；level 仅作为粗略嵌套深度参考。"""
        elements: List[DocumentElement] = []

        for child in element.children:
            if isinstance(child, NavigableString):
                text = str(child).strip()
                if text:
                    elements.append(
                        DocumentElement(type=ElementType.TEXT, content=text)
                    )
                continue

            tag = child.name

            if tag in ["h1", "h2", "h3", "h4", "h5", "h6"]:
                heading_level = int(tag[1])
                elements.append(
                    DocumentElement(
                        type=ElementType.HEADING,
                        content=child.get_text().strip(),
                        level=heading_level,
                    )
                )

            elif tag == "table":
                table_data = self._parse_table(child)
                elements.append(
                    DocumentElement(
                        type=ElementType.TABLE,
                        content=str(table_data),
                        metadata={"table_data": table_data},
                    )
                )

            elif tag in ["ul", "ol"]:
                for li in child.find_all("li", recursive=False):
                    elements.append(
                        DocumentElement(
                            type=ElementType.LIST,
                            content=li.get_text().strip(),
                            level=level + 1,
                            metadata={"list_type": tag},
                        )
                    )

            elif tag in ["pre", "code"]:
                elements.append(
                    DocumentElement(
                        type=ElementType.CODE,
                        content=child.get_text().strip(),
                        metadata={"language": child.get("class", [""])[0]},
                    )
                )

            elif tag == "blockquote":
                elements.append(
                    DocumentElement(
                        type=ElementType.QUOTE, content=child.get_text().strip()
                    )
                )

            elif tag == "img":
                alt = child.get("alt", "")
                src = child.get("src", "")
                elements.append(
                    DocumentElement(
                        type=ElementType.IMAGE,
                        content=f"[图片: {alt}]",
                        metadata={"src": src, "alt": alt},
                    )
                )

            elif tag in ["p", "div", "section", "article", "main"]:
                if level < 5:
                    nested = self._parse_dom(child, level + 1)
                    elements.extend(nested)

        return elements

    @staticmethod
    def _parse_table(table) -> List[List[str]]:
        """解析 HTML 表格为二维列表。"""
        data: List[List[str]] = []
        for row in table.find_all("tr"):
            row_data = [
                cell.get_text().strip() for cell in row.find_all(["td", "th"])
            ]
            if row_data:
                data.append(row_data)
        return data

    def parse_markdown(self, md_content: str, source_path: str = "") -> ParsedDocument:
        """Markdown 解析：先转 HTML 再走统一 DOM 流程，并写入 raw_text。"""
        html = markdown.markdown(md_content, extensions=["tables", "fenced_code"])
        doc = self.parse_html(html, url=source_path)
        doc.metadata["format"] = "markdown"
        return doc

    # ------------------------------------------------------------------
    # 公共辅助（与 PDFParser / OfficeParser 保持同口径）
    # ------------------------------------------------------------------
    @staticmethod
    def _to_raw_text(elements: List[DocumentElement]) -> str:
        lines: List[str] = []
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
            else:
                if elem.content:
                    lines.append(elem.content)
        return "\n\n".join(line for line in lines if line != "")

    @staticmethod
    def _calculate_quality(doc: ParsedDocument) -> float:
        if not doc.elements:
            return 0.0
        scores: List[float] = []
        for elem in doc.elements:
            length = len(elem.content)
            if length >= 1000:
                scores.append(0.5)
            elif length < 3:
                scores.append(0.3)
            else:
                scores.append(1.0)
        return sum(scores) / len(scores) if scores else 0.0