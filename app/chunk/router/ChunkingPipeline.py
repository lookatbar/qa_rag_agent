from typing import Dict, Any, Optional
from app.chunk.router.StrategyRegistry import StrategyRegistry
from app.chunk.router.StrategyRouter import StrategyRouter
from app.chunk.router.SplitterEngine import SplitterEngine
from app.chunk.router.DynamicParameterTuner import DynamicParameterTuner

class ChunkingPipeline:
    """完整的分块流水线：分类 → 路由 → 调参 → 执行 → 输出"""
    
    def __init__(self, 
                 classifier=None,
                 registry: Optional[StrategyRegistry] = None,
                 enable_dynamic_tuning: bool = True):
        self.classifier = classifier
        self.router = StrategyRouter(registry)
        self.engine = SplitterEngine()
        self.tuner = DynamicParameterTuner() if enable_dynamic_tuning else None
        
        # 统计
        self.stats = {
            'total_processed': 0,
            'strategy_usage': {},
            'avg_chunk_count': 0
        }
    
    def process(self, text: str, 
                classification=None,
                file_path: str = "",
                mime_type: str = "",
                metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        处理文档并分块
        """
        # 1. 分类（如果未提供）
        if classification is None and self.classifier:
            classification = self.classifier.classify(file_path, text)
        
        # 2. 路由选择策略
        strategy = self.router.route(
            classification, 
            file_path=file_path,
            text_sample=text[:2000],
            mime_type=mime_type
        )
        
        # 3. 动态调参
        if self.tuner:
            strategy = self.tuner.tune(text, strategy)
        
        # 4. 执行分块
        chunks = self.engine.execute(text, strategy, metadata or {})
        
        # 5. 更新统计
        self._update_stats(strategy.name, len(chunks))
        
        return {
            'strategy_used': strategy.name,
            'splitter_type': strategy.splitter_type.value,
            'chunk_count': len(chunks),
            'chunks': chunks,
            'classification': classification,
            'parameters': {
                'chunk_size': strategy.chunk_size,
                'chunk_overlap': strategy.chunk_overlap,
                'extra_params': strategy.extra_params
            }
        }
    
    def _update_stats(self, strategy_name: str, chunk_count: int):
        self.stats['total_processed'] += 1
        self.stats['strategy_usage'][strategy_name] = \
            self.stats['strategy_usage'].get(strategy_name, 0) + 1
        
        # 滚动平均
        total = self.stats['total_processed']
        prev_avg = self.stats['avg_chunk_count']
        self.stats['avg_chunk_count'] = (prev_avg * (total - 1) + chunk_count) / total
    
    def get_stats(self) -> Dict:
        return self.stats.copy()