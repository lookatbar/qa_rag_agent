from app.chunk.router.enum import ChunkStrategy, SplitterType
from typing import Dict

class DynamicParameterTuner:
    """根据内容特征动态调整分块参数"""
    
    def tune(self, text: str, base_strategy: ChunkStrategy) -> ChunkStrategy:
        """动态调整策略参数"""
        # 计算内容特征
        features = self._analyze_content(text)
        
        # 创建策略副本
        tuned = ChunkStrategy(
            name=f"{base_strategy.name}_tuned",
            splitter_type=base_strategy.splitter_type,
            chunk_size=base_strategy.chunk_size,
            chunk_overlap=base_strategy.chunk_overlap,
            separators=base_strategy.separators.copy(),
            extra_params=base_strategy.extra_params.copy(),
            min_chunk_length=base_strategy.min_chunk_length,
            max_chunk_length=base_strategy.max_chunk_length
        )
        
        # 根据信息密度调整chunk_size
        density = features['info_density']
        if density > 0.8:  # 高密度（代码、API）
            tuned.chunk_size = int(base_strategy.chunk_size * 0.7)
            tuned.chunk_overlap = int(tuned.chunk_size * 0.15)
        elif density < 0.3:  # 低密度（散文、日志）
            tuned.chunk_size = int(base_strategy.chunk_size * 1.5)
            tuned.chunk_overlap = int(tuned.chunk_size * 0.05)
        
        # 根据文本长度调整
        text_len = len(text)
        if text_len < 1000:
            tuned.chunk_size = min(tuned.chunk_size, text_len // 2)
            tuned.chunk_overlap = 0
        
        # 根据句子长度调整分隔符优先级
        avg_sentence_len = features['avg_sentence_length']
        if avg_sentence_len > 100:  # 长句为主
            tuned.separators = ["\n\n", "\n", "。", "；"] + tuned.separators
        
        return tuned
    
    def _analyze_content(self, text: str) -> Dict[str, float]:
        """分析内容特征"""
        import re
        
        # 信息密度：实体词、专业术语占比
        words = re.findall(r'\w+', text)
        total_words = len(words) or 1
        
        # 专业术语密度（简单启发式：大写缩写、下划线命名、驼峰命名）
        tech_terms = len(re.findall(r'\b[A-Z]{2,}\b|[a-z]+_[a-z]+|[a-z][a-zA-Z]*[A-Z][a-zA-Z]*', text))
        
        # 标点密度
        punctuations = len(re.findall(r'[，。；：！？,.;:!?]', text))
        
        # 句子平均长度
        sentences = re.split(r'[。！？\n]', text)
        avg_sentence = sum(len(s) for s in sentences) / max(len(sentences), 1)
        
        return {
            'info_density': min(tech_terms / total_words * 5, 1.0),  # 归一化
            'punctuation_density': punctuations / max(len(text), 1),
            'avg_sentence_length': avg_sentence,
            'total_length': len(text)
        }