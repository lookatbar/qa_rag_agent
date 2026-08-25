class StructureMarker(BasePreprocessor):
    """预标记文档结构，加速后续分块"""
    def process(self, text: str, strategy: 'ChunkStrategy') -> tuple:
        import re
        marks = []
        
        # 标记代码块
        for m in re.finditer(r'```[\w]*\n[\s\S]*?```', text):
            marks.append({
                "type": "code_block",
                "start": m.start(),
                "end": m.end(),
                "content": m.group()
            })
        
        # 标记表格
        for m in re.finditer(r'(\|[^\n]*\|\n)+\|[-:\s|]+\|\n(\|[^\n]*\|\n)*', text):
            marks.append({
                "type": "table",
                "start": m.start(),
                "end": m.end()
            })
        
        return text, marks