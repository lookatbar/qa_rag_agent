import hashlib
from functools import lru_cache
from typing import Optional
from app.chunk.classifier.AdaptiveDocumentClassifier import AdaptiveDocumentClassifier

class CachedClassifier(AdaptiveDocumentClassifier):
    """带缓存的分类器"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._cache = {}
    
    def classify(self, file_path: str, text: Optional[str] = None, **kwargs):
        # 用文件内容哈希作为缓存key
        if text:
            key = hashlib.md5(text[:5000].encode()).hexdigest()
        else:
            key = hashlib.md5(open(file_path, 'rb').read(8192)).hexdigest()
        
        if key in self._cache:
            return self._cache[key]
        
        result = super().classify(file_path, text, **kwargs)
        self._cache[key] = result
        return result