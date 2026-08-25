from app.chunk.classifier.emuns import DocCategory,ClassificationResult
from app.chunk.classifier.RuleClassifier import RuleClassifier
from app.chunk.classifier.ContentFeatureExtractor import ContentFeatureExtractor
from app.chunk.classifier.HeuristicClassifier import HeuristicClassifier
from app.chunk.classifier.BERTClassifier import BERTClassifier
from app.chunk.classifier.LLMClassifier import LLMClassifier
from typing import Optional, Dict, Any
import magic

class AdaptiveDocumentClassifier:
    """自适应文档分类器：L1 → L2 → L3 级联"""
    
    def __init__(self, 
                 llm_api_key: Optional[str] = None,
                 llm_api_base_url: Optional[str] = None,
                 bert_model_path: Optional[str] = None,
                 l2_threshold: float = 0.75,   # L2置信度阈值
                 l3_threshold: float = 0.70):  # L3置信度阈值
        self.rule_classifier = RuleClassifier()
        self.feature_extractor = ContentFeatureExtractor()
        self.heuristic_classifier = HeuristicClassifier()
        self.bert_classifier = BERTClassifier(bert_model_path) if bert_model_path else None
        self.llm_classifier = LLMClassifier(llm_api_key, llm_api_base_url) if llm_api_key else None
        
        self.l2_threshold = l2_threshold
        self.l3_threshold = l3_threshold
        
        # 统计
        self.stats = {'l1': 0, 'l2': 0, 'l3': 0, 'unknown': 0}
    
    def classify(self, file_path: str, text: Optional[str] = None, 
                 file_name: Optional[str] = None, 
                 mime_type: Optional[str] = None) -> ClassificationResult:
        """
        完整的分类流水线
        """
        file_name = file_name or file_path
        mime_type = mime_type or magic.from_file(file_path, mime=True)
        
        # ===== L1: 规则层 =====
        result = self.rule_classifier.classify(file_path, file_name, mime_type)
        if result and result.confidence >= 0.85:
            self.stats['l1'] += 1
            return result
        
        # 需要内容才能继续
        if text is None:
            # 尝试读取文件
            text = self._read_file_text(file_path)
        
        # ===== L2: 特征层 =====
        features = self.feature_extractor.extract(text)
        
        # 先尝试启发式
        result = self.heuristic_classifier.classify(text, features)
        if result and result.confidence >= self.l2_threshold:
            self.stats['l2'] += 1
            return result
        
        # 如果有BERT模型，尝试BERT
        if self.bert_classifier:
            result = self.bert_classifier.classify(text)
            if result.confidence >= self.l2_threshold:
                self.stats['l2'] += 1
                return result
        
        # ===== L3: LLM层 =====
        if self.llm_classifier:
            result = self.llm_classifier.classify(text, features)
            if result.confidence >= self.l3_threshold:
                self.stats['l3'] += 1
                return result
        
        # ===== Fallback =====
        self.stats['unknown'] += 1
        return ClassificationResult(
            category=DocCategory.UNKNOWN,
            sub_category=None,
            confidence=0.0,
            method="fallback",
            features=features,
            reasoning="所有分类层均无法确定类型",
            suggested_strategy="default_recursive"
        )
    
    def _read_file_text(self, file_path: str) -> str:
        """安全读取文件文本"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            for enc in ['gbk', 'latin-1', 'cp1252']:
                try:
                    with open(file_path, 'r', encoding=enc) as f:
                        return f.read()
                except:
                    continue
        return ""
    
    def get_stats(self) -> Dict[str, int]:
        return self.stats.copy()