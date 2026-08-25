from app.chunk.parser.ParsedDocument import ParsedDocument
from app.chunk.parser.ParsedDocument import DocumentElement
from app.chunk.parser.ParsedDocument import ElementType
from typing import List


class ParsingValidator:
    """解析质量验证"""
    
    def validate(self, doc: ParsedDocument) -> ParsedDocument:
        errors = []
        
        # 1. 空内容检查
        if not doc.elements or all(len(e.content.strip()) == 0 for e in doc.elements):
            errors.append("文档内容为空")
        
        # 2. 乱码检测
        total_text = doc.raw_text
        if self._has_garbled_text(total_text):
            errors.append("检测到乱码，可能编码错误")
        
        # 3. 结构合理性
        headings = [e for e in doc.elements if e.type == ElementType.HEADING]
        if len(headings) > len(doc.elements) * 0.5:
            errors.append("标题占比过高，可能解析异常")
        
        # 4. 重复内容检测
        if self._has_excessive_duplication(doc.elements):
            errors.append("检测到大量重复内容")
        
        doc.parsing_errors.extend(errors)
        doc.quality_score = self._recalculate_score(doc)
        
        return doc
    
    def _has_garbled_text(self, text: str) -> bool:
        """检测乱码特征"""
        # 常见乱码模式
        garbled_patterns = ['�', 'ï¿½', 'Ã', 'Â', 'Â©']
        return any(p in text for p in garbled_patterns)
    
    def _has_excessive_duplication(self, elements: List[DocumentElement]) -> bool:
        """检测内容重复率"""
        contents = [e.content for e in elements if len(e.content) > 20]
        if len(contents) < 2:
            return False
        
        from difflib import SequenceMatcher
        duplicates = 0
        for i in range(len(contents)):
            for j in range(i+1, len(contents)):
                if SequenceMatcher(None, contents[i], contents[j]).ratio() > 0.9:
                    duplicates += 1
        
        return duplicates > len(contents) * 0.3
    
    def _recalculate_score(self, doc: ParsedDocument) -> float:
        base = doc.quality_score
        penalty = len(doc.parsing_errors) * 0.1
        return max(0.0, base - penalty)