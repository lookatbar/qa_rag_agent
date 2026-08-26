from enum import Enum
from dataclasses import dataclass
from typing import Optional, Dict, List, Any

class DocCategory(Enum):
    """文档大类"""
    TECHNICAL = "technical"      # 技术文档（API、开发手册）
    POLICY = "policy"            # 规章制度（HR、合规）
    FINANCIAL = "financial"      # 财务/报表
    PRODUCT = "product"          # 产品手册/说明书
    COMMUNICATION = "comm"       # 邮件/聊天记录
    CODE = "code"                # 源代码文件
    REFERENCE = "reference"      # 参考资料/百科
    REPORT = "report"            # 分析报告/年报
    FAQ = "faq"                  # 问答对
    LOG = "log"                  # 日志文件
    TABULAR = "tabular"          # 纯表格数据
    UNKNOWN = "unknown"

class DocSubCategory(Enum):
    """子类别（用于精细化分片策略）"""
    API_DOC = "api_doc"
    ARCHITECTURE = "architecture"
    DEPLOY_GUIDE = "deploy_guide"
    HR_POLICY = "hr_policy"
    IT_POLICY = "it_policy"
    FINANCIAL_REPORT = "financial_report"
    INVOICE = "invoice"
    EMAIL_THREAD = "email_thread"
    CHAT_LOG = "chat_log"
    PYTHON_CODE = "python"
    JAVA_CODE = "java"
    SQL_CODE = "sql"

@dataclass
class ClassificationResult:
    category: DocCategory
    sub_category: Optional[DocSubCategory]
    confidence: float           # 0.0 - 1.0
    method: str                 # 使用的分类方法
    features: Dict[str, Any]    # 提取的特征
    reasoning: str              # 推理依据（LLM用）
    suggested_strategy: str     # 推荐的分片策略名