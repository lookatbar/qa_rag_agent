# 初始化引擎
from langchain_openai import OpenAIEmbeddings

engine = ChunkingEngine(
    embedding_model=OpenAIEmbeddings(),
    tokenizer=tiktoken.get_encoding("cl100k_base")  # 可选
)

# 定义策略
strategy = ChunkStrategy(
    name="tech_doc",
    splitter_type=SplitterType.RECURSIVE,
    chunk_size=800,
    chunk_overlap=100,
    separators=["\n## ", "\n### ", "\n\n", "\n", "。", " "],
    min_chunk_length=50,
    max_chunk_length=1500,
    inject_metadata={"domain": "technical"}
)

# 执行分块
text = """
# 系统架构设计

## 1. 整体架构
本系统采用微服务架构，包含以下核心模块...

## 2. 数据流
数据从采集层进入，经过清洗后存储到...

### 2.1 采集层
采集层负责接收外部数据，支持多种协议...

### 2.2 存储层
使用分布式数据库，保证高可用...
"""

result = engine.chunk(text, strategy, doc_id="doc_001")

print(f"策略: {result.strategy_name}")
print(f"分块数: {len(result.chunks)}")
print(f"质量报告: {result.quality_report}")

for chunk in result.chunks:
    print(f"\n--- Chunk {chunk.index} [{chunk.type.value}] (质量: {chunk.quality_score}) ---")
    print(chunk.content[:150] + "...")