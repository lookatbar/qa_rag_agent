class WhitespaceNormalizer(BasePreprocessor):
    """空白字符标准化"""
    def process(self, text: str, strategy: 'ChunkStrategy') -> tuple:
        # 统一换行符
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        # 去除行尾空格
        text = '\n'.join(line.rstrip() for line in text.split('\n'))
        # 合并连续空行（最多保留2个）
        while '\n\n\n\n' in text:
            text = text.replace('\n\n\n\n', '\n\n\n')
        return text, []