from concurrent.futures import ThreadPoolExecutor
import asyncio
from typing import List, Dict
from app.chunk.classifier.AdaptiveDocumentClassifier import AdaptiveDocumentClassifier
from app.chunk.classifier.emuns import ClassificationResult

class BatchClassifier:
    """批量异步分类"""
    
    def __init__(self, classifier: AdaptiveDocumentClassifier, max_workers: int = 10):
        self.classifier = classifier
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
    
    async def classify_batch(self, items: List[Dict]) -> List[ClassificationResult]:
        """items: [{"file_path": ..., "text": ...}, ...]"""
        loop = asyncio.get_event_loop()
        futures = [
            loop.run_in_executor(
                self.executor, 
                self.classifier.classify,
                item['file_path'],
                item.get('text'),
                item.get('file_name'),
                item.get('mime_type')
            )
            for item in items
        ]
        return await asyncio.gather(*futures)