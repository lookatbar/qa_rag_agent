from typing import Dict, Any, Optional
from app.chunk.classifier.emuns import DocCategory,ClassificationResult,DocSubCategory


class HeuristicClassifier:
    """基于特征统计的启发式分类，无需训练数据"""
    
    def classify(self, text: str, features: Dict[str, Any]) -> Optional[ClassificationResult]:
        scores = {cat: 0.0 for cat in DocCategory}
        
        # 代码特征
        if features['has_code_blocks'] or features['keyword_density'].get('code', 0) > 2:
            scores[DocCategory.CODE] += 3.0
        if features['tab_density'] > 0.01:
            scores[DocCategory.CODE] += 1.0
        
        # API文档特征
        if features['keyword_density'].get('api', 0) > 1.5:
            scores[DocCategory.TECHNICAL] += 2.0
            return self._build_result(DocCategory.TECHNICAL, DocSubCategory.API_DOC, scores, features, "heuristic")
        
        # 财务特征
        if features['keyword_density'].get('financial', 0) > 1.5 or features['money_count'] > 3:
            scores[DocCategory.FINANCIAL] += 3.0
        
        # 邮件特征
        if features['keyword_density'].get('email', 0) > 1 or features['email_count'] > 2:
            scores[DocCategory.COMMUNICATION] += 3.0
        
        # 日志特征
        if features['keyword_density'].get('log', 0) > 2:
            scores[DocCategory.LOG] += 3.0
        
        # 表格特征
        if features['has_tables'] and features['chinese_ratio'] < 0.3:
            scores[DocCategory.TABULAR] += 2.0
        
        # 政策特征
        if features['keyword_density'].get('policy', 0) > 1.5:
            scores[DocCategory.POLICY] += 3.0
        
        # 问答特征
        if features['has_qa_pattern']:
            scores[DocCategory.FAQ] += 3.0
        
        # 选择最高分
        best_cat = max(scores, key=scores.get)
        best_score = scores[best_cat]
        
        # 置信度计算：领先幅度 / 总分
        total_score = sum(scores.values()) or 1
        second_best = sorted(scores.values(), reverse=True)[1] if len(scores) > 1 else 0
        confidence = (best_score - second_best) / total_score if total_score > 0 else 0
        
        if best_score < 1.0 or confidence < 0.3:
            return None  # 不确定，进入L3
        
        return self._build_result(best_cat, None, scores, features, "heuristic")
    
    def _build_result(self, category, sub, scores, features, method):
        return ClassificationResult(
            category=category, sub_category=sub,
            confidence=min(0.8, 0.5 + max(scores.values()) * 0.1),
            method=method, features={'scores': scores, **features},
            reasoning=f"启发式评分: {scores}",
            suggested_strategy=self._get_strategy(category, sub)
        )
    
    def _get_strategy(self, category, sub):
        # 同RuleClassifier
        return "default_recursive"