from typing import Dict, List, Optional
from app.chunk.router.enum import ChunkStrategy, SplitterType
from app.chunk.router.enum import RouteRule

class StrategyRegistry:
    """策略注册中心：管理所有分块策略和路由规则"""
    
    def __init__(self):
        self._strategies: Dict[str, ChunkStrategy] = {}
        self._rules: List[RouteRule] = []
        self._default_strategy: Optional[str] = None
        
        # 内置默认策略
        self._register_defaults()
    
    def register(self, strategy: ChunkStrategy) -> "StrategyRegistry":
        """注册分片策略"""
        self._strategies[strategy.name] = strategy
        return self
    
    def add_rule(self, rule: RouteRule) -> "StrategyRegistry":
        """添加路由规则"""
        self._rules.append(rule)
        # 按优先级排序（高优先级在前）
        self._rules.sort(key=lambda r: r.priority, reverse=True)
        return self
    
    def set_default(self, strategy_name: str) -> "StrategyRegistry":
        """设置默认策略"""
        if strategy_name not in self._strategies:
            raise ValueError(f"策略 {strategy_name} 未注册")
        self._default_strategy = strategy_name
        return self
    
    def get_strategy(self, name: str) -> ChunkStrategy:
        """获取策略配置"""
        if name not in self._strategies:
            raise KeyError(f"未知策略: {name}")
        return self._strategies[name]
    
    def get_default(self) -> ChunkStrategy:
        """获取默认策略"""
        if not self._default_strategy:
            raise RuntimeError("未设置默认策略")
        return self._strategies[self._default_strategy]
    
    def list_strategies(self) -> List[str]:
        return list(self._strategies.keys())
    
    def list_rules(self) -> List[RouteRule]:
        return self._rules.copy()
    
    def _register_defaults(self):
        """注册内置默认策略"""
        defaults = [
            ChunkStrategy(
                name="default_recursive",
                splitter_type=SplitterType.RECURSIVE,
                chunk_size=512,
                chunk_overlap=50,
                separators=["\n\n", "\n", "。", "；", " ", ""],
                min_chunk_length=20
            ),
            ChunkStrategy(
                name="code_ast",
                splitter_type=SplitterType.CODE_AST,
                chunk_size=1500,
                chunk_overlap=100,
                extra_params={"language": "auto", "preserve_comments": True}
            ),
            ChunkStrategy(
                name="api_structured",
                splitter_type=SplitterType.MARKDOWN_HEADER,
                chunk_size=2000,
                chunk_overlap=0,
                extra_params={"header_levels": ["#", "##", "###"]}
            ),
            ChunkStrategy(
                name="policy_hierarchical",
                splitter_type=SplitterType.HIERARCHICAL,
                chunk_size=400,      # 子块
                chunk_overlap=50,
                extra_params={
                    "parent_chunk_size": 3000,
                    "header_splitters": [("第[一二三四五六七八九十]+章", 1), ("第\d+条", 2)]
                }
            ),
            ChunkStrategy(
                name="faq_qa",
                splitter_type=SplitterType.QA_EXTRACTOR,
                chunk_size=500,
                chunk_overlap=0,
                extra_params={"qa_patterns": ["Q:", "问：", "A:", "答："]}
            ),
            ChunkStrategy(
                name="table_aware",
                splitter_type=SplitterType.TABLE_AWARE,
                chunk_size=1000,
                chunk_overlap=0,
                extra_params={"rows_per_chunk": 20, "preserve_headers": True}
            ),
            ChunkStrategy(
                name="log_session",
                splitter_type=SplitterType.REGEX,
                chunk_size=2000,
                chunk_overlap=0,
                extra_params={"split_pattern": r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}"}
            ),
            ChunkStrategy(
                name="semantic_smart",
                splitter_type=SplitterType.SEMANTIC,
                chunk_size=512,
                chunk_overlap=0,
                extra_params={"breakpoint_threshold": 85, "buffer_size": 1}
            ),
        ]
        
        for s in defaults:
            self.register(s)
        
        # 注册默认路由规则
        rules = [
            RouteRule(
                doc_categories=["code"],
                file_extensions=[".py", ".java", ".js", ".go", ".ts", ".sql"],
                strategy_name="code_ast",
                priority=100
            ),
            RouteRule(
                doc_categories=["technical"],
                doc_subcategories=["api_doc"],
                content_patterns=[r"(GET|POST|PUT|DELETE)\s+/[\w/]+", r"endpoint|接口|参数|返回值"],
                strategy_name="api_structured",
                priority=95
            ),
            RouteRule(
                doc_categories=["policy"],
                content_patterns=[r"第[一二三四五六七八九十]+章|第\d+条|制度|规定|规范"],
                strategy_name="policy_hierarchical",
                priority=90
            ),
            RouteRule(
                doc_categories=["faq"],
                content_patterns=[r"[Qq][:：]\s|问[：:]|答[：:]|FAQ|常见问题"],
                strategy_name="faq_qa",
                priority=90
            ),
            RouteRule(
                doc_categories=["tabular"],
                file_extensions=[".csv", ".xlsx", ".xls"],
                strategy_name="table_aware",
                priority=90
            ),
            RouteRule(
                doc_categories=["log"],
                file_extensions=[".log"],
                content_patterns=[r"\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\s+(INFO|WARN|ERROR|DEBUG)"],
                strategy_name="log_session",
                priority=90
            ),
            RouteRule(
                doc_categories=["financial", "report"],
                strategy_name="semantic_smart",
                priority=70
            ),
        ]
        
        for r in rules:
            self.add_rule(r)
        
        self.set_default("default_recursive")