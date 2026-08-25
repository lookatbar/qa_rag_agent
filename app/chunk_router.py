# 1. 初始化流水线
from app.chunk.classifier.AdaptiveDocumentClassifier import AdaptiveDocumentClassifier  # 之前的分类器
from app.chunk.router.StrategyRegistry import StrategyRegistry
from app.chunk.router.StrategyRouter import StrategyRouter
from app.chunk.router.ChunkingPipeline import ChunkingPipeline

classifier = AdaptiveDocumentClassifier()
registry = StrategyRegistry()
router = StrategyRouter(registry)
pipeline = ChunkingPipeline(classifier=classifier, registry=registry)

# 2. 处理Python代码
code_text = """
import os
from typing import List

def process_files(paths: List[str]) -> dict:
    '''处理文件列表'''
    results = {}
    for path in paths:
        if os.path.exists(path):
            results[path] = open(path).read()
    return results

class FileProcessor:
    def __init__(self, config):
        self.config = config
    
    def batch_process(self, files):
        return [self.process(f) for f in files]
"""

result = pipeline.process(
    text=code_text,
    file_path=r"D:\project\ai\agents\qa_agent\qa_rag_agent\ee.py",
    mime_type="text/x-python",
    metadata={"source": "github", "project": "demo"}
)

print(f"策略: {result['strategy_used']}")
print(f"分块数: {result['chunk_count']}")
for i, chunk in enumerate(result['chunks'][:3]):
    print(f"Chunk {i}: {chunk['content'][:80]}...")

# 3. 处理FAQ文档
faq_text = """
Q: 如何重置密码？
A: 请点击登录页的"忘记密码"，输入邮箱后接收重置链接。

Q: 支持哪些支付方式？
A: 我们支持支付宝、微信支付、银联卡。

Q: 如何联系客服？
A: 请发送邮件至 support@example.com 或拨打 400-xxx-xxxx。
"""

result = pipeline.process(text=faq_text, file_path=r"D:\project\ai\agents\qa_agent\qa_rag_agent\faq.md")
print(f"\nFAQ策略: {result['strategy_used']}, 分块数: {result['chunk_count']}")

# 4. 查看统计
print(pipeline.get_stats())