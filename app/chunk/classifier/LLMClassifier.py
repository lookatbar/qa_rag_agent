import json
from typing import Optional, Dict
from app.chunk.classifier.emuns import DocCategory,ClassificationResult,DocSubCategory

class LLMClassifier:
    """基于大模型的零样本分类，作为最终裁决"""
    
    def __init__(self, api_key: Optional[str] = None, api_base_url: Optional[str] = None):
        self.api_key = api_key
        self.api_base_url = api_base_url
        # 也可以使用本地模型，如 Qwen2.5, DeepSeek, Llama3.1
        self.system_prompt = """你是一个企业文档分类专家。请分析给定的文档内容，判断其最可能的类别。

可选类别：
- technical: 技术文档（API文档、开发手册、架构设计、部署指南）
- policy: 规章制度（HR制度、IT安全规范、合规文件）
- financial: 财务文档（报表、发票、预算、审计）
- product: 产品手册（用户指南、功能说明、产品介绍）
- comm: 通信记录（邮件、聊天记录、会议纪要）
- code: 源代码文件
- reference: 参考资料（百科、论文、新闻）
- report: 分析报告（市场调研、数据报告、年报）
- faq: 问答对/FAQ
- log: 系统日志/操作记录
- tabular: 纯表格数据

请输出JSON格式：
{
    "category": "类别代码",
    "sub_category": "子类别（如有）",
    "confidence": 0.0-1.0,
    "reasoning": "分类理由（50字以内）",
    "key_features": ["特征1", "特征2"]
}"""
    
    def classify(self, text: str, features: Optional[Dict] = None) -> ClassificationResult:
        # 构建提示
        sample = text[:4000]  # 控制token数
        feature_text = json.dumps(features, ensure_ascii=False, indent=2) if features else "无"
        
        user_prompt = f"""请分类以下文档：

【文档内容前4000字】：
{sample}

【已提取特征】：
{feature_text}

请严格按JSON格式输出分类结果。"""

        # 调用LLM（示例用OpenAI格式，可替换为任意API）
        response = self._call_llm(self.system_prompt, user_prompt)
        
        try:
            result = json.loads(self._extract_json(response))
            
            category = DocCategory(result['category'])
            sub = DocSubCategory(result['sub_category']) if result.get('sub_category') else None
            
            return ClassificationResult(
                category=category,
                sub_category=sub,
                confidence=result.get('confidence', 0.7),
                method="llm",
                features=result.get('key_features', []),
                reasoning=result.get('reasoning', 'LLM推理'),
                suggested_strategy=self._get_strategy(category, sub)
            )
        except Exception as e:
            # LLM输出解析失败，fallback
            return ClassificationResult(
                category=DocCategory.UNKNOWN,
                sub_category=None,
                confidence=0.0,
                method="llm_failed",
                features={'error': str(e)},
                reasoning="LLM分类失败",
                suggested_strategy="default_recursive"
            )
    
    def _call_llm(self, system: str, user: str) -> str:
        # 实际调用你的LLM API
        # 这里用伪代码表示
        from openai import OpenAI
        # 阿里云百炼（DashScope）兼容 OpenAI 接口
        client = OpenAI(
            api_key=self.api_key,
            base_url=self.api_base_url
        )
        response = client.chat.completions.create(
            model="qwen3.7-plus-2026-05-26",  # 可选 qwen-turbo / qwen-max / qwen-long
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user}
            ],
            temperature=0.1,
            max_tokens=300
        )
        return response.choices[0].message.content
    
    def _extract_json(self, text: str) -> str:
        """从LLM输出中提取JSON"""
        # 尝试直接解析
        text = text.strip()
        if text.startswith('```json'):
            text = text[7:]
        if text.endswith('```'):
            text = text[:-3]
        return text.strip()
    
    def _get_strategy(self, category, sub):
        strategy_map = {
            DocCategory.CODE: "code_ast",
            DocCategory.TECHNICAL: "semantic_technical",
            DocCategory.POLICY: "hierarchical_policy",
            DocCategory.FAQ: "qa_pair",
            DocCategory.TABULAR: "table_aware",
            DocCategory.LOG: "session_based",
            DocCategory.COMMUNICATION: "thread_aware",
            DocCategory.FINANCIAL: "structured_financial",
            DocCategory.PRODUCT: "semantic_product",
            DocCategory.REPORT: "semantic_report",
            DocCategory.REFERENCE: "semantic",
        }
        return strategy_map.get(category, "default_recursive")