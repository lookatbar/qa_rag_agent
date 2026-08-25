from typing import List
import fitz  # PyMuPDF
from PIL import Image
import pytesseract
from app.chunk.parser.ParsedDocument import ParsedDocument
from app.chunk.parser.ParsedDocument import DocumentElement
from app.chunk.parser.ParsedDocument import ElementType

class PDFParser:
    """
    PDF解析策略：
    1. 优先提取原生文本（保留结构）
    2. 扫描件 fallback 到 OCR
    3. 表格用专用库解析
    4. 保留阅读顺序和标题层级
    """
    
    def __init__(self, ocr_enabled=True, table_extraction=True):
        self.ocr_enabled = ocr_enabled
        self.table_extraction = table_extraction
        
    def parse(self, file_path: str) -> ParsedDocument:
        doc = ParsedDocument()
        doc.metadata['source'] = file_path
        doc.metadata['format'] = 'pdf'
        
        pdf = fitz.open(file_path)
        doc.metadata['total_pages'] = len(pdf)
        
        all_elements = []
        
        for page_num, page in enumerate(pdf):
            # 检测是否为扫描件（无文本层）
            text = page.get_text()
            is_scanned = len(text.strip()) < 50 and self.ocr_enabled
            
            if is_scanned:
                elements = self._parse_scanned_page(page, page_num)
            else:
                elements = self._parse_native_page(page, page_num)
            
            all_elements.extend(elements)
        
        # 后处理：标题层级推断、段落合并
        doc.elements = self._post_process(all_elements)
        doc.raw_text = self._to_raw_text(doc.elements)
        doc.quality_score = self._calculate_quality(doc)
        
        pdf.close()
        return doc
    
    def _parse_native_page(self, page, page_num: int) -> List[DocumentElement]:
        """解析有文本层的PDF页"""
        elements = []
        
        # 按块提取，保留阅读顺序
        blocks = page.get_text("dict")["blocks"]
        
        for block in blocks:
            if block["type"] == 0:  # 文本块
                for line in block["lines"]:
                    for span in line["spans"]:
                        text = span["text"].strip()
                        if not text:
                            continue
                        
                        # 判断是否为标题（基于字体大小和粗细）
                        is_heading, level = self._detect_heading(span)
                        
                        if is_heading:
                            elements.append(DocumentElement(
                                type=ElementType.HEADING,
                                content=text,
                                level=level,
                                page_num=page_num,
                                bbox=(block["bbox"]),
                                metadata={
                                    'font': span["font"],
                                    'size': span["size"],
                                    'flags': span["flags"]
                                }
                            ))
                        else:
                            elements.append(DocumentElement(
                                type=ElementType.TEXT,
                                content=text,
                                page_num=page_num,
                                bbox=(block["bbox"])
                            ))
            
            elif block["type"] == 1:  # 图片块
                # 尝试图片OCR或描述
                elements.append(DocumentElement(
                    type=ElementType.IMAGE,
                    content=f"[图片: 第{page_num+1}页]",
                    page_num=page_num,
                    bbox=(block["bbox"]),
                    metadata={'image_bbox': block["bbox"]}
                ))
        
        return elements
    
    def _parse_scanned_page(self, page, page_num: int) -> List[DocumentElement]:
        """扫描件OCR解析"""
        # 渲染为图片
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x放大提高OCR精度
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        
        # OCR（中文+英文）
        ocr_text = pytesseract.image_to_string(img, lang='chi_sim+eng')
        
        # 简单分段（实际可用版面分析模型）
        paragraphs = [p.strip() for p in ocr_text.split('\n\n') if p.strip()]
        
        return [
            DocumentElement(
                type=ElementType.TEXT,
                content=p,
                page_num=page_num,
                metadata={'source': 'ocr'}
            )
            for p in paragraphs
        ]
    
    def _detect_heading(self, span: dict) -> tuple:
        """基于字体特征推断标题层级"""
        size = span["size"]
        flags = span["flags"]  # 1=italic, 2=bold, 4=serif, etc.
        is_bold = bool(flags & 2)
        
        # 启发式规则（需根据实际文档调参）
        if size > 20 and is_bold:
            return True, 1
        elif size > 16 and is_bold:
            return True, 2
        elif size > 14 and is_bold:
            return True, 3
        elif size > 12 and is_bold:
            return True, 4
        return False, 0
    
    def _post_process(self, elements: List[DocumentElement]) -> List[DocumentElement]:
        """后处理：合并同段落、修复层级、去重"""
        processed = []
        current_text = []
        
        for elem in elements:
            if elem.type == ElementType.TEXT:
                # 合并连续短文本（同一段被拆分了）
                current_text.append(elem)
            else:
                if current_text:
                    merged = self._merge_text_elements(current_text)
                    processed.append(merged)
                    current_text = []
                processed.append(elem)
        
        if current_text:
            processed.append(self._merge_text_elements(current_text))
        
        # 标题层级修复（确保层级连续）
        processed = self._fix_heading_levels(processed)
        
        return processed
    
    def _merge_text_elements(self, elements: List[DocumentElement]) -> DocumentElement:
        """合并同一组的文本元素"""
        content = " ".join(e.content for e in elements)
        return DocumentElement(
            type=ElementType.TEXT,
            content=content,
            page_num=elements[0].page_num,
            bbox=elements[0].bbox
        )
    
    def _fix_heading_levels(self, elements: List[DocumentElement]) -> List[DocumentElement]:
        """确保标题层级连续（不出现从H1跳到H3）"""
        levels = [e.level for e in elements if e.type == ElementType.HEADING]
        if not levels:
            return elements
        
        # 标准化层级
        unique_levels = sorted(set(levels))
        level_map = {old: new+1 for new, old in enumerate(unique_levels)}
        
        for elem in elements:
            if elem.type == ElementType.HEADING:
                elem.level = level_map.get(elem.level, elem.level)
        
        return elements
    
    def _to_raw_text(self, elements: List[DocumentElement]) -> str:
        """转换为纯文本"""
        lines = []
        for elem in elements:
            if elem.type == ElementType.HEADING:
                lines.append(f"{'#' * elem.level} {elem.content}")
            elif elem.type == ElementType.TEXT:
                lines.append(elem.content)
            elif elem.type == ElementType.TABLE:
                lines.append("[表格]")
            elif elem.type == ElementType.IMAGE:
                lines.append(elem.content)
        return "\n\n".join(lines)
    
    def _calculate_quality(self, doc: ParsedDocument) -> float:
        """计算解析质量评分"""
        if not doc.elements:
            return 0.0
        
        scores = []
        for elem in doc.elements:
            # 文本长度合理
            if len(elem.content) > 1000:  # 过长可能解析错误
                scores.append(0.5)
            elif len(elem.content) < 3:   # 过短可能是噪声
                scores.append(0.3)
            else:
                scores.append(1.0)
        
        # OCR来源降权
        for i, elem in enumerate(doc.elements):
            if elem.metadata.get('source') == 'ocr':
                scores[i] *= 0.8
        
        return sum(scores) / len(scores) if scores else 0.0