# 初始化引擎
from langchain_openai import OpenAIEmbeddings
from app.chunk.chunking.ChunkingEngine import ChunkingEngine
import tiktoken
from transformers import AutoTokenizer

engine = ChunkingEngine(
    embedding_model=OpenAIEmbeddings(
         # -------- 核心接口参数 --------
    api_key="sk-589ed8b7693744519ad8b5bce33f945e",                  # api密钥，不填读环境变量 OPENAI_API_KEY
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1", # 代理/兼容接口地址，第三方中转必填
    model="qwen3.7-text-embedding",    # 嵌入模型名称，默认 text‑embedding‑3‑small
    dimensions=1024,                   # 向量维度，**仅text‑embedding‑3系列支持**，ada‑002不能设置,

    # -------- 网络、重试、超时（RAG生产必配） --------
    request_timeout=30,                # 请求超时，秒；别名 timeout
    max_retries=3,                     # 失败最大重试次数，默认2次
    default_headers={},                # 自定义http请求头

    # -------- 文本处理相关 --------
    strip_new_lines=True,              # 是否自动去掉文本换行符，openai官方建议开启
    show_progress_bar=True,           # 批量向量化是否显示进度条，大批量文档打开True,
    tiktoken_enabled=False,            # 是否用tiktoken统计token；第三方非openai模型建议关闭False

    ),
    #tokenizer=AutoTokenizer.from_pretrained("Qwen/Qwen3-Tokenizer")  # token 解析器（可选）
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