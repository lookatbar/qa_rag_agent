class EncodingFixer(BasePreprocessor):
    """编码修复"""
    def process(self, text: str, strategy: 'ChunkStrategy') -> tuple:
        # 替换常见乱码
        fixes = {
            '\u00a0': ' ',      # 不间断空格
            '\u200b': '',       # 零宽空格
            '\ufeff': '',       # BOM
            '\u3000': ' ',      # 全角空格
        }
        for old, new in fixes.items():
            text = text.replace(old, new)
        return text, []