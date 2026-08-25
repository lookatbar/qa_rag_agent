from docx import Document as DocxDocument
from docx.table import Table
import openpyxl
from pptx import Presentation
from app.chunk.parser.ParsedDocument import ParsedDocument
from app.chunk.parser.ParsedDocument import DocumentElement
from app.chunk.parser.ParsedDocument import ElementType

class OfficeParser:
    """Office文档解析"""
    
    def parse_word(self, file_path: str) -> ParsedDocument:
        doc = ParsedDocument()
        docx = DocxDocument(file_path)
        
        # 提取标题
        doc.title = docx.core_properties.title or ""
        doc.metadata['author'] = docx.core_properties.author
        
        for para in docx.paragraphs:
            text = para.text.strip()
            if not text:
                continue
            
            # 判断样式
            style = para.style.name if para.style else "Normal"
            
            if style.startswith('Heading'):
                level = int(style.replace('Heading ', '')) if ' ' in style else 1
                doc.elements.append(DocumentElement(
                    type=ElementType.HEADING,
                    content=text,
                    level=level
                ))
            elif para.style and 'List' in style:
                doc.elements.append(DocumentElement(
                    type=ElementType.LIST,
                    content=text,
                    level=self._get_list_level(para)
                ))
            else:
                doc.elements.append(DocumentElement(
                    type=ElementType.TEXT,
                    content=text
                ))
        
        # 提取表格
        for table in docx.tables:
            table_data = []
            for row in table.rows:
                row_data = [cell.text for cell in row.cells]
                table_data.append(row_data)
            
            doc.tables.append(table_data)
            doc.elements.append(DocumentElement(
                type=ElementType.TABLE,
                content=str(table_data),
                metadata={'table_data': table_data}
            ))
        
        return doc
    
    def parse_excel(self, file_path: str) -> ParsedDocument:
        doc = ParsedDocument()
        wb = openpyxl.load_workbook(file_path, data_only=True)
        
        for sheet_name in wb.sheetnames:
            sheet = wb[sheet_name]
            sheet_data = []
            
            for row in sheet.iter_rows(values_only=True):
                sheet_data.append([str(cell) if cell is not None else "" for cell in row])
            
            # 每个Sheet作为一个表格元素
            doc.elements.append(DocumentElement(
                type=ElementType.TABLE,
                content=f"Sheet: {sheet_name}\n{str(sheet_data)}",
                metadata={
                    'sheet_name': sheet_name,
                    'table_data': sheet_data,
                    'headers': sheet_data[0] if sheet_data else []
                }
            ))
            doc.tables.append(sheet_data)
        
        return doc
    
    def parse_ppt(self, file_path: str) -> ParsedDocument:
        doc = ParsedDocument()
        prs = Presentation(file_path)
        
        for slide_num, slide in enumerate(prs.slides, 1):
            slide_texts = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_texts.append(shape.text.strip())
            
            if slide_texts:
                doc.elements.append(DocumentElement(
                    type=ElementType.TEXT,
                    content=f"\n".join(slide_texts),
                    page_num=slide_num,
                    metadata={'slide_layout': slide.slide_layout.name}
                ))
        
        return doc