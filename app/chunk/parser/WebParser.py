from bs4 import BeautifulSoup, NavigableString
import markdown
from markdownify import markdownify as md
from app.chunk.parser.ParsedDocument import ParsedDocument
from app.chunk.parser.ParsedDocument import DocumentElement
from app.chunk.parser.ParsedDocument import ElementType
from typing import List



class WebParser:
    """网页和Markdown解析"""
    
    def parse_html(self, html_content: str, url: str = "") -> ParsedDocument:
        doc = ParsedDocument()
        doc.metadata['source_url'] = url
        
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # 移除脚本和样式
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()
        
        # 提取标题
        title_tag = soup.find('title') or soup.find('h1')
        doc.title = title_tag.get_text() if title_tag else ""
        
        # 递归解析DOM
        body = soup.find('body') or soup
        doc.elements = self._parse_dom(body)
        
        return doc
    
    def _parse_dom(self, element, level=0) -> List[DocumentElement]:
        """递归解析DOM树"""
        elements = []
        
        for child in element.children:
            if isinstance(child, NavigableString):
                text = str(child).strip()
                if text:
                    elements.append(DocumentElement(
                        type=ElementType.TEXT,
                        content=text
                    ))
                continue
            
            tag = child.name
            
            if tag in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
                level = int(tag[1])
                elements.append(DocumentElement(
                    type=ElementType.HEADING,
                    content=child.get_text().strip(),
                    level=level
                ))
            
            elif tag == 'table':
                table_data = self._parse_table(child)
                elements.append(DocumentElement(
                    type=ElementType.TABLE,
                    content=str(table_data),
                    metadata={'table_data': table_data}
                ))
            
            elif tag in ['ul', 'ol']:
                for li in child.find_all('li', recursive=False):
                    elements.append(DocumentElement(
                        type=ElementType.LIST,
                        content=li.get_text().strip(),
                        level=level + 1,
                        metadata={'list_type': tag}
                    ))
            
            elif tag in ['pre', 'code']:
                elements.append(DocumentElement(
                    type=ElementType.CODE,
                    content=child.get_text().strip(),
                    metadata={'language': child.get('class', [''])[0]}
                ))
            
            elif tag == 'blockquote':
                elements.append(DocumentElement(
                    type=ElementType.QUOTE,
                    content=child.get_text().strip()
                ))
            
            elif tag == 'img':
                alt = child.get('alt', '')
                src = child.get('src', '')
                elements.append(DocumentElement(
                    type=ElementType.IMAGE,
                    content=f"[图片: {alt}]",
                    metadata={'src': src, 'alt': alt}
                ))
            
            elif tag in ['p', 'div', 'section', 'article']:
                # 递归解析，但限制层级防止过深
                if level < 5:
                    nested = self._parse_dom(child, level + 1)
                    elements.extend(nested)
        
        return elements
    
    def _parse_table(self, table) -> List[List[str]]:
        """解析HTML表格"""
        data = []
        for row in table.find_all('tr'):
            row_data = []
            for cell in row.find_all(['td', 'th']):
                row_data.append(cell.get_text().strip())
            if row_data:
                data.append(row_data)
        return data
    
    def parse_markdown(self, md_content: str) -> ParsedDocument:
        """Markdown解析（可先转HTML再解析）"""
        html = markdown.markdown(md_content, extensions=['tables', 'fenced_code'])
        return self.parse_html(html)