from app.chunk.router.splitters.BaseSplitter import BaseSplitter
from typing import List, Dict
from app.chunk.router.enum import ChunkStrategy   
import re
from langchain_text_splitters import RecursiveCharacterTextSplitter

class RegexSplitter(BaseSplitter):
    """正则分割（用于日志等）"""
    
    def split(self, text: str, strategy: ChunkStrategy) -> List[Dict]:
        pattern = strategy.extra_params.get('split_pattern', r'\n')
        flags = re.MULTILINE
        
        # 找到所有分割点
        matches = list(re.finditer(pattern, text, flags))
        
        if not matches:
            return RecursiveSplitter().split(text, strategy)
        
        chunks = []
        start = 0
        
        for i, match in enumerate(matches[1:], 1):  # 从第二个匹配点开始分割
            end = match.start()
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append({
                    'content': chunk_text,
                    'metadata': {
                        'chunk_type': 'regex_split',
                        'split_index': i,
                        'matched_header': matches[i-1].group(0)
                    }
                })
            start = end
        
        # 最后一段
        if start < len(text):
            final = text[start:].strip()
            if final:
                chunks.append({
                    'content': final,
                    'metadata': {'chunk_type': 'regex_split', 'split_index': len(matches)}
                })
        
        return chunks
