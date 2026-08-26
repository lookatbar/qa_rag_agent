from app.chunk.router.splitters.BaseSplitter import BaseSplitter
from langchain_text_splitters import RecursiveCharacterTextSplitter
from typing import List, Dict
from app.chunk.router.enum import ChunkStrategy   


class CodeASTSplitter(BaseSplitter):
    """代码AST分割（基于语言特性）"""
    
    LANGUAGE_MAP = {
        'python': 'python',
        'py': 'python',
        'java': 'java',
        'javascript': 'js',
        'js': 'js',
        'typescript': 'ts',
        'ts': 'ts',
        'go': 'go',
        'sql': 'sql',
    }
    
    def split(self, text: str, strategy: ChunkStrategy) -> List[Dict]:
        from langchain_text_splitters.base import Language
        
        lang = strategy.extra_params.get('language', 'auto')
        if lang == 'auto':
            lang = self._detect_language(text)
        
        lang_enum = getattr(Language, lang.upper(), None)
        if not lang_enum:
            # Fallback到递归分割
            return RecursiveSplitter().split(text, strategy)
        
        splitter = RecursiveCharacterTextSplitter.from_language(
            language=lang_enum,
            chunk_size=strategy.chunk_size,
            chunk_overlap=strategy.chunk_overlap
        )
        docs = splitter.create_documents([text])
        return [
            {
                'content': doc.page_content,
                'metadata': {
                    **doc.metadata,
                    'language': lang
                }
            }
            for doc in docs
        ]
    
    def _detect_language(self, text: str) -> str:
        """自动检测编程语言"""
        if 'def ' in text and ('import ' in text or 'from ' in text):
            return 'python'
        if 'public class' in text or 'private class' in text:
            return 'java'
        if 'func ' in text or 'package main' in text:
            return 'go'
        if 'function ' in text or 'const ' in text or 'let ' in text:
            return 'js'
        return 'python'  # 默认
