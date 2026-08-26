import re
from typing import Optional, Tuple
from app.chunk.router.enum import ChunkStrategy
from app.chunk.router.enum import RouteRule
from typing import Any, Dict
from app.chunk.router.StrategyRegistry import StrategyRegistry

class StrategyRouter:
    """策略路由器：根据文档特征选择最优分块策略"""
    
    def __init__(self, registry: Optional[StrategyRegistry] = None):
        self.registry = registry or StrategyRegistry()
        self._match_cache: Dict[str, str] = {}  # 缓存匹配结果
    
    def route(self, classification: Any, file_path: str = "", 
              text_sample: str = "", mime_type: str = "") -> ChunkStrategy:
        """
        主路由方法
        """
        # 构建缓存key
        cache_key = self._build_cache_key(classification, file_path, mime_type)
        if cache_key in self._match_cache:
            strategy_name = self._match_cache[cache_key]
            return self.registry.get_strategy(strategy_name)
        
        # 按优先级遍历规则
        matched_rule = None
        for rule in self.registry.list_rules():
            if self._match_rule(rule, classification, file_path, text_sample, mime_type):
                matched_rule = rule
                break  # 已按优先级排序，第一个匹配即最优
        
        if matched_rule:
            strategy_name = matched_rule.strategy_name
            self._match_cache[cache_key] = strategy_name
            return self.registry.get_strategy(strategy_name)
        
        # Fallback到默认策略
        return self.registry.get_default()
    
    def _match_rule(self, rule: RouteRule, classification: Any, 
                    file_path: str, text_sample: str, mime_type: str) -> bool:
        """判断规则是否匹配"""
        conditions = []
        
        # 大类匹配
        if rule.doc_categories:
            cat = getattr(classification, 'category', None)
            cat_val = cat.value if hasattr(cat, 'value') else str(cat)
            conditions.append(cat_val in rule.doc_categories)
        
        # 子类匹配
        if rule.doc_subcategories:
            sub = getattr(classification, 'sub_category', None)
            sub_val = sub.value if hasattr(sub, 'value') else str(sub)
            conditions.append(sub_val in rule.doc_subcategories)
        
        # 扩展名匹配
        if rule.file_extensions:
            ext = file_path.lower().split('.')[-1] if '.' in file_path else ''
            conditions.append(f".{ext}" in [e.lower() for e in rule.file_extensions])
        
        # MIME匹配
        if rule.mime_types:
            conditions.append(any(mime_type.startswith(m) for m in rule.mime_types))
        
        # 内容正则匹配
        if rule.content_patterns and text_sample:
            text_matched = any(
                re.search(pattern, text_sample, re.IGNORECASE) 
                for pattern in rule.content_patterns
            )
            conditions.append(text_matched)
        
        if not conditions:
            return False
        
        if rule.match_mode == "all":
            return all(conditions)
        else:
            return any(conditions)
    
    def _build_cache_key(self, classification, file_path: str, mime_type: str) -> str:
        """构建缓存key"""
        cat = getattr(classification, 'category', 'unknown')
        cat_str = cat.value if hasattr(cat, 'value') else str(cat)
        sub = getattr(classification, 'sub_category', 'none')
        sub_str = sub.value if hasattr(sub, 'value') else str(sub)
        ext = file_path.split('.')[-1] if '.' in file_path else 'unknown'
        return f"{cat_str}:{sub_str}:{ext}:{mime_type}"
    
    def add_custom_route(self, rule: RouteRule):
        """动态添加路由规则（运行时扩展）"""
        self.registry.add_rule(rule)
        self._match_cache.clear()  # 清空缓存