from typing import List, Dict, Optional
from app.chunk.classifier.AdaptiveDocumentClassifier import AdaptiveDocumentClassifier
import time

class ClassificationPipeline:
    """完整流水线，含人工审核"""
    
    def __init__(self, classifier: AdaptiveDocumentClassifier, 
                 review_threshold: float = 0.6):
        self.classifier = classifier
        self.review_threshold = review_threshold
        self.review_queue = []  # 待审核队列
    
    def process(self, file_path: str, text: Optional[str] = None) -> Dict:
        result = self.classifier.classify(file_path, text)
        
        if result.confidence < self.review_threshold:
            # 进入人工审核队列
            self.review_queue.append({
                'file_path': file_path,
                'auto_result': result,
                'timestamp': time.time()
            })
            return {
                'status': 'pending_review',
                'auto_classification': result,
                'message': '置信度不足，已提交人工审核'
            }
        
        return {
            'status': 'success',
            'classification': result
        }