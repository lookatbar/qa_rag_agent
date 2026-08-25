import re
from collections import Counter
from typing import Dict, Any

class ContentFeatureExtractor:
    """提取文档内容的多维特征"""
    
    def extract(self, text: str, max_sample_len: int = 3000) -> Dict[str, Any]:
        sample = text[:max_sample_len]
        
        features = {
            # 基础统计
            'total_length': len(text),
            'sample_length': len(sample),
            'line_count': text.count('\n'),
            'avg_line_length': len(text) / max(text.count('\n'), 1),
            
            # 字符分布
            'chinese_ratio': self._chinese_ratio(sample),
            'english_ratio': self._english_ratio(sample),
            'digit_ratio': sum(c.isdigit() for c in sample) / max(len(sample), 1),
            'punctuation_ratio': sum(not c.isalnum() and not c.isspace() for c in sample) / max(len(sample), 1),
            
            # 结构特征
            'has_markdown_headers': bool(re.search(r'^#{1,6}\s', text, re.M)),
            'has_html_tags': bool(re.search(r'<[a-zA-Z][^>]*>', sample)),
            'has_code_blocks': bool(re.search(r'```|def\s+\w+|class\s+\w+|import\s+\w+', sample)),
            'has_tables': bool(re.search(r'\|.*\|.*\n\|[-:\s|]+\|', sample)) or '┌' in sample or '+-' in sample,
            'has_qa_pattern': bool(re.search(r'[Qq][:：]\s|问[：:]|答[：:]|FAQ|常见问题', sample)),
            'has_steps': bool(re.search(r'(步骤|Step\s*\d|第\s*\d+\s*步|\d+\.\s+\w+)', sample)),
            
            # 密度特征
            'newline_density': text.count('\n') / max(len(text), 1),
            'space_density': text.count(' ') / max(len(text), 1),
            'tab_density': text.count('\t') / max(len(text), 1),
            
            # 关键词密度（每1000字符）
            'keyword_density': self._keyword_density(sample),
            
            # 特殊标记
            'email_count': len(re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', sample)),
            'url_count': len(re.findall(r'https?://\S+', sample)),
            'phone_count': len(re.findall(r'1[3-9]\d{9}|\d{3,4}-\d{7,8}', sample)),
            'date_count': len(re.findall(r'\d{4}[-/年]\d{1,2}[-/月]\d{1,2}', sample)),
            'money_count': len(re.findall(r'[¥￥$€]\s*\d+[,\d]*\.?\d*|\d+[,\d]*\.?\d*\s*(元|美元|CNY|USD)', sample)),
            
            # 首行特征（通常包含标题/主题）
            'first_line': text.split('\n')[0][:100] if text else "",
        }
        
        return features
    
    def _chinese_ratio(self, text: str) -> float:
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        return chinese_chars / max(len(text), 1)
    
    def _english_ratio(self, text: str) -> float:
        english_chars = len(re.findall(r'[a-zA-Z]', text))
        return english_chars / max(len(text), 1)
    
    def _keyword_density(self, text: str) -> Dict[str, float]:
        """各类别关键词密度"""
        keywords = {
            'code': ['def ', 'class ', 'import ', 'function', 'return', 'var ', 'const ', 'print(', 'if __name__'],
            'api': ['GET', 'POST', 'PUT', 'DELETE', 'endpoint', 'request', 'response', 'JSON', 'status code', '参数'],
            'financial': ['收入', '利润', '资产', '负债', '现金流', '营收', '毛利率', '净利润', 'balance sheet', 'revenue'],
            'policy': ['制度', '规定', '规范', '办法', '通知', '全体员工', '违反', '处罚', '审批', '流程'],
            'email': ['发件人', '收件人', '抄送', '主题', 'From:', 'To:', 'Subject:', 'Dear', 'Regards'],
            'log': ['ERROR', 'WARN', 'INFO', 'DEBUG', 'timestamp', 'trace', 'exception', 'at ', '.java:', '2024-'],
        }
        
        text_lower = text.lower()
        density = {}
        for category, words in keywords.items():
            count = sum(text_lower.count(w.lower()) for w in words)
            density[category] = count / max(len(text) / 1000, 1)
        
        return density