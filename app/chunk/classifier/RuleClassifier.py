import re
import magic
from pathlib import Path
from app.chunk.classifier.emuns import DocCategory, DocSubCategory, ClassificationResult
from typing import Optional


class RuleClassifier:
    """基于元数据的极速分类，平均耗时 < 1ms"""

    # 扩展名 → 类别映射
    EXT_MAP = {
        ".py": (DocCategory.CODE, DocSubCategory.PYTHON_CODE),
        ".java": (DocCategory.CODE, DocSubCategory.JAVA_CODE),
        ".sql": (DocCategory.CODE, DocSubCategory.SQL_CODE),
        ".js": (DocCategory.CODE, None),
        ".go": (DocCategory.CODE, None),
        ".md": (DocCategory.TECHNICAL, None),
        ".rst": (DocCategory.TECHNICAL, None),
        ".json": (DocCategory.TECHNICAL, None),
        ".yaml": (DocCategory.TECHNICAL, None),
        ".yml": (DocCategory.TECHNICAL, None),
        ".csv": (DocCategory.TABULAR, None),
        ".xlsx": (DocCategory.TABULAR, None),
        ".xls": (DocCategory.TABULAR, None),
        ".log": (DocCategory.LOG, None),
        ".eml": (DocCategory.COMMUNICATION, DocSubCategory.EMAIL_THREAD),
        ".msg": (DocCategory.COMMUNICATION, DocSubCategory.EMAIL_THREAD),
    }

    # 文件名关键词 → 类别映射
    NAME_PATTERNS = [
        (
            r"(?i)(api|接口|endpoint|swagger|openapi)",
            DocCategory.TECHNICAL,
            DocSubCategory.API_DOC,
        ),
        (
            r"(?i)(架构|architecture|系统设计)",
            DocCategory.TECHNICAL,
            DocSubCategory.ARCHITECTURE,
        ),
        (
            r"(?i)(部署|deploy|运维|docker|k8s|kubernetes)",
            DocCategory.TECHNICAL,
            DocSubCategory.DEPLOY_GUIDE,
        ),
        (
            r"(?i)(员工手册|hr|人事|招聘|考勤|薪酬)",
            DocCategory.POLICY,
            DocSubCategory.HR_POLICY,
        ),
        (
            r"(?i)(it制度|信息安全|网络安全|权限|密码)",
            DocCategory.POLICY,
            DocSubCategory.IT_POLICY,
        ),
        (
            r"(?i)(年报|季报|财报|financial|annual.report)",
            DocCategory.FINANCIAL,
            DocSubCategory.FINANCIAL_REPORT,
        ),
        (
            r"(?i)(发票|invoice|receipt|报销)",
            DocCategory.FINANCIAL,
            DocSubCategory.INVOICE,
        ),
        (r"(?i)(faq|常见问题|问答|q&a)", DocCategory.FAQ, None),
        (r"(?i)(changelog|更新日志|版本历史)", DocCategory.TECHNICAL, None),
        (
            r"(?i)(chat|对话|聊天记录|wechat|slack)",
            DocCategory.COMMUNICATION,
            DocSubCategory.CHAT_LOG,
        ),
    ]

    # MIME类型映射
    MIME_MAP = {
        "text/x-python": (DocCategory.CODE, DocSubCategory.PYTHON_CODE),
        "text/x-java-source": (DocCategory.CODE, DocSubCategory.JAVA_CODE),
        "text/x-sql": (DocCategory.CODE, DocSubCategory.SQL_CODE),
        "text/csv": (DocCategory.TABULAR, None),
        "application/vnd.ms-excel": (DocCategory.TABULAR, None),
    }

    def classify(
        self, file_path: str, file_name: str, mime_type: str
    ) -> Optional[ClassificationResult]:
        ext = Path(file_name).suffix.lower()

        # 1. 扩展名匹配（最高优先级）
        if ext in self.EXT_MAP:
            cat, sub = self.EXT_MAP[ext]
            return ClassificationResult(
                category=cat,
                sub_category=sub,
                confidence=0.95,
                method="rule_extension",
                features={"extension": ext},
                reasoning=f"文件扩展名 {ext} 明确对应 {cat.value}",
                suggested_strategy=self._get_strategy(cat, sub),
            )

        # 2. MIME类型匹配
        for mime_prefix, (cat, sub) in self.MIME_MAP.items():
            if (
                mime_type.startswith(mime_prefix)
                if mime_prefix.endswith("/")
                else mime_type == mime_prefix
            ):
                return ClassificationResult(
                    category=cat,
                    sub_category=sub,
                    confidence=0.9,
                    method="rule_mime",
                    features={"mime": mime_type},
                    reasoning=f"MIME类型 {mime_type} 匹配",
                    suggested_strategy=self._get_strategy(cat, sub),
                )

        # 3. 文件名正则匹配
        for pattern, cat, sub in self.NAME_PATTERNS:
            if re.search(pattern, file_name):
                return ClassificationResult(
                    category=cat,
                    sub_category=sub,
                    confidence=0.85,
                    method="rule_filename",
                    features={"pattern": pattern},
                    reasoning=f"文件名匹配模式: {pattern}",
                    suggested_strategy=self._get_strategy(cat, sub),
                )

        return None  # 无法确定，进入L2

    def _get_strategy(
        self, category: DocCategory, sub: Optional[DocSubCategory]
    ) -> str:
        strategy_map = {
            (DocCategory.CODE, None): "code_ast",
            (DocCategory.TECHNICAL, DocSubCategory.API_DOC): "structured_api",
            (DocCategory.TECHNICAL, None): "semantic_technical",
            (DocCategory.POLICY, None): "hierarchical_policy",
            (DocCategory.FAQ, None): "qa_pair",
            (DocCategory.TABULAR, None): "table_aware",
            (DocCategory.LOG, None): "session_based",
            (DocCategory.COMMUNICATION, None): "thread_aware",
        }
        return strategy_map.get((category, sub), "default_recursive")
